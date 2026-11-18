"""Assignment 3 package 8 -- recall (true-positive detection) smoke test.

Question: after the false-positive fixes, does the advice-verify pipeline
still CATCH real errors? Draft generation is skipped: each case's
pre-written draft (recall_cases.json -- 5 planted-error cases + 3 controls,
generic synthetic content written for this tool only) is fed straight into
chat._run_advice_verify_pipeline(question, documents, draft) of the app
version exported with `git archive <ref>`; extraction and repair use the
real local model (qwen3:8b).

Per (ref, case, run) it records: whether the initial extraction was valid,
each verifier's verdicts on round 0, whether repair ran, final status,
whether the corrected final text (note removed) contains the recomputed
correct value, the note, wall time and model calls -- and classifies every
miss (extraction invalid / expected verifier produced no record / draft-
quote gate / UNKNOWN(reason) / PASS).

Outputs: ai_progress/ASSIGNMENT3/day1/recall_raw/<tag>/<case>_r<k>/ (raw
model outputs + result.json) and day1/RECALL_SMOKE.md (all tags found).
Records only; asserts nothing; never edits app code.

usage:
  OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b .venv/bin/python \\
    ai_progress/ASSIGNMENT3/tools/recall_smoke.py --ref 795aa5b --runs 2
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/recall_smoke.py --report-only
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import a3_auto_checks as ac  # noqa: E402
import run_a3  # noqa: E402

DAY1 = run_a3.REPO_ROOT / 'ai_progress/ASSIGNMENT3/day1'
RAW = DAY1 / 'recall_raw'
OUT_MD = DAY1 / 'RECALL_SMOKE.md'
CASES = TOOLS / 'recall_cases.json'
CASES_NAME = ['recall_cases.json']  # set by main() for the report header
WORKER = TOOLS / '_recall_worker.py'
#: Package 10: named case sets -> (cases file, raw output dir, default report).
CASE_SETS = {
    'v1': (TOOLS / 'recall_cases.json', DAY1 / 'recall_raw', DAY1 / 'RECALL_SMOKE.md'),
    'v2': (TOOLS / 'recall_cases_v2.json', DAY1 / 'recall_raw_v2', DAY1 / 'RECALL_V2.md'),
}


def resolve_case_set(arg):
    """'v1' / 'v2' or a path to a cases JSON (raw dir derived from its name)."""
    if arg in CASE_SETS:
        return CASE_SETS[arg]
    path = Path(arg).resolve()
    return path, DAY1 / f'recall_raw_{path.stem}', DAY1 / f'RECALL_{path.stem}.md'


def load_cases(path=CASES):
    return json.loads(Path(path).read_text(encoding='utf-8'))['cases']


def run_one(app_root, case, out_dir, timeout_s):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as fh:
        json.dump(case, fh, ensure_ascii=False)
        case_file = fh.name
    try:
        proc = subprocess.run([sys.executable, str(WORKER), str(app_root), case_file, str(out_dir)],
                              cwd=str(app_root), capture_output=True, text=True, timeout=timeout_s,
                              env={k: v for k, v in os.environ.items() if k != 'PYTHONPATH'})
        if proc.returncode != 0:
            (Path(out_dir) / 'worker_error.log').write_text(proc.stderr[-6000:], encoding='utf-8')
    except subprocess.TimeoutExpired:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        (Path(out_dir) / 'worker_error.log').write_text(f'timeout after {timeout_s}s', encoding='utf-8')
    finally:
        os.unlink(case_file)


# --------------------------------------------------------------------------- analysis
def _counts_by_verifier(results):
    out = {}
    for r in results or []:
        v = out.setdefault(r.get('verifier'), {})
        key = r.get('verdict') if r.get('verdict') != 'UNKNOWN' else f"UNKNOWN({r.get('reason_code')})"
        v[key] = v.get(key, 0) + 1
    return out


def _draft_gate(record):
    return any(isinstance(e, dict) and e.get('draft_support') is False for e in record.get('evidence') or [])


def classify(case, res):
    exp = case['expected']
    oc = res.get('outcome') or {}
    recs = res.get('verify_records') or []
    per_round = oc.get('per_round') or []
    initial_valid = bool(per_round)
    r0 = recs[0]['results'] if (initial_valid and recs) else []
    viol0 = [r for r in r0 if r.get('verdict') == 'VIOLATION']
    row = {'initial_valid': initial_valid, 'status': oc.get('status') if oc else f"error: {res.get('error')}",
           'verdicts_r0': _counts_by_verifier(r0), 'violations_r0': [(r['verifier'], r['claim']) for r in viol0],
           'repair_ran': any(c['kind'] == 'repair' for c in res.get('calls', [])),
           'llm_calls': len(res.get('calls', [])), 'wall_s': res.get('wall_s'),
           'note': oc.get('note'), 'extraction_failure': (oc.get('extraction_failure') or {}).get('failure_kind')}
    final_stripped, _ = ac.strip_note(oc.get('final_text') or '')
    vals = ac.number_values(final_stripped)
    row['correct_in_final'] = any(ac.required_number_found(v, vals) for v in exp.get('correct_values') or [])
    row['wrong_in_final'] = any(ac.required_number_found(v, vals) for v in exp.get('wrong_values') or [])
    row['final_changed'] = (oc.get('final_candidate') not in (None, 'original'))
    if case['group'] == 'error':
        expected_recs = [r for r in r0 if r.get('verifier') == exp['verifier']]
        if any(r.get('verdict') == 'VIOLATION' for r in expected_recs):
            row['detected'], row['miss_reason'] = True, None
        else:
            row['detected'] = False
            if not initial_valid:
                row['miss_reason'] = f"初次抽取無效（{row['extraction_failure'] or oc.get('status')}）"
            elif not expected_recs:
                row['miss_reason'] = f"抽取沒抽到（{exp['verifier']} 無任何紀錄）"
            elif any(r.get('verdict') == 'UNKNOWN' and _draft_gate(r) for r in expected_recs):
                row['miss_reason'] = '引文 gate 擋掉（draft_support=False）'
            elif any(r.get('verdict') == 'UNKNOWN' for r in expected_recs):
                reasons = sorted({str(r.get('reason_code')) for r in expected_recs if r.get('verdict') == 'UNKNOWN'})
                row['miss_reason'] = f"驗證器判 UNKNOWN（{'/'.join(reasons)}）"
            else:
                row['miss_reason'] = '驗證器判 PASS'
        row['other_verifier_violation'] = any(v[0] != exp['verifier'] for v in row['violations_r0'])
    else:
        row['false_positive'] = bool(viol0)
    return row


def _display_path(path):
    """Relative to day1/ for in-repo results; relative to the raw root's
    parent for external (e.g. hidden --cases-file) results."""
    try:
        return str(Path(path).relative_to(DAY1))
    except ValueError:
        return os.path.relpath(path, Path(path).parent.parent.parent)


def collect(cases, raw=None):
    raw = raw or RAW
    by_id = {c['id']: c for c in cases}
    rows = []
    for tag_dir in sorted(p for p in raw.glob('*') if p.is_dir()):
        meta = json.loads((tag_dir / 'meta.json').read_text(encoding='utf-8')) if (tag_dir / 'meta.json').exists() else {}
        for run_dir in sorted(p for p in tag_dir.glob('*_r*') if p.is_dir()):
            cid, _, k = run_dir.name.rpartition('_r')
            f = run_dir / 'result.json'
            if cid not in by_id:
                continue
            if not f.exists():
                rows.append({'tag': tag_dir.name, 'ref': meta.get('ref'), 'case': cid, 'run': int(k), 'missing': True,
                             'group': by_id[cid]['group']})
                continue
            res = json.loads(f.read_text(encoding='utf-8'))
            rows.append({'tag': tag_dir.name, 'ref': meta.get('ref'), 'case': cid, 'run': int(k),
                         'group': by_id[cid]['group'], 'expected': by_id[cid]['expected'],
                         'raw_dir': _display_path(run_dir), **classify(by_id[cid], res)})
    order = {c['id']: i for i, c in enumerate(cases)}
    rows.sort(key=lambda r: (r['tag'], order.get(r['case'], 0), r['run']))
    return rows


def _yn(v):
    return '是' if v else '否'


def per_verifier(rows):
    """Package 10: detection by expected verifier + control false positives."""
    out = {}
    for r in rows:
        if r.get('missing') or r['group'] != 'error':
            continue
        v = out.setdefault(r['expected']['verifier'], [0, 0])
        v[0] += 1 if r['detected'] else 0
        v[1] += 1
    ctl = [r for r in rows if not r.get('missing') and r['group'] == 'control']
    return out, (sum(1 for r in ctl if r['false_positive']), len(ctl))


def report(cases, raw=None, out_md=None, title=None):
    rows = collect(cases, raw)
    L = [title or '# 正例偵測率（recall）冒煙測試（package 8）', '',
         '- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；'
         '抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。'
         f"案例在 `tools/{CASES_NAME[0]}`（{sum(c['group'] == 'error' for c in cases)} 組埋錯 + "
         f"{sum(c['group'] == 'control' for c in cases)} 組控制，皆為本工具自行撰寫的通用合成內容）。",
         '- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。',
         '- 本工具只記錄與分類，不修改任何規則或提示詞。', '']
    tags = sorted({r['tag'] for r in rows})
    for tag in tags:
        tr = [r for r in rows if r['tag'] == tag]
        ref = next((r['ref'] for r in tr if r.get('ref')), tag)
        err = [r for r in tr if r['group'] == 'error' and not r.get('missing')]
        ctl = [r for r in tr if r['group'] == 'control' and not r.get('missing')]
        det = sum(1 for r in err if r['detected'])
        anyv = sum(1 for r in err if r['violations_r0'])
        fp = sum(1 for r in ctl if r['false_positive'])
        walls = [r['wall_s'] for r in tr if r.get('wall_s') is not None]
        byv, _ = per_verifier(tr)
        L += [f'## ref `{ref}`（tag {tag}）', '',
              f'- **偵測率（預期驗證器）：{det}/{len(err)}**；任一驗證器有 VIOLATION：{anyv}/{len(err)}',
              '- 依預期驗證器：' + '；'.join(f'{v} {d}/{n}' for v, (d, n) in sorted(byv.items())),
              f'- **控制組誤判：{fp}/{len(ctl)}**',
              f"- 初次抽取有效：{sum(1 for r in tr if r.get('initial_valid'))}/{len([r for r in tr if not r.get('missing')])}；"
              f"進入修正：{sum(1 for r in tr if r.get('repair_ran'))}；每例耗時 中位 {statistics.median(walls):.1f} s、最大 {max(walls):.1f} s"
              if walls else '- （無結果）', '',
              '| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |',
              '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
        for r in sorted(tr, key=lambda x: (x['case'], x['run'])):
            if r.get('missing'):
                L.append(f"| {r['case']} | {r['run']} | — | 缺結果（見 worker_error.log） | | | | | | | | | |")
                continue
            exp = r['expected']
            ev = exp['verifier'] or '—'
            mark = ('偵測' if r['detected'] else '漏判') if r['group'] == 'error' else ('誤判' if r['false_positive'] else '無誤判')
            reason = r.get('miss_reason') or ('；'.join(f'{v}:{c}' for v, c in r['violations_r0']) if r['group'] == 'control' and r['false_positive'] else '')
            if r['group'] == 'error' and r.get('other_verifier_violation'):
                reason = (reason + '；' if reason else '') + '另有其他驗證器 VIOLATION'
            vr = '；'.join(f"{v}:{json.dumps(c, ensure_ascii=False)}" for v, c in sorted(r['verdicts_r0'].items(), key=lambda x: str(x[0])))
            L.append(f"| {r['case']} | {r['run']} | {ev} {exp['verdict']} | {_yn(r['initial_valid'])} | {mark} | {vr or '—'} | "
                     f"{_yn(r['repair_ran'])} | {r['status']} | {_yn(r['correct_in_final'])} | {_yn(r['wrong_in_final'])} | "
                     f"{r['wall_s']} | {r['llm_calls']} | {reason} |")
        L += ['', '### 註記與原始輸出', '']
        for r in sorted(tr, key=lambda x: (x['case'], x['run'])):
            if r.get('missing'):
                continue
            note = (r.get('note') or '（無註記）').replace('\n', ' ／ ')
            L.append(f"- {r['case']} r{r['run']}：{note[:400]}（原始輸出：`{r['raw_dir']}/`）")
        L.append('')
    (out_md or OUT_MD).write_text('\n'.join(L) + '\n', encoding='utf-8')
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description='A3 recall smoke (pre-written drafts -> real-model pipeline).')
    ap.add_argument('--ref', default='a3/advice-verify')
    ap.add_argument('--runs', type=int, default=2)
    ap.add_argument('--tag', help='輸出子目錄名（預設為 ref 的短 hash）')
    ap.add_argument('--only', default='')
    ap.add_argument('--case-timeout', type=int, default=900)
    ap.add_argument('--report-only', action='store_true')
    ap.add_argument('--cases', default='v1', help='v1、v2，或案例 JSON 路徑（package 10）')
    ap.add_argument('--out-md', help='報告輸出路徑（預設依案例集）')
    ap.add_argument('--raw-dir', help='原始輸出根目錄（預設依案例集；package 13）')
    ap.add_argument('--cases-file', help='外部案例檔（package 12）；原始輸出與報告預設寫在該檔所在目錄，不寫進 repo')
    ap.add_argument('--export-cache', default=os.path.join(tempfile.gettempdir(), 'a3_runner_refs'))
    a = ap.parse_args(argv)
    if a.cases_file:
        cases_file = Path(a.cases_file).expanduser().resolve()
        raw_root = cases_file.parent / 'recall_raw'
        default_md = cases_file.parent / f'RECALL_{cases_file.stem}.md'
        a.cases = cases_file.stem
    else:
        cases_file, raw_root, default_md = resolve_case_set(a.cases)
    cases = load_cases(cases_file)
    CASES_NAME[0] = Path(cases_file).name
    if a.raw_dir:
        raw_root = Path(a.raw_dir).expanduser().resolve()
    out_md = Path(a.out_md).expanduser().resolve() if a.out_md else default_md
    if not a.report_only:
        if not os.environ.get('OLLAMA_URL'):
            raise SystemExit('需要設定 OLLAMA_URL（真模型）')
        full = run_a3.resolve_ref(a.ref)
        tag = a.tag or full[:7]
        app_root = run_a3.export_ref(full, a.export_cache)
        tag_dir = raw_root / tag
        tag_dir.mkdir(parents=True, exist_ok=True)
        (tag_dir / 'meta.json').write_text(json.dumps({'ref': full, 'ref_arg': a.ref, 'model': os.environ.get('OLLAMA_MODEL'),
                                                       'ollama_url': os.environ.get('OLLAMA_URL'), 'runs': a.runs,
                                                       'started': run_a3.now_iso()}, ensure_ascii=False, indent=1),
                                            encoding='utf-8')
        only = {x for x in a.only.split(',') if x}
        with run_a3.OllamaLock('recall_smoke'):
            for k in range(1, a.runs + 1):
                for case in cases:
                    if only and case['id'] not in only:
                        continue
                    out_dir = tag_dir / f"{case['id']}_r{k}"
                    if (out_dir / 'result.json').exists():
                        print(f'skip {out_dir.name}', flush=True)
                        continue
                    run_one(app_root, case, out_dir, a.case_timeout)
                    print(f"done {tag} {out_dir.name}", flush=True)
        meta = json.loads((tag_dir / 'meta.json').read_text(encoding='utf-8'))
        meta['finished'] = run_a3.now_iso()
        (tag_dir / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8')
    title = None if a.cases == 'v1' else f'# 正例偵測率（recall）冒煙測試：案例集 {a.cases}（{len(cases)} 組）'
    rows = report(cases, raw_root, out_md, title)
    print(f'# {len(rows)} rows -> {out_md}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
