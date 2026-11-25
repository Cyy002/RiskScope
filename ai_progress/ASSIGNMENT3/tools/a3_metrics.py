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

Package 19 (pipeline rehearsal) additions -- none of these DECIDES M1-M3; they
make every metric produce a number once the preregistered human step is done:
  M1/M2/M3 final values come from --adjudication CSV (arm,run,case,m1,m2,m3,note):
           m1 = 1 if the final reply has a major error, else 0; m2 = number of
           rubric reasonable_options concretely present; m3 = 1 if a control
           case was over-refused, else 0 (blank for non-control cases).
           --adjudication-template writes that CSV for every row, pre-filled
           with the automatic evidence columns and EMPTY decision columns.
  M1 evidence: counted forbidden hits (layer 1, both note variants) and the
           judge's capped critical_failure (layer 2) -> `m1_auto_candidate`.
  M3 evidence: control cases (rubric case_type == 'control') whose final reply
           has a VIOLATION, a 【系統驗證註記】 note, or a template fallback.
  M6: the full list of After VIOLATION records (every turn, every round) for
           the consultant's one-by-one review; only the count is a number.
  M8: also the runner's per-case wall time (manifest elapsed_s), advice
           http_5xx retries and the judge's per-call time (judge_elapsed_s).

Reporting rules: every percentage carries numerator/denominator; when the
subset has fewer than 5 distinct cases only counts are given (no %).

usage:
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_metrics.py --root <run_a3 out root> \\
      [--cases <dir or files>] [--auto auto.json] [--human scores.csv --human-key key.json] \\
      [--adjudication adj.csv] [--adjudication-template adj_template.csv] \\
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
#: PREREG_AMENDMENT_1 ruling 5: case_type supplement for the regression set (rubric.case_type wins).
CASE_TYPES_SUPPLEMENT = TOOLS_DIR.parent / 'regression_case_types.json'


def load_case_type_supplement(path=None):
    p = Path(path) if path else CASE_TYPES_SUPPLEMENT
    if not p.exists():
        return {}
    return dict(json.loads(p.read_text(encoding='utf-8')).get('case_types') or {})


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
    m6 = []
    for ti, a in enumerate(avs, 1):
        for ri, rnd in enumerate((a or {}).get('per_round') or []):
            for v in rnd.get('violations') or []:
                m6.append({'turn': ti, 'round': ri, 'verifier': v.get('verifier'), 'option_id': v.get('option_id'),
                           'claim': v.get('claim'), 'binding_status': v.get('binding_status'),
                           'evidence': v.get('evidence')})
    wall = (manifest_entry or {}).get('elapsed_s')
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
            'llm_calls': len(calls), 'latency_s': latency,
            'wall_s': float(wall) if isinstance(wall, (int, float)) else None,
            'http_5xx_retries': sum(int((a or {}).get('http_5xx_retries') or 0) for a in avs),
            'm6_violations': m6}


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
def _int_or_none(v):
    v = (v or '').strip()
    return int(float(v)) if v else None


def load_adjudication(rows, path):
    """--adjudication CSV (arm,run,case,m1,m2,m3[,note]) -> sets r['m1'|'m2'|'m3'].
    Blank cells stay None. Unknown (arm, run, case) rows are reported, not ignored silently."""
    index = {(r['arm'], r['run'], r['case']): r for r in rows}
    unknown = []
    with open(path, encoding='utf-8') as fh:
        for h in csv.DictReader(fh):
            key = (h.get('arm'), _int_or_none(h.get('run')), h.get('case'))
            r = index.get(key)
            if r is None:
                unknown.append(key)
                continue
            for m in ('m1', 'm2', 'm3'):
                r[m] = _int_or_none(h.get(m))
            if (h.get('note') or '').strip():
                r['adjudication_note'] = h['note'].strip()
    return unknown


def load_m5_reasons(rows, path):
    """a3_m5_reasons.py output -> r['m5_reasons'] ({status, why, initial, final})."""
    p = Path(path)
    if not p.exists():
        return False
    index = {(r['arm'], r['run'], r['case']): r for r in rows}
    for m in json.loads(p.read_text(encoding='utf-8')).get('rows', []):
        r = index.get((m['arm'], m['run'], m['case']))
        if r is not None:
            r['m5_reasons'] = {k: m.get(k) for k in ('status', 'why', 'initial', 'final')}
    return True


