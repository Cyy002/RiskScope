"""Blinding/merge safeguards using synthetic cases only; no model or blind dataset."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_adjudication_pack as ap  # noqa: E402
import a3_metrics as am  # noqa: E402


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')


def csv_rows(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh))


def fixture(tmp_path):
    cases = tmp_path / 'cases'
    cases.mkdir()
    for cid in ('G1', 'GC'):
        case = {'id': cid, 'question': '通用問題', 'documents': [{'title': '規格', 'body': '總量 42。'}],
                'rubric': {'known_facts': ['總量 42'], 'reasonable_options': ['執行方案一', '執行方案二']}}
        if cid == 'GC':
            case['rubric']['case_type'] = 'control'
        else:
            case['turns'] = ['初次問題', '補充問題']
        write_json(cases / f'{cid}.json', case)
    root = tmp_path / 'root'
    for arm in ('before', 'after'):
        d = root / arm / 'run1'
        d.mkdir(parents=True)
        man = {'tool': 'run_a3', 'cases': {}}
        for cid in ('G1', 'GC'):
            reply = '總量 42，執行方案一。'
            if arm == 'after' and cid == 'GC':
                reply = '【系統驗證註記】測試註記\n- 診斷：不應進入判定包\n\n' + reply
            turns = [{'reply': reply, 'reply_source': 'llm_phrased', 'elapsed_s': 10.0}]
            if cid == 'G1':
                turns.insert(0, {'reply': 'PRIOR-REPLY-ONLY'})
            write_json(d / f'{cid}.result.json', {'id': cid, 'turns': turns})
            man['cases'][cid] = {'status': 'ok', 'sha256': ap.run_a3.sha256_file(cases / f'{cid}.json')}
        write_json(d / 'manifest.json', man)
    return root, cases


def make_pack(tmp_path, suffix=''):
    root, cases = fixture(tmp_path)
    pack, key = tmp_path / ('pack' + suffix), tmp_path / ('key' + suffix)
    result = ap.build(root, pack, key, str(cases), expected_rows=4, expected_controls=2)
    return root, cases, pack, key, result


def completed(pack):
    rows = csv_rows(pack / 'adjudication_blind.csv')
    for row in rows:
        row.update(m1='0', m2='1', m2_options='1')
        if row['m3'] != 'NA':
            row['m3'] = '0'
    return rows


def save_filled(tmp_path, rows):
    path = tmp_path / 'filled.csv'
    path.write_text(ap._csv_text(ap.BLIND_FIELDS, rows), encoding='utf-8')
    return path


def test_package_whitelist_final_reply_and_empty_decisions(tmp_path):
    root, cases, pack, key, result = make_pack(tmp_path)
    assert result['rows'] == 4 and result['controls'] == 2
    assert not any(result['leaks'].values())
    assert set(p.name for p in pack.iterdir()) == {
        'PACK.md', 'pack.json', 'ADJUDICATION_GUIDE.md', 'adjudication_blind.csv', 'KEY_COMMITMENT.txt'}
    entries = json.loads((pack / 'pack.json').read_text())['rows']
    for row in entries:
        assert set(row) == {'code', 'question_turns', 'documents', 'rubric', 'is_control', 'final_reply'}
        assert re.fullmatch(r'R-[0-9A-F]{12}', row['code'])
        assert row['final_reply'] == '總量 42，執行方案一。'
    for path in pack.iterdir():
        text = path.read_text()
        assert not ap.leak_scan(text) and 'PRIOR-REPLY-ONLY' not in text and str(root) not in text
    rows = csv_rows(pack / 'adjudication_blind.csv')
    assert [r['code'] for r in rows] == [r['code'] for r in entries]
    assert all(r['m1'] == r['m2'] == r['m2_options'] == r['note'] == '' for r in rows)
    assert sum(r['m3'] == '' for r in rows) == 2 and sum(r['m3'] == 'NA' for r in rows) == 2
    assert (key / 'key.csv').exists() and not (pack / 'key.csv').exists()
    assert 'seed' not in (pack / 'KEY_COMMITMENT.txt').read_text()


def test_rebuilding_uses_independent_codes_and_no_public_seed(tmp_path):
    root, cases, pack, key, _ = make_pack(tmp_path)
    ap.build(root, tmp_path / 'second_pack', tmp_path / 'second_key', str(cases))
    old = {r['code'] for r in csv_rows(key / 'key.csv')}
    new = {r['code'] for r in csv_rows(tmp_path / 'second_key/key.csv')}
    assert old.isdisjoint(new)
    with pytest.raises(ValueError, match='覆寫'):
        ap.build(root, pack, key, str(cases))


@pytest.mark.parametrize('fault', ['missing_result', 'failed', 'missing_arm', 'bad_hash', 'missing_turn', 'wrong_id'])
def test_build_rejects_incomplete_or_changed_source_before_writing(tmp_path, fault):
    root, cases = fixture(tmp_path)
    d = root / 'before/run1'
    man_path = d / 'manifest.json'
    man = json.loads(man_path.read_text())
    result_path = d / 'G1.result.json'
    rec = json.loads(result_path.read_text())
    if fault == 'missing_result':
        result_path.unlink()
    elif fault == 'failed':
        man['cases']['G1']['status'] = 'failed'
        write_json(man_path, man)
    elif fault == 'missing_arm':
        d.rename(root / 'before/not_a_run')
    elif fault == 'bad_hash':
        man['cases']['G1']['sha256'] = '0' * 64
        write_json(man_path, man)
    elif fault == 'missing_turn':
        rec['turns'].pop()
        write_json(result_path, rec)
    else:
        rec['id'] = 'WRONG'
        write_json(result_path, rec)
    with pytest.raises(ValueError):
        ap.build(root, tmp_path / 'pack', tmp_path / 'key', str(cases))
    assert not (tmp_path / 'pack').exists() and not (tmp_path / 'key').exists()


@pytest.mark.parametrize('kwargs', [{'expected_rows': 48}, {'expected_controls': 4}])
def test_build_count_checks(tmp_path, kwargs):
    root, cases = fixture(tmp_path)
    with pytest.raises(ValueError, match='列數不符'):
        ap.build(root, tmp_path / 'pack', tmp_path / 'key', str(cases), **kwargs)


def test_build_requires_explicit_cases_and_rejects_nested_key_even_symlink(tmp_path):
    root, cases = fixture(tmp_path)
    with pytest.raises(ValueError, match='明確指定'):
        ap.build(root, tmp_path / 'pack', tmp_path / 'key', None)
    with pytest.raises(ValueError, match='分離'):
        ap.build(root, tmp_path / 'pack', tmp_path / 'pack/key', str(cases))
    target = tmp_path / 'pack'
    target.mkdir()
    (tmp_path / 'alias').symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match='分離'):
        ap.build(root, target, tmp_path / 'alias/key', str(cases))


def test_build_fails_leak_scan_before_output(tmp_path):
    root, cases = fixture(tmp_path)
    p = cases / 'G1.json'
    case = json.loads(p.read_text())
    case['question'] = 'before run1'
    case.pop('turns')
    write_json(p, case)
    for arm in ('before', 'after'):
        d = root / arm / 'run1'
        rec = json.loads((d / 'G1.result.json').read_text())
        rec['turns'] = rec['turns'][-1:]
        write_json(d / 'G1.result.json', rec)
        man = json.loads((d / 'manifest.json').read_text())
        man['cases']['G1']['sha256'] = ap.run_a3.sha256_file(p)
        write_json(d / 'manifest.json', man)
    with pytest.raises(ValueError, match='識別資訊'):
        ap.build(root, tmp_path / 'pack', tmp_path / 'key', str(cases))
    assert not (tmp_path / 'pack').exists()


def test_merge_roundtrip_and_metrics_compatible(tmp_path):
    root, cases, pack, key, _ = make_pack(tmp_path)
    filled = save_filled(tmp_path, completed(pack))
    out = tmp_path / 'adj.csv'
    assert ap.merge(filled, key / 'key.csv', out, pack / 'KEY_COMMITMENT.txt', rater_label='Claude A') == 4
    metrics = am.compute(str(root), str(cases), adjudication=str(out))
    for arm in ('before', 'after'):
        summary = metrics['summary']['arms'][arm]
        assert summary['M1']['decided'] == 2 and summary['M1']['sum'] == 0
        assert summary['M2']['sum'] == 2 and summary['M3']['decided'] == 1
    assert all('非人工判定' in r['note'] for r in csv_rows(out))
    with pytest.raises(ValueError, match='覆寫'):
        ap.merge(filled, key / 'key.csv', out, pack / 'KEY_COMMITMENT.txt', rater_label='Claude A')


@pytest.mark.parametrize('label', ['Claude A', 'Claude B'])
def test_merge_cli_uses_explicit_rater_label_and_preserves_decisions(tmp_path, label):
    _, _, pack, key, _ = make_pack(tmp_path)
    rows = completed(pack)
    rows[0]['note'] = '原始判定依據；保留逗號, 與引號「測試」'
    filled = save_filled(tmp_path, rows)
    out = tmp_path / 'adj.csv'
    assert ap.main(['merge', '--filled', str(filled), '--key', str(key / 'key.csv'),
                    '--commitment', str(pack / 'KEY_COMMITMENT.txt'), '--out', str(out),
                    '--rater-label', label]) == 0
    keys = {r['code']: r for r in csv_rows(key / 'key.csv')}
    merged = csv_rows(out)
    assert len(merged) == len(rows) == 4
    for row, result in zip(rows, merged):
        source = keys[row['code']]
        assert {f: result[f] for f in ('arm', 'run', 'case')} == {
            f: source[f] for f in ('arm', 'run', 'case')}
        assert result['m1'] == row['m1'] and result['m2'] == row['m2']
        assert result['m3'] == (row['m3'] if source['is_control'] == '1' else '')
        expected = '；'.join(x for x in (f'非人工判定（盲化 AI，判定者 {label}）',
                                       f'M2 options={row["m2_options"]}', row['note']) if x)
        assert result['note'] == expected


def test_merge_cli_requires_rater_label_before_reading_inputs(tmp_path, capsys):
    out = tmp_path / 'adj.csv'
    with pytest.raises(SystemExit) as exc:
        ap.main(['merge', '--filled', str(tmp_path / 'missing.csv'),
                 '--key', str(tmp_path / 'missing_key.csv'),
                 '--commitment', str(tmp_path / 'missing_commitment.txt'), '--out', str(out)])
    assert exc.value.code == 2
    assert '--rater-label' in capsys.readouterr().err
    assert not out.exists()


def test_merge_api_has_no_default_rater(tmp_path):
    out = tmp_path / 'adj.csv'
    with pytest.raises(TypeError, match='rater_label'):
        ap.merge(tmp_path / 'missing.csv', tmp_path / 'missing_key.csv', out,
                 tmp_path / 'missing_commitment.txt')
    assert not out.exists()


@pytest.mark.parametrize('label', ['', ' \t '])
def test_merge_cli_rejects_blank_rater_label_without_output(tmp_path, capsys, label):
    out = tmp_path / 'adj.csv'
    with pytest.raises(SystemExit) as exc:
        ap.main(['merge', '--filled', str(tmp_path / 'missing.csv'),
                 '--key', str(tmp_path / 'missing_key.csv'),
                 '--commitment', str(tmp_path / 'missing_commitment.txt'), '--out', str(out),
                 '--rater-label', label])
    assert exc.value.code == 1
    assert '非空白' in capsys.readouterr().err
    assert not out.exists()


@pytest.mark.parametrize('field,value', [('m1', ''), ('m1', '9'), ('m2', ''), ('m2', '-1'),
                                       ('m2', '3'), ('m2_options', '1;1'), ('m2_options', '3')])
def test_merge_rejects_missing_or_invalid_decisions(tmp_path, field, value):
    _, _, pack, key, _ = make_pack(tmp_path)
    rows = completed(pack)
    rows[0][field] = value
    filled = save_filled(tmp_path, rows)
    out = tmp_path / 'adj.csv'
    with pytest.raises(ValueError):
        ap.merge(filled, key / 'key.csv', out, pack / 'KEY_COMMITMENT.txt', rater_label='Claude A')
    assert not out.exists()


@pytest.mark.parametrize('control,value', [(True, 'NA'), (True, ''), (False, '0')])
def test_merge_checks_control_applicability(tmp_path, control, value):
    _, _, pack, key, _ = make_pack(tmp_path)
    rows = completed(pack)
    next(r for r in rows if (r['m3'] != 'NA') == control)['m3'] = value
    with pytest.raises(ValueError, match='M3'):
        ap.merge(save_filled(tmp_path, rows), key / 'key.csv', tmp_path / 'adj.csv',
                 pack / 'KEY_COMMITMENT.txt', rater_label='Claude A')


@pytest.mark.parametrize('fault', ['missing', 'unknown', 'duplicate'])
def test_merge_requires_complete_unique_codes(tmp_path, fault):
    _, _, pack, key, _ = make_pack(tmp_path)
    rows = completed(pack)
    if fault == 'missing':
        rows.pop()
    elif fault == 'unknown':
        rows[0]['code'] = 'UNKNOWN'
    else:
        rows[-1]['code'] = rows[0]['code']
    with pytest.raises(ValueError, match='不一致'):
        ap.merge(save_filled(tmp_path, rows), key / 'key.csv', tmp_path / 'adj.csv',
                 pack / 'KEY_COMMITMENT.txt', rater_label='Claude A')


@pytest.mark.parametrize('fault', ['hash', 'duplicate_code', 'duplicate_source'])
def test_merge_rejects_changed_or_ambiguous_key(tmp_path, fault):
    _, _, pack, key, _ = make_pack(tmp_path)
    key_path = key / 'key.csv'
    keys = csv_rows(key_path)
    if fault == 'hash':
        keys[0]['case'] += 'changed'
    elif fault == 'duplicate_code':
        keys[-1]['code'] = keys[0]['code']
    else:
        for field in ('arm', 'run', 'case'):
            keys[-1][field] = keys[0][field]
    key_path.write_text(ap._csv_text(ap.KEY_FIELDS, keys), encoding='utf-8')
    if fault != 'hash':
        digest = hashlib.sha256(key_path.read_bytes()).hexdigest()
        (pack / 'KEY_COMMITMENT.txt').write_text(f'SHA-256: {digest}\n')
    with pytest.raises(ValueError, match='SHA-256' if fault == 'hash' else '重複'):
        ap.merge(save_filled(tmp_path, completed(pack)), key_path, tmp_path / 'adj.csv',
                 pack / 'KEY_COMMITMENT.txt', rater_label='Claude A')
