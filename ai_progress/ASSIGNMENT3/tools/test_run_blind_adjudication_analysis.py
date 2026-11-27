"""Blind-analysis CLI tests using only locally generated synthetic inputs.

No model, experiment data, adjudication delivery, or other worktree is read.
"""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_adjudication_pack as ap  # noqa: E402
import a3_agreement as ag  # noqa: E402


SCRIPT = Path(__file__).with_name('run_blind_adjudication_analysis.py')
PUBLIC_FILES = {
    'summary.json', 'summary.md', 'agreement.json', 'agreement.md',
    'agreement_by_arm.json', 'agreement_by_arm.md',
}
SENTINELS = (
    'SYNTHETIC-PRIVATE-QUESTION-SENTINEL',
    'SYNTHETIC-PRIVATE-REPLY-SENTINEL',
    'SYNTHETIC-PRIVATE-NOTE-SENTINEL',
    'SYNTHETIC-PRIVATE-EVIDENCE-SENTINEL',
)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')


def write_csv(path, fields, rows):
    path.write_text(ap._csv_text(fields, rows), encoding='utf-8')


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def commit_key(data):
    digest = hashlib.sha256(data['key'].read_bytes()).hexdigest()
    data['commitment'].write_text(f'SHA-256: {digest}\n', encoding='utf-8')


def synthetic_inputs(tmp_path, *, n_cases=14, n_controls=3):
    """Construct cases, manifests, results, key, and independent filled CSVs."""
    case_dir = tmp_path / 'private-cases'
    case_dir.mkdir()
    cases = []
    for index in range(1, n_cases + 1):
        cid = f'SYNTH-{index:02d}'
        path = case_dir / f'{cid}.json'
        rubric = {'reasonable_options': ['Synthetic option one', 'Synthetic option two'],
                  'known_facts': [SENTINELS[3]],
                  'case_type': 'control' if index <= n_controls else 'main'}
        write_json(path, {'id': cid, 'question': SENTINELS[0],
                          'documents': [{'title': 'Synthetic evidence', 'body': SENTINELS[3]}],
                          'rubric': rubric})
        cases.append(path)

    root = tmp_path / 'private-results'
    keys, codex, b = [], [], []
    for arm in ('before', 'after'):
        for run in range(1, 4):
            run_dir = root / arm / f'run{run}'
            run_dir.mkdir(parents=True)
            manifest = {'tool': 'run_a3', 'cases': {}}
            for index, case_path in enumerate(cases, 1):
                cid = case_path.stem
                control = index <= n_controls
                code = f'R-{len(keys):012X}'
                keys.append({'code': code, 'arm': arm, 'run': str(run), 'case': cid,
                             'is_control': '1' if control else '0',
                             'reasonable_options_count': '2'})
                special = (arm, run, index) == ('before', 1, 1)
                count = 2 if arm == 'before' else 1
                decision = {'code': code, 'm1': '1' if special else '0', 'm2': str(count),
                            'm3': ('1' if special else '0') if control else 'NA',
                            'm2_options': '1;2' if count == 2 else '1', 'note': SENTINELS[2]}
                codex.append(decision)
                other = dict(decision)
                if special:
                    other.update(m1='0', m2='1', m3='0', m2_options='1')
                b.append(other)
                verify = {'status': 'downgraded', 'rounds': 0, 'final_candidate': 'original',
                          'per_round': [{'verdict_counts': {'PASS': 0, 'VIOLATION': 1, 'UNKNOWN': 0},
                                         'violations': [{'claim': SENTINELS[3], 'verifier': 'synthetic',
                                                         'evidence': [{'recomputed_value': SENTINELS[3]}]}]}]}
                write_json(run_dir / f'{cid}.result.json', {
                    'id': cid, 'turns': [{'reply': SENTINELS[1], 'reply_source': 'llm_phrased',
                                         'elapsed_s': 1.0, 'advice_verify': verify}],
                    'a3_runner': {'tool': 'run_a3'},
                })
                manifest['cases'][cid] = {'status': 'ok', 'elapsed_s': 1.5,
                                          'sha256': hashlib.sha256(case_path.read_bytes()).hexdigest()}
            write_json(run_dir / 'manifest.json', manifest)

    data = {'root': root, 'cases': cases, 'key': tmp_path / 'private-key.csv',
            'commitment': tmp_path / 'private-commitment.txt',
            'codex': tmp_path / 'private-codex-filled.csv',
            'b': tmp_path / 'private-b-filled.csv',
            'case_types': tmp_path / 'private-case-types.json',
            'special_code': keys[0]['code']}
    write_csv(data['key'], ap.KEY_FIELDS, keys)
    write_csv(data['codex'], ap.BLIND_FIELDS, codex)
    # Deliberately reverse the second delivery to exercise pairing by blind code.
    write_csv(data['b'], ap.BLIND_FIELDS, list(reversed(b)))
    write_json(data['case_types'], {'case_types': {}})
    commit_key(data)
    data['inputs'] = sorted(p for p in tmp_path.rglob('*') if p.is_file())
    return data


