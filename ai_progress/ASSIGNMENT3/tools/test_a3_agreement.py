"""Agreement tests: generated synthetic CSVs only; no experiment files or branches."""
import builtins
import csv
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_agreement as ag

FIELDS = ['code', 'm1', 'm2', 'm3', 'm2_options', 'note']


def row(i, m1=None, m2=None, m3=None, options=None):
    m2 = i % 3 if m2 is None else m2
    options = list(range(1, m2 + 1)) if options is None else options
    return {'code': f'SYNTH-{i:03d}', 'm1': str(i % 2 if m1 is None else m1), 'm2': str(m2),
            'm3': str(i % 2) if m3 is None and i < 4 else ('NA' if m3 is None else str(m3)),
            'm2_options': ';'.join(str(x) for x in options), 'note': 'SYNTHETIC-PRIVATE-RATIONALE'}


def write(path, rows, fields=FIELDS, bom=False):
    with open(path, 'w', encoding='utf-8-sig' if bom else 'utf-8', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return path


def pair(tmp_path, a=None, b=None):
    a = [row(i) for i in range(48)] if a is None else a
    b = [dict(r) for r in a] if b is None else b
    return write(tmp_path / 'a.csv', a), write(tmp_path / 'b.csv', b)


def key_rows():
    return [{'code': f'SYNTH-{i:03d}', 'arm': 'before' if i < 24 else 'after',
             'run': str(1 + i % 2), 'case': f'PRIVATE-SOURCE-{i:03d}',
             'is_control': '1' if i < 4 else '0', 'reasonable_options_count': '4'} for i in range(48)]


def write_key(path, rows=None):
    return write(path, key_rows() if rows is None else rows,
                 ['code', 'arm', 'run', 'case', 'is_control', 'reasonable_options_count'])


def test_complete_agreement(tmp_path):
    a, b = pair(tmp_path)
    result = ag.analyze(a, b)
    assert result['n'] == 48 and result['control_n'] == 4
    assert result['m1']['agreement'] == {'matches': 48, 'n': 48, 'rate': 1.0}
    assert result['m1']['cohen_kappa'] == 1
    assert result['m1']['crosstab']['counts'] == [[24, 0], [0, 24]]
    assert result['m3']['agreement']['rate'] == 1 and result['m3']['cohen_kappa'] is None
    assert '樣本少' in result['m3']['kappa_reason']
    assert result['m2']['linear_weighted_kappa'] == 1 and result['m2']['mean_absolute_difference'] == 0
    assert result['m2_options']['mean_jaccard'] == 1 and result['disagreements'] == []
    assert not result['key_used'] and 'by_arm' not in result
    assert 'SYNTHETIC-PRIVATE-RATIONALE' not in json.dumps(result)


def test_complete_balanced_disagreement(tmp_path):
    a = [row(i, m1=i % 2, m2=2 * (i % 2), m3=i % 2 if i < 4 else 'NA') for i in range(48)]
    b = [row(i, m1=1 - i % 2, m2=2 * (1 - i % 2), m3=1 - i % 2 if i < 4 else 'NA') for i in range(48)]
    result = ag.analyze(*pair(tmp_path, a, b))
    assert result['m1']['cohen_kappa'] == -1 and result['m1']['agreement']['rate'] == 0
    assert result['m1']['crosstab']['counts'] == [[0, 24], [24, 0]]
    assert result['m3']['crosstab']['counts'] == [[0, 2], [2, 0]]
    assert result['m3']['agreement']['rate'] == 0
    assert result['m2']['exact_agreement']['rate'] == 0
    assert result['m2']['mean_absolute_difference'] == 2 and result['m2']['linear_weighted_kappa'] == -1
    assert result['m2_options']['mean_jaccard'] == 0 and len(result['disagreements']) == 48


def test_known_small_kappa_examples_and_gapped_count_scale(tmp_path):
    m1 = ag.binary_stats([0, 0, 0, 1], [0, 0, 1, 1])
    assert m1['crosstab']['counts'] == [[2, 1], [0, 1]]
    assert m1['agreement']['rate'] == 3 / 4 and m1['expected_agreement'] == 1 / 2
    assert m1['cohen_kappa'] == 1 / 2
    m2 = ag.count_stats([0, 0, 1, 4], [0, 1, 1, 4])
    assert m2['exact_agreement']['rate'] == 3 / 4 and m2['mean_absolute_difference'] == 1 / 4
    assert m2['observed_weighted_agreement'] == 15 / 16
    assert m2['expected_weighted_agreement'] == 19 / 32
    assert m2['linear_weighted_kappa'] == pytest.approx(11 / 13)
    assert m2['linear_weighted_kappa'] != pytest.approx(5 / 7)  # wrong rank compression
    assert m2['linear_weighting']['category_max'] == 4
    aa, bb = [0, 0, 1, 4], [0, 1, 1, 4]
    a = [row(i, m1=[0, 0, 0, 1][i % 4], m2=aa[i % 4]) for i in range(48)]
    b = [row(i, m1=[0, 0, 1, 1][i % 4], m2=bb[i % 4]) for i in range(48)]
    result = ag.analyze(*pair(tmp_path, a, b))
    assert result['m1']['cohen_kappa'] == 1 / 2
    assert result['m2']['linear_weighted_kappa'] == pytest.approx(11 / 13)


def test_degenerate_and_empty_kappa_are_null_not_nan():
    for value in (0, 1):
        result = ag.binary_stats([value] * 4, [value] * 4)
        assert result['agreement']['rate'] == 1 and result['cohen_kappa'] is None
        assert 'expected agreement = 1' in result['kappa_reason']
    assert ag.binary_stats([0, 0], [1, 1])['cohen_kappa'] == 0
    for value in (0, 3):
        result = ag.count_stats([value] * 4, [value] * 4)
        assert result['linear_weighted_kappa'] is None and result['mean_absolute_difference'] == 0
        json.dumps(result, allow_nan=False)
    assert ag.binary_stats([], [])['agreement']['rate'] is None
    assert ag.binary_stats([], [])['cohen_kappa'] is None
    assert ag.count_stats([], [])['mean_absolute_difference'] is None
    assert ag.count_stats([], [])['linear_weighted_kappa'] is None
    assert ag.binary_stats([1], [1])['cohen_kappa'] is None


def test_jaccard_macro_empty_union_and_equal_counts_different_options(tmp_path):
    options_a = [[], [1], [1, 2], [2, 4]]
    options_b = [[], [1, 3], [3, 4], [2, 4]]
    a = [row(i, m2=len(options_a[i % 4]), options=options_a[i % 4]) for i in range(48)]
    b = [row(i, m2=len(options_b[i % 4]), options=options_b[i % 4]) for i in range(48)]
    result = ag.analyze(*pair(tmp_path, a, b))
    assert result['m2_options']['mean_jaccard'] == 5 / 8
    assert result['m2_options']['mean_jaccard'] != 3 / 8  # micro instead of macro
    assert result['m2']['exact_agreement']['rate'] == 3 / 4
    disagreement = next(r for r in result['disagreements'] if r['code'] == 'SYNTH-002')
    assert disagreement['a']['m2'] == disagreement['b']['m2'] == 2
    assert disagreement['a']['m2_options'] == [1, 2] and disagreement['b']['m2_options'] == [3, 4]
    assert set(disagreement) == {'code', 'a', 'b'}


def test_pairing_ignores_row_and_option_order_and_accepts_bom(tmp_path):
    a, b = pair(tmp_path)
    reference = ag.analyze(a, b)
    rows = [row(i) for i in reversed(range(48))]
    for r in rows:
        r['m2_options'] = ';'.join(reversed(r['m2_options'].split(';')))
        r['note'] = 'different explanation only'
    write(b, rows, bom=True)
    assert ag.analyze(a, b) == reference


def test_m3_only_common_control_rows_and_zero_controls(tmp_path):
    a = [row(i, m3=0 if i in (1, 2) else 'NA') for i in range(48)]
    b = [row(i, m3=(1 if i == 2 else 0) if i in (1, 2) else 'NA') for i in range(48)]
    result = ag.analyze(*pair(tmp_path, a, b))
    assert result['m3']['n'] == 2 and result['m3']['agreement']['rate'] == 1 / 2
    assert result['m3']['crosstab']['counts'] == [[1, 1], [0, 0]]
    a = [row(i, m3='NA') for i in range(48)]
    result = ag.analyze(*pair(tmp_path, a))
    assert result['m3']['n'] == 0 and result['m3']['agreement']['rate'] is None


@pytest.mark.parametrize('field,value', [
    ('m1', ''), ('m1', '2'), ('m1', '-1'), ('m1', '0.0'),
    ('m3', ''), ('m3', '2'), ('m3', 'na'),
    ('m2', ''), ('m2', '-1'), ('m2', '1.5'), ('m2', '01'),
    ('m2_options', '1'), ('m2_options', '0'), ('m2_options', '-1'),
    ('m2_options', '1;1'), ('m2_options', '01'), ('m2_options', '1;'),
    ('code', ''), ('code', ' leading-space'), ('code', 'embedded\nnewline')])
def test_invalid_values_are_rejected(tmp_path, field, value):
    rows = [row(i) for i in range(48)]
    rows[0][field] = value
    a, b = pair(tmp_path, b=rows)
    with pytest.raises(ag.AgreementError):
        ag.analyze(a, b)


@pytest.mark.parametrize('fault', ['47_rows', '49_rows', 'duplicate_code', 'different_codes', 'na_mask'])
def test_invalid_pair_structure_is_rejected(tmp_path, fault):
    rows = [row(i) for i in range(48)]
    if fault == '47_rows':
        rows.pop()
    elif fault == '49_rows':
        rows.append(row(48))
    elif fault == 'duplicate_code':
        rows[1]['code'] = rows[0]['code']
    elif fault == 'different_codes':
        rows[0]['code'] = 'UNKNOWN-CODE'
    else:
        rows[0]['m3'] = 'NA'
    with pytest.raises(ag.AgreementError):
        ag.analyze(*pair(tmp_path, b=rows))


@pytest.mark.parametrize('fault', ['missing_header', 'extra_header', 'duplicate_header', 'short_row', 'long_row', 'bad_utf8'])
def test_invalid_csv_shape_is_rejected(tmp_path, fault):
    a, b = pair(tmp_path)
    if fault == 'missing_header':
        b.write_text('code,m1\nSYNTH-000,0\n')
    elif fault == 'extra_header':
        b.write_text('code,m1,m2,m3,m2_options,note,arm\n')
    elif fault == 'duplicate_header':
        b.write_text('code,m1,m2,m3,m2_options,note,note\n')
    elif fault == 'short_row':
        b.write_text(b.read_text().replace('SYNTH-000,0,0,0,,SYNTHETIC-PRIVATE-RATIONALE', 'SYNTH-000,0', 1))
    elif fault == 'long_row':
        b.write_text(b.read_text().replace('SYNTH-000,0,0,0,,SYNTHETIC-PRIVATE-RATIONALE', 'SYNTH-000,0,0,0,,x,EXTRA', 1))
    else:
        b.write_bytes(b'\xff\xfe\xff')
    with pytest.raises(ag.AgreementError):
        ag.analyze(a, b)


def test_key_is_never_opened_or_searched_when_not_supplied(tmp_path, monkeypatch):
    a, b = pair(tmp_path)
    write_key(tmp_path / 'key.csv')  # decoy must not be discovered
    allowed = {a.resolve(), b.resolve()}
    real_open = builtins.open
    real_path_open = Path.open

    def guarded_open(path, *args, **kwargs):
        assert Path(path).resolve() in allowed, f'unexpected file read: {path}'
        return real_open(path, *args, **kwargs)

    def guarded_path_open(path, *args, **kwargs):
        assert Path(path).resolve() in allowed, f'unexpected Path read: {path}'
        return real_path_open(path, *args, **kwargs)

    monkeypatch.setattr(builtins, 'open', guarded_open)
    monkeypatch.setattr(Path, 'open', guarded_path_open)
    monkeypatch.setattr(Path, 'glob', lambda *args, **kwargs: pytest.fail('must not search for key'))
    monkeypatch.setattr(ag, 'load_key', lambda *args, **kwargs: pytest.fail('must not load key'))
    assert not ag.analyze(a, b)['key_used']


def test_explicit_key_adds_aggregate_arm_rates_without_source_mapping(tmp_path):
    a = [row(i) for i in range(48)]
    b = [dict(r) for r in a]
    b[0]['m1'] = '1'
    a_path, b_path = pair(tmp_path, a, b)
    key = write_key(tmp_path / 'key.csv')
    result = ag.analyze(a_path, b_path, key)
    assert result['key_used']
    assert result['by_arm']['before']['m1'] == {'matches': 23, 'n': 24, 'rate': 23 / 24}
    assert result['by_arm']['after']['m1']['rate'] == 1
    assert result['by_arm']['after']['m3']['n'] == 0
    assert result['by_arm']['after']['m3']['rate'] is None
    assert all('code' not in group for group in result['by_arm'].values())
    for disagreement in result['disagreements']:
        assert set(disagreement) == {'code', 'a', 'b'}
        assert all(set(disagreement[k]) == {'m1', 'm2', 'm3', 'm2_options'} for k in ('a', 'b'))
    text = json.dumps(result) + ag.to_markdown(result)
    assert 'PRIVATE-SOURCE' not in text and 'SYNTHETIC-PRIVATE-RATIONALE' not in text


@pytest.mark.parametrize('fault', ['missing_code', 'duplicate_code', 'bad_arm', 'bad_control', 'wrong_control', 'bad_limit', 'low_limit'])
def test_invalid_explicit_key_stops(tmp_path, fault):
    a, b = pair(tmp_path)
    rows = key_rows()
    if fault == 'missing_code':
        rows.pop()
    elif fault == 'duplicate_code':
        rows[1]['code'] = rows[0]['code']
    elif fault == 'bad_arm':
        rows[0]['arm'] = 'unknown'
    elif fault == 'bad_control':
        rows[0]['is_control'] = 'NA'
    elif fault == 'wrong_control':
        rows[0]['is_control'] = '0'
    elif fault == 'bad_limit':
        rows[0]['reasonable_options_count'] = '-1'
    else:
        rows[2]['reasonable_options_count'] = '1'
    with pytest.raises(ag.AgreementError):
        ag.analyze(a, b, write_key(tmp_path / 'key.csv', rows))


def test_minimal_explicit_key_with_just_code_and_arm(tmp_path):
    a, b = pair(tmp_path)
    key = write(tmp_path / 'key.csv', [{'code': r['code'], 'arm': r['arm']} for r in key_rows()], ['code', 'arm'])
    assert ag.analyze(a, b, key)['by_arm']['before']['n'] == 24


def test_cli_writes_json_and_markdown_for_synthetic_data(tmp_path, capsys):
    a, b = pair(tmp_path)
    out_json, out_md = tmp_path / 'reports/agreement.json', tmp_path / 'reports/agreement.md'
    assert ag.main(['--a', str(a), '--b', str(b), '--out-json', str(out_json), '--out-md', str(out_md)]) == 0
    result = json.loads(out_json.read_text())
    text = out_md.read_text()
    assert result['n'] == 48 and result['disagreements'] == []
    assert 'Cohen' in text and 'M3 控制列交叉表' in text and '無不一致代號' in text
    assert '非人工判定' in text and 'SYNTHETIC-PRIVATE-RATIONALE' not in text
    assert '48 paired rows' in capsys.readouterr().out


def test_cli_invalid_input_creates_no_outputs(tmp_path, capsys):
    a, b = pair(tmp_path)
    write(b, [row(i) for i in range(47)])
    out_json, out_md = tmp_path / 'new/report.json', tmp_path / 'new/report.md'
    with pytest.raises(SystemExit) as exc:
        ag.main(['--a', str(a), '--b', str(b), '--out-json', str(out_json), '--out-md', str(out_md)])
    assert exc.value.code == 1 and '48' in capsys.readouterr().err
    assert not out_json.exists() and not out_md.exists() and not out_json.parent.exists()


@pytest.mark.parametrize('alias', ['a', 'b', 'key', 'same_outputs', 'symlink_a'])
def test_cli_cannot_overwrite_inputs_or_alias_outputs(tmp_path, alias):
    a, b = pair(tmp_path)
    key = write_key(tmp_path / 'key.csv')
    original = {p: p.read_bytes() for p in (a, b, key)}
    out_json, out_md = tmp_path / 'report.json', tmp_path / 'report.md'
    if alias in ('a', 'b', 'key'):
        out_json = {'a': a, 'b': b, 'key': key}[alias]
    elif alias == 'same_outputs':
        out_md = out_json
    else:
        out_json.symlink_to(a)
    with pytest.raises(SystemExit) as exc:
        ag.main(['--a', str(a), '--b', str(b), '--key', str(key),
                 '--out-json', str(out_json), '--out-md', str(out_md)])
    assert exc.value.code == 1
    assert all(p.read_bytes() == data for p, data in original.items())
