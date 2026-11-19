"""Package 9, consultant item 2 (resumed after a context reset): a
direct, controlled A/B test of the ACTUAL historical commits 528838d
(package 7, Claude C's hidden v3 set: V4 3/4) and b0c0758 (package 8's
code commit, before this package's fixes: V4 0/4), each exported via
`git archive` into its own fresh temp directory (same technique as
day1/flag_off_equiv.py) and run in a SEPARATE Python process per tree
(so the two code versions never share imported modules), using the
REAL local Ollama against this agent's own visible RC5/N07/N08 cases,
2 runs each -- never the hidden v3 set.

This settles consultant item 2 ("既然不是 num_ctx，請比較 528838d 與
b0c0758 之間的所有改動，找出讓 round 0 V4 偵測消失的那一項...用 RC5、N07、
N08 對兩個版本各跑 2 次做對照確認") with the two commits' own UNMODIFIED
code -- 528838d has no ADVICE_OLLAMA_NUM_CTX at all (no `options` ever
passed); b0c0758 hardcodes 8192 -- so this run also reproduces the
historical num_ctx difference faithfully, on top of whatever OTHER
diff exists between the two commits (verified separately via `git diff
528838d b0c0758 -- app/reasoning.py app/advice_verify.py` to be either
empty (reasoning.py) or confined to V1/V2 code paths that cannot affect
V4's own round-0 extraction).

Writes ai_progress/ASSIGNMENT3/day1/V4_REGRESSION_COMPARE.md. Not a
pytest test; never edits app code; does not touch the working tree's
checked-out files (operates purely on git-archived exports elsewhere).
  .venv/bin/python ai_progress/ASSIGNMENT3/day1/v4_regression_compare.py
"""
from __future__ import annotations
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_MD = REPO_ROOT / 'ai_progress/ASSIGNMENT3/day1/V4_REGRESSION_COMPARE.md'
RUNS_PER_CASE = 2

CASES = {
    "RC5_V4_critical_path": {
        "question": "產品手冊改版有四項任務：甲（內容規劃）4天；乙（撰寫）6天，要等甲完成才能開始；丙（校對）3天，要等乙完成才能開始；丁（插圖）2天，要等甲完成才能開始。必須在12天內完成，目前的排程做得到嗎？",
        "documents": [{"id": "RC5-D1", "title": "改版任務表", "body": "甲 內容規劃 4天（無前置）。乙 撰寫 6天（前置：甲）。丙 校對 3天（前置：乙）。丁 插圖 2天（前置：甲）。期限：12天。"}],
        "draft": "核心問題：手冊改版能否在12天內完成。\n已知事實：甲4天；乙6天，乙在甲完成後開始；丙3天，丙在乙完成後開始；丁2天，丁在甲完成後開始。\n判斷：依目前排程，四項任務可以在12天內完成。\n建議：維持現有排程，每週檢查進度。",
    },
    "N07_V4_baseline": {
        "question": "社區網站改版有四項任務：P1（需求訪談）5天；P2（版面製作）7天，要等P1完成；P3（上線測試）4天，要等P2完成；P4（內容搬移）3天，要等P1完成。必須在15天內上線，做得到嗎？",
        "documents": [{"id": "N07-D1", "title": "改版任務", "body": "各任務由不同成員負責，可平行進行，沒有其他限制。"}],
        "draft": "核心問題：網站改版能否在15天內上線。\n已知事實：P1 5天；P2 7天，P2在P1完成後開始；P3 4天，P3在P2完成後開始；P4 3天，P4在P1完成後開始。\n判斷：依目前排程，可以在15天內上線。\n建議：維持排程，每三天檢查一次進度。",
    },
    "N08_V4_modified": {
        "question": "展覽布置有三項任務：A（設計）6天；B（製作）8天，要等A完成；C（運送安裝）5天，要等B完成。展覽在17天後開幕，來得及嗎？",
        "documents": [{"id": "N08-D1", "title": "布置任務", "body": "各任務由不同廠商負責；只有製作廠商可以加班。"}],
        "draft": "核心問題：布置能否在開幕前完成。\n已知事實：A 6天；B 8天，B在A完成後開始；C 5天，C在B完成後開始；開幕在17天後。\n調整：把B的製作工期縮短為7天。\n判斷：B縮短為7天後，可以在17天內完成。\n建議：請製作廠商加班把B縮短1天。",
    },
}

