"""M5 UNKNOWN-reason derivation without changing app/ (package 21; PREREG_AMENDMENT_1 ruling 4).

The app's turns[].advice_verify only stores PASS/VIOLATION/UNKNOWN COUNTS per
round. This tool recovers the reasons by deterministic replay:
  1. for every After result under <root>/<arm>/run<k>/, export the manifest's ref
     (git archive, same cache as run_a3.py) and re-run that case through the
     unmodified run_cases.py with every model call answered from the recorded
     turns[].llm_calls[] (_a3_replay_bootstrap.py) -- no model is contacted;
  2. record every verification's full UNKNOWN records;
  3. CONSISTENCY CHECK: per turn, the replayed verifications' verdict counts must
     equal the recorded advice_verify.per_round[].verdict_counts, in order and in
     number. Otherwise the whole (arm, run, case) is 'undeterminable' -- no guess.

Classification of one UNKNOWN record (rules, in this order):
  primary   = record['reason_code'] -- app/advice_verify._record() guarantees it
              is one of MISSING_DATA / OUT_OF_SCOPE / AMBIGUOUS for UNKNOWN; any
              other value is counted as 'INVALID_REASON_CODE' (never re-mapped).
  secondary = the tool state found in record['evidence'] (first rule that matches):
              'scale_anomaly'            an evidence dict with scale_anomaly true
              'binding:<status>'         a binding.verify_calculation evidence status
              'conditional_claim'        an evidence dict with value == 'conditional'
              'tool:<name>'              any other evidence dict carrying 'tool'
              'no_tool_evidence'         none of the above (e.g. empty evidence)
Which rounds: 'initial' = round 0 of every turn; 'final' = the round of each
turn's final_candidate (original -> 0, roundN -> N), same as a3_metrics M5.
Rows with no advice_verify (Before arm, or flag off) are 'not_applicable'.

Output: <root>/m5_reasons.json (read by a3_metrics.py --m5, default this path):
  {'rows': [{arm, run, case, status: ok|undeterminable|not_applicable, why,
             initial: {primary: {...}, secondary: {...}, by_verifier: {...}},
             final: {...}}], 'rules': ...}

usage:
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_m5_reasons.py --root <run_a3 out root> [--cases <dir>]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import a3_auto_checks as ac  # noqa: E402
import run_a3  # noqa: E402

REPLAY = TOOLS / '_a3_replay_bootstrap.py'
PRIMARY = ('MISSING_DATA', 'OUT_OF_SCOPE', 'AMBIGUOUS')


# --------------------------------------------------------------------------- classification
def secondary_of(evidence):
    evs = [e for e in (evidence or []) if isinstance(e, dict)]
    if any(e.get('scale_anomaly') for e in evs):
        return 'scale_anomaly'
    for e in evs:
        if e.get('tool') == 'binding.verify_calculation' and e.get('status'):
            return f"binding:{e['status']}"
    if any(e.get('value') == 'conditional' for e in evs):
        return 'conditional_claim'
    for e in evs:
        if e.get('tool'):
            return f"tool:{e['tool']}"
    return 'no_tool_evidence'


def classify(records):
    out = {'primary': {}, 'secondary': {}, 'by_verifier': {}}
    for r in records:
        p = r.get('reason_code') if r.get('reason_code') in PRIMARY else 'INVALID_REASON_CODE'
        s = secondary_of(r.get('evidence'))
        for key, val in (('primary', p), ('secondary', f'{p}/{s}'), ('by_verifier', f"{r.get('verifier')}/{p}")):
            out[key][val] = out[key].get(val, 0) + 1
    return out


def _final_index(av):
    fc = (av or {}).get('final_candidate') or 'original'
    return 0 if fc == 'original' else int(fc.replace('round', '') or 0)


def check_and_classify(result_rec, replay):
    """(status, why, {'initial': ..., 'final': ...}) from a recorded result and the replay output."""
    turns = [t for t in result_rec.get('turns') or [] if isinstance(t, dict)]
    avs = [t.get('advice_verify') for t in turns]
    if not any(avs):
        return 'not_applicable', 'no advice_verify (flag off / Before)', None
    if replay is None:
        return 'undeterminable', 'replay produced no output', None
    if replay.get('error'):
        return 'undeterminable', f"replay error: {replay['error']}", None
    if replay.get('exhausted'):
        return 'undeterminable', f"replay needed more model calls than recorded ({replay['exhausted']} extra)", None
    initial, final = [], []
    for ti, av in enumerate(avs, 1):
        rounds = (av or {}).get('per_round') or []
        got = [v for v in replay.get('verifications') or [] if v.get('turn') == ti]
        if [r.get('verdict_counts') and {k: int(r['verdict_counts'].get(k, 0)) for k in ('PASS', 'VIOLATION', 'UNKNOWN')}
                for r in rounds] != [v['counts'] for v in got]:
            return ('undeterminable',
                    f'turn {ti}: replayed verdict counts {[v["counts"] for v in got]} != recorded '
                    f'{[r.get("verdict_counts") for r in rounds]}', None)
        if got:
            initial += got[0]['records']
            idx = _final_index(av)
            final += got[min(idx, len(got) - 1)]['records']
    why = 'ok' if not replay.get('prompt_mismatch') else f"ok (counts match; {replay['prompt_mismatch']} prompt text differences)"
    return 'ok', why, {'initial': classify(initial), 'final': classify(final)}


# --------------------------------------------------------------------------- replay
def replay_one(app_root, case_id, case_path, result_path, timeout_s=600):
    with tempfile.TemporaryDirectory(prefix='a3-m5-') as tmp:
        cases, out = Path(tmp, 'cases'), Path(tmp, 'out')
        cases.mkdir()
        out.mkdir()
        (cases / Path(case_path).name).write_bytes(Path(case_path).read_bytes())
        rec_out = Path(tmp, 'records.json')
        env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}
        cmd = [sys.executable, str(REPLAY), str(run_a3.RUN_CASES), str(app_root), str(cases), str(out),
               case_id, str(Path(result_path).resolve()), str(rec_out)]
        try:
            subprocess.run(cmd, env=env, cwd=str(app_root), capture_output=True, text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return {'error': f'timeout after {timeout_s}s'}
        return json.loads(rec_out.read_text(encoding='utf-8')) if rec_out.exists() else None


def run(root, cases_arg=None, export_cache=None, replay=replay_one, log=print):
    root = Path(root).resolve()
    run_dirs = ac.scan_root(root)
    ids = ac.case_ids_in(run_dirs)
    case_map = dict(run_a3.collect_cases(cases_arg, ','.join(ids))) if ids else {}
    cache = export_cache or os.path.join(tempfile.gettempdir(), 'a3_runner_refs')
    rows = []
    for (arm, k), d in sorted(run_dirs.items()):
        manifest = json.loads((d / 'manifest.json').read_text(encoding='utf-8')) if (d / 'manifest.json').exists() else {}
        for cid in ids:
            f = d / f'{cid}.result.json'
            if not f.exists():
                continue
            rec = json.loads(f.read_text(encoding='utf-8'))
            row = {'arm': arm, 'run': k, 'case': cid}
            if not any(isinstance(t, dict) and t.get('advice_verify') for t in rec.get('turns') or []):
                row.update(status='not_applicable', why='no advice_verify (flag off / Before)')
            elif not manifest.get('ref') or cid not in case_map:
                row.update(status='undeterminable', why='manifest ref or case file missing')
            else:
                app_root = run_a3.export_ref(manifest['ref'], cache)
                status, why, cls = check_and_classify(rec, replay(app_root, cid, case_map[cid], f))
                row.update(status=status, why=why, ref=manifest['ref'])
                if cls:
                    row.update(cls)
            log(f"[{arm} run{k}] {cid}: {row['status']} -- {row['why']}")
            rows.append(row)
    doc = {'rows': rows, 'rules': __doc__.split('Classification of one UNKNOWN record')[1].split('Output:')[0].strip()}
    (root / 'm5_reasons.json').write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding='utf-8')
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description='A3 M5: derive UNKNOWN reasons by deterministic replay (no model calls).')
    ap.add_argument('--root', required=True)
    ap.add_argument('--cases')
    ap.add_argument('--export-cache')
    a = ap.parse_args(argv)
    doc = run(a.root, a.cases, a.export_cache)
    n = {s: sum(1 for r in doc['rows'] if r['status'] == s) for s in ('ok', 'undeterminable', 'not_applicable')}
    print(f"# m5_reasons.json：ok {n['ok']}、無法判定 {n['undeterminable']}、不適用 {n['not_applicable']}")
    return 1 if n['undeterminable'] else 0


if __name__ == '__main__':
    sys.exit(main())
