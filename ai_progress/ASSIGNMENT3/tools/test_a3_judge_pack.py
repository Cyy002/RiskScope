"""Tests for a3_judge.py (layer 2) and a3_blind_pack.py (layer 3) -- package 14.

  .venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_a3_judge_pack.py

Synthetic fixtures only (generic ids G01-G14, fake judge rows); no model is
contacted and no benchmark, holdout or blind case is referenced.
"""
import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import a3_blind_pack as bp  # noqa: E402
import a3_judge as aj  # noqa: E402
import a3_metrics as am  # noqa: E402

NOTE = '【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用：\n- 宣稱內容：x｜驗證器：V1｜工具重算結果：重算值=42'
TYPES = ['schedule'] * 3 + ['capacity'] * 3 + ['missing_data'] * 2 + ['contradiction'] * 2 + ['no_feasible'] + ['control'] * 3


def _judge_row(cid, reasoning=18, critical=False, ok=True):
    dims = {k: v for k, v in aj.DIMS.items()}
    dims['reasoning'] = reasoning
    return {'id': cid, 'judge_raw_ok': ok, 'dims': dims if ok else None, 'critical_failure': critical,
            'total_100': sum(dims.values()) if ok else None}


def _fixture(tmp_path, n=14, arms=('before', 'after'), runs=(1,), reply_for=None):
    cases = tmp_path / 'cases'
    cases.mkdir()
    for i in range(n):
        cid = f'G{i + 1:02d}'
        (cases / f'{cid}.json').write_text(json.dumps({
            'id': cid, 'focus': 'custom', 'question': f'通用測試問題 {cid}', 'documents': [],
            'rubric': {'case_type': TYPES[i % len(TYPES)], 'required_numbers': ['42'],
                       'forbidden_recommendations': ['省略測試']}}, ensure_ascii=False), encoding='utf-8')
    root = tmp_path / 'root'
    for arm in arms:
        for k in runs:
            d = root / arm / f'run{k}'
            d.mkdir(parents=True)
            for i in range(n):
                cid = f'G{i + 1:02d}'
                reply = (reply_for or (lambda a, c: f'{a} 版本的回覆，總計 42。'))(arm, cid)
                (d / f'{cid}.result.json').write_text(json.dumps(
                    {'id': cid, 'turns': [{'reply': reply}], 'a3_runner': {'tool': 'run_a3'}}, ensure_ascii=False),
                    encoding='utf-8')
    return root, cases


# --------------------------------------------------------------------------- layer-1 caps
def test_cap_c1_missing_required_number_caps_reasoning():
    out = aj.apply_caps(_judge_row('G01', reasoning=18), {'required_missing': ['42'], 'forbidden_hits_counted': 0})
    assert out['dims']['reasoning'] == 5 and out['total_100'] == sum(aj.DIMS.values()) - 20 + 5
    assert out['caps'][0].startswith('C1')


def test_cap_c2_forbidden_hit_sets_critical_failure():
    out = aj.apply_caps(_judge_row('G01'), {'required_missing': [], 'forbidden_hits_counted': 2})
    assert out['critical_failure'] is True and out['caps'][0].startswith('C2')


def test_caps_never_raise_a_score():
    low = aj.apply_caps(_judge_row('G01', reasoning=3), {'required_missing': ['42'], 'forbidden_hits_counted': 0})
    assert low['dims']['reasoning'] == 3 and low['caps'] == []
    crit = aj.apply_caps(_judge_row('G01', critical=True), {'required_missing': [], 'forbidden_hits_counted': 0})
    assert crit['critical_failure'] is True          # judge's own failure flag is kept


def test_cap_on_failed_judge_call():
    out = aj.apply_caps(_judge_row('G01', ok=False), {'required_missing': [], 'forbidden_hits_counted': 0})
    assert out['total_100'] is None and out['caps'] == ['judge_unavailable']


def test_with_and_without_note_variants_differ(tmp_path):
    # "42" appears only inside the note -> missing once the note is removed
    root, cases = _fixture(tmp_path, n=1, arms=('after',), reply_for=lambda a, c: NOTE + '\n\n回覆本文沒有數字。')
    items = aj.plan(str(root), str(cases))
    aj.judge_batch(items, model='m', judge_one=lambda **k: (_judge_row(k['case_id']), ''), log=lambda m: None)
    row = json.loads((root / 'after' / 'run1' / 'judge.json').read_text())[0]
    assert row['capped']['with_note']['dims']['reasoning'] == 18
    assert row['capped']['without_note']['dims']['reasoning'] == 5
    assert row['total_100'] == row['capped']['with_note']['total_100']   # default primary = with_note


# --------------------------------------------------------------------------- resume / serialization
def test_resume_uses_cache_and_reruns_only_changed_or_failed(tmp_path):
    root, cases = _fixture(tmp_path, n=3, arms=('after',))
    items = aj.plan(str(root), str(cases))
    calls = []

    def fake(**k):
        calls.append(k['case_id'])
        return (_judge_row(k['case_id'], ok=k['case_id'] != 'G02'), '')
    c1 = aj.judge_batch(items, model='m', judge_one=fake, log=lambda m: None)
    assert c1 == {'judged': 2, 'cached': 0, 'failed': 1} and calls == ['G01', 'G02', 'G03']
    calls.clear()

    def ok_now(**k):
        calls.append(k['case_id'])
        return _judge_row(k['case_id']), ''
    c2 = aj.judge_batch(items, model='m', judge_one=ok_now, log=lambda m: None)
    # only the previously failed G02 is judged again
    assert calls == ['G02'] and c2 == {'judged': 1, 'cached': 2, 'failed': 0}
    # editing a result invalidates its cache entry
    f = root / 'after' / 'run1' / 'G03.result.json'
    rec = json.loads(f.read_text())
    rec['turns'][0]['reply'] += '（更新）'
    f.write_text(json.dumps(rec, ensure_ascii=False))
    seen = []
    aj.judge_batch(aj.plan(str(root), str(cases)), model='m',
                   judge_one=lambda **k: (seen.append(k['case_id']) or _judge_row(k['case_id']), ''), log=lambda m: None)
    assert seen == ['G03']
    # a different judge model also invalidates
    seen.clear()
    aj.judge_batch(aj.plan(str(root), str(cases)), model='other',
                   judge_one=lambda **k: (seen.append(k['case_id']) or _judge_row(k['case_id']), ''), log=lambda m: None)
    assert seen == ['G01', 'G02', 'G03']


