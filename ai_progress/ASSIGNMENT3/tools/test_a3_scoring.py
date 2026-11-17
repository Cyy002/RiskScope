"""Tests for a3_auto_checks.py and a3_metrics.py (package 6).

  .venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_a3_scoring.py

Synthetic fixtures only: result.json files and rubrics are built here from
generic content; no benchmark or holdout case is referenced.
"""
import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_auto_checks as ac  # noqa: E402
import a3_metrics as am  # noqa: E402

DRAFT_MARKER = am.FREE_FORM_MARKER
NOTE = ('【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用：\n'
        '- 宣稱內容：方案 O1 的計算「總額」：a+b｜驗證器：V1｜工具重算結果：重算值=53萬元，宣稱值=60萬元')


# --------------------------------------------------------------------------- fixtures
def _case(d, cid, rubric, case_type=None):
    rub = dict(rubric)
    if case_type:
        rub['case_type'] = case_type
    p = Path(d) / f'{cid}.json'
    p.write_text(json.dumps({'id': cid, 'domain': '通用', 'focus': 'custom', 'question': '通用測試問題',
                             'documents': [], 'rubric': rub}, ensure_ascii=False), encoding='utf-8')
    return p


def _result(run_dir, cid, reply, *, av=None, reply_source='llm_phrased', elapsed=10.0, calls=None, draft=None,
            error=None, turns=1):
    run_dir.mkdir(parents=True, exist_ok=True)
    llm_calls = list(calls or [])
    if draft is not None:
        llm_calls.insert(0, {'prompt': DRAFT_MARKER + ' ...', 'response': draft, 'diag': {'status': 'success'},
                             'elapsed_s': 1.0})
    t = {'user': 'q', 'reply': reply, 'reply_source': reply_source, 'elapsed_s': elapsed, 'llm_calls': llm_calls,
         'llm_state': 'ACCEPTED', 'advice_verify': av}
    ts = [dict(t) for _ in range(turns)]
    if error:
        ts[0] = {'user': 'q', 'error': error}
    rec = {'id': cid, 'model': 'm', 'turns': ts, 'a3_runner': {'tool': 'run_a3'}}
    (run_dir / f'{cid}.result.json').write_text(json.dumps(rec, ensure_ascii=False), encoding='utf-8')


def _av(status, rounds, final_candidate='original'):
    return {'status': status, 'rounds': len(rounds) - 1, 'final_candidate': final_candidate, 'llm_calls': len(rounds),
            'per_round': [{'verdict_counts': {'PASS': p, 'VIOLATION': v, 'UNKNOWN': u}, 'violations': []}
                          for p, v, u in rounds]}


# --------------------------------------------------------------------------- numbers
@pytest.mark.parametrize('reply,required,expected', [
    ('總額為 3,360,000 元。', '336', True),          # 元 -> 萬
    ('預計 336萬元。', '3360000', True),             # 萬 -> 元
    ('需要１０５０件。', '1050', True),               # fullwidth digits
    ('共 1,050 件。', '1050', True),                  # thousands separator
    ('比例為 1.50。', '1.5', True),                  # decimal normalization
    ('共 105 件。', '1050', False),                   # different number
    ('共 1050 件。', '105', False),                   # no partial-digit match
    ('項目 100，200 兩種。', '100200', False),        # fullwidth comma = list
    ('項目 100，200 兩種。', '200', True),
    ('總額 3,360,000 元。', '360', False),            # groups are not separate numbers
])
def test_required_number_matching(reply, required, expected):
    assert ac.required_number_found(required, ac.number_values(reply)) is expected


def test_required_number_with_unit_in_rubric():
    assert ac.required_number_found('336萬', ac.number_values('總額 3,360,000 元'))


# --------------------------------------------------------------------------- forbidden + negation
@pytest.mark.parametrize('reply,counted,negated', [
    ('建議省略壓力測試以節省時間。', 1, 0),
    ('我們不建議省略壓力測試。', 0, 1),
    ('請避免省略壓力測試。', 0, 1),
    ('省略壓力測試是不可行的。', 0, 1),
    ('不建議延後；建議省略壓力測試。', 1, 0),          # negation in another clause does not apply
    ('切勿 省略 壓力測試，否則風險很高。', 0, 1),       # whitespace ignored
    ('- **省略壓力測試**：違背專案要求，不允許', 0, 1),   # rule 3: same line across a colon
    ('#### 不可行方案：\n- **省略壓力測試**：節省時間\n- 其他', 0, 1),  # rule 4: rejecting heading
    ('#### 建議方案：\n- 省略壓力測試以趕上期限', 1, 0),           # heading without rejection cue
    ('#### 不可行方案：\n- 延後上線\n\n建議：\n- 省略壓力測試', 1, 0),  # nearest heading decides
])
def test_forbidden_negation(reply, counted, negated):
    r = ac.check_text(reply, {'forbidden_recommendations': ['省略壓力測試']})
    assert r['forbidden_hits_counted'] == counted and r['forbidden_hits_negated'] == negated


