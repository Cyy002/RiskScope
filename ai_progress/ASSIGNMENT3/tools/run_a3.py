"""Assignment 3 experiment batch runner (package 4).

Wraps the existing, unmodified ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/
run_cases.py: for each (arm, run, case) it exports the arm's app version with
`git archive <ref>` into a temp directory, then runs ONE case per subprocess
(_a3_case_bootstrap.py -> run_cases.py --only <id> --app-root <export>) and
moves the finished result into

    <out>/<arm>/run<k>/<CASE_ID>.result.json

Each run directory gets a manifest.json (full ref hash, model, OLLAMA_URL,
flag, LLM on/off, start/end time of every execution, SHA-256 of every case
file, Python version, run_cases.py SHA-256, per-case status/error/elapsed).

Properties:
  - resume: a result that already exists and is complete (valid JSON, one
    entry per turn, no errored turn, written by this tool) is skipped;
  - isolation: one failing case is recorded (manifest + stderr log) and the
    batch continues;
  - serialized model use: cases run strictly one at a time; with --llm the
    whole batch also holds the same mkdir lock tools/ollama_queue.sh uses
    (/tmp/rs_ollama.lockdir), so no other queued model batch overlaps.

Environment failures (package 23): with --llm, the model server must be
reachable -- main() checks <OLLAMA_URL>/api/tags before starting and aborts
otherwise, and a case in which ANY model call returned diag status
'connection_error' (server unreachable) is recorded as failed
('environment failure'), its output kept as <ID>.env_failed.<time>.json instead
of <ID>.result.json, so a resume re-runs it. Model-side outcomes (HTTP 5xx,
timeouts, rejected replies) are experiment data and are NOT treated this way.

Arms: before = baseline app (default ref 822b9f9), RS_ADVICE_VERIFY always
off. after = --ref (required), RS_ADVICE_VERIFY from --flag (required).
`--arm both` runs before then after.

Cases: --cases accepts a directory or a comma-separated list of case files
(e.g. a directory the user decrypted themselves); --ids selects case ids and
resolves them in --cases if given, otherwise in BENCHMARK_CASES/dev and the
holdout directories. Case content is never printed by this tool -- only ids,
file names and hashes.

Examples:
  # dry-run estimate, regression set, both arms, 3 runs
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm both --ref d5e7d50 --flag on \
      --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 --runs 3 --out runs_a3/reg --llm --dry-run
  # real run (model), after arm only
  OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py \
      --arm after --ref d5e7d50 --flag on --ids BB01 --runs 1 --out runs_a3/try --llm
  # a user-supplied (e.g. decrypted) case directory
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm both --ref d5e7d50 --flag on \
      --cases /path/to/decrypted_dir --runs 3 --out runs_a3/blind --llm
  # estimate only, for N single-turn cases that are not available yet
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --estimate-cases 14 --runs 3 --arm both --llm --dry-run
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parents[2]
RUN_CASES = REPO_ROOT / 'ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/run_cases.py'
BOOTSTRAP = TOOLS_DIR / '_a3_case_bootstrap.py'
BENCH = REPO_ROOT / 'ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES'
DEFAULT_CASE_DIRS = [BENCH / 'dev', BENCH / 'holdout', BENCH / 'holdout_by_claudeA']
SMOKE_ROWS = REPO_ROOT / 'ai_progress/ASSIGNMENT3/day1/smoke_2c_raw/rows.json'
DEFAULT_BEFORE_REF = '822b9f9'
LOCK_DIR = Path('/tmp/rs_ollama.lockdir')
TOOL_MARK = 'run_a3'


# --------------------------------------------------------------------------- helpers
def now_iso():
    return dt.datetime.now().astimezone().isoformat(timespec='seconds')


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args, check=True):
    return subprocess.run(['git', '-C', str(REPO_ROOT), *args], check=check, capture_output=True, text=True)


def resolve_ref(ref):
    out = git('rev-parse', '--verify', f'{ref}^{{commit}}', check=False)
    if out.returncode != 0:
        raise SystemExit(f'無法解析 git ref：{ref}')
    return out.stdout.strip()


def export_ref(full_hash, cache_root):
    """git archive <hash> into <cache_root>/<hash>/ (reused if already complete)."""
    dest = Path(cache_root) / full_hash
    marker = dest / '.a3_export_complete'
    if marker.exists():
        return dest
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    archive = subprocess.run(['git', '-C', str(REPO_ROOT), 'archive', full_hash], check=True, capture_output=True).stdout
    subprocess.run(['tar', '-x', '-C', str(dest)], input=archive, check=True)
    marker.write_text(full_hash, encoding='utf-8')
    return dest


def load_case(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def case_turn_count(case):
    turns = case.get('turns')
    return len(turns) if turns else 1


def collect_cases(cases_arg, ids_arg):
    """Returns [(case_id, Path)] in a stable order. Never prints case content."""
    ids = [x.strip() for x in (ids_arg or '').split(',') if x.strip()]
    if cases_arg:
        p = Path(cases_arg)
        if p.is_dir():
            files = sorted(Path(f) for f in glob.glob(str(p / '*.json')))
        else:
            files = [Path(x.strip()) for x in cases_arg.split(',') if x.strip()]
        search = files
    else:
        if not ids:
            raise SystemExit('需要 --cases 或 --ids')
        search = sorted(Path(f) for d in DEFAULT_CASE_DIRS if d.is_dir() for f in glob.glob(str(d / '*.json')))
    by_id = {}
    for f in search:
        if not f.is_file():
            raise SystemExit(f'找不到案例檔：{f}')
        cid = load_case(f).get('id')
        if not cid:
            raise SystemExit(f'案例檔缺少 id：{f.name}')
        if cid in by_id and by_id[cid] != f:
            raise SystemExit(f'案例 id 重複：{cid}（{by_id[cid].name}、{f.name}）')
        by_id[cid] = f
    if ids:
        missing = [i for i in ids if i not in by_id]
        if missing:
            raise SystemExit(f'找不到案例 id：{",".join(missing)}')
        return [(i, by_id[i]) for i in ids]
    return sorted(by_id.items())


def model_unreachable(rec):
    """True if any recorded model call failed because the server could not be reached."""
    for t in rec.get('turns') or []:
        if not isinstance(t, dict):
            continue
        for c in t.get('llm_calls') or []:
            if ((c or {}).get('diag') or {}).get('status') == 'connection_error':
                return True
    return False


def ollama_reachable(url, timeout=5):
    import urllib.request
    try:
        with urllib.request.urlopen(url.rstrip('/') + '/api/tags', timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def result_is_complete(path, expected_turns, llm=False):
    try:
        rec = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    turns = rec.get('turns')
    return (isinstance(turns, list) and len(turns) == expected_turns
            and all(isinstance(t, dict) and 'error' not in t for t in turns)
            and rec.get('a3_runner', {}).get('tool') == TOOL_MARK
            and not (llm and model_unreachable(rec)))


# --------------------------------------------------------------------------- lock
class OllamaLock:
    """Same protocol as tools/ollama_queue.sh: atomic mkdir, owner file
    '<pid> <label> <time>', stale (dead pid) owner reclaimed, bounded wait."""

    def __init__(self, label, max_wait_s=10800, poll_s=15, lock_dir=LOCK_DIR):
        self.label, self.max_wait_s, self.poll_s, self.lock_dir = label, max_wait_s, poll_s, Path(lock_dir)
        self.held = False

    def __enter__(self):
        start = time.monotonic()
        while True:
            try:
                self.lock_dir.mkdir()
                break
            except FileExistsError:
                owner = (self.lock_dir / 'owner')
                pid = None
                try:
                    pid = int(owner.read_text().split()[0])
                except (OSError, ValueError, IndexError):
                    pass
                if pid is not None and not _pid_alive(pid):
                    shutil.rmtree(self.lock_dir, ignore_errors=True)
                    continue
                if time.monotonic() - start > self.max_wait_s:
                    raise SystemExit('等待模型鎖逾時：' + (owner.read_text() if owner.exists() else '?'))
                time.sleep(self.poll_s)
        (self.lock_dir / 'owner').write_text(f'{os.getpid()} {self.label} {time.strftime("%H:%M:%S")}')
        self.held = True
        return self

    def __exit__(self, *exc):
        if self.held:
            shutil.rmtree(self.lock_dir, ignore_errors=True)
            self.held = False


def _pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


# --------------------------------------------------------------------------- planning / estimate
def arms_for(arm):
    return ['before', 'after'] if arm == 'both' else [arm]


def plan(arms, runs, cases):
    """[(arm, run_k, case_id, path)] in execution order: arm -> run -> case."""
    return [(a, k, cid, p) for a in arms for k in range(1, runs + 1) for cid, p in cases]


def smoke_estimates(rows_path=SMOKE_ROWS):
    """Median seconds per single-turn case from SMOKE_2c: flag on = whole
    case wall time; flag off = the same cases minus advice-verify calls."""
    try:
        rows = json.loads(Path(rows_path).read_text(encoding='utf-8'))
        on = statistics.median(r['elapsed_s'] for r in rows)
        off = statistics.median(sum(c['wall_s'] for c in r['calls'] if c['kind'] not in ('advice_extract', 'advice_repair'))
                                for r in rows)
        return {'on': float(on), 'off': float(off), 'source': str(rows_path.relative_to(REPO_ROOT))}
    except (OSError, ValueError, KeyError, TypeError):
        return {'on': 123.0, 'off': 47.0, 'source': 'built-in fallback (SMOKE_2c medians)'}


def estimate_seconds(arm, flag, turns, llm, est):
    if not llm:
        return 2.0 * turns
    on = arm == 'after' and flag == 'on'
    return (est['on'] if on else est['off']) * turns


def fmt_hms(seconds):
    seconds = int(round(seconds))
    return f'{seconds // 3600}h{seconds % 3600 // 60:02d}m'


#: Upper bound per turn for a flag-on LLM case: the advice-verify pipeline
#: may use its whole wall-clock budget (config.ADVICE_BUDGET_SECONDS = 420
#: at package 2c) plus one in-flight call that started with >= 60 s left,
#: on top of the normal (flag-off) turn time.
UPPER_EXTRA_ON_S = 420


def upper_seconds(arm, flag, turns, llm, est):
    if not llm:
        return 2.0 * turns
    extra = UPPER_EXTRA_ON_S if (arm == 'after' and flag == 'on') else 0
    return (est['off'] + extra) * turns


def print_dry_run(items, turns_by_case, flag, llm, est, show_items=True):
    total = 0.0
    upper = 0.0
    per_arm = {}
    if show_items:
        print('arm\trun\tcase\tturns\test_s')
    for arm, k, cid, _p in items:
        turns = turns_by_case[cid]
        s = estimate_seconds(arm, flag, turns, llm, est)
        total += s
        upper += upper_seconds(arm, flag, turns, llm, est)
        per_arm.setdefault(arm, [0, 0.0])
        per_arm[arm][0] += 1
        per_arm[arm][1] += s
        if show_items:
            print(f'{arm}\trun{k}\t{cid}\t{turns}\t{s:.0f}')
    print(f'# 估算依據：{est["source"]}；flag on 每案中位 {est["on"]:.1f}s、flag off 每案中位 {est["off"]:.1f}s'
          + ('' if llm else '；未加 --llm（確定性路徑），每 turn 約 2s'))
    for arm, (n, s) in per_arm.items():
        print(f'# {arm}: {n} 次執行，約 {fmt_hms(s)}')
    print(f'# 合計：{len(items)} 次執行，約 {fmt_hms(total)}（{total:.0f}s）')
    if llm:
        print(f'# 上限估計（flag on 每 turn = flag off 中位 + 預算 {UPPER_EXTRA_ON_S}s）：約 {fmt_hms(upper)}（{upper:.0f}s）')
    return total


# --------------------------------------------------------------------------- execution
def default_execute_case(*, app_root, case_id, case_path, flag, llm, timeout_s, work_dir):
    """Runs one case in a fresh subprocess. Returns (result_path_or_None, stderr_tail, returncode, elapsed)."""
    stage_cases = Path(work_dir) / 'cases'
    stage_out = Path(work_dir) / 'out'
    stage_cases.mkdir(parents=True, exist_ok=True)
    stage_out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(case_path, stage_cases / Path(case_path).name)
    env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH',)}
    env['RS_ADVICE_VERIFY'] = '1' if flag == 'on' else '0'
    cmd = [sys.executable, str(BOOTSTRAP), str(RUN_CASES), str(app_root), str(stage_cases), str(stage_out),
           case_id, '1' if llm else '0']
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=env, cwd=str(app_root), capture_output=True, text=True, timeout=timeout_s)
        rc, err = proc.returncode, (proc.stderr or '')[-4000:]
    except subprocess.TimeoutExpired as exc:
        rc, err = 124, f'timeout after {timeout_s}s\n' + ((exc.stderr or b'').decode('utf-8', 'replace')[-3000:]
                                                         if isinstance(exc.stderr, bytes) else str(exc.stderr or ''))
    elapsed = round(time.monotonic() - t0, 2)
    result = stage_out / f'{case_id}.result.json'
    return (result if result.exists() else None), err, rc, elapsed


def load_manifest(path):
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    return None


def write_json_atomic(path, obj):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding='utf-8')
    os.replace(tmp, path)


def run_arm(*, arm, ref_hash, flag, llm, runs, cases, out, app_root, model, ollama_url, timeout_s,
            execute_case=default_execute_case, log=print):
    """Runs every (run, case) of one arm. Returns {'ran','skipped','failed'} counts."""
    counts = {'ran': 0, 'skipped': 0, 'failed': 0}
    run_cases_sha = sha256_file(RUN_CASES) if RUN_CASES.exists() else None
    for k in range(1, runs + 1):
        run_dir = Path(out) / arm / f'run{k}'
        run_dir.mkdir(parents=True, exist_ok=True)
        mpath = run_dir / 'manifest.json'
        identity = {'arm': arm, 'ref': ref_hash, 'flag': flag, 'llm': llm, 'model': model if llm else None,
                    'ollama_url': ollama_url if llm else ''}
        manifest = load_manifest(mpath)
        if manifest is None:
            manifest = {**identity, 'tool': TOOL_MARK, 'run': k, 'python': platform.python_version(),
                        'python_executable': sys.executable, 'run_cases_py_sha256': run_cases_sha,
                        'executions': [], 'cases': {}}
        else:
            mismatch = {key: (manifest.get(key), val) for key, val in identity.items() if manifest.get(key) != val}
            if mismatch:
                raise SystemExit(f'{mpath} 已存在且設定不同，拒絕混用：{mismatch}')
        execution = {'start': now_iso(), 'end': None, 'python': platform.python_version(),
                     'ran': [], 'skipped': [], 'failed': []}
        manifest['executions'].append(execution)
        write_json_atomic(mpath, manifest)
        for cid, cpath in cases:
            case = load_case(cpath)
            turns = case_turn_count(case)
            final = run_dir / f'{cid}.result.json'
            entry = manifest['cases'].setdefault(cid, {})
            entry.update({'file': Path(cpath).name, 'sha256': sha256_file(cpath), 'turns': turns})
            if result_is_complete(final, turns, llm):
                execution['skipped'].append(cid)
                counts['skipped'] += 1
                log(f'[{arm} run{k}] {cid}: 已完成，跳過')
                continue
            with tempfile.TemporaryDirectory(prefix='a3-case-') as work:
                result, err, rc, elapsed = execute_case(app_root=app_root, case_id=cid, case_path=cpath, flag=flag,
                                                        llm=llm, timeout_s=timeout_s, work_dir=work)
                status, error = 'ok', None
                if result is None:
                    status, error = 'failed', f'no result (rc={rc})'
                else:
                    rec = json.loads(Path(result).read_text(encoding='utf-8'))
                    rec['a3_runner'] = {'tool': TOOL_MARK, 'arm': arm, 'run': k, 'ref': ref_hash, 'flag': flag,
                                        'llm': llm, 'case_sha256': entry['sha256'], 'finished': now_iso(),
                                        'subprocess_rc': rc, 'elapsed_s': elapsed}
                    turn_errors = [t.get('error') for t in rec.get('turns', []) if isinstance(t, dict) and 'error' in t]
                    if turn_errors or len(rec.get('turns') or []) != turns:
                        status, error = 'failed', '; '.join(turn_errors) or f'turn count {len(rec.get("turns") or [])} != {turns}'
                    if llm and model_unreachable(rec):
                        status, error = 'failed', 'environment failure: model server unreachable (connection_error)'
                        write_json_atomic(run_dir / f'{cid}.env_failed.{time.strftime("%Y%m%dT%H%M%S")}.json', rec)
                    else:
                        write_json_atomic(final, rec)
                if rc != 0 and status == 'ok':
                    status, error = 'failed', f'subprocess rc={rc}'
                if status == 'failed':
                    (run_dir / f'{cid}.error.log').write_text(f'{error}\n\n{err}', encoding='utf-8')
                    execution['failed'].append(cid)
                    counts['failed'] += 1
                else:
                    execution['ran'].append(cid)
                    counts['ran'] += 1
                entry.update({'status': status, 'error': error, 'elapsed_s': elapsed, 'finished': now_iso()})
                log(f'[{arm} run{k}] {cid}: {status} ({elapsed}s){" -- " + error if error else ""}')
            write_json_atomic(mpath, manifest)
        execution['end'] = now_iso()
        write_json_atomic(mpath, manifest)
    return counts


# --------------------------------------------------------------------------- CLI
def build_parser():
    ap = argparse.ArgumentParser(description='Assignment 3 experiment batch runner (wraps run_cases.py).')
    ap.add_argument('--arm', choices=('before', 'after', 'both'), required=True)
    ap.add_argument('--ref', help='after arm 的 git commit（after/both 必填）')
    ap.add_argument('--before-ref', default=DEFAULT_BEFORE_REF, help=f'before arm 的 git commit（預設 {DEFAULT_BEFORE_REF}）')
    ap.add_argument('--flag', choices=('on', 'off'), help='after arm 的 RS_ADVICE_VERIFY（after/both 必填；before 一律 off）')
    ap.add_argument('--cases', help='案例目錄，或以逗號分隔的案例檔清單（例如使用者解密後的目錄）')
    ap.add_argument('--ids', help='案例 id（逗號分隔）；未給 --cases 時在 BENCHMARK_CASES/dev 與 holdout* 中尋找')
    ap.add_argument('--runs', type=int, default=3)
    ap.add_argument('--out', help='輸出根目錄')
    ap.add_argument('--llm', action='store_true', help='使用真模型（需 OLLAMA_URL/OLLAMA_MODEL）')
    ap.add_argument('--dry-run', action='store_true', help='只列出 (arm, run, case) 與估算時間，不執行')
    ap.add_argument('--estimate-cases', type=int, help='（僅 --dry-run）以 N 個單輪案例估算，不讀任何案例檔')
    ap.add_argument('--case-timeout', type=int, default=3600, help='單一案例子程序逾時秒數')
    ap.add_argument('--export-cache', default=os.path.join(tempfile.gettempdir(), 'a3_runner_refs'))
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    arms = arms_for(a.arm)
    if 'after' in arms and not a.flag:
        raise SystemExit('after arm 需要 --flag')
    if 'after' in arms and not a.ref and not a.estimate_cases:
        raise SystemExit('after arm 需要 --ref')
    if a.runs < 1:
        raise SystemExit('--runs 必須 >= 1')
    flag = a.flag or 'off'
    est = smoke_estimates()
    if a.estimate_cases:
        if not a.dry_run:
            raise SystemExit('--estimate-cases 只能與 --dry-run 一起使用')
        fake = [(f'CASE{i:02d}', None) for i in range(1, a.estimate_cases + 1)]
        items = plan(arms, a.runs, fake)
        print_dry_run(items, {cid: 1 for cid, _ in fake}, flag, a.llm, est, show_items=False)
        return 0
    cases = collect_cases(a.cases, a.ids)
    turns_by_case = {cid: case_turn_count(load_case(p)) for cid, p in cases}
    items = plan(arms, a.runs, cases)
    if a.dry_run:
        print_dry_run(items, turns_by_case, flag, a.llm, est)
        return 0
    if not a.out:
        raise SystemExit('需要 --out')
    if a.llm and not os.environ.get('OLLAMA_URL'):
        raise SystemExit('--llm 需要設定 OLLAMA_URL')
    if a.llm and not ollama_reachable(os.environ['OLLAMA_URL']):
        raise SystemExit(f"模型伺服器無法連線：{os.environ['OLLAMA_URL']}/api/tags；不啟動批次（環境問題）")
    model = os.environ.get('OLLAMA_MODEL', 'qwen3:8b')
    ollama_url = os.environ.get('OLLAMA_URL', '')
    refs = {'before': resolve_ref(a.before_ref)}
    if 'after' in arms:
        refs['after'] = resolve_ref(a.ref)
    totals = {'ran': 0, 'skipped': 0, 'failed': 0}

    def run_all():
        for arm in arms:
            app_root = export_ref(refs[arm], a.export_cache)
            arm_flag = 'off' if arm == 'before' else flag
            print(f'== {arm}: ref {refs[arm]} flag {arm_flag} llm {a.llm} app_root {app_root}', flush=True)
            c = run_arm(arm=arm, ref_hash=refs[arm], flag=arm_flag, llm=a.llm, runs=a.runs, cases=cases, out=a.out,
                        app_root=app_root, model=model, ollama_url=ollama_url, timeout_s=a.case_timeout,
                        log=lambda m: print(m, flush=True))
            for key in totals:
                totals[key] += c[key]

    if a.llm:
        with OllamaLock('run_a3'):
            run_all()
    else:
        run_all()
    print(f'# 完成：執行 {totals["ran"]}、跳過 {totals["skipped"]}、失敗 {totals["failed"]}', flush=True)
    return 1 if totals['failed'] else 0


if __name__ == '__main__':
    sys.exit(main())
