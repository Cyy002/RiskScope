"""Real-model smoke test for Assignment 3 package 11 (consultant item 6):
the SAME 5 questions as smoke_2b.py (imported directly from there, not
redefined), each run ONCE, against package 11's fixes (the N02 unit-
conversion bug -- a digit-named variable's own name disagreeing with
its grounded source; review-b r3 N1/N2/N3's claim_wrong_value_absent()
gate shared by every resolution avenue; N5/N6's text_check/
_draft_supports number-normalization fixes -- see FREEZE_CHECKLIST.md
for the full list). Same harness as smoke_3.py/smoke_5.py/smoke_6.py/
smoke_7.py/smoke_8.py/smoke_9.py
(FastAPI TestClient in-process, real local Ollama, disposable sqlite db
in a tempdir, RS_ADVICE_VERIFY=1); confirms no new misjudgment, no HTTP
500, and normal budget/deadline behaviour through the full chat_turn()
path (the recall-smoke tool covers the planted-error cases via the
pipeline directly; this script covers the end-to-end generic-question
path these 5 cases exercise). Records and annotates; does not assert.
  .venv/bin/python ai_progress/ASSIGNMENT3/day1/smoke_11.py
"""
from __future__ import annotations
import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault('OLLAMA_URL', 'http://127.0.0.1:11434')
os.environ.setdefault('OLLAMA_MODEL', 'qwen3:8b')
os.environ['RS_ADVICE_VERIFY'] = '1'

DAY1 = Path(__file__).resolve().parent
REPO_ROOT = DAY1.parents[2]
OUT_MD = DAY1 / 'SMOKE_11.md'
RAW_DIR = DAY1 / 'smoke_11_raw'
sys.path.insert(0, str(REPO_ROOT))

from app import chat, db  # noqa: E402
from app.api import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

sys.path.insert(0, str(DAY1))
from smoke_2b import CASES  # noqa: E402 -- reuse smoke_2b.py's own 5 cases verbatim

RUNS = [dict(c, key=f"{c['key']}_r1", session_id=f"{c['session_id']}-11-r1") for c in CASES]

_MARKERS = [('user_supplied_extract', '只負責從使用者訊息'), ('advice_repair', '你之前針對同一個問題寫過一份回覆'),
            ('advice_extract', '你是一個資訊抽取器'), ('free_form_draft', '你是資深的跨領域專案風險分析顧問')]
_real_call = chat.call_ollama
_state = {'case': None, 'calls': [], 'n_extract': 0, 'n_repair': 0}


def _kind(prompt):
    for kind, marker in _MARKERS:
        if marker in prompt:
            return kind
    return 'other'


def _recording_call(prompt, *args, **kwargs):
    kind = _kind(prompt)
    t0 = time.monotonic()
    text, diag = _real_call(prompt, *args, **kwargs)
    rec = {'kind': kind, 'wall_s': round(time.monotonic() - t0, 2), 'status': (diag or {}).get('status'),
           'out_chars': len(text or '')}
    saved = text if text is not None else f'<None: {diag}>'
    if kind == 'advice_extract':
        _state['n_extract'] += 1
        fname = f"{_state['case']}_extract{_state['n_extract']}.txt"
        (RAW_DIR / fname).write_text(saved, encoding='utf-8')
        rec['raw_file'] = f'smoke_11_raw/{fname}'
    elif kind == 'free_form_draft':
        fname = f"{_state['case']}_draft.txt"
        (RAW_DIR / fname).write_text(saved, encoding='utf-8')
        rec['raw_file'] = f'smoke_11_raw/{fname}'
    elif kind == 'advice_repair':
        _state['n_repair'] += 1
        fname = f"{_state['case']}_repair{_state['n_repair']}.txt"
        (RAW_DIR / fname).write_text(saved, encoding='utf-8')
        rec['raw_file'] = f'smoke_11_raw/{fname}'
    _state['calls'].append(rec)
    return text, diag