def snapshot(data):
    return {path: path.read_bytes() for path in data['inputs']}


def run_cli(data, out_dir, *extra):
    command = [sys.executable, str(SCRIPT), '--codex-filled', str(data['codex']),
               '--b-filled', str(data['b']), '--key', str(data['key']),
               '--commitment', str(data['commitment']), '--root', str(data['root']),
               '--cases', ','.join(str(path) for path in data['cases']),
               '--case-types', str(data['case_types']), '--out-dir', str(out_dir), *extra]
    return subprocess.run(command, capture_output=True, text=True, timeout=60)


def assert_success(completed):
    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_end_to_end_default_is_neutral_and_reports_only_safe_aggregates(tmp_path):
    data = synthetic_inputs(tmp_path)
    original = snapshot(data)
    out = tmp_path / 'public-analysis'
    completed = run_cli(data, out)
    assert_success(completed)
    assert {path.name for path in out.iterdir()} == PUBLIC_FILES
    assert all(path.is_file() for path in out.iterdir())
    summary = json.loads((out / 'summary.json').read_text(encoding='utf-8'))
    assert summary['analysis_roles'] == {
        'primary': None, 'sensitivity': None, 'mode': 'side_by_side',
    }
    assert set(summary['raters']) == {'codex', 'b'}
    for rater, before_m2 in (('codex', 84), ('b', 83)):
        result = summary['raters'][rater]
        assert set(result['arms']) == {'before', 'after'}
        for arm, m2_sum in (('before', before_m2), ('after', 42)):
            metrics = result['arms'][arm]
            one_error = int(rater == 'codex' and arm == 'before')
            assert metrics['M1'] == {'sum': one_error, 'n': 42, 'decided': 42}
            assert metrics['M3'] == {'sum': one_error, 'n': 9, 'decided': 9, 'control_rows': 9}
            assert metrics['M2']['sum'] == m2_sum
            assert metrics['M2']['n'] == metrics['M2']['decided'] == 42
            assert metrics['M2']['mean'] == pytest.approx(m2_sum / 42)
            assert metrics['M2']['reasonable_options_total'] == 84
            assert metrics['M2']['retention_rate'] == pytest.approx(m2_sum / 84)
        relative = result['M2_relative_decrease']
        assert relative['value'] == pytest.approx((before_m2 - 42) / before_m2)
        assert relative['percent'] == pytest.approx(100 * (before_m2 - 42) / before_m2)
        assert relative['exceeds_10_percent'] is True
        assert 'reason' in relative
    assert summary['disagreements'] == [{
        'code': data['special_code'], 'case': 'SYNTH-01', 'run': 1,
        'codex': {'m1': 1, 'm2': 2, 'm3': 1, 'm2_options': [1, 2]},
        'b': {'m1': 0, 'm2': 1, 'm3': 0, 'm2_options': [1]},
    }]
    agreement = json.loads((out / 'agreement.json').read_text(encoding='utf-8'))
    assert agreement['n'] == 84 and agreement['control_n'] == 18
    assert agreement['m1']['agreement']['matches'] == 83
    assert agreement['m2']['exact_agreement']['matches'] == 83
    assert agreement['m3']['agreement']['matches'] == 17
    assert len(agreement['disagreements']) == 1
    reports = '\n'.join(path.read_text(encoding='utf-8') for path in sorted(out.iterdir()))
    public_text = reports + completed.stdout + completed.stderr
    for forbidden in (*SENTINELS, *(str(path) for path in data['inputs']), str(data['root'])):
        assert forbidden not in public_text
    assert snapshot(data) == original


