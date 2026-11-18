"""Package 11: per-round repair trace for recall_smoke.py results.

For every case whose expected verifier produced a VIOLATION in round 0, and
for every repair round k, reports from the saved raw files:
  - whether the repair draft (repair<k>.txt) contains the correct value and
    whether it still contains the planted wrong value -- UNIT-AWARE: the
    number must be followed by the same unit (so "6個部門" does not count as
    the wrong value "6萬元"; recall_smoke.py's original column ignores units);
  - whether round k resolved each round-0 violation and why, replaying the
    pipeline's R4 rule on the saved per-round verification records
    (verify_records[k]): resolved only when that round's extraction is
    complete (no dropped_items) and every record with the same
    (verifier, option_id, claim) key is PASS.
Also returns the final unresolved_violations from the advice_verify outcome.

usage: .venv/bin/python ai_progress/ASSIGNMENT3/tools/recall_repair_trace.py <raw_tag_dir> <cases_json>
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path


def _norm(text):
    return re.sub(r'[^\S\n]+', '', unicodedata.normalize('NFKC', (text or '').replace('，', '、')))


def value_present(value_with_unit, text):
    """Unit-aware: '6萬元' matches '6萬元'/'6 萬元'/'6.0萬元', not '6個部門' or '16萬元'."""
    m = re.match(r'^\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(.*)$', unicodedata.normalize('NFKC', value_with_unit))
    if not m:
        return False
    num, unit = m.group(1).replace(',', ''), _norm(m.group(2))
    t = _norm(text)
    for hit in re.finditer(r'(?<![0-9.])([0-9][0-9,]*(?:\.[0-9]+)?)', t):
        if hit.group(1).replace(',', '') != num and _dec_eq(hit.group(1).replace(',', ''), num) is False:
            continue
        if t[hit.end():].startswith(unit):
            return True
    return False


def _dec_eq(a, b):
    try:
        return float(a) == float(b)
    except ValueError:
        return False


_NOTE_RE = re.compile(r'【系統驗證註記】[^\n]*(?:\n- [^\n]*)*\n*')


def strip_note(text):
    return _NOTE_RE.sub('', text or '')


def _recomputed_strings(viol0):
    out = []
    for r in viol0:
        for e in r.get('evidence') or []:
            if isinstance(e, dict) and e.get('recomputed_value') not in (None, ''):
                out.append(f"{e['recomputed_value']}{e.get('recomputed_unit') or ''}")
    return out


def _key(r):
    return (str(r.get('verifier')), str(r.get('option_id')), str(r.get('claim')))


def trace_case(run_dir, case):
    res = json.loads((run_dir / 'result.json').read_text(encoding='utf-8'))
    exp = case['expected']
    recs = res.get('verify_records') or []
    if not recs:
        return None
    viol0 = [r for r in recs[0]['results'] if r.get('verdict') == 'VIOLATION' and r.get('verifier') == exp['verifier']]
    if not viol0:
        return None
    oc = res.get('outcome') or {}
    keys = [_key(r) for r in viol0]
    recomputed = _recomputed_strings(viol0)
    rounds = []
    n_repairs = sum(1 for c in res.get('calls', []) if c['kind'] == 'repair')
    for k in range(1, n_repairs + 1):
        draft_file = run_dir / f'repair{k}.txt'
        draft = draft_file.read_text(encoding='utf-8') if draft_file.exists() else ''
        row = {'round': k,
               'correct_in_draft': any(value_present(v, draft) for v in exp.get('correct_values') or []),
               'wrong_in_draft': any(value_present(v, draft) for v in exp.get('wrong_values') or []),
               'tool_value_in_draft': any(value_present(v, draft) for v in recomputed),
               'per_violation': []}
        rec = recs[k] if k < len(recs) else None
        for key in keys:
            if rec is None:
                row['per_violation'].append((key[2], '未解除', '該輪重新抽取失敗或未執行（無驗證紀錄）'))
                continue
            dropped = rec.get('dropped_items') or []
            same = [r for r in rec['results'] if _key(r) == key]
            if not same:
                row['per_violation'].append((key[2], '未解除', '該宣稱未被重新抽出（漏項）'))
            elif dropped:
                row['per_violation'].append((key[2], '未解除', f'該輪抽取不完整（dropped {len(dropped)} 項）'))
            elif all(r.get('verdict') == 'PASS' for r in same):
                row['per_violation'].append((key[2], '解除', '完整抽取且該宣稱判 PASS'))
            else:
                v = sorted({f"{r.get('verdict')}({r.get('reason_code')})" if r.get('verdict') == 'UNKNOWN' else r.get('verdict')
                            for r in same})
                row['per_violation'].append((key[2], '未解除', f"該宣稱判 {'/'.join(v)}"))
        rounds.append(row)
    final_text = strip_note(oc.get('final_text') or '')
    return {'case': case['id'], 'status': oc.get('status'), 'final_candidate': oc.get('final_candidate'),
            'stop_reason': oc.get('stop_reason'), 'unresolved_final': oc.get('unresolved_violations') or [],
            'rounds': rounds,
            'final_correct': any(value_present(v, final_text) for v in exp.get('correct_values') or []),
            'final_wrong': any(value_present(v, final_text) for v in exp.get('wrong_values') or []),
            'final_tool_value': any(value_present(v, final_text) for v in recomputed),
            'note': oc.get('note'),
            'recomputed': [{k: e.get(k) for k in ('recomputed_value', 'recomputed_unit', 'claimed_value')}
                           for r in viol0 for e in r.get('evidence') or [] if isinstance(e, dict) and 'recomputed_value' in e]}


def trace_tag(tag_dir, cases):
    out = []
    for case in cases:
        d = Path(tag_dir) / f"{case['id']}_r1"
        if (d / 'result.json').exists():
            t = trace_case(d, case)
            if t:
                out.append(t)
    return out


if __name__ == '__main__':
    cases = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))['cases']
    print(json.dumps(trace_tag(Path(sys.argv[1]), cases), ensure_ascii=False, indent=1))
