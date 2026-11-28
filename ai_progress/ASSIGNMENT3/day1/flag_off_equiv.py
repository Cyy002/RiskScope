"""Assignment 3 package 2b -- flag-off equivalence proof.

Exports two git refs (default: ed74aad = last commit before advice-verify was
wired into chat.py, and HEAD) with `git archive` into a fresh temp directory,
then in a SEPARATE Python process per tree (so the two code versions never
share imported modules) runs the same scripted-fake-model scenario through
chat_turn() (via the real HTTP API in-process, FastAPI TestClient) with
RS_ADVICE_VERIFY off, and compares, per question:
  - the full HTTP response JSON,
  - the stored analyses.result_json,
  - the ordered list of prompts sent to the (fake) model (SHA-256 each),
ignoring only ids and timestamps (see normalize()). Writes
ai_progress/ASSIGNMENT3/day1/FLAG_OFF_EQUIV.md. Exit code 0 only on zero
differences.

Not a pytest test. Run:
  .venv/bin/python ai_progress/ASSIGNMENT3/day1/flag_off_equiv.py [BASE_REF] [HEAD_REF]
All questions are generic synthetic text; no benchmark case is used.
"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_MD = REPO_ROOT / 'ai_progress/ASSIGNMENT3/day1/FLAG_OFF_EQUIV.md'

# (focus, session_id, message, scripted draft reply). Two turns share a
# session to cover session-state carry-over.
QUESTIONS = [
    ('supplier', 'eq-1', '供應商通知原訂的到貨時間可能延後，請評估對專案的影響與應對方式。',
     '核心問題：到貨延後的影響。已知事實：目前沒有具體延後天數。建議：請供應商提供新的到貨日。'),
    ('requirements', 'eq-2', '客戶更新了驗收標準，請評估需要重新確認哪些項目。',
     '核心問題：驗收標準變更。已知事實：變更內容尚未逐條列出。建議：先整理差異清單再評估。'),
    ('custom', 'eq-3', '材料費19萬元，加工費34萬元，預算上限57萬元，總支出會超過預算嗎？',
     '核心問題：總支出是否超出預算。已知事實：材料費19萬元、加工費34萬元，合計53萬元，預算上限57萬元。建議：在預算內，可依報價執行。'),
    ('custom', 'eq-4', '任務甲需要6天，任務乙需要8天且要等任務甲完成才能開始，期限是13天，排程來得及嗎？',
     '核心問題：排程能否在期限內完成。已知事實：任務甲6天、任務乙8天且須在甲之後，合計14天，期限13天。建議：無法如期，需縮短其中一項任務或協商期限。'),
    ('custom', 'eq-4', '如果任務乙可以縮短到6天呢？',
     '核心問題：調整後排程。已知事實：任務甲6天、任務乙6天，合計12天，期限13天。建議：可如期，保留1天緩衝。'),
    ('supplier', 'eq-6', '目前沒有具體數字，請說明供應商品質不穩定時可能的風險與應對方向。',
     '核心問題：品質不穩定的風險。已知事實：沒有具體不良率資料。建議：先建立進料檢驗紀錄再評估。'),
]

RUNNER = r'''
import hashlib, json, os, sys, tempfile
from pathlib import Path
tree, out_path, questions_path = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, tree)
os.chdir(tree)
os.environ['RS_ADVICE_VERIFY'] = '0'
os.environ['OLLAMA_URL'] = 'http://127.0.0.1:9'
os.environ.setdefault('OLLAMA_MODEL', 'qwen3:8b')
from app import db, chat, config, llm_client
from app.api import app
from fastapi.testclient import TestClient
if hasattr(config, 'RS_ADVICE_VERIFY'):
    config.RS_ADVICE_VERIFY = False
tmp = Path(tempfile.mkdtemp(prefix='a3_eq_db_'))
db.DB_PATH = tmp / 'db.sqlite3'
db.CREDENTIALS_PATH = tmp / 'tokens.json'
questions = json.loads(Path(questions_path).read_text(encoding='utf-8'))
state = {'draft': None, 'prompts': []}
USER_SUPPLIED = '只負責從使用者訊息'
FREE_FORM = '你是資深的跨領域專案風險分析顧問'
def fake(prompt, timeout=30, keep_alive='10m'):
    state['prompts'].append(hashlib.sha256(prompt.encode('utf-8')).hexdigest())
    if USER_SUPPLIED in prompt:
        return '{}', {'status': 'success', 'elapsed_seconds': 0.01}
    if FREE_FORM in prompt:
        return state['draft'], {'status': 'success', 'elapsed_seconds': 0.01}
    return None, {'status': 'connection_error', 'detail': 'scripted fake: unknown prompt kind'}
chat.call_ollama = fake
llm_client.call_ollama = fake
rows = []
with TestClient(app) as client:
    tokens = json.loads(db.CREDENTIALS_PATH.read_text())
    headers = {'Authorization': 'Bearer ' + tokens['engineer']}
    for focus, sid, message, draft in questions:
        state['draft'] = draft
        state['prompts'] = []
        resp = client.post('/api/projects/demo-chamber/chat', headers=headers, json={
            'message': message, 'session_id': sid, 'use_local_llm': True, 'focus': focus})
        data = resp.json()
        conn = db.connect(db.DB_PATH)
        row = conn.execute('SELECT result_json FROM analyses WHERE id=?', (data.get('analysis_id'),)).fetchone()
        conn.close()
        rows.append({'http_status': resp.status_code, 'response': data,
                     'stored': json.loads(row[0]) if row else None, 'prompts': list(state['prompts'])})
Path(out_path).write_text(json.dumps(rows, ensure_ascii=False), encoding='utf-8')
'''

# Package 10 fix (review-b r2 B7): the scenario above replaces BOTH
# chat.call_ollama AND llm_client.call_ollama with a scripted fake, which
# is exactly why B7 (llm_client's own http_error diagnostic gaining two
# new keys under flag-off) went undetected -- these two scenarios instead
# point config.OLLAMA_URL at a REAL local HTTPServer and call the REAL,
# unmodified llm_client.call_ollama() directly (never replaced), the same
# technique tests/test_advice_verify_review_b_r2.py's own B7 test uses.
RUNNER2 = r'''
import json, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
tree, out_path, scenario = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, tree)
from app import config, llm_client

class Err500(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        self.send_response(500)
        self.send_header('Content-Length', '0')
        self.end_headers()

class Hang(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        time.sleep(5)

handler = Err500 if scenario == 'http_500' else Hang
srv = HTTPServer(('127.0.0.1', 0), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
config.OLLAMA_URL = f'http://127.0.0.1:{srv.server_port}'
text, diag = llm_client.call_ollama('x', timeout=(5 if scenario == 'http_500' else 0.2))
srv.shutdown()
srv.server_close()
json.dump({'text': text, 'diag': diag}, open(out_path, 'w', encoding='utf-8'))
'''


def run_tree_scenario(tree, work, scenario):
    out = work / f'{tree.name}.{scenario}.json'
    runner = work / f'runner2_{scenario}.py'
    runner.write_text(RUNNER2, encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'RS_ADVICE_VERIFY')}
    proc = subprocess.run([sys.executable, '-I', str(runner), str(tree), str(out), scenario],
                          cwd=str(tree), env=env, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError(f'runner2 ({scenario}) failed for {tree.name}:\n{proc.stderr[-3000:]}')
    return json.loads(out.read_text(encoding='utf-8'))


_IGNORED_KEYS = {'analysis_id', 'created_at', 'updated_at', 'timestamp', 'ts', 'generated_at', 'elapsed_seconds'}


def normalize(obj, parent=None):
    """Drops ids/timestamps only: any key in _IGNORED_KEYS, any key ending
    in '_at', and the 'id' key of the 'session' object."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in _IGNORED_KEYS or k.endswith('_at') or (parent == 'session' and k == 'id'):
                continue
            out[k] = normalize(v, k)
        return out
    if isinstance(obj, list):
        return [normalize(v, parent) for v in obj]
    return obj


