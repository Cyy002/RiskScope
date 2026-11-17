"""Per-case bootstrap used by run_a3.py (one subprocess per case).

Runs the UNMODIFIED ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/run_cases.py
via runpy, after wrapping app.chat.chat_turn so that each turn's
`advice_verify` dict (present only when RS_ADVICE_VERIFY is on and the app
version has it) is captured. run_cases.py itself does not copy that key into
its result.json, so this bootstrap adds it afterwards as
turns[i]['advice_verify'] (None when the app returned no such key).

Environment handling mirrors run_cases.py exactly (it sets these before
importing app; because this bootstrap imports app first, it must set them
first too): AGENT_DB_PATH / AGENT_CREDENTIALS_PATH -> throwaway temp files,
and OLLAMA_URL='' when --llm is not given.

usage (internal): python _a3_case_bootstrap.py <run_cases.py> <app_root> <cases_dir> <out_dir> <case_id> <llm 0|1>
"""
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path


def main(argv):
    run_cases, app_root, cases_dir, out_dir, case_id, llm = argv[1:7]
    llm = llm == '1'
    tmp = tempfile.mkdtemp(prefix='a3-boot-')
    os.environ['AGENT_DB_PATH'] = os.path.join(tmp, 'boot.sqlite3')
    os.environ['AGENT_CREDENTIALS_PATH'] = os.path.join(tmp, 'boot.json')
    if not llm:
        os.environ['OLLAMA_URL'] = ''
    sys.path.insert(0, app_root)
    sys.dont_write_bytecode = True
    from app import chat as chat_mod  # noqa: E402  (after env setup, same as run_cases.py)

    captured = []
    real_chat_turn = chat_mod.chat_turn

    def capturing_chat_turn(*args, **kwargs):
        result = real_chat_turn(*args, **kwargs)
        captured.append(result.get('advice_verify') if isinstance(result, dict) else None)
        return result
    chat_mod.chat_turn = capturing_chat_turn

    sys.argv = [run_cases, '--cases', cases_dir, '--out', out_dir, '--app-root', app_root, '--only', case_id]
    if llm:
        sys.argv.append('--llm')
    runpy.run_path(run_cases, run_name='__main__')

    result_path = Path(out_dir) / f'{case_id}.result.json'
    if result_path.exists():
        rec = json.loads(result_path.read_text(encoding='utf-8'))
        ok_turns = [t for t in rec.get('turns', []) if 'error' not in t]
        # chat_turn is called once per turn; an errored turn raised before returning, so
        # captured[] lines up with the non-error turns in order.
        for turn, av in zip(ok_turns, captured):
            turn['advice_verify'] = av
        for turn in rec.get('turns', []):
            turn.setdefault('advice_verify', None)
        rec['a3_bootstrap'] = {'advice_verify_captured_turns': len(captured)}
        result_path.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