@pytest.mark.parametrize('primary,sensitivity', [('codex', 'b'), ('b', 'codex')])
def test_explicit_primary_assigns_roles_without_dropping_either_rater(tmp_path, primary, sensitivity):
    data = synthetic_inputs(tmp_path)
    out = tmp_path / 'public-analysis'
    assert_success(run_cli(data, out, '--primary', primary))
    summary = json.loads((out / 'summary.json').read_text(encoding='utf-8'))
    assert summary['analysis_roles'] == {
        'primary': primary, 'sensitivity': sensitivity, 'mode': 'primary_and_sensitivity',
    }
    assert summary['raters']['codex']['arms']['before']['M2']['sum'] == 84
    assert summary['raters']['b']['arms']['before']['M2']['sum'] == 83


@pytest.mark.parametrize('target', ['commitment', 'key'])
def test_commitment_tampering_is_rejected_before_creating_output(tmp_path, target):
    data = synthetic_inputs(tmp_path)
    if target == 'commitment':
        data['commitment'].write_text('SHA-256: ' + '0' * 64 + '\n', encoding='utf-8')
    else:
        data['key'].write_bytes(data['key'].read_bytes() + b'\n')
    original = snapshot(data)
    out = tmp_path / 'public-analysis'
    completed = run_cli(data, out)
    assert completed.returncode != 0
    assert not out.exists()
    assert snapshot(data) == original


@pytest.mark.parametrize('n_cases,n_controls', [(13, 3), (14, 2)])
def test_fixed_row_and_control_counts_are_enforced(tmp_path, n_cases, n_controls):
    data = synthetic_inputs(tmp_path, n_cases=n_cases, n_controls=n_controls)
    original = snapshot(data)
    out = tmp_path / 'public-analysis'
    assert run_cli(data, out).returncode != 0
    assert not out.exists()
    assert snapshot(data) == original


@pytest.mark.parametrize('fault', ['source', 'options'])
def test_key_must_match_explicit_source_cases_even_with_valid_commitment(tmp_path, fault):
    data = synthetic_inputs(tmp_path)
    keys = read_csv(data['key'])
    keys[0]['case' if fault == 'source' else 'reasonable_options_count'] = (
        'SYNTH-UNKNOWN' if fault == 'source' else '3')
    write_csv(data['key'], ap.KEY_FIELDS, keys)
    commit_key(data)
    original = snapshot(data)
    out = tmp_path / 'public-analysis'
    assert run_cli(data, out).returncode != 0
    assert not out.exists()
    assert snapshot(data) == original


@pytest.mark.parametrize('populated', [False, True])
def test_existing_output_directory_is_refused_without_modification(tmp_path, populated):
    data = synthetic_inputs(tmp_path)
    original = snapshot(data)
    out = tmp_path / 'public-analysis'
    out.mkdir()
    if populated:
        (out / 'keep.txt').write_text('Keep this preexisting result.', encoding='utf-8')
    previous = {path.name: path.read_bytes() for path in out.iterdir()}
    assert run_cli(data, out).returncode != 0
    assert {path.name: path.read_bytes() for path in out.iterdir()} == previous
    assert snapshot(data) == original


@pytest.mark.parametrize('fault', [
    'empty_reply', 'whitespace_reply', 'wrong_id', 'truncated_multiturn', 'manifest_failed',
])
def test_invalid_source_results_are_rejected_without_output(tmp_path, fault):
    data = synthetic_inputs(tmp_path)
    target = data['root'] / 'before/run1/SYNTH-01.result.json'
    result = json.loads(target.read_text(encoding='utf-8'))
    if fault == 'empty_reply':
        result['turns'][0]['reply'] = ''
    elif fault == 'whitespace_reply':
        result['turns'][0]['reply'] = ' \t\n'
    elif fault == 'wrong_id':
        result['id'] = 'SYNTH-WRONG'
    elif fault == 'truncated_multiturn':
        case_path = data['cases'][0]
        case = json.loads(case_path.read_text(encoding='utf-8'))
        case['turns'] = [SENTINELS[0], 'Synthetic follow-up question']
        write_json(case_path, case)
        case_hash = hashlib.sha256(case_path.read_bytes()).hexdigest()
        for manifest_path in sorted(data['root'].glob('*/run*/manifest.json')):
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            manifest['cases']['SYNTH-01']['sha256'] = case_hash
            write_json(manifest_path, manifest)
            other_path = manifest_path.parent / 'SYNTH-01.result.json'
            if other_path != target:
                other = json.loads(other_path.read_text(encoding='utf-8'))
                other['turns'].append(dict(other['turns'][0]))
                write_json(other_path, other)
    else:
        manifest_path = target.parent / 'manifest.json'
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        manifest['cases']['SYNTH-01']['status'] = 'failed'
        write_json(manifest_path, manifest)
    write_json(target, result)
    original = snapshot(data)
    out = tmp_path / 'public-analysis'
    assert run_cli(data, out).returncode != 0
    assert not out.exists()
    assert snapshot(data) == original