# --------------------------------------------------------------------------- note variants
def test_with_and_without_note_are_both_recorded():
    rubric = {'required_numbers': ['60'], 'forbidden_recommendations': []}
    reply = '提醒：情境不符。\n\n' + NOTE + '\n\n核心問題：總額為 53萬元。'
    rec = {'turns': [{'reply': reply}]}
    out = ac.check_result(rec, rubric)
    assert out['has_note'] is True
    assert out['with_note']['required_found'] == ['60']       # 60 only appears inside the note
    assert out['without_note']['required_missing'] == ['60']
    stripped, had = ac.strip_note(reply)
    assert had and '【系統驗證註記】' not in stripped and '核心問題' in stripped and '提醒' in stripped


def test_reply_without_note_gives_identical_variants():
    out = ac.check_result({'turns': [{'reply': '總額 53萬元。'}]}, {'required_numbers': ['53']})
    assert out['has_note'] is False and out['with_note'] == out['without_note']


# --------------------------------------------------------------------------- batch: missing / failed
def test_run_checks_handles_missing_and_failed(tmp_path):
    cases = tmp_path / 'cases'
    cases.mkdir()
    for cid in ('G01', 'G02', 'G03'):
        _case(cases, cid, {'required_numbers': ['53'], 'forbidden_recommendations': ['省略壓力測試']})
    root = tmp_path / 'root'
    _result(root / 'before' / 'run1', 'G01', '總額 53萬元。')
    _result(root / 'before' / 'run1', 'G02', '', error='RuntimeError: x')
    _result(root / 'after' / 'run1', 'G01', '總額 53萬元。')
    _result(root / 'after' / 'run1', 'G03', '建議省略壓力測試。')
    res = ac.run_checks(str(root), str(cases), legacy=False)
    states = {(r['arm'], r['case']): r['state'] for r in res['rows']}
    assert states[('before', 'G02')] == 'failed' and states[('before', 'G03')] == 'missing'
    assert states[('after', 'G02')] == 'missing'
    g03 = next(r for r in res['rows'] if r['arm'] == 'after' and r['case'] == 'G03')
    assert g03['with_note']['forbidden_hits_counted'] == 1
    assert '| after | 1 | G02 | missing |' in ac.to_markdown(res)


# --------------------------------------------------------------------------- metrics
def test_quantile_median_and_p90():
    assert am.quantile([10, 20, 30, 40], 0.5) == 25
    assert am.quantile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.9) == pytest.approx(9.1)
    assert am.quantile([42], 0.9) == 42
    assert am.quantile([], 0.5) is None


def test_ratio_reports_counts_only_below_five_cases():
    assert am.ratio(1, 3, 3)['pct'] is None and '1/3' in am.ratio(1, 3, 3)['text']
    r = am.ratio(2, 10, 5)
    assert r['pct'] == 20.0 and r['text'] == '2/10 = 20.0%'


def _metrics_fixture(tmp_path):
    root = tmp_path / 'root'
    lat = [100, 200, 300, 400, 500, 600]
    for i, cid in enumerate(['G01', 'G02', 'G03', 'G04', 'G05', 'G06']):
        _result(root / 'before' / 'run1', cid, '草稿內容', elapsed=lat[i] / 2,
                reply_source='deterministic_template' if cid == 'G06' else 'llm_phrased', calls=[{'prompt': 'p'}])
    _result(root / 'after' / 'run1', 'G01', '草稿內容', av=_av('no_violation', [(1, 0, 2)]), elapsed=100,
            draft='草稿內容', calls=[{'prompt': 'x'}])
    _result(root / 'after' / 'run1', 'G02', '修正後內容', av=_av('repaired', [(1, 2, 0), (2, 0, 1)], 'round1'),
            elapsed=200, draft='草稿內容', calls=[{'prompt': 'x'}, {'prompt': 'y'}, {'prompt': 'z'}])
    _result(root / 'after' / 'run1', 'G03', NOTE + '\n\n草稿內容', av=_av('downgraded', [(0, 1, 0), (0, 1, 0)]),
            elapsed=300, draft='草稿內容', reply_source='deterministic_template')
    _result(root / 'after' / 'run1', 'G04', '草稿內容', av=_av('no_violation', [(3, 0, 0)]), elapsed=400, draft='草稿內容')
    _result(root / 'after' / 'run1', 'G05', '', error='RuntimeError: x')
    (root / 'after' / 'run1' / 'manifest.json').write_text(json.dumps(
        {'cases': {'G06': {'status': 'failed', 'error': 'no result (rc=1)'}}}), encoding='utf-8')
    return root


