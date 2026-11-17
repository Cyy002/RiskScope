"""Subprocess worker for recall_smoke.py: runs ONE pre-written draft through
chat._run_advice_verify_pipeline() of the app version at <app_root>, with
the real local model for extraction / repair, and records everything.

usage (internal): python _recall_worker.py <app_root> <case.json> <out_dir>
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path


def main(app_root, case_path, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='a3-recall-')
    os.environ['AGENT_DB_PATH'] = os.path.join(tmp, 'x.sqlite3')
    os.environ['AGENT_CREDENTIALS_PATH'] = os.path.join(tmp, 'x.json')
    os.environ.setdefault('OLLAMA_URL', 'http://127.0.0.1:11434')
    os.environ.setdefault('OLLAMA_MODEL', 'qwen3:8b')
    sys.path.insert(0, app_root)
    sys.dont_write_bytecode = True
    from app import advice_verify, chat  # noqa: E402

    case = json.loads(Path(case_path).read_text(encoding='utf-8'))
    docs = [{'id': d['id'], 'title': d.get('title', ''), 'excerpt': d['body'], 'body': d['body']}
            for d in case.get('documents', [])]

    verify_records = []
    real_verify = advice_verify.verify_advice

    def recording_verify(*a, **k):
        res = real_verify(*a, **k)
        verify_records.append(res)
        return res
    advice_verify.verify_advice = recording_verify

    calls = []
    real_call = chat.call_ollama

    def recording_call(prompt, *a, **k):
        kind = ('repair' if '你之前針對同一個問題寫過一份回覆' in prompt
                else 'extract' if '你是一個資訊抽取器' in prompt else 'other')
        t0 = time.monotonic()
        text, diag = real_call(prompt, *a, **k)
        rec = {'kind': kind, 'wall_s': round(time.monotonic() - t0, 2), 'status': (diag or {}).get('status'),
               'out_chars': len(text or '')}
        n = sum(1 for c in calls if c['kind'] == kind) + 1
        fname = f'{kind}{n}.txt'
        (out / fname).write_text(text if text is not None else f'<None: {diag}>', encoding='utf-8')
        rec['raw_file'] = fname
        calls.append(rec)
        return text, diag
    chat.call_ollama = recording_call

    t0 = time.monotonic()
    error = None
    try:
        outcome = chat._run_advice_verify_pipeline(case['question'], docs, case['draft'])
    except Exception as exc:  # noqa: BLE001 -- recorded, not hidden
        outcome, error = None, f'{type(exc).__name__}: {exc}'
    wall = round(time.monotonic() - t0, 2)
    if outcome is not None:
        outcome = {k: (sorted(map(str, v)) if isinstance(v, set) else v) for k, v in outcome.items()}
    result = {'case': case['id'], 'wall_s': wall, 'error': error, 'outcome': outcome, 'calls': calls,
              'verify_records': [{'valid_extraction': r.get('valid_extraction'),
                                  'dropped_items': r.get('dropped_items'),
                                  'results': r.get('results')} for r in verify_records]}
    (out / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:4]))