def diff_paths(a, b, path=''):
    if type(a) is not type(b):
        return [f'{path or "<root>"}: type {type(a).__name__} != {type(b).__name__}']
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f'{path}.{k}: only in {"head" if k not in a else "base"}')
            else:
                out += diff_paths(a[k], b[k], f'{path}.{k}')
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [f'{path}: list length {len(a)} != {len(b)}']
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff_paths(x, y, f'{path}[{i}]')
        return out
    return [] if a == b else [f'{path}: {a!r} != {b!r}']


def export_tree(ref, dest):
    dest.mkdir(parents=True)
    archive = subprocess.run(['git', '-C', str(REPO_ROOT), 'archive', ref], check=True, capture_output=True).stdout
    subprocess.run(['tar', '-x', '-C', str(dest)], input=archive, check=True)
    return subprocess.run(['git', '-C', str(REPO_ROOT), 'rev-parse', ref], check=True,
                          capture_output=True, text=True).stdout.strip()


def run_tree(tree, work):
    out = work / f'{tree.name}.json'
    qpath = work / 'questions.json'
    qpath.write_text(json.dumps(QUESTIONS, ensure_ascii=False), encoding='utf-8')
    runner = work / 'runner.py'
    runner.write_text(RUNNER, encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'RS_ADVICE_VERIFY')}
    proc = subprocess.run([sys.executable, '-I', str(runner), str(tree), str(out), str(qpath)],
                          cwd=str(tree), env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f'runner failed for {tree.name}:\n{proc.stderr[-3000:]}')
    return json.loads(out.read_text(encoding='utf-8'))


