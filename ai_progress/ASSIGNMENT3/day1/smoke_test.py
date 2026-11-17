"""Real-model smoke test for Assignment 3 package 2 (section E). Drives
app/chat.py's chat_turn() (via the real HTTP API, FastAPI TestClient --
in-process, no network hop for the HTTP layer itself) through the generic
free-form path with RS_ADVICE_VERIFY=1 against the real local Ollama
(qwen3:8b), using 3 self-authored synthetic questions (schedule, capacity,
a no-concrete-numbers control). Writes a disposable sqlite db under a
tempdir -- never touches runtime/. Not a pytest test; run directly:
  .venv/bin/python ai_progress/ASSIGNMENT3/day1/smoke_test.py
Only measures/records outcome, time, and call count -- does not assert
anything about correctness (that is what tests/test_advice_verify_chat.py's
scripted-model tests are for).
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

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_MD = REPO_ROOT / 'ai_progress/ASSIGNMENT3/day1/SMOKE.md'
sys.path.insert(0, str(REPO_ROOT))

from app import db  # noqa: E402  (must come after the env vars above)
from app.api import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

CASES = [
    {
        'name': '排程（schedule）',
        'session_id': 'smoke-schedule',
        'focus': 'supplier',
        'message': ('供應商表示任務A需要5天、任務B需要9天且必須等任務A完成才能開始，雙方同意的最終交期是12天。'
                    '請評估目前的排程能不能在12天內完成，如果不行要怎麼辦。'),
    },
    {
        'name': '產能（capacity）',
        'session_id': 'smoke-capacity',
        'focus': 'supplier',
        'message': ('供應商的產線每天可生產100件，我們這個月需要3000件，交期是30天。'
                    '請評估這樣的產能是否足夠準時交貨。'),
    },
    {
        'name': '無違規控制（no concrete numbers）',
        'session_id': 'smoke-control',
        'focus': 'supplier',
        'message': '供應商最近交期有延誤的風險，目前沒有具體數字可以評估，請說明可能的風險與應對方向。',
    },
]


def main():
    tmp_dir = Path(tempfile.mkdtemp(prefix='a3_smoke_'))
    db.DB_PATH = tmp_dir / 'db.sqlite3'
    db.CREDENTIALS_PATH = tmp_dir / 'tokens.json'
    rows = []
    with TestClient(app) as client:
        tokens = json.loads(db.CREDENTIALS_PATH.read_text())
        headers = {'Authorization': 'Bearer ' + tokens['engineer']}
        root = '/api/projects/demo-chamber'
        for case in CASES:
            t0 = time.monotonic()
            try:
                resp = client.post(f"{root}/chat", headers=headers, json={
                    'message': case['message'], 'session_id': case['session_id'],
                    'use_local_llm': True, 'focus': case['focus'],
                }, timeout=600)
                elapsed = round(time.monotonic() - t0, 2)
                data = resp.json()
                av = data.get('advice_verify')
                rows.append({
                    'name': case['name'], 'http_status': resp.status_code, 'elapsed_s': elapsed,
                    'reply_source': data.get('reply_source'),
                    'reasoning_status': (data.get('llm_diagnostic') or {}).get('reasoning', {}).get('status'),
                    'advice_verify': av,
                    'reply_excerpt': (data.get('reply') or '')[:400],
                })
            except Exception as exc:  # noqa: BLE001 -- smoke test must record failures, not crash silently
                elapsed = round(time.monotonic() - t0, 2)
                rows.append({'name': case['name'], 'http_status': None, 'elapsed_s': elapsed,
                             'error': f'{type(exc).__name__}: {exc}'})
    write_report(rows)


def write_report(rows):
    lines = ['# Day-1 真模型冒煙測試（Assignment 3 package 2）', '',
             f'模型：{os.environ.get("OLLAMA_MODEL")}；端點：{os.environ.get("OLLAMA_URL")}；'
             f'RS_ADVICE_VERIFY=1；資料庫為暫存目錄，不影響 runtime/。', '']
    for r in rows:
        lines.append(f"## {r['name']}")
        if 'error' in r:
            lines.append(f"- 例外：`{r['error']}`（耗時 {r['elapsed_s']}s）")
            lines.append('')
            continue
        av = r.get('advice_verify')
        lines.append(f"- HTTP 狀態：{r['http_status']}；耗時：{r['elapsed_s']}s")
        lines.append(f"- reasoning 狀態：{r.get('reasoning_status')}；reply_source：{r.get('reply_source')}")
        if av:
            lines.append(f"- advice_verify.status：{av.get('status')}；rounds：{av.get('rounds')}；"
                         f"llm_calls：{av.get('llm_calls')}；pipeline elapsed_s：{av.get('elapsed_s')}；"
                         f"final_candidate：{av.get('final_candidate')}；m7_passed：{av.get('m7_passed')}")
            for i, rnd in enumerate(av.get('per_round') or []):
                lines.append(f"  - round {i}: {rnd.get('verdict_counts')}；violations: {rnd.get('violations')}")
        else:
            lines.append('- advice_verify：（鍵不存在 -- 不應發生，RS_ADVICE_VERIFY 已設為 1）')
        lines.append(f"- 回覆前 400 字：\n\n  > {r.get('reply_excerpt', '').replace(chr(10), ' ')}")
        lines.append('')
    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {OUT_MD}')


if __name__ == '__main__':
    main()
