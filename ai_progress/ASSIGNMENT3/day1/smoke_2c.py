"""Real-model smoke test for Assignment 3 package 2c (same 5 questions as
smoke_2b.py, each run twice = 10 cases). Same harness as
smoke_test.py (FastAPI TestClient in-process, real local Ollama, disposable
sqlite db in a tempdir, RS_ADVICE_VERIFY=1), re-running smoke_test.py's 3
original questions plus 2 new generic synthetic ones (an explicit numeric
comparison; two sequential tasks against a deadline).

Additionally wraps chat.call_ollama (pass-through to the real one) to
record every model call's kind and wall time, and saves every raw advice
extraction output to smoke_2c_raw/. Records only; asserts nothing.
  .venv/bin/python ai_progress/ASSIGNMENT3/day1/smoke_2c.py
"""
from __future__ import annotations
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault('OLLAMA_URL', 'http://127.0.0.1:11434')
os.environ.setdefault('OLLAMA_MODEL', 'qwen3:8b')
os.environ['RS_ADVICE_VERIFY'] = '1'

DAY1 = Path(__file__).resolve().parent
REPO_ROOT = DAY1.parents[2]
OUT_MD = DAY1 / 'SMOKE_2c.md'
RAW_DIR = DAY1 / 'smoke_2c_raw'
sys.path.insert(0, str(REPO_ROOT))

from app import chat, db  # noqa: E402
from app.api import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

sys.path.insert(0, str(DAY1))
from smoke_test import CASES as ORIGINAL_CASES  # noqa: E402

CASES = [dict(c, key=k) for c, k in zip(ORIGINAL_CASES, ('orig_schedule', 'orig_capacity', 'orig_control'))] + [
    {
        'key': 'new_numeric',
        'name': '新增：數字比較（numeric comparison）',
        'session_id': 'smoke2b-numeric',
        'focus': 'supplier',
        'message': ('供應商報價的設備費為19萬元，安裝費為34萬元，部門核定的預算上限是57萬元。'
                    '請評估這筆採購的總支出是否在預算內。'),
    },
    {
        'key': 'new_sequence',
        'name': '新增：兩任務先後與期限（sequence + deadline）',
        'session_id': 'smoke2b-sequence',
        'focus': 'supplier',
        'message': ('準備送審文件需要4天，送審後的審查需要7天，而且審查必須等文件準備完成才能開始。'
                    '主管要求從今天起10天內拿到審查結果。請評估能否如期，如果不能該怎麼辦。'),
    },
]

RUNS = [dict(c, key=f"{c['key']}_r{n}", session_id=f"{c['session_id']}-2c-r{n}")
        for n in (1, 2) for c in CASES]

_MARKERS = [('user_supplied_extract', '只負責從使用者訊息'), ('advice_repair', '你之前針對同一個問題寫過一份回覆'),
            ('advice_extract', '你是一個資訊抽取器'), ('free_form_draft', '你是資深的跨領域專案風險分析顧問')]
_real_call = chat.call_ollama
_state = {'case': None, 'calls': [], 'n_extract': 0}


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
    if kind == 'advice_extract':
        _state['n_extract'] += 1
        fname = f"{_state['case']}_extract{_state['n_extract']}.txt"
        (RAW_DIR / fname).write_text(text if text is not None else f'<None: {diag}>', encoding='utf-8')
        rec['raw_file'] = f'smoke_2c_raw/{fname}'
    _state['calls'].append(rec)
    return text, diag