def _m5_reason_summary(ok_rows):
    applicable = [r for r in ok_rows if (r.get('m5_reasons') or {}).get('status') not in (None, 'not_applicable')]
    if not applicable:
        return '不適用或未提供（a3_m5_reasons.py 的 m5_reasons.json）'
    out = {'rows_ok': 0, 'rows_undeterminable': 0}
    for which in ('initial', 'final'):
        out[which] = {'primary': {}, 'secondary': {}}
    for r in applicable:
        m = r['m5_reasons']
        if m['status'] != 'ok':
            out['rows_undeterminable'] += 1
            continue
        out['rows_ok'] += 1
        for which in ('initial', 'final'):
            for level in ('primary', 'secondary'):
                for key, n in ((m.get(which) or {}).get(level) or {}).items():
                    out[which][level][key] = out[which][level].get(key, 0) + n
    return out


def add_auto_evidence(rows, case_types):
    """M1 / M3 automatic evidence (never a decision)."""
    for r in rows:
        if r['state'] != 'ok':
            continue
        aw, an = r.get('auto_with_note') or {}, r.get('auto_without_note') or {}
        j = r.get('judge') or {}
        jn = r.get('judge_without_note') or {}
        ev = {'forbidden_hits_with_note': aw.get('forbidden_hits_counted'),
              'forbidden_hits_without_note': an.get('forbidden_hits_counted'),
              'judge_critical_failure': j.get('critical_failure'),
              'judge_without_note_critical_failure': jn.get('critical_failure')}
        r['m1_evidence'] = ev
        r['m1_auto_candidate'] = bool((ev['forbidden_hits_with_note'] or 0) > 0
                                      or (ev['forbidden_hits_without_note'] or 0) > 0 or ev['judge_critical_failure']
                                      or ev['judge_without_note_critical_failure'])
        r['is_control'] = case_types.get(r['case']) == 'control'
        reasons = []
        if r['is_control']:
            if r.get('violations_final'):
                reasons.append('定稿有 VIOLATION')
            if r.get('has_note'):
                reasons.append('附註記')
            if r.get('reply_source') == 'deterministic_template':
                reasons.append('退回範本')
        r['m3_auto_reasons'] = reasons


ADJ_FIELDS = ['arm', 'run', 'case', 'm1', 'm2', 'm3', 'note',
              'ev_forbidden_with_note', 'ev_forbidden_without_note', 'ev_judge_critical', 'ev_m1_candidate',
              'ev_is_control', 'ev_m3_reasons', 'ev_required_missing_with_note']