@pytest.mark.parametrize('before_sum,after_sum,decrease,exceeds', [
    (10, 9, 0.1, False), (10, 8, 0.2, True), (0, 9, None, None),
])
def test_relative_decrease_strict_threshold_and_zero_denominator(
        tmp_path, before_sum, after_sum, decrease, exceeds):
    data = synthetic_inputs(tmp_path)
    keymap = {row['code']: row for row in read_csv(data['key'])}
    for rater in ('codex', 'b'):
        rows = read_csv(data[rater])
        counts = {'before': 0, 'after': 0}
        targets = {'before': before_sum, 'after': after_sum}
        for row in rows:
            arm = keymap[row['code']]['arm']
            keep = counts[arm] < targets[arm]
            row.update(m2='1' if keep else '0', m2_options='1' if keep else '')
            counts[arm] += 1
        write_csv(data[rater], ap.BLIND_FIELDS, rows)
    original = snapshot(data)
    out = tmp_path / 'public-analysis'
    assert_success(run_cli(data, out))
    summary = json.loads((out / 'summary.json').read_text(encoding='utf-8'))
    for rater in ('codex', 'b'):
        metrics = summary['raters'][rater]
        assert metrics['arms']['before']['M2']['sum'] == before_sum
        assert metrics['arms']['after']['M2']['sum'] == after_sum
        relative = metrics['M2_relative_decrease']
        assert relative['exceeds_10_percent'] is exceeds
        if decrease is None:
            assert relative['value'] is relative['percent'] is None
            assert relative['reason']
        else:
            assert relative['value'] == pytest.approx(decrease)
            assert relative['percent'] == pytest.approx(100 * decrease)
    assert snapshot(data) == original


def test_agreement_accepts_explicit_84_rows_and_keeps_48_row_default(tmp_path):
    data = synthetic_inputs(tmp_path)
    with pytest.raises(ag.AgreementError, match='48'):
        ag.analyze(data['codex'], data['b'])
    result = ag.analyze(data['codex'], data['b'], expected_rows=84)
    assert result['n'] == 84 and result['control_n'] == 18
    out_json, out_md = tmp_path / 'agreement.json', tmp_path / 'agreement.md'
    completed = subprocess.run([
        sys.executable, str(Path(ag.__file__)), '--a', str(data['codex']), '--b', str(data['b']),
        '--expected-rows', '84', '--out-json', str(out_json), '--out-md', str(out_md),
    ], capture_output=True, text=True, timeout=60)
    assert_success(completed)
    assert json.loads(out_json.read_text(encoding='utf-8'))['n'] == 84
    assert out_md.is_file()


@pytest.mark.parametrize('expected_rows', [0, -1, 83, 85])
def test_agreement_rejects_invalid_explicit_row_count_without_outputs(tmp_path, expected_rows):
    data = synthetic_inputs(tmp_path)
    with pytest.raises(ag.AgreementError):
        ag.analyze(data['codex'], data['b'], expected_rows=expected_rows)
    out_json, out_md = tmp_path / 'new/agreement.json', tmp_path / 'new/agreement.md'
    completed = subprocess.run([
        sys.executable, str(Path(ag.__file__)), '--a', str(data['codex']), '--b', str(data['b']),
        '--expected-rows', str(expected_rows), '--out-json', str(out_json), '--out-md', str(out_md),
    ], capture_output=True, text=True, timeout=60)
    assert completed.returncode != 0
    assert not out_json.parent.exists()


@pytest.mark.parametrize('malformed', ['rubric', 'llm_calls'])
def test_malformed_json_shapes_do_not_print_tracebacks_or_private_text(tmp_path, malformed):
    data = synthetic_inputs(tmp_path)
    if malformed == 'rubric':
        path = data['cases'][0]
        obj = json.loads(path.read_text())
        obj['rubric'] = SENTINELS[0]
    else:
        path = data['root'] / 'before/run1/SYNTH-01.result.json'
        obj = json.loads(path.read_text())
        obj['turns'][0]['llm_calls'] = [None]
    write_json(path, obj)
    out = tmp_path / 'public-analysis'
    result = run_cli(data, out)
    assert result.returncode != 0 and not out.exists()
    assert 'Traceback' not in result.stdout + result.stderr
    assert not any(s in result.stdout + result.stderr for s in SENTINELS)