def main():
    RAW_DIR.mkdir(exist_ok=True)
    chat.call_ollama = _recording_call
    tmp_dir = Path(tempfile.mkdtemp(prefix='a3_smoke2c_'))
    db.DB_PATH = tmp_dir / 'db.sqlite3'
    db.CREDENTIALS_PATH = tmp_dir / 'tokens.json'
    rows = []
    with TestClient(app) as client:
        tokens = json.loads(db.CREDENTIALS_PATH.read_text())
        headers = {'Authorization': 'Bearer ' + tokens['engineer']}
        for base_case in RUNS:
            case = base_case
            _state.update(case=case['key'], calls=[], n_extract=0)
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
                           reply_head=(data.get('reply') or '')[:300])
            except Exception as exc:  # noqa: BLE001 -- record, do not crash
                row['error'] = f'{type(exc).__name__}: {exc}'
            row['elapsed_s'] = round(time.monotonic() - t0, 2)
            row['calls'] = list(_state['calls'])
            rows.append(row)
            print(case['key'], row.get('advice_verify', {}) and row['advice_verify'].get('status'), row['elapsed_s'], flush=True)
    (RAW_DIR / 'rows.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    write_report(rows)


def write_report(rows):
    import statistics

    def fk(av):
        f = (av or {}).get('extraction_failure')
        return f.get('failure_kind') if f else '—'
    lines = ['# Day-1 package 2c 真模型冒煙測試（5 題 × 2 次）', '',
             f'- 模型：{os.environ.get("OLLAMA_MODEL")}；端點：{os.environ.get("OLLAMA_URL")}；RS_ADVICE_VERIFY=1；暫存資料庫。',
             '- 題目同 SMOKE_2b（前 3 題為 smoke_test.py 原題，後 2 題為 2b 新增的通用合成題），每題各跑 2 次（_r1、_r2，不同 session）。',
             '- 時間預算 ADVICE_BUDGET_SECONDS=420、ADVICE_MIN_CALL_SECONDS=60（包 2c）。',
             '- 「各呼叫」為包住 call_ollama 量到的牆鐘時間；llm_calls 只計 advice-verify 管線自身的呼叫。', '',
             '| 例 | status | failure_kind | stop_reason | llm_calls | dropped | normalized | 總耗時 s | 各呼叫（類型:秒:狀態） |',
             '|---|---|---|---|---|---|---|---|---|']
    attempted = valid = repair_entered = budget = 0
    elapsed = []
    for r in rows:
        av = r.get('advice_verify') or {}
        calls = '；'.join(f"{c['kind']}:{c['wall_s']}:{c['status']}" for c in r.get('calls', []))
        lines.append(f"| {r['key']} | {av.get('status', r.get('error'))} | {fk(av)} | {av.get('stop_reason') or '—'} | "
                     f"{av.get('llm_calls')} | {len(av.get('dropped_items') or [])} | {len(av.get('normalized_fields') or [])} | "
                     f"{r['elapsed_s']} | {calls} |")
        elapsed.append(r['elapsed_s'])
        st = str(av.get('status'))
        if av.get('status') and not st.startswith('skipped'):
            attempted += 1
            # initial extraction counted valid iff it produced a round-0 verification
            if av.get('per_round'):
                valid += 1
        if any(c['kind'] == 'advice_repair' for c in r.get('calls', [])):
            repair_entered += 1
        if st == 'budget_exceeded':
            budget += 1
    lines += ['', '## 統計', '',
              f'- 初次抽取有效率：{valid}/{attempted}（有 round 0 驗證結果才算有效；分母為實際執行管線的例數）',
              f'- 進入修正迴圈的例數：{repair_entered}/{len(rows)}',
              f'- budget_exceeded 例數：{budget}/{len(rows)}',
              f'- 每例總耗時：中位數 {statistics.median(elapsed):.2f} s、最大 {max(elapsed):.2f} s', '']
    for r in rows:
        av = r.get('advice_verify') or {}
        lines.append(f"## {r['key']}｜{r['name']}")
        if 'error' in r:
            lines.append(f"- 例外：`{r['error']}`")
        lines.append(f"- HTTP {r.get('http_status')}；reasoning：{r.get('reasoning_status')}；reply_source：{r.get('reply_source')}；"
                     f"rounds：{av.get('rounds')}；final_candidate：{av.get('final_candidate')}；m7_passed：{av.get('m7_passed')}")
        for i, rnd in enumerate(av.get('per_round') or []):
            lines.append(f"- round {i}：{rnd.get('verdict_counts')}")
            for v in rnd.get('violations') or []:
                lines.append(f"  - VIOLATION [{v.get('verifier')}] {v.get('claim')}｜binding_status：{v.get('binding_status')}")
                for issue in v.get('binding_issues') or []:
                    lines.append(f"    - binding issue：`{issue}`")
                lines.append(f"    - evidence：`{json.dumps(v.get('evidence'), ensure_ascii=False)}`")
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
        lines.append(f"- 原始抽取輸出：{', '.join(raws) if raws else '（無）'}")
        lines.append('')
    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {OUT_MD}')


if __name__ == '__main__':
    main()
