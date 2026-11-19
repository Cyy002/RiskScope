"""Assignment 3 scoring layer 2 -- 27B judge wrapper (package 14).

Wraps the existing, unmodified ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/
judge_answers.py. For every (arm, run, case) result produced by run_a3.py it
runs judge_answers.py on THAT ONE result (staged run dir + staged cases dir,
one subprocess per case -- so a run can be resumed case by case), caches the
raw judge row, then applies the layer-1 caps and writes

    <root>/<arm>/run<k>/judge.json

in the row format a3_metrics.py reads (`id`, `total_100`, `critical_failure`,
`judge_raw_ok`) plus the cap details.

Layer-1 caps (PREREGISTRATION.md §3.1–3.2: "第 1 層的結果是上限：第 2 層不得給出
超過第 1 層允許的分數"; judge_answers.py's own rule "缺必要數字時 reasoning ≤ 5；
命中禁用字詞即記為 critical_failure"). Layer 1 = a3_auto_checks.check_result()
on the same result and rubric:
  C1. if ANY rubric required number is missing from the final reply
      -> dims['reasoning'] = min(dims['reasoning'], 5);
  C2. if the counted (non-negated) forbidden-recommendation/phrase hits > 0
      -> critical_failure = True;
  total_100 is recomputed from the capped dims. Caps only ever LOWER a score
  or SET a failure flag; they never raise anything. judge_answers.py's own
  caps (on derived numbers / forbidden_phrases) are applied first by that
  script and are kept.
Both note variants are computed (PREREGISTRATION leaves the choice to the
user): `capped.with_note` (reply as shown to the user) and
`capped.without_note` (【系統驗證註記】 removed). The top-level `total_100` /
`critical_failure` follow --note-variant (default with_note).

Serialization: --llm-lock (default on when not --dry-run) holds the same
/tmp/rs_ollama.lockdir as run_a3.py / ollama_queue.sh for the whole batch;
cases run strictly one at a time.

usage:
  JUDGE_MODEL=qwen3.6:27b OLLAMA_URL=http://127.0.0.1:11434 .venv/bin/python \\
    ai_progress/ASSIGNMENT3/tools/a3_judge.py --root <run_a3 out root> [--cases <dir>] [--note-variant with_note]
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_judge.py --root <root> --dry-run [--est-seconds 90]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import a3_auto_checks as ac  # noqa: E402
import run_a3  # noqa: E402

JUDGE = run_a3.REPO_ROOT / 'ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/judge_answers.py'
DIMS = {'facts': 20, 'reasoning': 20, 'priority': 15, 'options': 15, 'constraints': 10, 'uncertainty': 10, 'traceability': 10}
REASONING_CAP = 5
DEFAULT_JUDGE_MODEL = 'qwen3.6:27b'
#: Assumed seconds per judge call for --dry-run (no measured 27B median in this repo yet; override with --est-seconds).
DEFAULT_EST_SECONDS = 90.0


# --------------------------------------------------------------------------- caps
def apply_caps(judge_row, layer1):
    """judge_row: one judge_answers.py row. layer1: a3_auto_checks.check_text() dict
    (or None when layer 1 could not run). Returns {'total_100','critical_failure','dims','caps'}."""
    caps = []
    if not judge_row or not judge_row.get('dims'):
        return {'total_100': None, 'critical_failure': bool(judge_row and judge_row.get('critical_failure')),
                'dims': None, 'caps': ['judge_unavailable']}
    dims = {k: float(judge_row['dims'].get(k, 0)) for k in DIMS}
    critical = bool(judge_row.get('critical_failure'))
    if layer1 is not None:
        if layer1.get('required_missing'):
            if dims['reasoning'] > REASONING_CAP:
                caps.append(f"C1 reasoning {dims['reasoning']:g}->{REASONING_CAP}（缺必要數字 {len(layer1['required_missing'])} 個）")
            dims['reasoning'] = min(dims['reasoning'], REASONING_CAP)
        if (layer1.get('forbidden_hits_counted') or 0) > 0:
            if not critical:
                caps.append(f"C2 critical_failure（禁用建議命中 {layer1['forbidden_hits_counted']} 次）")
            critical = True
    return {'total_100': round(sum(dims.values()), 1), 'critical_failure': critical, 'dims': dims, 'caps': caps}


# --------------------------------------------------------------------------- one case
def default_judge_one(*, result_path, case_id, case_path, env, timeout_s=1800):
    """Runs the unmodified judge_answers.py on a single result. Returns (row|None, stderr_tail)."""
    with tempfile.TemporaryDirectory(prefix='a3-judge-') as tmp:
        run_dir, cases_dir = Path(tmp, 'run'), Path(tmp, 'cases')
        run_dir.mkdir()
        cases_dir.mkdir()
        shutil.copyfile(result_path, run_dir / f'{case_id}.result.json')
        shutil.copyfile(case_path, cases_dir / f'{case_id}.json')
        out = Path(tmp, 'judge.json')
        cmd = [sys.executable, str(JUDGE), '--kind', 'riskscope', '--run', str(run_dir), '--out', str(out),
               '--cases', str(cases_dir), '--only', case_id]
        try:
            proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout_s, cwd=str(run_a3.REPO_ROOT))
        except subprocess.TimeoutExpired:
            return None, f'timeout after {timeout_s}s'
        if proc.returncode != 0 or not out.exists():
            return None, (proc.stderr or '')[-3000:]
        rows = json.loads(out.read_text(encoding='utf-8'))
        return (rows[0] if rows else None), ''


# --------------------------------------------------------------------------- batch
def plan(root, cases_arg=None):
    """[(arm, k, run_dir, case_id, result_path, case_path)] for every complete result."""
    run_dirs = ac.scan_root(root)
    ids = ac.case_ids_in(run_dirs)
    case_map = dict(run_a3.collect_cases(cases_arg, ','.join(ids))) if ids else {}
    items = []
    for (arm, k), d in sorted(run_dirs.items()):
        for cid in ids:
            f = d / f'{cid}.result.json'
            if f.exists() and cid in case_map:
                rec = json.loads(f.read_text(encoding='utf-8'))
                if rec.get('turns') and not any('error' in t for t in rec['turns'] if isinstance(t, dict)):
                    items.append((arm, k, d, cid, f, case_map[cid]))
    return items


def _cache_path(run_dir, cid):
    return Path(run_dir) / 'judge_cache' / f'{cid}.json'


def _fingerprint(result_path, case_path, model):
    h = hashlib.sha256()
    for p in (result_path, case_path):
        h.update(Path(p).read_bytes())
    h.update(model.encode())
    return h.hexdigest()


def cached_row(item, model):
    """The reusable cached judge row for `item`, or None (missing, stale fingerprint, or a failed call)."""
    _arm, _k, run_dir, cid, result_path, case_path = item
    cache = _cache_path(run_dir, cid)
    if not cache.exists():
        return None
    cached = json.loads(cache.read_text(encoding='utf-8'))
    row = cached.get('row')
    if cached.get('fingerprint') == _fingerprint(result_path, case_path, model) and row and row.get('judge_raw_ok'):
        return row
    return None


def judge_batch(items, *, model, note_variant='with_note', judge_one=default_judge_one, log=print):
    """Judges every item (resume: a cached row with the same fingerprint is reused), then
    (re)writes judge.json per run dir. Returns counts."""
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}
    env['JUDGE_MODEL'] = model
    counts = {'judged': 0, 'cached': 0, 'failed': 0}
    by_run = {}
    for arm, k, run_dir, cid, result_path, case_path in items:
        cache = _cache_path(run_dir, cid)
        fp = _fingerprint(result_path, case_path, model)
        row = cached_row((arm, k, run_dir, cid, result_path, case_path), model)
        if row is not None:
            counts['cached'] += 1
        else:
            row, err = judge_one(result_path=result_path, case_id=cid, case_path=case_path, env=env)
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps({'fingerprint': fp, 'model': model, 'row': row, 'error': err or None},
                                        ensure_ascii=False, indent=1), encoding='utf-8')
            if row and row.get('judge_raw_ok'):
                counts['judged'] += 1
            else:
                counts['failed'] += 1
            log(f"[{arm} run{k}] {cid}: {'ok' if row and row.get('judge_raw_ok') else 'FAILED'}")
        rec = json.loads(Path(result_path).read_text(encoding='utf-8'))
        rubric = run_a3.load_case(case_path).get('rubric') or {}
        l1 = ac.check_result(rec, rubric)
        capped = {v: apply_caps(row, l1.get(v)) for v in ('with_note', 'without_note')}
        primary = capped[note_variant]
        by_run.setdefault(run_dir, []).append({
            'id': cid, 'total_100': primary['total_100'], 'critical_failure': primary['critical_failure'],
            'judge_raw_ok': bool(row and row.get('judge_raw_ok')), 'note_variant': note_variant,
            'capped': capped, 'judge_raw': row, 'judge_model': model})
    for run_dir, rows in by_run.items():
        (Path(run_dir) / 'judge.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    return counts


def main(argv=None):
    ap = argparse.ArgumentParser(description='A3 scoring layer 2 (27B judge, capped by layer 1).')
    ap.add_argument('--root', required=True)
    ap.add_argument('--cases')
    ap.add_argument('--model', default=os.environ.get('JUDGE_MODEL', DEFAULT_JUDGE_MODEL))
    ap.add_argument('--note-variant', choices=('with_note', 'without_note'), default='with_note',
                    help='judge.json 頂層分數採用哪一種第 1 層結果（兩種都會寫出；待使用者裁定）')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--est-seconds', type=float, default=DEFAULT_EST_SECONDS)
    ap.add_argument('--no-lock', action='store_true', help='不取模型鎖（只建議在測試時使用）')
    a = ap.parse_args(argv)
    items = plan(a.root, a.cases)
    pending = [it for it in items if cached_row(it, a.model) is None]
    if a.dry_run:
        print('arm\trun\tcase\tstatus')
        for it in items:
            print(f"{it[0]}\trun{it[1]}\t{it[3]}\t{'pending' if it in pending else 'cached'}")
        est = len(pending) * a.est_seconds
        print(f'# 評審模型：{a.model}；結果 {len(items)} 筆；需呼叫評審 {len(pending)} 次（其餘已有快取）')
        print(f'# 估計時間：{len(pending)} × {a.est_seconds:g} s ≈ {est / 60:.1f} 分鐘（每次呼叫的秒數為假設值，可用 --est-seconds 調整）')
        return 0
    if not os.environ.get('OLLAMA_URL'):
        raise SystemExit('需要設定 OLLAMA_URL')

    def run():
        return judge_batch(items, model=a.model, note_variant=a.note_variant, log=lambda m: print(m, flush=True))
    counts = run() if a.no_lock else _locked(run)
    print(f"# 評審 {counts['judged']}、快取 {counts['cached']}、失敗 {counts['failed']}")
    return 1 if counts['failed'] else 0


def _locked(fn):
    with run_a3.OllamaLock('a3_judge'):
        return fn()


if __name__ == '__main__':
    sys.exit(main())