def main():
    base_ref = sys.argv[1] if len(sys.argv) > 1 else 'ed74aad'
    head_ref = sys.argv[2] if len(sys.argv) > 2 else 'HEAD'
    work = Path(tempfile.mkdtemp(prefix='a3_flag_off_equiv_'))
    base_sha = export_tree(base_ref, work / 'base')
    head_sha = export_tree(head_ref, work / 'head')
    base_rows = run_tree(work / 'base', work)
    head_rows = run_tree(work / 'head', work)
    lines = [f'# Flag-off 等價證明（Assignment 3；head = {head_ref}）', '',
             f'- base：`{base_ref}` = `{base_sha}`（advice-verify 尚未接入 chat.py）',
             f'- head：`{head_ref}` = `{head_sha}`',
             '- 方法：兩個 ref 以 `git archive` 匯出到暫存目錄，各自在獨立 Python 程序中、RS_ADVICE_VERIFY 關閉、'
             '同一個腳本化假 call_ollama（chat.call_ollama 與 llm_client.call_ollama 皆替換）下，經 HTTP API 執行 chat_turn。'
             '另外兩個情境（模型回 500／逾時，見下方第二個表）改用真實本機 HTTPServer，'
             '直接呼叫未替換的 `llm_client.call_ollama()`（package 10，review-b r2 B7）。',
             '- 比對：HTTP 回應全文、資料庫 analyses.result_json 全文、送給模型的 prompt 序列（逐筆 SHA-256）；'
             '只忽略 analysis_id、session.id、時間戳類鍵（*_at 等）與 elapsed_seconds（真實計時，非決定性）。',
             f'- 題數：{len(QUESTIONS)}（其中 2 輪共用同一 session，測試跨輪狀態）；全部為通用合成題。', '',
             '| # | focus | session | HTTP | 模型呼叫數 base/head | reply_source | 差異數 |', '|---|---|---|---|---|---|---|']
    total = 0
    details = []
    for i, (q, a, b) in enumerate(zip(QUESTIONS, base_rows, head_rows), 1):
        d = diff_paths(normalize({'http_status': a['http_status'], 'response': a['response'], 'stored': a['stored'],
                                  'prompts': a['prompts']}),
                       normalize({'http_status': b['http_status'], 'response': b['response'], 'stored': b['stored'],
                                  'prompts': b['prompts']}))
        total += len(d)
        lines.append(f"| {i} | {q[0]} | {q[1]} | {a['http_status']}/{b['http_status']} | "
                     f"{len(a['prompts'])}/{len(b['prompts'])} | {b['response'].get('reply_source')} | {len(d)} |")
        details += [f'- 題 {i}：{x}' for x in d[:50]]
        if 'advice_verify' in b['response'] or (b['stored'] and 'advice_verify' in b['stored']):
            total += 1
            details.append(f'- 題 {i}：head 在 flag 關閉時出現 advice_verify 鍵')
    # Package 10 fix (review-b r2 B7, item 6): two extra scenarios that
    # call the REAL, unmodified llm_client.call_ollama() against a real
    # local HTTPServer (never a scripted fake) -- the only way to catch a
    # diagnostic-shape regression like B7, which the scripted-fake
    # scenario above cannot see by construction.
    lines += ['', '## llm_client.call_ollama() 原始診斷（未替換，真實本機伺服器）', '',
              '| 情境 | base/head text | 差異數 |', '|---|---|---|']
    for scenario, label in (('http_500', '模型回 500'), ('timeout', '逾時')):
        a2 = run_tree_scenario(work / 'base', work, scenario)
        b2 = run_tree_scenario(work / 'head', work, scenario)
        d2 = diff_paths(normalize(a2), normalize(b2))
        total += len(d2)
        lines.append(f"| {label} | {a2['text']!r}/{b2['text']!r} | {len(d2)} |")
        details += [f'- {label}：{x}' for x in d2[:50]]
    lines += ['', f'**結果：{"零差異" if total == 0 else f"有 {total} 項差異"}**', '']
    if details:
        lines += ['## 差異明細', ''] + details + ['']
    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines))
    return 0 if total == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
