"""Tests for recall_stats_report.py repair-kind buckets (review-b r3 N4) and
a3_metrics.py repair_kind in M7. Synthetic fixtures only; no model, no real case.

  .venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_recall_stats_report.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_metrics as am  # noqa: E402
import recall_stats_report as rsr  # noqa: E402

KINDS = ['repaired_corrected', 'repaired_text_check', 'repaired_withdrawn', None, 'repaired_something_new']


def _fixture(tmp_path):
    cases = [{'id': f'G{i}', 'group': 'error',
              'expected': {'verifier': 'V1', 'verdict': 'VIOLATION', 'correct_values': ['42件'], 'wrong_values': []},
              'question': 'q', 'documents': [], 'draft': 'd'} for i in range(len(KINDS))]
    cases.append({'id': 'GC', 'group': 'control', 'expected': {'verifier': None, 'verdict': 'NO_VIOLATION',
                  'correct_values': [], 'wrong_values': []}, 'question': 'q', 'documents': [], 'draft': 'd'})
    cf = tmp_path / 'cases.json'
    cf.write_text(json.dumps({'cases': cases}, ensure_ascii=False), encoding='utf-8')
    raw = tmp_path / 'raw' / 'tagx'
    raw.mkdir(parents=True)
    (raw / 'meta.json').write_text(json.dumps({'ref': 'x' * 40}), encoding='utf-8')
    viol = {'verifier': 'V1', 'verdict': 'VIOLATION', 'option_id': 'O1', 'claim': 'c', 'reason_code': None, 'evidence': []}
    for i, kind in enumerate(KINDS):
        d = raw / f'G{i}_r1'
        d.mkdir()
        (d / 'result.json').write_text(json.dumps({
            'case': f'G{i}', 'wall_s': 10.0 + i, 'error': None,
            'outcome': {'status': 'repaired', 'repair_kind': kind, 'final_candidate': 'round1', 'note': None,
                        'final_text': '共 42件。', 'per_round': [{'verdict_counts': {'PASS': 0, 'VIOLATION': 1, 'UNKNOWN': 0}}]},
            'calls': [{'kind': 'extract', 'status': 'success'}, {'kind': 'repair', 'status': 'success'},
                      {'kind': 'extract', 'status': 'success'}],
            'verify_records': [{'valid_extraction': True, 'dropped_items': [], 'results': [viol]},
                               {'valid_extraction': True, 'dropped_items': [], 'results': [{**viol, 'verdict': 'PASS'}]}]},
            ensure_ascii=False), encoding='utf-8')
    d = raw / 'GC_r1'
    d.mkdir()
    (d / 'result.json').write_text(json.dumps({
        'case': 'GC', 'wall_s': 5.0, 'error': None,
        'outcome': {'status': 'no_violation', 'final_text': 'ok', 'per_round': [{'verdict_counts': {'PASS': 1}}]},
        'calls': [{'kind': 'extract', 'status': 'success'}],
        'verify_records': [{'valid_extraction': True, 'dropped_items': [], 'results': []}]}), encoding='utf-8')
    return cf, tmp_path / 'raw'


def test_every_repaired_run_lands_in_exactly_one_bucket(tmp_path):
    cf, raw = _fixture(tmp_path)
    recs = rsr.build(cf, raw, 'tagx')
    rep = [r for r in recs if r['status'] == 'repaired']
    b = rsr.repair_kind_buckets(rep)
    assert b == {'repaired_corrected': 1, 'repaired_text_check': 1, 'repaired_withdrawn': 1, 'unlabelled': 1, 'other': 1}
    assert sum(b.values()) == len(rep) == 5


def test_summary_has_text_check_row_and_reconciliation_ok(tmp_path):
    cf, raw = _fixture(tmp_path)
    s = rsr.summary(rsr.build(cf, raw, 'tagx'))
    assert s['└ repaired_text_check（文字檢查解除，另列）'] == '1/5'
    assert s['└ repaired_corrected（修正數字）'] == '1/5'          # text_check NOT folded into corrected
    assert s['└ 其他（未知的 repair_kind 值）'] == '1/5'
    assert s['└ 合計核對（corrected＋text_check＋withdrawn＋未區分＋其他 ＝ repaired）'] == '5 ＝ 5 ✓'
    md = rsr.to_markdown(rsr.build(cf, raw, 'tagx'), 'tagx', 'x' * 40, 'sha', 1)
    assert 'repaired_text_check' in md and '✓' in md


def test_a3_metrics_m7_reports_repair_kind(tmp_path):
    run = tmp_path / 'root' / 'after' / 'run1'
    run.mkdir(parents=True)
    for i, kind in enumerate(['repaired_corrected', 'repaired_text_check', None]):
        av = {'status': 'repaired' if kind else 'no_violation', 'repair_kind': kind, 'rounds': 1 if kind else 0,
              'final_candidate': 'round1' if kind else 'original',
              'per_round': [{'verdict_counts': {'PASS': 0, 'VIOLATION': 1, 'UNKNOWN': 0}}]}
        (run / f'G{i}.result.json').write_text(json.dumps({'id': f'G{i}', 'turns': [
            {'reply': 'r', 'reply_source': 'llm_phrased', 'elapsed_s': 1.0, 'llm_calls': [], 'advice_verify': av}],
            'a3_runner': {'tool': 'run_a3'}}), encoding='utf-8')
    res = am.compute(str(tmp_path / 'root'))
    assert res['summary']['arms']['after']['M7']['repair_kind_counts'] == {'repaired_corrected': 1, 'repaired_text_check': 1}
    assert 'A repair_kind' in am.to_markdown(res)
