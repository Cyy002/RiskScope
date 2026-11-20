"""Assignment 3 metrics from run_a3.py results (package 6).

Computes from <root>/<arm>/run<k>/*.result.json (+ manifest.json):
  M5  verification coverage: PASS / VIOLATION / UNKNOWN counts from each
      turn's advice_verify.per_round -- round 0 (the original draft) and
      the final candidate's round. UNKNOWN sub-reasons are NOT stored in
      the advice_verify meta, so they are reported as unavailable.
  M7  repair effect: per (case, run), whether a repair round ran, the final
      candidate, VIOLATIONs in round 0 vs the final candidate, whether a
      【系統驗證註記】 note was attached, and the draft-vs-final text pairing
      (draft = the free-form draft model call's response; final = reply).
  M8  cost: per (case, run) model calls and latency; per arm median and
      p90 (inclusive linear interpolation: position (n-1)*q on the sorted
      values), Before and After separately.
  Template fallback: reply_source == 'deterministic_template' ratio, per arm.
  Pairing table: every case x run with Before/After state, advice_verify
      status, reply_source, final VIOLATION count, latency.
M1-M4 need scoring results; the input interface is defined here (see
load_scoring_inputs) and the columns are left empty (null) when no input is
given:
  --auto   a3_auto_checks.py JSON        -> evidence columns (required numbers
                                            missing, counted forbidden hits)
  --judge  judge_answers.py JSON files    -> found as <root>/<arm>/run<k>/judge.json
  --human  CSV: group,label,m4_score,m1_note,m2_note
           + --human-key JSON {group: {case, run, before_label}} (kept by the
             mapping holder until rating is finished)

Reporting rules: every percentage carries numerator/denominator; when the
subset has fewer than 5 distinct cases only counts are given (no %).

usage:
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_metrics.py --root <run_a3 out root> \\
      [--cases <dir or files>] [--auto auto.json] [--human scores.csv --human-key key.json] \\
      --out-json metrics.json --out-md metrics.md
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import os
import re
import statistics
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import run_a3  # noqa: E402

FREE_FORM_MARKER = '你是資深的跨領域專案風險分析顧問'
NOTE_HEADER = '【系統驗證註記】'
MIN_CASES_FOR_PCT = 5


# --------------------------------------------------------------------------- small helpers
def quantile(values, q):
    """Inclusive linear interpolation (position (n-1)*q on sorted values)."""
    xs = sorted(values)
    if not xs:
        return None
    pos = (len(xs) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def ratio(k, n, n_cases):
    """{'k','n','pct','text'}; pct only when n_cases >= MIN_CASES_FOR_PCT."""
    if n == 0:
        return {'k': k, 'n': n, 'pct': None, 'text': f'{k}/{n}'}
    if n_cases < MIN_CASES_FOR_PCT:
        return {'k': k, 'n': n, 'pct': None, 'text': f'{k}/{n}（{n_cases} 題 < {MIN_CASES_FOR_PCT}，只報次數）'}
    pct = round(100.0 * k / n, 1)
    return {'k': k, 'n': n, 'pct': pct, 'text': f'{k}/{n} = {pct}%'}


def scan_runs(root):
    out = {}
    for d in sorted(glob.glob(os.path.join(root, '*', 'run*'))):
        p = Path(d)
        m = re.fullmatch(r'run(\d+)', p.name)
        if m and p.is_dir():
            out[(p.parent.name, int(m.group(1)))] = p
    return out


def _manifest(run_dir):
    p = run_dir / 'manifest.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else {}


# --------------------------------------------------------------------------- per-row extraction
def _round_counts(av, which):
    rounds = (av or {}).get('per_round') or []
    if not rounds:
        return None
    if which == 'initial':
        r = rounds[0]
    else:
        fc = (av or {}).get('final_candidate') or 'original'
        idx = 0 if fc == 'original' else int(fc.replace('round', '') or 0)
        r = rounds[idx] if idx < len(rounds) else rounds[-1]
    return {k: int((r.get('verdict_counts') or {}).get(k, 0)) for k in ('PASS', 'VIOLATION', 'UNKNOWN')}


def _sum_counts(items):
    items = [c for c in items if c]
    if not items:
        return None
    return {k: sum(c[k] for c in items) for k in ('PASS', 'VIOLATION', 'UNKNOWN')}


def row_from_result(arm, run, case_id, path, manifest_entry):
    base = {'arm': arm, 'run': run, 'case': case_id, 'm1': None, 'm2': None, 'm3': None, 'm4': None}
    if path is None or not path.exists():
        state = 'failed' if (manifest_entry or {}).get('status') == 'failed' else 'missing'
        return {**base, 'state': state, 'error': (manifest_entry or {}).get('error')}
    rec = json.loads(path.read_text(encoding='utf-8'))
    turns = [t for t in rec.get('turns') or [] if isinstance(t, dict)]
    errors = [t['error'] for t in turns if 'error' in t]
    if not turns or errors:
        return {**base, 'state': 'failed', 'error': '; '.join(errors) or 'no turns'}
    last = turns[-1]
    avs = [t.get('advice_verify') for t in turns]
    av_last = avs[-1] or {}
    initial = _sum_counts(_round_counts(a, 'initial') for a in avs)
    final = _sum_counts(_round_counts(a, 'final') for a in avs)
    calls = [c for t in turns for c in (t.get('llm_calls') or [])]
    draft_calls = [c for c in (last.get('llm_calls') or []) if FREE_FORM_MARKER in (c.get('prompt') or '')]
    draft = (draft_calls[0].get('response') if draft_calls else None)
    reply = last.get('reply') or ''
    latency = round(sum(float(t.get('elapsed_s') or 0) for t in turns), 2)
    return {**base, 'state': 'ok', 'turns': len(turns),
            'av_status': av_last.get('status'), 'stop_reason': av_last.get('stop_reason'),
            'repair_kind': av_last.get('repair_kind'),
            'rounds': sum(int((a or {}).get('rounds') or 0) for a in avs),
            'final_candidate': av_last.get('final_candidate'),
            'reply_source': last.get('reply_source'), 'llm_state': last.get('llm_state'),
            'verdicts_initial': initial, 'verdicts_final': final,
            'violations_initial': initial['VIOLATION'] if initial else None,
            'violations_final': final['VIOLATION'] if final else None,
            'has_note': NOTE_HEADER in reply,
            'draft_chars': len(draft) if draft is not None else None, 'final_chars': len(reply),
            'draft_equals_final': (draft.strip() == reply.strip()) if draft is not None else None,
            'llm_calls': len(calls), 'latency_s': latency}


def collect_rows(root):
    runs = scan_runs(root)
    manifests = {key: _manifest(d) for key, d in runs.items()}
    ids = set()
    for key, d in runs.items():
        ids |= {Path(f).name[:-len('.result.json')] for f in glob.glob(str(d / '*.result.json'))}
        ids |= set(manifests[key].get('cases', {}))
    rows = []
    for (arm, k), d in sorted(runs.items()):
        for cid in sorted(ids):
            f = d / f'{cid}.result.json'
            rows.append(row_from_result(arm, k, cid, f if f.exists() else None,
                                        manifests[(arm, k)].get('cases', {}).get(cid)))
    return rows, sorted(ids), runs, manifests


# --------------------------------------------------------------------------- scoring inputs (M1-M4 interface)
def load_scoring_inputs(rows, root, auto_path=None, human_csv=None, human_key=None):
    index = {(r['arm'], r['run'], r['case']): r for r in rows}
    if auto_path:
        auto = json.loads(Path(auto_path).read_text(encoding='utf-8'))
        for a in auto.get('rows', []):
            r = index.get((a['arm'], a['run'], a['case']))
            if not r or a.get('state') != 'ok':
                continue
            for variant in ('with_note', 'without_note'):
                v = a.get(variant) or {}
                r[f'auto_{variant}'] = {'required_missing': len(v.get('required_missing') or []),
                                        'required_total': len(v.get('required_numbers') or []),
                                        'forbidden_hits_counted': v.get('forbidden_hits_counted')}
    for (arm, k), d in scan_runs(root).items():
        jf = d / 'judge.json'
        if not jf.exists():
            continue
        for j in json.loads(jf.read_text(encoding='utf-8')):
            r = index.get((arm, k, j.get('id')))
            if r:
                r['judge'] = {'total_100': j.get('total_100'), 'critical_failure': j.get('critical_failure'),
                              'judge_raw_ok': j.get('judge_raw_ok')}
    human = []
    if human_csv and human_key:
        key = json.loads(Path(human_key).read_text(encoding='utf-8'))
        with open(human_csv, encoding='utf-8') as fh:
            for h in csv.DictReader(fh):
                g = key.get(h['group'])
                if not g:
                    continue
                arm = 'before' if h['label'] == g['before_label'] else 'after'
                human.append({'group': h['group'], 'case': g['case'], 'run': g['run'], 'arm': arm,
                              'm4_score': float(h['m4_score']) if h.get('m4_score') not in (None, '') else None,
                              'm1_note': h.get('m1_note'), 'm2_note': h.get('m2_note')})
                r = index.get((arm, int(g['run']), g['case']))
                if r and human[-1]['m4_score'] is not None:
                    r['m4'] = human[-1]['m4_score']
    return human


# --------------------------------------------------------------------------- aggregation
def summarize(rows, case_types=None):
    case_types = case_types or {}
    arms = sorted({r['arm'] for r in rows}, key=lambda a: (a != 'before', a))
    out = {'arms': {}, 'by_case_type': {}}
    for arm in arms:
        ar = [r for r in rows if r['arm'] == arm]
        ok = [r for r in ar if r['state'] == 'ok']
        n_cases = len({r['case'] for r in ok})
        lat = [r['latency_s'] for r in ok]
        calls = [r['llm_calls'] for r in ok]
        m5i = _sum_counts(r['verdicts_initial'] for r in ok)
        m5f = _sum_counts(r['verdicts_final'] for r in ok)
        repaired = [r for r in ok if (r.get('rounds') or 0) > 0]
        out['arms'][arm] = {
            'rows_total': len(ar), 'rows_ok': len(ok),
            'rows_failed': sum(1 for r in ar if r['state'] == 'failed'),
            'rows_missing': sum(1 for r in ar if r['state'] == 'missing'),
            'cases_ok': n_cases,
            'M5': {'initial': m5i, 'final': m5f, 'unknown_reasons': '不可得（advice_verify meta 未記錄 reason_code 計數）'},
            'M7': {'repair_entered': ratio(len(repaired), len(ok), n_cases),
                   'violations_initial_total': sum(r['violations_initial'] or 0 for r in ok),
                   'violations_final_total': sum(r['violations_final'] or 0 for r in ok),
                   'note_attached': ratio(sum(1 for r in ok if r['has_note']), len(ok), n_cases),
                   'status_counts': _count(r['av_status'] for r in ok),
                   # review-b r3 N4: who confirmed the repair (verifier re-check vs text heuristic)
                   'repair_kind_counts': _count(r.get('repair_kind') for r in ok if r.get('av_status') == 'repaired')},
            'M8': {'llm_calls_median': quantile(calls, 0.5), 'llm_calls_p90': quantile(calls, 0.9),
                   'latency_median_s': quantile(lat, 0.5), 'latency_p90_s': quantile(lat, 0.9), 'n': len(ok)},
            'template_fallback': ratio(sum(1 for r in ok if r['reply_source'] == 'deterministic_template'),
                                       len(ok), n_cases),
        }
    for t in sorted({v for v in case_types.values() if v}):
        ids = [c for c, v in case_types.items() if v == t]
        entry = {'cases': len(ids)}
        for arm in arms:
            ok = [r for r in rows if r['arm'] == arm and r['state'] == 'ok' and r['case'] in ids]
            entry[arm] = {'template_fallback': ratio(sum(1 for r in ok if r['reply_source'] == 'deterministic_template'),
                                                     len(ok), len(ids)),
                          'violations_final_total': sum(r['violations_final'] or 0 for r in ok)}
        out['by_case_type'][t] = entry
    return out


def _count(values):
    out = {}
    for v in values:
        out[str(v)] = out.get(str(v), 0) + 1
    return out


def pairing_table(rows):
    by = {}
    for r in rows:
        by.setdefault((r['case'], r['run']), {})[r['arm']] = r
    return [{'case': c, 'run': k, 'before': by[(c, k)].get('before'), 'after': by[(c, k)].get('after')}
            for c, k in sorted(by)]


# --------------------------------------------------------------------------- output
def _fmt(v):
    if v is None:
        return '—'
    if isinstance(v, float):
        return f'{v:.1f}'
    return str(v)


def to_markdown(result):
    L = ['# A3 指標（a3_metrics）', '', f'- 根目錄：`{result["root"]}`',
         f'- 百分比一律附分子／分母；題數 < {MIN_CASES_FOR_PCT} 的子集只報次數。',
         '- M1–M4 需要評分結果：未提供評分輸入時為空欄（—）。', '']
    for arm, s in result['summary']['arms'].items():
        L += [f'## {arm}', '',
              f"- 結果：ok {s['rows_ok']}／失敗 {s['rows_failed']}／缺漏 {s['rows_missing']}（共 {s['rows_total']}；題數 {s['cases_ok']}）",
              f"- M5（round 0）：{s['M5']['initial']}；（定稿）：{s['M5']['final']}；UNKNOWN 細分：{s['M5']['unknown_reasons']}",
              f"- M7：進入修正 {s['M7']['repair_entered']['text']}；VIOLATION 初稿 {s['M7']['violations_initial_total']} → 定稿 {s['M7']['violations_final_total']}；"
              f"附註記 {s['M7']['note_attached']['text']}；status {s['M7']['status_counts']}；"
              f"repaired 的 repair_kind {s['M7']['repair_kind_counts']}",
              f"- M8：模型呼叫 中位 {_fmt(s['M8']['llm_calls_median'])}／p90 {_fmt(s['M8']['llm_calls_p90'])}；"
              f"延遲 中位 {_fmt(s['M8']['latency_median_s'])} s／p90 {_fmt(s['M8']['latency_p90_s'])} s（n={s['M8']['n']}）",
              f"- 退回範本：{s['template_fallback']['text']}", '']
    if result['summary']['by_case_type']:
        L += ['## 依類別（只報次數）', '']
        for t, e in result['summary']['by_case_type'].items():
            parts = '；'.join(f"{arm}：退回範本 {v['template_fallback']['text']}、VIOLATION {v['violations_final_total']}"
                             for arm, v in e.items() if arm != 'cases')
            L.append(f"- {t}（{e['cases']} 題）：{parts}")
        L.append('')
    L += ['## Before／After 逐題配對', '',
          '| case | run | B 狀態 | B reply_source | B 延遲 s | A 狀態 | A status | A repair_kind | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | A 延遲 s | M1 | M2 | M3 | M4 |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for p in result['pairs']:
        b, a = p['before'] or {}, p['after'] or {}
        L.append(f"| {p['case']} | {p['run']} | {b.get('state', '—')} | {_fmt(b.get('reply_source'))} | {_fmt(b.get('latency_s'))} | "
                 f"{a.get('state', '—')} | {_fmt(a.get('av_status'))} | {_fmt(a.get('repair_kind'))} | {_fmt(a.get('reply_source'))} | "
                 f"{_fmt(a.get('violations_initial'))}→{_fmt(a.get('violations_final'))} | "
                 f"{'是' if a.get('has_note') else ('否' if a.get('state') == 'ok' else '—')} | {_fmt(a.get('llm_calls'))} | "
                 f"{_fmt(a.get('latency_s'))} | {_fmt(a.get('m1'))} | {_fmt(a.get('m2'))} | {_fmt(a.get('m3'))} | {_fmt(a.get('m4'))} |")
    bad = [r for r in result['rows'] if r['state'] != 'ok']
    if bad:
        L += ['', '## 失敗與缺漏', ''] + [f"- {r['arm']} run{r['run']} {r['case']}：{r['state']} {r.get('error') or ''}" for r in bad]
    return '\n'.join(L) + '\n'


def compute(root, cases_arg=None, auto=None, human_csv=None, human_key=None):
    rows, ids, _runs, _m = collect_rows(root)
    case_types = {}
    if ids:
        try:
            for cid, p in run_a3.collect_cases(cases_arg, ','.join(ids)):
                case_types[cid] = (run_a3.load_case(p).get('rubric') or {}).get('case_type')
        except SystemExit:
            case_types = {}
    human = load_scoring_inputs(rows, root, auto, human_csv, human_key)
    return {'root': str(root), 'summary': summarize(rows, case_types), 'pairs': pairing_table(rows),
            'rows': rows, 'human': human}


def main(argv=None):
    ap = argparse.ArgumentParser(description='A3 metrics (M5/M7/M8, template fallback, pairing; M1-M4 inputs).')
    ap.add_argument('--root', required=True)
    ap.add_argument('--cases')
    ap.add_argument('--auto', help='a3_auto_checks.py 的 JSON 輸出')
    ap.add_argument('--human', help='人工盲評 CSV：group,label,m4_score,m1_note,m2_note')
    ap.add_argument('--human-key', help='對照表 JSON：{group: {case, run, before_label}}')
    ap.add_argument('--out-json', required=True)
    ap.add_argument('--out-md')
    a = ap.parse_args(argv)
    result = compute(a.root, a.cases, a.auto, a.human, a.human_key)
    Path(a.out_json).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    if a.out_md:
        Path(a.out_md).write_text(to_markdown(result), encoding='utf-8')
    print(f"# {len(result['rows'])} rows -> {a.out_json}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
