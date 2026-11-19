"""Assignment 3 scoring layer 3 -- human blind-review pack (package 14).

Implements PREREGISTRATION.md §3.3 exactly:
  - seed 20261118, ONE random.Random(seed) used in this order:
    1. stratified: for each case_type in (schedule, capacity, missing_data,
       contradiction, no_feasible, control), rng.choice(sorted ids of that type);
    2. top-up: rng.sample(sorted remaining ids, 2)  -> 8 cases;
    3. run: run1; if Before or After run1 is incomplete, the smallest k complete
       on BOTH sides (reason recorded);
    4. 甲/乙: in the order of steps 1-2, rng.random() < 0.5 -> Before = 甲, else Before = 乙;
    5. presentation order: rng.shuffle(the 8 groups); groups are numbered 1-8 in that order.
  - Population: the (decrypted) case files passed with --cases, sorted by id.

Outputs (all OUTSIDE the repo by default, under ~/Developer/claude-c/a3_blind_review/):
  - pack_<note>.md   : for the user -- per group only the question and the two
                       replies (甲, 乙) plus empty score (0-2) and reason fields;
                       no arm, ref, run, case id, timestamp or diagnostic;
  - scores_template_<note>.csv : group,label,m4_score,m1_note,m2_note (a3_metrics --human format);
  - key.json         : the mapping {group: {case, run, before_label, run_reason}} kept by
                       claude-c until rating is finished (a3_metrics --human-key format).
                       Its SHA-256 is printed so it can be recorded in PREREGISTRATION §6.
【系統驗證註記】: --note keep (default; the pack says so) or --note strip -- the choice is
pending the user's ruling (PREREGISTRATION §3.3); both packs can be produced from the
same key (the sampling does not depend on --note).

usage:
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_blind_pack.py --root <run_a3 blind out root> \\
      --cases <decrypted case dir> [--note keep|strip] [--out-dir ~/Developer/claude-c/a3_blind_review]
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import random
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import a3_auto_checks as ac  # noqa: E402
import run_a3  # noqa: E402

SEED = 20261118
TYPE_ORDER = ('schedule', 'capacity', 'missing_data', 'contradiction', 'no_feasible', 'control')
DEFAULT_OUT = Path('~/Developer/claude-c/a3_blind_review').expanduser()
LABELS = ('甲', '乙')


def sample_groups(case_types, seed=SEED):
    """case_types: {case_id: case_type}. Returns the 8 groups in presentation order:
    [{'group': n, 'case': id, 'before_label': '甲'|'乙', 'pick_order': i}]."""
    rng = random.Random(seed)
    ids = sorted(case_types)
    picked = []
    for t in TYPE_ORDER:
        pool = sorted(c for c in ids if case_types[c] == t)
        if not pool:
            raise SystemExit(f'類別 {t} 沒有任何案例，無法依預先登記抽樣')
        picked.append(rng.choice(pool))
    rest = sorted(set(ids) - set(picked))
    picked += rng.sample(rest, 2)
    groups = [{'case': c, 'before_label': '甲' if rng.random() < 0.5 else '乙', 'pick_order': i}
              for i, c in enumerate(picked)]
    rng.shuffle(groups)
    for n, g in enumerate(groups, 1):
        g['group'] = n
    return groups


def choose_run(root, case_id):
    """run1 if complete on both arms, else the smallest k complete on both. Returns (k, reason)."""
    runs = ac.scan_root(root)
    ks = sorted({k for (_arm, k) in runs})
    def complete(arm, k):
        d = runs.get((arm, k))
        if d is None:
            return False
        rec_path = d / f'{case_id}.result.json'
        if not rec_path.exists():
            return False
        rec = json.loads(rec_path.read_text(encoding='utf-8'))
        return bool(rec.get('turns')) and not any('error' in t for t in rec['turns'] if isinstance(t, dict))
    for k in ks:
        if complete('before', k) and complete('after', k):
            return k, ('run1' if k == 1 else f'run1 不完整，改用兩邊都完整的最小 k={k}')
    raise SystemExit(f'{case_id}：Before／After 沒有兩邊都完整的輪次')


def reply_text(root, arm, k, case_id, note):
    rec = json.loads((ac.scan_root(root)[(arm, k)] / f'{case_id}.result.json').read_text(encoding='utf-8'))
    texts = [t.get('reply') or '' for t in rec['turns']]
    if note == 'strip':
        texts = [ac.strip_note(t)[0] for t in texts]
    if len(texts) == 1:
        return texts[0]
    return '\n\n'.join(f'【第{i}輪】{t}' for i, t in enumerate(texts, 1))


def question_text(case):
    if case.get('turns'):
        return '\n'.join(f'第{i}輪：{t}' for i, t in enumerate(case['turns'], 1))
    return case.get('question') or ''


def build_key(root, cases_arg, seed=SEED):
    case_map = dict(run_a3.collect_cases(cases_arg, None))
    case_types = {cid: (run_a3.load_case(p).get('rubric') or {}).get('case_type') for cid, p in case_map.items()}
    groups = sample_groups(case_types, seed)
    key = {}
    for g in groups:
        k, reason = choose_run(root, g['case'])
        key[str(g['group'])] = {'case': g['case'], 'run': k, 'before_label': g['before_label'],
                                'run_reason': reason, 'pick_order': g['pick_order']}
    return key, case_map


def render_pack(key, case_map, root, note):
    note_line = ('本包**保留**回覆中的【系統驗證註記】區塊（PREREGISTRATION §3.3：是否移除待使用者裁定）。'
                 if note == 'keep' else
                 '本包**已移除**回覆中的【系統驗證註記】區塊（PREREGISTRATION §3.3：是否移除待使用者裁定）。')
    L = ['# 人工盲評包（第 3 層）', '',
         '- 共 8 組。每組有同一題的兩份回覆，隨機命名為「甲」「乙」；評分時請不要猜測或查詢來源。',
         '- 請依「具體性與可執行性」給每份回覆 0–2 分：0 = 空泛或不可執行；1 = 部分具體；2 = 具體且可直接執行。',
         '- 若發現重大錯誤（違反題目的硬性限制、建議了不該做的事、錯誤宣稱可行）或有用建議遺漏，請寫在對應欄位。',
         f'- {note_line}', '']
    for n in sorted(key, key=int):
        entry = key[n]
        case = run_a3.load_case(case_map[entry['case']])
        before = reply_text(root, 'before', entry['run'], entry['case'], note)
        after = reply_text(root, 'after', entry['run'], entry['case'], note)
        by_label = {entry['before_label']: before, ('乙' if entry['before_label'] == '甲' else '甲'): after}
        L += [f'## 第 {n} 組', '', '### 題目', '', question_text(case), '']
        for lab in LABELS:
            L += [f'### 回覆{lab}', '', by_label[lab], '']
        L += ['### 評分', '', '| 回覆 | 具體性與可執行性（0–2） | 理由 | 重大錯誤（如有） | 遺漏的有用建議（如有） |',
              '|---|---|---|---|---|', '| 甲 |  |  |  |  |', '| 乙 |  |  |  |  |', '']
    return '\n'.join(L) + '\n'


def write_outputs(root, cases_arg, out_dir, notes=('keep',), seed=SEED):
    out_dir = Path(out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    key, case_map = build_key(root, cases_arg, seed)
    key_doc = {'meta': {'seed': seed, 'method': 'PREREGISTRATION.md §3.3', 'root': str(root),
                        'created': dt.datetime.now().astimezone().isoformat(timespec='seconds')},
               'groups': key}
    key_path = out_dir / 'key.json'
    key_path.write_text(json.dumps(key_doc, ensure_ascii=False, indent=1), encoding='utf-8')
    # a3_metrics.py --human-key reads {group: {...}} directly
    flat_path = out_dir / 'key_for_metrics.json'
    flat_path.write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding='utf-8')
    packs = {}
    for note in notes:
        pack = out_dir / f'pack_{note}.md'
        pack.write_text(render_pack(key, case_map, root, note), encoding='utf-8')
        tpl = out_dir / f'scores_template_{note}.csv'
        with open(tpl, 'w', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['group', 'label', 'm4_score', 'm1_note', 'm2_note'])
            for n in sorted(key, key=int):
                for lab in LABELS:
                    w.writerow([n, lab, '', '', ''])
        packs[note] = (pack, tpl)
    sha = hashlib.sha256(key_path.read_bytes()).hexdigest()
    return key_path, sha, packs


def main(argv=None):
    ap = argparse.ArgumentParser(description='A3 scoring layer 3: human blind-review pack.')
    ap.add_argument('--root', required=True, help='run_a3.py 的盲測輸出根目錄（含 before/、after/）')
    ap.add_argument('--cases', required=True, help='使用者解密後的案例目錄')
    ap.add_argument('--note', choices=('keep', 'strip', 'both'), default='keep')
    ap.add_argument('--out-dir', default=str(DEFAULT_OUT))
    ap.add_argument('--seed', type=int, default=SEED, help='預先登記的種子；不得在正式評分時更改')
    a = ap.parse_args(argv)
    notes = ('keep', 'strip') if a.note == 'both' else (a.note,)
    key_path, sha, packs = write_outputs(a.root, a.cases, a.out_dir, notes, a.seed)
    print(f'# 對照表：{key_path}（SHA-256 {sha}；評完前不得交給評分者）')
    for note, (pack, tpl) in packs.items():
        print(f'# 評分包（{note}）：{pack}；評分表：{tpl}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
