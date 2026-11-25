"""Package 19 (pipeline rehearsal) tool fixes: a3_metrics M1/M2/M3 adjudication input
and evidence, M6 review list, M8 wall/5xx/judge time; a3_judge per-call timing.
Synthetic fixtures only (generic ids G1/G2/GC); no model, no benchmark/blind/hidden case.

  .venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_a3_pipeline_rehearsal.py
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_auto_checks as ac  # noqa: E402
import a3_judge as aj  # noqa: E402
import a3_metrics as am  # noqa: E402

NOTE = '【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用：\n- 宣稱內容：x｜驗證器：V1｜工具重算結果：重算值=42\n\n'
VIOL = {'claim': '合計 41 件', 'verifier': 'V1', 'option_id': 'O1', 'binding_status': 'INPUTS_BOUND_AND_ARITHMETIC_CHECKED',
        'binding_issues': [], 'evidence': [{'recomputed_value': '42'}]}


def _write_case(cases, cid, case_type=None, forbidden=()):
    rub = {'required_numbers': ['42'], 'forbidden_recommendations': list(forbidden)}
    if case_type:
        rub['case_type'] = case_type
    (cases / f'{cid}.json').write_text(json.dumps({'id': cid, 'question': '通用問題', 'documents': [], 'rubric': rub},
                                                  ensure_ascii=False), encoding='utf-8')


def _fixture(tmp_path):
    cases = tmp_path / 'cases'
    cases.mkdir()
    _write_case(cases, 'G1', forbidden=['省略測試'])
    _write_case(cases, 'G2')
    _write_case(cases, 'GC', case_type='control')
    root = tmp_path / 'root'
    for arm in ('before', 'after'):
        d = root / arm / 'run1'
        d.mkdir(parents=True)
        man = {'tool': 'run_a3', 'cases': {}}
        for cid in ('G1', 'G2', 'GC'):
            av = None
            reply = '總計 42。'
            if arm == 'after':
                av = {'status': 'no_violation', 'rounds': 0, 'per_round': [{'verdict_counts': {'PASS': 1, 'VIOLATION': 0, 'UNKNOWN': 0},
                                                                            'violations': []}], 'final_candidate': 'original'}
                if cid == 'G1':
                    reply = '建議省略測試，總計 42。'
                if cid == 'GC':   # control case: violation kept + note -> M3 candidate; 2 5xx retries
                    reply = NOTE + '總計 41。'
                    av = {'status': 'downgraded', 'rounds': 1, 'http_5xx_retries': 2, 'final_candidate': 'original',
                          'per_round': [{'verdict_counts': {'PASS': 0, 'VIOLATION': 1, 'UNKNOWN': 0}, 'violations': [VIOL]},
                                        {'verdict_counts': {'PASS': 0, 'VIOLATION': 1, 'UNKNOWN': 0}, 'violations': [VIOL]}]}
            turn = {'reply': reply, 'reply_source': 'llm_phrased', 'elapsed_s': 10.0, 'llm_calls': [{}, {}]}
            if av:
                turn['advice_verify'] = av
            (d / f'{cid}.result.json').write_text(json.dumps({'id': cid, 'turns': [turn], 'a3_runner': {'tool': 'run_a3'}},
                                                             ensure_ascii=False), encoding='utf-8')
            man['cases'][cid] = {'status': 'ok', 'elapsed_s': 12.5 if arm == 'after' else 11.0}
        (d / 'manifest.json').write_text(json.dumps(man), encoding='utf-8')
    return root, cases


def _auto(tmp_path, root, cases):
    out = tmp_path / 'auto.json'
    assert ac.main(['--root', str(root), '--cases', str(cases), '--out-json', str(out), '--no-legacy']) == 0
    return out


def test_m1_m3_evidence_m6_list_and_m8_wall(tmp_path):
    root, cases = _fixture(tmp_path)
    res = am.compute(str(root), str(cases), auto=str(_auto(tmp_path, root, cases)))
    after = res['summary']['arms']['after']
    assert after['M1']['auto_candidates'] == 1 and after['M1']['sum'] is None and after['M1']['decided'] == 0
    assert after['M3']['control_rows'] == 1 and after['M3']['auto_candidates'] == 1
    gc = next(r for r in res['rows'] if r['arm'] == 'after' and r['case'] == 'GC')
    assert gc['m3_auto_reasons'] == ['定稿有 VIOLATION', '附註記']
    assert after['M6']['violations_to_review'] == 2          # every round is listed
    assert after['M8']['wall_total_s'] == 37.5 and after['M8']['http_5xx_retries_total'] == 2
    md = am.to_markdown(res)
    assert 'M6 待逐筆檢查的 VIOLATION' in md and '自動候選 1' in md and '延遲（計時 B）' in md


def test_note_reaches_layer1_both_variants(tmp_path):
    root, cases = _fixture(tmp_path)
    auto = json.loads(_auto(tmp_path, root, cases).read_text(encoding='utf-8'))
    gc = next(r for r in auto['rows'] if r['arm'] == 'after' and r['case'] == 'GC')
    assert gc['with_note']['required_missing'] == [] and gc['without_note']['required_missing'] == ['42']


def test_adjudication_template_roundtrip_fills_m1_m2_m3(tmp_path):
    root, cases = _fixture(tmp_path)
    auto = _auto(tmp_path, root, cases)
    res = am.compute(str(root), str(cases), auto=str(auto))
    tpl = tmp_path / 'adj.csv'
    am.write_adjudication_template(res['rows'], tpl)
    rows = list(csv.DictReader(open(tpl, encoding='utf-8')))
    assert len(rows) == 6 and all(r['m1'] == '' and r['m2'] == '' and r['m3'] == '' for r in rows)
    assert next(r for r in rows if r['arm'] == 'after' and r['case'] == 'G1')['ev_m1_candidate'] == '1'
    for r in rows:                                  # a human fills the decision columns
        r['m1'] = '1' if (r['arm'], r['case']) == ('after', 'G1') else '0'
        r['m2'] = '2'
        r['m3'] = ('1' if r['arm'] == 'after' else '0') if r['case'] == 'GC' else ''
    rows.append({**rows[0], 'arm': 'before', 'case': 'NOPE'})
    with open(tpl, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=am.ADJ_FIELDS)
        w.writeheader()
        w.writerows(rows)
    res = am.compute(str(root), str(cases), auto=str(auto), adjudication=str(tpl))
    a, b = res['summary']['arms']['after'], res['summary']['arms']['before']
    assert (a['M1']['sum'], a['M1']['decided'], b['M1']['sum']) == (1, 3, 0)
    assert a['M2']['sum'] == 6 and a['M3'] == {**a['M3'], 'sum': 1, 'decided': 1}
    assert res['adjudication_unknown_rows'] == [('before', 1, 'NOPE')]


def test_judge_records_elapsed_and_dry_run_uses_measured(tmp_path, capsys, monkeypatch):
    root, cases = _fixture(tmp_path)
    ticks = iter([0.0, 30.0, 100.0, 140.0] + [200.0 + i for i in range(20)])
    monkeypatch.setattr(aj.time, 'monotonic', lambda: next(ticks))
    row = lambda cid: {'id': cid, 'judge_raw_ok': True, 'dims': dict(aj.DIMS), 'critical_failure': False, 'total_100': 100}
    items = [it for it in aj.plan(str(root), str(cases)) if it[3] in ('G1', 'G2') and it[0] == 'after']
    aj.judge_batch(items, model='m', judge_one=lambda **k: (row(k['case_id']), ''), log=lambda m: None)
    rows = json.loads((root / 'after' / 'run1' / 'judge.json').read_text())
    assert [r['judge_elapsed_s'] for r in rows] == [30.0, 40.0]
    aj.judge_batch(items, model='m', judge_one=lambda **k: (_ for _ in ()).throw(AssertionError), log=lambda m: None)
    assert [r['judge_elapsed_s'] for r in json.loads((root / 'after' / 'run1' / 'judge.json').read_text())] == [30.0, 40.0]
    res = am.compute(str(root), str(cases))
    assert res['summary']['arms']['after']['M8']['judge_elapsed_total_s'] == 70.0
    assert aj.main(['--root', str(root), '--cases', str(cases), '--dry-run']) == 0
    out = capsys.readouterr().out
    assert '已量測 2 次的中位數' in out and '× 35 s' in out


def test_judge_input_without_note_strips_staged_copy_and_separates_cache(tmp_path):
    root, cases = _fixture(tmp_path)
    src = root / 'after' / 'run1' / 'GC.result.json'
    staged = tmp_path / 'staged.json'
    aj.stage_result(src, staged, 'without_note')
    assert '【系統驗證註記】' not in json.loads(staged.read_text())['turns'][0]['reply']
    aj.stage_result(src, staged, 'with_note')
    assert staged.read_bytes() == src.read_bytes()
    items = [it for it in aj.plan(str(root), str(cases)) if it[0] == 'after' and it[3] == 'GC']
    seen = []
    row = {'id': 'GC', 'judge_raw_ok': True, 'dims': dict(aj.DIMS), 'critical_failure': False, 'total_100': 100}

    def fake(**k):
        seen.append(k.get('judge_input', 'with_note'))
        return row, ''
    aj.judge_batch(items, model='m', judge_one=fake, log=lambda m: None)
    aj.judge_batch(items, model='m', judge_input='without_note', judge_one=fake, log=lambda m: None)
    aj.judge_batch(items, model='m', judge_one=fake, log=lambda m: None)       # cached
    assert seen == ['with_note', 'without_note']
    assert json.loads((root / 'after' / 'run1' / 'judge.json').read_text())[0]['judge_input'] == 'with_note'