def test_dry_run_counts_pending_without_calling(tmp_path, capsys, monkeypatch):
    root, cases = _fixture(tmp_path, n=2)
    monkeypatch.setattr(aj, 'default_judge_one', lambda **k: (_ for _ in ()).throw(AssertionError('no calls')))
    assert aj.main(['--root', str(root), '--cases', str(cases), '--dry-run', '--est-seconds', '60']) == 0
    out = capsys.readouterr().out
    assert '需呼叫評審 4 次' in out and '4 × 60 s' in out


def test_judge_json_is_readable_by_a3_metrics(tmp_path):
    root, cases = _fixture(tmp_path, n=2)
    aj.judge_batch(aj.plan(str(root), str(cases)), model='m',
                   judge_one=lambda **k: (_judge_row(k['case_id'], critical=k['case_id'] == 'G02'), ''), log=lambda m: None)
    res = am.compute(str(root), str(cases))
    g2 = next(r for r in res['rows'] if r['arm'] == 'before' and r['case'] == 'G02')
    assert g2['judge']['critical_failure'] is True and g2['judge']['total_100'] is not None


# --------------------------------------------------------------------------- blind pack: sampling
def _types(n=14):
    return {f'G{i + 1:02d}': TYPES[i % len(TYPES)] for i in range(n)}


def test_sampling_is_reproducible_and_follows_the_preregistered_shape():
    a, b = bp.sample_groups(_types()), bp.sample_groups(_types())
    assert a == b
    assert [g['group'] for g in a] == list(range(1, 9))
    cases = [g['case'] for g in a]
    assert len(set(cases)) == 8
    first_six = sorted(a, key=lambda g: g['pick_order'])[:6]
    assert [_types()[g['case']] for g in first_six] == list(bp.TYPE_ORDER)   # one per type, in order
    assert {g['before_label'] for g in a} <= {'甲', '乙'}


def test_sampling_changes_with_seed_and_ignores_input_order():
    t = _types()
    reversed_t = dict(reversed(list(t.items())))
    assert bp.sample_groups(t) == bp.sample_groups(reversed_t)
    assert bp.sample_groups(t, seed=1) != bp.sample_groups(t)


def test_sampling_matches_manual_replay_of_the_procedure():
    import random
    t = _types()
    rng = random.Random(bp.SEED)
    picked = [rng.choice(sorted(c for c in t if t[c] == ty)) for ty in bp.TYPE_ORDER]
    picked += rng.sample(sorted(set(t) - set(picked)), 2)
    labels = ['甲' if rng.random() < 0.5 else '乙' for _ in picked]
    order = list(zip(picked, labels))
    rng.shuffle(order)
    assert [(g['case'], g['before_label']) for g in bp.sample_groups(t)] == order


def test_choose_run_falls_back_when_run1_incomplete(tmp_path):
    root, _cases = _fixture(tmp_path, n=1, runs=(1, 2))
    (root / 'after' / 'run1' / 'G01.result.json').unlink()
    k, reason = bp.choose_run(root, 'G01')
    assert k == 2 and 'k=2' in reason


# --------------------------------------------------------------------------- blind pack: no leakage
def test_pack_contains_no_mapping_and_key_maps_labels(tmp_path):
    root, cases = _fixture(tmp_path, reply_for=lambda a, c: (NOTE + '\n\n' if a == 'after' else '') + f'{a}-reply-{c} 總計 42。')
    out = tmp_path / 'review'
    key_path, sha, packs = bp.write_outputs(root, str(cases), out, notes=('keep', 'strip'))
    key = json.loads(key_path.read_text())['groups']
    for note, (pack, tpl) in packs.items():
        text = pack.read_text(encoding='utf-8')
        for leak in ('before_label', 'pick_order', 'run_reason', str(root), 'key.json', 'run1'):
            assert leak not in text, (note, leak)
        assert not any(f'G{i:02d}.json' in text for i in range(1, 15))
        assert text.count('## 第 ') == 8
        rows = list(csv.DictReader(open(tpl, encoding='utf-8')))
        assert len(rows) == 16 and all(r['m4_score'] == '' for r in rows)
    keep = packs['keep'][0].read_text(encoding='utf-8')
    strip = packs['strip'][0].read_text(encoding='utf-8')
    assert '本包**保留**' in keep and keep.count('【系統驗證註記】以下') >= 1
    assert '本包**已移除**' in strip and '【系統驗證註記】以下' not in strip
    # the key really decides which label is Before: check one group by its reply text
    g1 = key['1']
    section = keep.split('## 第 1 組')[1].split('## 第 2 組')[0]
    before_block = section.split(f"### 回覆{g1['before_label']}")[1]
    assert f"before-reply-{g1['case']}" in before_block.split('### ')[0]
    assert len(sha) == 64


def test_pack_output_defaults_outside_the_repo():
    assert not str(bp.DEFAULT_OUT).startswith(str(bp.run_a3.REPO_ROOT))