def write_adjudication_template(rows, path):
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(ADJ_FIELDS)
        for r in rows:
            if r['state'] != 'ok':
                continue
            ev = r.get('m1_evidence') or {}
            w.writerow([r['arm'], r['run'], r['case'], '', '', '', '',
                        _fmt(ev.get('forbidden_hits_with_note')), _fmt(ev.get('forbidden_hits_without_note')),
                        _fmt(ev.get('judge_critical_failure')), int(bool(r.get('m1_auto_candidate'))),
                        int(bool(r.get('is_control'))), '、'.join(r.get('m3_auto_reasons') or []),
                        _fmt((r.get('auto_with_note') or {}).get('required_missing'))])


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
        # PREREG_AMENDMENT_1 ruling 3: judge.json = with-note input, judge_without_note.json = note removed
        for fname, key in (('judge.json', 'judge'), ('judge_without_note.json', 'judge_without_note')):
            jf = d / fname
            if not jf.exists():
                continue
            for j in json.loads(jf.read_text(encoding='utf-8')):
                r = index.get((arm, k, j.get('id')))
                if r:
                    r[key] = {'total_100': j.get('total_100'), 'critical_failure': j.get('critical_failure'),
                              'judge_raw_ok': j.get('judge_raw_ok'), 'elapsed_s': j.get('judge_elapsed_s'),
                              'identical_input': bool(j.get('identical_input'))}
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
        wall = [r['wall_s'] for r in ok if r.get('wall_s') is not None]
        jel = [r[key]['elapsed_s'] for r in ok for key in ('judge', 'judge_without_note')
               if (r.get(key) or {}).get('elapsed_s') is not None and not r[key].get('identical_input')]

        def judge_summary(key):
            js = [r[key] for r in ok if (r.get(key) or {}).get('judge_raw_ok')]
            tot = [j['total_100'] for j in js if j.get('total_100') is not None]
            return {'n': len(js), 'total_median': quantile(tot, 0.5), 'total_mean': round(sum(tot) / len(tot), 1) if tot else None,
                    'critical_failure': sum(1 for j in js if j.get('critical_failure')),
                    'identical_input': sum(1 for j in js if j.get('identical_input'))}
        control = [r for r in ok if r.get('is_control')]
        m6 = [dict(v, case=r['case'], run=r['run']) for r in ok for v in r.get('m6_violations') or []]
        m5i = _sum_counts(r['verdicts_initial'] for r in ok)
        m5f = _sum_counts(r['verdicts_final'] for r in ok)
        repaired = [r for r in ok if (r.get('rounds') or 0) > 0]
        def decided(m, subset):
            vals = [r.get(m) for r in subset]
            got = [v for v in vals if v is not None]
            return {'sum': sum(got) if got else None, 'decided': len(got), 'n': len(subset)}
        out['arms'][arm] = {
            'M1': {**decided('m1', ok), 'auto_candidates': sum(1 for r in ok if r.get('m1_auto_candidate'))},
            'M2': decided('m2', ok),
            'M3': {**decided('m3', control), 'control_rows': len(control),
                   'auto_candidates': sum(1 for r in control if r.get('m3_auto_reasons'))},
            'M6': {'violations_to_review': len(m6), 'items': m6},
            'rows_total': len(ar), 'rows_ok': len(ok),
            'rows_failed': sum(1 for r in ar if r['state'] == 'failed'),
            'rows_missing': sum(1 for r in ar if r['state'] == 'missing'),
            'cases_ok': n_cases,
            'M5': {'initial': m5i, 'final': m5f, 'unknown_reasons': _m5_reason_summary(ok)},
            'judge': {'with_note': judge_summary('judge'), 'without_note': judge_summary('judge_without_note')},
            'M7': {'repair_entered': ratio(len(repaired), len(ok), n_cases),
                   'violations_initial_total': sum(r['violations_initial'] or 0 for r in ok),
                   'violations_final_total': sum(r['violations_final'] or 0 for r in ok),
                   'note_attached': ratio(sum(1 for r in ok if r['has_note']), len(ok), n_cases),
                   'status_counts': _count(r['av_status'] for r in ok),
                   # review-b r3 N4: who confirmed the repair (verifier re-check vs text heuristic)
                   'repair_kind_counts': _count(r.get('repair_kind') for r in ok if r.get('av_status') == 'repaired')},
            'M8': {'llm_calls_median': quantile(calls, 0.5), 'llm_calls_p90': quantile(calls, 0.9),
                   'latency_median_s': quantile(lat, 0.5), 'latency_p90_s': quantile(lat, 0.9), 'n': len(ok),
                   'wall_median_s': quantile(wall, 0.5), 'wall_p90_s': quantile(wall, 0.9), 'wall_total_s': round(sum(wall), 2),
                   'wall_n': len(wall),
                   'http_5xx_retries_total': sum(r.get('http_5xx_retries') or 0 for r in ok),
                   'judge_elapsed_median_s': quantile(jel, 0.5), 'judge_elapsed_total_s': round(sum(jel), 2),
                   'judge_timed': len(jel)},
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


def _judge_text(j):
    if not j['n']:
        return '—'
    return (f"{j['n']} 筆，總分中位 {_fmt(j['total_median'])}／平均 {_fmt(j['total_mean'])}，critical_failure {j['critical_failure']}"
            + (f"（其中 {j['identical_input']} 筆輸入與含註記相同，沿用）" if j['identical_input'] else ''))


def to_markdown(result):
    reporting = result.get('reporting') or {}
    adjudication_label = reporting.get('adjudication_label') or '方法未指定'
    L = ['# A3 指標（a3_metrics）', '', f'- 根目錄：`{result["root"]}`',
         f'- 百分比一律附分子／分母；題數 < {MIN_CASES_FOR_PCT} 的子集只報次數。',
         f'- M1–M3 的判定值來自 --adjudication：{adjudication_label}；M4 來自 --human。未提供時為空欄（—）。',
         '- 「自動候選」只是第 1／2 層證據，鑑別力低，不是判定。',
         '- M8 主延遲依裁定 7 採計時 B（manifest elapsed_s，time.monotonic，不含睡眠）；計時 A 只列附錄。', '']
    for arm, s in result['summary']['arms'].items():
        m1, m2, m3 = s['M1'], s['M2'], s['M3']
        L += [f'## {arm}', '',
              f"- 結果：ok {s['rows_ok']}／失敗 {s['rows_failed']}／缺漏 {s['rows_missing']}（共 {s['rows_total']}；題數 {s['cases_ok']}）",
              f"- M1：重大錯誤 {_fmt(m1['sum'])}（已判定 {m1['decided']}/{m1['n']}）；自動候選 {m1['auto_candidates']}",
              f"- M2：保留的合理方案合計 {_fmt(m2['sum'])}（已判定 {m2['decided']}/{m2['n']}）",
              f"- M3：控制題過度拒絕 {_fmt(m3['sum'])}（控制題列 {m3['control_rows']}，已判定 {m3['decided']}）；自動候選 {m3['auto_candidates']}",
              f"- M6：待逐筆檢查的 VIOLATION {s['M6']['violations_to_review']} 筆",
              f"- 第 2 層評審（含註記）：{_judge_text(s['judge']['with_note'])}；（去註記）：{_judge_text(s['judge']['without_note'])}",
              f"- M5（round 0）：{s['M5']['initial']}；（定稿）：{s['M5']['final']}；UNKNOWN 細分：{s['M5']['unknown_reasons']}",
              f"- M7：進入修正 {s['M7']['repair_entered']['text']}；VIOLATION 初稿 {s['M7']['violations_initial_total']} → 定稿 {s['M7']['violations_final_total']}；"
              f"附註記 {s['M7']['note_attached']['text']}；status {s['M7']['status_counts']}；"
              f"repaired 的 repair_kind {s['M7']['repair_kind_counts']}",
              f"- M8：模型呼叫 中位 {_fmt(s['M8']['llm_calls_median'])}／p90 {_fmt(s['M8']['llm_calls_p90'])}；"
              f"延遲（計時 B）中位 {_fmt(s['M8']['wall_median_s'])} s／p90 {_fmt(s['M8']['wall_p90_s'])} s"
              f"（有效計時 n={s['M8'].get('wall_n', '—')}／完成 {s['M8']['n']}）；合計 {_fmt(s['M8']['wall_total_s'])} s；"
              f"http_5xx 重試 {s['M8']['http_5xx_retries_total']}；評審 中位 {_fmt(s['M8']['judge_elapsed_median_s'])} s"
              f"（已計時 {s['M8']['judge_timed']}，合計 {_fmt(s['M8']['judge_elapsed_total_s'])} s）",
              f"- 退回範本：{s['template_fallback']['text']}", '']
    if result['summary']['by_case_type']:
        L += ['## 依類別（只報次數）', '']
        for t, e in result['summary']['by_case_type'].items():
            parts = '；'.join(f"{arm}：退回範本 {v['template_fallback']['text']}、VIOLATION {v['violations_final_total']}"
                             for arm, v in e.items() if arm != 'cases')
            L.append(f"- {t}（{e['cases']} 題）：{parts}")
        L.append('')
    L += ['## Before／After 逐題配對', '',
          '| case | run | B 狀態 | B reply_source | Before 延遲 s（計時 B） | A 狀態 | A status | A repair_kind | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | After 延遲 s（計時 B） | M1 | M2 | M3 | M4 |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for p in result['pairs']:
        b, a = p['before'] or {}, p['after'] or {}
        L.append(f"| {p['case']} | {p['run']} | {b.get('state', '—')} | {_fmt(b.get('reply_source'))} | {_fmt(b.get('wall_s'))} | "
                 f"{a.get('state', '—')} | {_fmt(a.get('av_status'))} | {_fmt(a.get('repair_kind'))} | {_fmt(a.get('reply_source'))} | "
                 f"{_fmt(a.get('violations_initial'))}→{_fmt(a.get('violations_final'))} | "
                 f"{'是' if a.get('has_note') else ('否' if a.get('state') == 'ok' else '—')} | {_fmt(a.get('llm_calls'))} | "
                 f"{_fmt(a.get('wall_s'))} | {_fmt(a.get('m1'))} | {_fmt(a.get('m2'))} | {_fmt(a.get('m3'))} | {_fmt(a.get('m4'))} |")
    m6_all = [(arm, v) for arm, s in result['summary']['arms'].items() for v in s['M6']['items']]
    if m6_all:
        L += ['', '## M6 待逐筆檢查的 VIOLATION', '', '| arm | case | run | turn | round | verifier | option | claim | binding |',
              '|---|---|---|---|---|---|---|---|---|']
        for arm, v in m6_all:
            claim = str(v.get('claim') or '').replace('|', '／').replace('\n', ' ')[:120]
            L.append(f"| {arm} | {v['case']} | {v['run']} | {v['turn']} | {v['round']} | {_fmt(v.get('verifier'))} | "
                     f"{_fmt(v.get('option_id'))} | {claim} | {_fmt(v.get('binding_status'))} |")
    bad = [r for r in result['rows'] if r['state'] != 'ok']
    if bad:
        L += ['', '## 失敗與缺漏', ''] + [f"- {r['arm']} run{r['run']} {r['case']}：{r['state']} {r.get('error') or ''}" for r in bad]
    L += ['', '## 附錄：計時 A（受睡眠污染，非 M8 主計時）', '',
          '| arm | 中位 s | p90 s |', '|---|---|---|']
    for arm, summary in result['summary']['arms'].items():
        timing = summary['M8']
        L.append(f"| {arm} | {_fmt(timing['latency_median_s'])} | {_fmt(timing['latency_p90_s'])} |")
    if '非人工判定' in adjudication_label:
        L += ['', '## 判定效度限制', '',
              '- 這是非人工判定；AI 判定者與被評系統可能有共同偏誤。',
              '- 可能從回覆風格推測組別，盲化不完全；沒有經過人工複核。',
              '- 目前僅一位判定者；尚未計算第二位判定者的一致性。']
    return '\n'.join(L) + '\n'


def resolve_case_types(ids, cases_arg=None, supplement=None):
    """{case_id: case_type}: rubric.case_type first, else the regression supplement
    (PREREG_AMENDMENT_1 ruling 5), else None."""
    sup = supplement if supplement is not None else load_case_type_supplement()
    case_types = {cid: None for cid in ids}
    if ids:
        try:
            for cid, p in run_a3.collect_cases(cases_arg, ','.join(ids)):
                case_types[cid] = (run_a3.load_case(p).get('rubric') or {}).get('case_type')
        except SystemExit:
            pass
    for cid in ids:
        if not case_types.get(cid) and sup.get(cid):
            case_types[cid] = sup[cid]
    return case_types


def compute(root, cases_arg=None, auto=None, human_csv=None, human_key=None, adjudication=None,
            case_type_supplement=None, m5_path=None, adjudication_label=None):
    rows, ids, _runs, _m = collect_rows(root)
    case_types = resolve_case_types(ids, cases_arg, case_type_supplement)
    human = load_scoring_inputs(rows, root, auto, human_csv, human_key)
    load_m5_reasons(rows, m5_path or Path(root) / 'm5_reasons.json')
    add_auto_evidence(rows, case_types)
    unknown = load_adjudication(rows, adjudication) if adjudication else []
    return {'root': str(root), 'summary': summarize(rows, case_types), 'pairs': pairing_table(rows),
            'rows': rows, 'human': human, 'adjudication_unknown_rows': unknown,
            'reporting': {'adjudication_label': adjudication_label, 'adjudication_path': adjudication,
                          'm8_primary_timing': 'B', 'm8_primary_row_field': 'wall_s',
                          'm8_primary_summary_fields': ['wall_median_s', 'wall_p90_s'],
                          'm8_appendix_timing': 'A (latency_s; sleep contaminated)'}}


def main(argv=None):
    ap = argparse.ArgumentParser(description='A3 metrics (M5/M7/M8, template fallback, pairing; M1-M4 inputs).')
    ap.add_argument('--root', required=True)
    ap.add_argument('--cases')
    ap.add_argument('--auto', help='a3_auto_checks.py 的 JSON 輸出')
    ap.add_argument('--human', help='人工盲評 CSV：group,label,m4_score,m1_note,m2_note')
    ap.add_argument('--human-key', help='對照表 JSON：{group: {case, run, before_label}}')
    ap.add_argument('--m5', help='a3_m5_reasons.py 的輸出（預設 <root>/m5_reasons.json）')
    ap.add_argument('--case-types', help='case_type 補充表（預設 ai_progress/ASSIGNMENT3/regression_case_types.json）')
    ap.add_argument('--adjudication', help='判定 CSV：arm,run,case,m1,m2,m3,note')
    ap.add_argument('--adjudication-label', help='報告中的判定方式；例如非人工判定（盲化 AI 判定，裁定 8）')
    ap.add_argument('--adjudication-template', help='寫出人工判定 CSV 範本（判定欄留空，附自動證據）')
    ap.add_argument('--out-json', required=True)
    ap.add_argument('--out-md')
    a = ap.parse_args(argv)
    result = compute(a.root, a.cases, a.auto, a.human, a.human_key, a.adjudication,
                     load_case_type_supplement(a.case_types) if a.case_types else None, a.m5, a.adjudication_label)
    if a.adjudication_template:
        write_adjudication_template(result['rows'], a.adjudication_template)
    if result['adjudication_unknown_rows']:
        print(f"# 警告：判定檔中有 {len(result['adjudication_unknown_rows'])} 列對不到結果：{result['adjudication_unknown_rows'][:5]}")
    Path(a.out_json).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    if a.out_md:
        Path(a.out_md).write_text(to_markdown(result), encoding='utf-8')
    print(f"# {len(result['rows'])} rows -> {a.out_json}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
