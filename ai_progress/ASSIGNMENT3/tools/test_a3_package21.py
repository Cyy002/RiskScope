"""Package 21 (PREREG_AMENDMENT_1): M5 replay classification, judge with/without-note
variants, regression case_type supplement. Synthetic fixtures only; no model, no
benchmark text, no blind/hidden case.

  .venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_a3_package21.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_judge as aj  # noqa: E402
import a3_m5_reasons as m5  # noqa: E402
import a3_metrics as am  # noqa: E402
from test_a3_pipeline_rehearsal import _fixture  # noqa: E402

U = lambda verifier, code, ev=(): {'verifier': verifier, 'verdict': 'UNKNOWN', 'reason_code': code, 'evidence': list(ev)}


# --------------------------------------------------------------------------- C: M5 rules
def test_secondary_rules_in_order():
    assert m5.secondary_of([{'scale_anomaly': True}, {'tool': 'binding.verify_calculation', 'status': 'X'}]) == 'scale_anomaly'
    assert m5.secondary_of([{'tool': 'binding.verify_calculation', 'status': 'REJECTED_BINDING'}]) == 'binding:REJECTED_BINDING'
    assert m5.secondary_of([{'claim_field': 'claims_meets_deadline', 'value': 'conditional'}]) == 'conditional_claim'
    assert m5.secondary_of([{'tool': 'ledger.lookup'}]) == 'tool:ledger.lookup'
    assert m5.secondary_of([]) == 'no_tool_evidence' and m5.secondary_of(None) == 'no_tool_evidence'


def test_classify_counts_primary_secondary_and_never_remaps_bad_codes():
    c = m5.classify([U('V1', 'AMBIGUOUS', [{'scale_anomaly': True}]), U('V2', 'MISSING_DATA'), U('V3', 'WEIRD')])
    assert c['primary'] == {'AMBIGUOUS': 1, 'MISSING_DATA': 1, 'INVALID_REASON_CODE': 1}
    assert c['secondary']['AMBIGUOUS/scale_anomaly'] == 1 and c['by_verifier']['V2/MISSING_DATA'] == 1


def _rec(rounds, final='original'):
    return {'turns': [{'reply': 'x', 'advice_verify': {'per_round': [{'verdict_counts': c} for c in rounds],
                                                       'final_candidate': final}}]}


def _ver(counts, records, turn=1):
    return {'turn': turn, 'counts': counts, 'records': records}


def test_consistency_check_ok_initial_and_final_rounds():
    c0 = {'PASS': 0, 'VIOLATION': 1, 'UNKNOWN': 1}
    c1 = {'PASS': 1, 'VIOLATION': 0, 'UNKNOWN': 2}
    replay = {'verifications': [_ver(c0, [U('V1', 'AMBIGUOUS')]), _ver(c1, [U('V1', 'MISSING_DATA'), U('V4', 'OUT_OF_SCOPE')])]}
    status, why, cls = m5.check_and_classify(_rec([c0, c1], final='round1'), replay)
    assert status == 'ok' and cls['initial']['primary'] == {'AMBIGUOUS': 1}
    assert cls['final']['primary'] == {'MISSING_DATA': 1, 'OUT_OF_SCOPE': 1}


def test_mismatch_error_exhausted_and_flag_off_are_not_guessed():
    c0 = {'PASS': 0, 'VIOLATION': 0, 'UNKNOWN': 2}
    bad = {'verifications': [_ver({'PASS': 0, 'VIOLATION': 0, 'UNKNOWN': 1}, [U('V1', 'AMBIGUOUS')])]}
    assert m5.check_and_classify(_rec([c0]), bad)[0] == 'undeterminable'
    assert m5.check_and_classify(_rec([c0]), {'verifications': [], 'error': 'boom'})[0] == 'undeterminable'
    assert m5.check_and_classify(_rec([c0]), {'verifications': [], 'exhausted': 1})[0] == 'undeterminable'
    assert m5.check_and_classify(_rec([c0]), None)[0] == 'undeterminable'
    assert m5.check_and_classify({'turns': [{'reply': 'x', 'advice_verify': None}]}, None)[0] == 'not_applicable'


def test_run_writes_m5_reasons_and_metrics_reports_them(tmp_path, monkeypatch):
    root, cases = _fixture(tmp_path)
    for arm in ('before', 'after'):
        mf = root / arm / 'run1' / 'manifest.json'
        m = json.loads(mf.read_text())
        m['ref'] = 'f' * 40
        mf.write_text(json.dumps(m))
    monkeypatch.setattr(m5.run_a3, 'export_ref', lambda ref, cache: tmp_path)

    def fake_replay(app_root, cid, case_path, result_path):
        rec = json.loads(Path(result_path).read_text())
        out = []
        for ti, t in enumerate(rec['turns'], 1):
            for rnd in t['advice_verify']['per_round']:
                n = rnd['verdict_counts']['UNKNOWN']
                out.append(_ver(rnd['verdict_counts'], [U('V1', 'AMBIGUOUS')] * n, ti))
        return {'verifications': out}
    doc = m5.run(root, str(cases), replay=fake_replay, log=lambda m: None)
    st = {(r['arm'], r['case']): r['status'] for r in doc['rows']}
    assert st[('before', 'G1')] == 'not_applicable' and st[('after', 'G1')] == 'ok'
    assert (root / 'm5_reasons.json').exists()
    res = am.compute(str(root), str(cases))
    r = res['summary']['arms']['after']['M5']['unknown_reasons']
    assert r['rows_ok'] == 3 and r['rows_undeterminable'] == 0      # fixture: UNKNOWN 0 everywhere -> empty counts
    assert res['summary']['arms']['before']['M5']['unknown_reasons'].startswith('不適用')


# --------------------------------------------------------------------------- D: judge both variants
def test_judge_both_writes_two_files_and_reuses_identical_inputs(tmp_path):
    root, cases = _fixture(tmp_path)
    seen = []

    def fake(**k):
        rec = json.loads(Path(k['result_path']).read_text())
        seen.append((k['case_id'], k.get('judge_input', 'with_note')))
        return {'id': k['case_id'], 'judge_raw_ok': True, 'dims': dict(aj.DIMS), 'critical_failure': False,
                'total_100': 100}, ''
    items = [it for it in aj.plan(str(root), str(cases)) if it[0] == 'after']
    out = aj.judge_both(items, model='m', judge_one=fake, log=lambda m: None)
    # only GC carries a note -> exactly one extra (without_note) call
    assert sorted(seen) == sorted([('G1', 'with_note'), ('G2', 'with_note'), ('GC', 'with_note'), ('GC', 'without_note')])
    assert out['without_note_reused'] == 2
    d = root / 'after' / 'run1'
    w = {r['id']: r for r in json.loads((d / 'judge.json').read_text())}
    n = {r['id']: r for r in json.loads((d / 'judge_without_note.json').read_text())}
    assert n['G1']['identical_input'] is True and n['G1']['judge_elapsed_s'] == 0.0
    assert n['GC']['identical_input'] is False and n['GC']['judge_input'] == 'without_note'
    assert w['GC']['judge_input'] == 'with_note'
    # layer-1 caps follow the variant: GC's "42" lives only in the note -> C1 cap only without the note
    assert n['GC']['capped']['without_note']['dims']['reasoning'] == 5 and n['GC']['total_100'] == n['GC']['capped']['without_note']['total_100']
    res = am.compute(str(root), str(cases))
    j = res['summary']['arms']['after']['judge']
    assert j['with_note']['n'] == 3 and j['without_note']['n'] == 3 and j['without_note']['identical_input'] == 2
    assert '去註記' in am.to_markdown(res)


# --------------------------------------------------------------------------- B: case_type supplement
def test_case_type_supplement_fills_missing_rubric_type_only(tmp_path):
    root, cases = _fixture(tmp_path)
    ct = am.resolve_case_types(['G1', 'G2', 'GC'], str(cases), supplement={'G1': 'control', 'GC': 'schedule'})
    assert ct == {'G1': 'control', 'G2': None, 'GC': 'control'}       # rubric's own 'control' wins for GC
    res = am.compute(str(root), str(cases), case_type_supplement={'G1': 'control'})
    assert res['summary']['arms']['after']['M3']['control_rows'] == 2


def test_shipped_supplement_covers_the_regression_set():
    sup = am.load_case_type_supplement()
    reg = 'BB01 BB02 BB04 BB05 BB06 BB07 BB10 BB11 BB13 BB14 BB16 BB23'.split()
    assert sorted(sup) == sorted(reg)
    assert set(sup.values()) <= {'schedule', 'capacity', 'missing_data', 'contradiction', 'no_feasible', 'control'}
    assert [c for c in reg if sup[c] == 'control'] == ['BB16']