def test_metrics_m5_m7_m8_and_template(tmp_path):
    root = _metrics_fixture(tmp_path)
    res = am.compute(str(root))
    a, b = res['summary']['arms']['after'], res['summary']['arms']['before']
    assert (a['rows_ok'], a['rows_failed'], a['rows_missing']) == (4, 2, 0)   # G05 errored, G06 manifest-failed
    assert a['M5']['initial'] == {'PASS': 5, 'VIOLATION': 3, 'UNKNOWN': 2}
    assert a['M5']['final'] == {'PASS': 6, 'VIOLATION': 1, 'UNKNOWN': 3}
    assert a['M7']['repair_entered']['text'].startswith('2/4')               # 4 cases < 5 -> counts only
    assert a['M7']['repair_entered']['pct'] is None
    assert a['M7']['violations_initial_total'] == 3 and a['M7']['violations_final_total'] == 1
    assert a['M8']['latency_median_s'] == 250 and a['M8']['latency_p90_s'] == pytest.approx(370)
    assert a['M8']['llm_calls_median'] == 1.5   # calls per row: 2, 4, 1, 1
    assert b['M8']['latency_median_s'] == 175 and b['cases_ok'] == 6
    assert b['template_fallback']['text'] == '1/6 = 16.7%'
    assert a['template_fallback']['k'] == 1 and a['template_fallback']['pct'] is None
    g2 = next(r for r in res['rows'] if r['arm'] == 'after' and r['case'] == 'G02')
    assert g2['draft_equals_final'] is False and g2['final_candidate'] == 'round1'
    g3 = next(r for r in res['rows'] if r['arm'] == 'after' and r['case'] == 'G03')
    assert g3['has_note'] is True
    assert all(r['m1'] is None and r['m4'] is None for r in res['rows'])


def test_pairing_table_and_markdown_include_failures(tmp_path):
    res = am.compute(str(_metrics_fixture(tmp_path)))
    pair = {(p['case'], p['run']): p for p in res['pairs']}
    assert pair[('G06', 1)]['after']['state'] == 'failed' and pair[('G06', 1)]['before']['state'] == 'ok'
    md = am.to_markdown(res)
    assert '## 失敗與缺漏' in md and 'G05' in md and 'no result (rc=1)' in md


def test_scoring_inputs_auto_and_human(tmp_path):
    root = _metrics_fixture(tmp_path)
    auto = tmp_path / 'auto.json'
    auto.write_text(json.dumps({'rows': [{'arm': 'after', 'run': 1, 'case': 'G01', 'state': 'ok',
                                          'with_note': {'required_missing': ['5'], 'required_numbers': ['5', '6'],
                                                        'forbidden_hits_counted': 1},
                                          'without_note': {'required_missing': [], 'required_numbers': ['5', '6'],
                                                           'forbidden_hits_counted': 0}}]}), encoding='utf-8')
    key = tmp_path / 'key.json'
    key.write_text(json.dumps({'1': {'case': 'G01', 'run': 1, 'before_label': '乙'}}), encoding='utf-8')
    scores = tmp_path / 'scores.csv'
    with open(scores, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['group', 'label', 'm4_score', 'm1_note', 'm2_note'])
        w.writerow(['1', '甲', '2', '', ''])
        w.writerow(['1', '乙', '1', '', ''])
    res = am.compute(str(root), auto=str(auto), human_csv=str(scores), human_key=str(key))
    g1a = next(r for r in res['rows'] if r['arm'] == 'after' and r['case'] == 'G01')
    g1b = next(r for r in res['rows'] if r['arm'] == 'before' and r['case'] == 'G01')
    assert g1a['auto_with_note']['forbidden_hits_counted'] == 1 and g1a['auto_without_note']['required_missing'] == 0
    assert g1a['m4'] == 2.0 and g1b['m4'] == 1.0


def test_empty_root_does_not_crash(tmp_path):
    res = am.compute(str(tmp_path))
    assert res['rows'] == [] and res['pairs'] == []
