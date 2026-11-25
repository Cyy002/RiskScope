"""Replay bootstrap for a3_m5_reasons.py (package 21; PREREG_AMENDMENT_1 ruling 4).

Re-executes ONE recorded run_a3 case through the UNMODIFIED run_cases.py and the
SAME app version (git archive of the ref in the run's manifest), but every model
call is answered from the recorded result.json (turns[].llm_calls[] in order) --
no model is contacted. app.advice_verify's verify entry points are wrapped so the
FULL verdict records (verifier, verdict, reason_code, evidence) of every
verification are written to <records_out>. V1-V5 are deterministic, so the same
model responses reproduce the same verdicts; a3_m5_reasons.py checks this against
the recorded per_round verdict counts.

usage (internal): python _a3_replay_bootstrap.py <run_cases.py> <app_root> <cases_dir> <out_dir> <case_id>
                  <recorded_result.json> <records_out.json>
"""
import hashlib
import json
import os
import runpy
import sys
import tempfile


def main(argv):
    run_cases, app_root, cases_dir, out_dir, case_id, recorded_path, records_out = argv[1:8]
    tmp = tempfile.mkdtemp(prefix='a3-replay-')
    os.environ['AGENT_DB_PATH'] = os.path.join(tmp, 'replay.sqlite3')
    os.environ['AGENT_CREDENTIALS_PATH'] = os.path.join(tmp, 'replay.json')
    os.environ['OLLAMA_URL'] = 'http://replay.invalid:9'     # never contacted: every call is served below
    os.environ['RS_ADVICE_VERIFY'] = '1'
    sys.path.insert(0, app_root)
    sys.dont_write_bytecode = True
    from app import advice_verify, chat, llm_client  # noqa: E402

    rec = json.load(open(recorded_path, encoding='utf-8'))
    queue = [c for t in rec.get('turns') or [] if isinstance(t, dict) for c in (t.get('llm_calls') or [])]
    state = {'served': 0, 'prompt_mismatch': 0, 'exhausted': 0, 'depth': 0, 'turn': 0}
    verifications = []

    def replay_call(prompt, *a, **k):
        i = state['served']
        state['served'] += 1
        if i >= len(queue):
            state['exhausted'] += 1
            return None, {'status': 'replay_exhausted'}
        c = queue[i]
        if hashlib.sha256((c.get('prompt') or '').encode()).digest() != hashlib.sha256((prompt or '').encode()).digest():
            state['prompt_mismatch'] += 1
        return c.get('response'), dict(c.get('diag') or {'status': 'success'})

    for mod in (chat, llm_client):
        mod.call_ollama = replay_call

    def wrap(fn):
        def inner(*a, **k):
            state['depth'] += 1
            try:
                out = fn(*a, **k)
            finally:
                state['depth'] -= 1
            if state['depth'] == 0:
                verified = out[0] if isinstance(out, tuple) else out
                res = (verified or {}).get('results') or []
                verifications.append({
                    'turn': state['turn'],
                    'counts': {v: sum(1 for r in res if r.get('verdict') == v) for v in ('PASS', 'VIOLATION', 'UNKNOWN')},
                    'records': [{'verifier': r.get('verifier'), 'verdict': r.get('verdict'),
                                 'reason_code': r.get('reason_code'), 'evidence': r.get('evidence')}
                                for r in res if r.get('verdict') == 'UNKNOWN']})
            return out
        return inner
    for name in ('verify_advice', 'verify_advice_with_followups'):
        if hasattr(advice_verify, name):
            setattr(advice_verify, name, wrap(getattr(advice_verify, name)))

    real_turn = chat.chat_turn

    def counting_turn(*a, **k):
        state['turn'] += 1
        return real_turn(*a, **k)
    chat.chat_turn = counting_turn

    sys.argv = [run_cases, '--cases', cases_dir, '--out', out_dir, '--app-root', app_root, '--only', case_id, '--llm']
    err = None
    try:
        runpy.run_path(run_cases, run_name='__main__')
    except SystemExit:
        pass
    except Exception as exc:  # recorded, not raised: the caller reports the case as undeterminable
        err = f'{type(exc).__name__}: {exc}'
    json.dump({'verifications': verifications, 'calls_recorded': len(queue), 'calls_served': state['served'],
               'prompt_mismatch': state['prompt_mismatch'], 'exhausted': state['exhausted'], 'error': err},
              open(records_out, 'w', encoding='utf-8'), ensure_ascii=False)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