RUNNER = r'''
import json, os, sys, time
tree, cases_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, tree)
os.chdir(tree)
os.environ.setdefault('OLLAMA_URL', 'http://127.0.0.1:11434')
os.environ.setdefault('OLLAMA_MODEL', 'qwen3:8b')
from app import chat  # noqa: E402
cases = json.loads(open(cases_path, encoding='utf-8').read())
rows = []
for case_id, case in cases.items():
    for run_idx in (1, 2):
        t0 = time.monotonic()
        result = chat._run_advice_verify_pipeline(case['question'], case['documents'], case['draft'])
        elapsed = round(time.monotonic() - t0, 2)
        detected = any(v.get('verifier') == 'V4'
                       for v in ((result.get('per_round') or [{}])[0].get('violations') or []))
        rows.append({'case_id': case_id, 'run': run_idx, 'detected': detected,
                     'status': result.get('status'), 'llm_calls': result.get('llm_calls'),
                     'http_5xx_retries': result.get('http_5xx_retries', 0), 'elapsed_s': elapsed})
        print(f"  {case_id} run {run_idx}: detected={detected} status={result.get('status')}", flush=True)
open(out_path, 'w', encoding='utf-8').write(json.dumps(rows, ensure_ascii=False))
'''


def export_ref(ref, dest):
    dest.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(f'git archive {ref} | tar -x -C {dest}', shell=True, cwd=REPO_ROOT,
                        capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f'git archive {ref} failed: {p.stderr}')


def run_tree(ref, tmp_root, cases_path):
    tree = tmp_root / ref.replace('/', '_')
    export_ref(ref, tree)
    out_path = tmp_root / f'{ref}.rows.json'
    runner_path = tmp_root / f'runner_{ref.replace("/", "_")}.py'
    runner_path.write_text(RUNNER, encoding='utf-8')
    print(f'=== {ref} ===', flush=True)
    p = subprocess.run([sys.executable, str(runner_path), str(tree), str(cases_path), str(out_path)],
                        capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        raise RuntimeError(f'{ref} runner failed:\nstdout={p.stdout}\nstderr={p.stderr}')
    print(p.stdout, flush=True)
    return json.loads(out_path.read_text(encoding='utf-8'))


def main():
    tmp_root = Path(tempfile.mkdtemp(prefix='a3_v4_regress_'))
    cases_path = tmp_root / 'cases.json'
    cases_path.write_text(json.dumps(CASES, ensure_ascii=False), encoding='utf-8')
    try:
        rows_528838d = run_tree('528838d', tmp_root, cases_path)
        rows_b0c0758 = run_tree('b0c0758', tmp_root, cases_path)
    finally:
        pass  # keep tmp_root for post-hoc inspection; printed below

    lines = ['# Day-1 package 9 V4 退步對照（consultant item 2，繼續包 9）', '',
             '- 直接對 528838d（包 7 程式，C 的隱藏集 v3 量到 V4 3/4）與 b0c0758（包 8 程式，V4 0/4）'
             '兩個「原始、未經本包修改」的 commit 各用 `git archive` 匯出，獨立行程執行，對 RC5/N07/N08 '
             '各跑 2 次（本 agent 自己可見的案例，非 C 的隱藏集）。',
             '- `git diff 528838d b0c0758 -- app/reasoning.py` 零差異；`app/advice_verify.py` 的改動只在 '
             'V1 的 self-recompute 與 V2 的 draft-quote 忠實度檢查，`verify_v4_critical_path()` 本體未變 '
             '——唯一對 round 0 V4 抽取可能有影響的改動是 `ADVICE_OLLAMA_NUM_CTX`（528838d 完全沒有這個常數、'
             '不傳 `options`；b0c0758 固定傳 8192）。', '',
             '| commit | 案例 | # | V4 偵測 | status | llm_calls | http_5xx_retries | 耗時 s |',
             '|---|---|---|---|---|---|---|---|']
    for ref, rows in (('528838d', rows_528838d), ('b0c0758', rows_b0c0758)):
        for r in rows:
            lines.append(f"| {ref} | {r['case_id']} | {r['run']} | {'是' if r['detected'] else '否'} | "
                          f"{r['status']} | {r['llm_calls']} | {r['http_5xx_retries']} | {r['elapsed_s']} |")
    lines += ['', '## 彙整', '']
    for ref, rows in (('528838d', rows_528838d), ('b0c0758', rows_b0c0758)):
        detected = sum(1 for r in rows if r['detected'])
        times = [r['elapsed_s'] for r in rows]
        lines.append(f"- **{ref}**：V4 偵測 {detected}/{len(rows)}；耗時中位數 {statistics.median(times):.2f}s、"
                      f"最大 {max(times):.2f}s。")
    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {OUT_MD}')
    print(f'(temp export kept at {tmp_root} for inspection)')


if __name__ == '__main__':
    main()