def main():
    RAW_DIR.mkdir(exist_ok=True)
    chat.call_ollama = _recording_call
    tmp_dir = Path(tempfile.mkdtemp(prefix='a3_smoke8_'))
    db.DB_PATH = tmp_dir / 'db.sqlite3'
    db.CREDENTIALS_PATH = tmp_dir / 'tokens.json'
    rows = []
    with TestClient(app) as client:
        tokens = json.loads(db.CREDENTIALS_PATH.read_text())
        headers = {'Authorization': 'Bearer ' + tokens['engineer']}
        for case in RUNS:
            _state.update(case=case['key'], calls=[], n_extract=0, n_repair=0)
            t0 = time.monotonic()
            row = {'key': case['key'], 'name': case['name']}
            try:
                resp = client.post('/api/projects/demo-chamber/chat', headers=headers, json={
                    'message': case['message'], 'session_id': case['session_id'],
                    'use_local_llm': True, 'focus': case['focus']}, timeout=900)
                data = resp.json()
                conn = db.connect(db.DB_PATH)
                stored = conn.execute('SELECT result_json FROM analyses WHERE id=?', (data.get('analysis_id'),)).fetchone()
                conn.close()
                row.update(http_status=resp.status_code, reply_source=data.get('reply_source'),
                           reasoning_status=((data.get('llm_diagnostic') or {}).get('reasoning') or {}).get('status'),
                           advice_verify=(json.loads(stored[0]).get('advice_verify') if stored else None),
                           reply_head=(data.get('reply') or '')[:400])
            except Exception as exc:  # noqa: BLE001 -- record, do not crash
                row['error'] = f'{type(exc).__name__}: {exc}'
            row['elapsed_s'] = round(time.monotonic() - t0, 2)
            row['calls'] = list(_state['calls'])
            rows.append(row)
            print(case['key'], row.get('advice_verify', {}) and row['advice_verify'].get('status'), row['elapsed_s'], flush=True)
    (RAW_DIR / 'rows.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    write_report(rows)


def write_report(rows):
    def fk(av):
        f = (av or {}).get('extraction_failure')
        return f.get('failure_kind') if f else '—'
    lines = ['# Day-1 package 11 真模型冒煙測試（5 題 × 1 次，package-11 修正後）', '',
             f'- 模型：{os.environ.get("OLLAMA_MODEL")}；端點：{os.environ.get("OLLAMA_URL")}；RS_ADVICE_VERIFY=1；暫存資料庫。',
             '- 題目直接 import 自 smoke_2b.py 的 CASES（未重新定義），每題各跑 1 次。',
             '- 每個 VIOLATION 皆附 binding_status／binding_issues／對應草稿原句（smoke_11_raw/ 下的 _draft.txt 或'
             ' _repairN.txt），並由我自行標註「真錯」或「誤判」（僅標註，不另外修改規則）。', '',
             '| 例 | status | failure_kind | llm_calls | dropped | 總耗時 s | 各呼叫（類型:秒:狀態） |', '|---|---|---|---|---|---|---|']
    attempted = valid = repair_entered = budget = total_violations = 0
    elapsed = []
    for r in rows:
        av = r.get('advice_verify') or {}
        calls = '；'.join(f"{c['kind']}:{c['wall_s']}:{c['status']}" for c in r.get('calls', []))
        lines.append(f"| {r['key']} | {av.get('status', r.get('error'))} | {fk(av)} | {av.get('llm_calls')} | "
                     f"{len(av.get('dropped_items') or [])} | {r['elapsed_s']} | {calls} |")
        elapsed.append(r['elapsed_s'])
        st = str(av.get('status'))
        if av.get('status') and not st.startswith('skipped'):
            attempted += 1
            if av.get('status') != 'extraction_invalid':
                valid += 1
        if any(c['kind'] == 'advice_repair' for c in r.get('calls', [])):
            repair_entered += 1
        if st == 'budget_exceeded':
            budget += 1
        for rnd in av.get('per_round') or []:
            total_violations += len(rnd.get('violations') or [])
    lines += ['', '## 統計', '',
              f'- 初次抽取有效率：{valid}/{attempted}（分母為實際執行管線的例數；skipped_* 不計）',
              f'- 進入修正迴圈的例數：{repair_entered}/{len(rows)}',
              f'- budget_exceeded 例數：{budget}/{len(rows)}',
              f'- 本次 {len(rows)} 例總 VIOLATION 數：{total_violations}',
              (f'- 每例總耗時：中位數 {statistics.median(elapsed):.2f} s、最大 {max(elapsed):.2f} s' if elapsed else ''), '']
    for r in rows:
        av = r.get('advice_verify') or {}
        lines.append(f"## {r['key']}｜{r['name']}")
        if 'error' in r:
            lines.append(f"- 例外：`{r['error']}`")
        lines.append(f"- HTTP {r.get('http_status')}；reasoning：{r.get('reasoning_status')}；reply_source：{r.get('reply_source')}；"
                     f"rounds：{av.get('rounds')}；final_candidate：{av.get('final_candidate')}；m7_passed：{av.get('m7_passed')}；"
                     f"http_5xx_retries：{av.get('http_5xx_retries', 0)}；repair_kind：{av.get('repair_kind')}")
        draft_files = [c['raw_file'] for c in r.get('calls', []) if c.get('kind') in ('free_form_draft', 'advice_repair') and c.get('raw_file')]
        for i, rnd in enumerate(av.get('per_round') or []):
            lines.append(f"- round {i}：{rnd.get('verdict_counts')}")
            for v in rnd.get('violations') or []:
                lines.append(f"  - VIOLATION [{v.get('verifier')}] {v.get('claim')}｜binding_status：{v.get('binding_status')}")
                for issue in v.get('binding_issues') or []:
                    lines.append(f"    - binding issue：`{issue}`")
                lines.append(f"    - evidence：`{json.dumps(v.get('evidence'), ensure_ascii=False)}`")
                draft_ref = draft_files[i] if i < len(draft_files) else (draft_files[-1] if draft_files else '（無）')
                lines.append(f"    - 對應草稿檔：{draft_ref}（請人工比對原句）")
                lines.append('    - 真錯／誤判：__（人工填寫，見下方「觀察」整理）__')
        f = av.get('extraction_failure')
        if f:
            lines.append(f"- extraction_failure：round {f.get('round')}；kind {f.get('failure_kind')}；detail {f.get('detail')}；"
                         f"llm_status {f.get('llm_status')}；raw {f.get('raw_output_chars')} 字；validation_errors（前 10）：")
            lines += [f'  - `{e}`' for e in f.get('validation_errors') or []]
        for d in av.get('dropped_items') or []:
            lines.append(f"- dropped：round {d.get('round')} `{d.get('path')}` — {d.get('reason')}")
        for n in av.get('normalized_fields') or []:
            lines.append(f"- normalized：round {n.get('round')} `{n.get('path')}`")
        raws = [c['raw_file'] for c in r.get('calls', []) if c.get('raw_file')]
        lines.append(f"- 原始檔案：{', '.join(raws) if raws else '（無）'}")
        lines.append('')
    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {OUT_MD}; total violations = {total_violations}')


if __name__ == '__main__':
    main()
