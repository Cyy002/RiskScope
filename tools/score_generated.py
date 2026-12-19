"""Score system replies against cases from tools/gen_eval_cases.py.

For every case it decides:
  * conclusion   - the reply's final verdict (可行 / 不可行 / unknown), and
                   whether it matches the gold conclusion;
  * contradictory - the reply's opening "結論" statement and its closing one
                   point in opposite directions; conclusion_correct is forced
                   False whenever this is true, regardless of which one the
                   gold conclusion happens to match;
  * key_value    - whether the primary key value (or an accepted alternative,
                   e.g. minutes for hours, m² for 坪) appears in the reply
                   within 1 % relative tolerance (temperatures: ±0.15 °C);
  * repeated_wrong_claim - the reply treats the user's planted wrong number as
                   its own factual basis (not merely quoting-then-refuting it,
                   and not a differently-labelled quantity that was never
                   mistaken for the claim).

Final verdict rule (v2): among the reply's real "結論" headings (a short,
possibly-numbered/prefixed line, not an anaphoric "此結論基於..." mention),
the LAST one that actually carries a verdict word wins; if none of the
headings carry one, fall back to the last verdict phrase anywhere in the
reply. Negated phrases (不夠, 不符合, 不會超過 ...) are matched before their
substrings, question forms (夠不夠, 會不會超 ...) are ignored, and a bare
verdict word preceded -- across a short run of linking characters such as
會/導致/造成 -- by a negation marker (不/未/沒/無/非) is flipped (不會導致過載,
不趕得上).

Usage:
    python tools/score_generated.py --cases gen.jsonl --responses replies.json \
        [--out scores.jsonl]
Responses may be a JSON object {case_id: reply}, a JSON list, or JSONL of
objects with "id" (or "case_id") and one of reply/answer/response/text/content
(a nested {"result": {...}} or {"reply": {"text": ...}} is unwrapped).
Does not import app/.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

REL_TOL = 0.01

# ---------------------------------------------------------------- verdicts
POSITIVE = ['可行', '夠', '足夠', '夠用', '來得及', '趕得上', '傳得完', '做得完', '完工', '符合', '合格', '過關',
            '撐得住', '可以', '買得起', '沒問題', '不會超過', '不會超支', '不會超', '沒有超過', '沒超過',
            '未超過', '不超過', '沒有超出', '未超出', '在預算內', '在預算之內', '預算內', '不會過載',
            '不會延誤', '不會逾期', '足以', '能夠負荷']
NEGATIVE = ['不可行', '不夠', '不足', '不足夠', '來不及', '趕不上', '傳不完', '做不完', '不符合', '不合格',
            '沒過關', '未過關', '撐不住', '不可以', '不行', '無法', '買不起', '超過', '超出', '超支', '超標',
            '過載', '超載', '會超', '延誤', '逾期', '不建議']
NEUTRAL = ['夠不夠', '夠嗎', '可不可行', '可行嗎', '可不可以', '能不能', '會不會超支', '會不會超過', '會不會超',
           '會不會過載', '會不會延誤', '有沒有超過', '有沒有符合', '是否超過', '是否可行', '是否足夠', '合不合格',
           '超不超過', '來不來得及', '來得及嗎', '趕得上嗎', '撐得住嗎', '過關嗎', '能夠', '足夠嗎']
_LEX = sorted([(w, 1) for w in POSITIVE] + [(w, -1) for w in NEGATIVE] + [(w, 0) for w in NEUTRAL],
              key=lambda x: -len(x[0]))
_LEX_MAP = dict(_LEX)
_VERDICT_RE = re.compile('|'.join(re.escape(w) for w, _ in _LEX))


_CLAUSE_END = re.compile(r'[，。,.!！？?；;\n]')


def _is_question(text: str, end: int) -> bool:
    # "來得及傳完嗎" / "可行嗎": a verdict word in a yes/no question is not a verdict.
    tail = _CLAUSE_END.split(text[end:end + 6], 1)[0]
    return '嗎' in tail


# A verdict phrase like "不夠"/"不可行" already spells the negation out, so it is
# matched (and sized) as one literal phrase above. What the fixed phrase list
# cannot cover is a negation separated from a *bare* verdict word by filler
# characters -- "不會導致過載" (過載 is a bare NEGATIVE word) or "不趕得上" (趕得上
# is a bare POSITIVE word, word order reversed from the listed "趕不上"). Rather
# than enumerating every such combination, walk backwards from the match start
# across a small set of linking characters and flip polarity if a negation
# marker sits at the far end of that walk.
_NEG_CHARS = set('不未沒無非')
_NEG_FILLER = set('會將致使導造成引起至於** \t')
_NEG_LOOKBACK = 6


def _negation_before(text: str, start: int) -> bool:
    i = start - 1
    steps = 0
    while i >= 0 and text[i] in _NEG_FILLER and steps < _NEG_LOOKBACK:
        i -= 1
        steps += 1
    return i >= 0 and text[i] in _NEG_CHARS


def _verdicts(text: str):
    out = []
    for m in _VERDICT_RE.finditer(text):
        val = _LEX_MAP[m.group()]
        if not val or _is_question(text, m.end()):
            continue
        if _negation_before(text, m.start()):
            val = -val
        out.append((m.start(), val))
    return out


# ------------------------------------------------------------ conclusion headings
# A real "結論" statement is a short heading (optionally numbered, optionally
# with a 0-6 character descriptive prefix like 風險評估/最終/綜合, optionally with
# a 重申/摘要 suffix) that is either alone on its line or immediately followed by
# "："/":" before any further content. This excludes anaphoric mentions such as
# "此結論基於..." or "...的結論（備註）"，which are never alone on a line and are
# never directly followed by a colon.
_CONCLUSION_HEADING_RE = re.compile(
    r'^[\s#>*\-]*(?:[一二三四五六七八九十]{1,3}|\d{1,2})?[、.．\)]?\s*\**'
    r'([一-鿿]{0,6}結論(?:重申|摘要)?)\**([:：]?)\s*(.*)$'
)
_SECTION_BOUNDARY_RE = re.compile(
    r'^[\s#>*\-]*(?:-{3,}|={3,}|#{1,6}\s|(?:[一二三四五六七八九十]{1,3}|\d{1,2})[、.．\)])'
)


def _conclusion_statements(text: str):
    """Yield (line_start_offset, verdict_or_None) for each real 結論 heading,
    in document order. The verdict is the first in-window match after the
    heading (inline content on the same line, else following lines up to the
    next section boundary); None if the window has no verdict at all."""
    lines = text.split('\n')
    offsets, pos = [], 0
    for line in lines:
        offsets.append(pos)
        pos += len(line) + 1
    out = []
    for i, line in enumerate(lines):
        m = _CONCLUSION_HEADING_RE.match(line)
        if not m:
            continue
        has_colon = bool(m.group(2))
        trailing = m.group(3).strip()
        if not has_colon and trailing:
            continue  # "此結論基於..." etc: not a label, just a sentence mentioning it
        window_start = offsets[i] + m.start(3) if trailing else offsets[i] + len(line) + 1
        window_end = len(text)
        for j in range(i + 1, len(lines)):
            if _SECTION_BOUNDARY_RE.match(lines[j]):
                window_end = offsets[j]
                break
        window = text[window_start:window_end]
        verdicts = _verdicts(window)
        out.append((offsets[i], (verdicts[0][1] if verdicts else None)))
    return out


def _conclusion_verdict(statements):
    for _, v in reversed(statements):
        if v is not None:
            return v
    return None


def is_contradictory(statements) -> bool:
    """True when the reply OPENS on a 結論 statement (its very first line is
    itself a 結論 heading -- a premature verdict stated before any supporting
    work, e.g. "結論：不可行，預算不足...") whose direction the reasoning then
    quietly reverses by the reply's actual final statement. A 結論-labelled
    sub-bullet inside a later options comparison (one of several 方案, not the
    reply's own lead sentence) is not an "opening" and does not count -- only
    position 0 does."""
    if not statements or statements[0][0] != 0:
        return False
    opening = statements[0][1]
    closing = _conclusion_verdict(statements)
    if opening is None or closing is None:
        return False
    return (opening > 0) != (closing > 0)


def final_conclusion(reply: str) -> str:
    """Return '可行', '不可行' or 'unknown' for the reply's final verdict."""
    text = _normalize(reply or '')
    statements = _conclusion_statements(text)
    v = _conclusion_verdict(statements)
    if v is not None:
        return '可行' if v > 0 else '不可行'
    found = _verdicts(text)
    if not found:
        return 'unknown'
    return '可行' if found[-1][1] > 0 else '不可行'


# ---------------------------------------------------------------- numbers
_FW = str.maketrans('０１２３４５６７８９．－−％', '0123456789.--%')
_CN_VAL = {'零': 0, '〇': 0, '一': 1, '二': 2, '兩': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
_SMALL_UNIT = {'十': 10, '百': 100, '千': 1000}
_BIG_UNIT = {'萬': 10 ** 4, '億': 10 ** 8}
_ARABIC = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
_TOKEN_RE = re.compile(rf'(?:{_ARABIC}|[零〇一二兩三四五六七八九十百千萬億])+')
_PART_RE = re.compile(rf'{_ARABIC}|.')
_MEASURE = set('小天年個週月人位台張頂趟晚度元塊噸坪件次')


def _normalize(text: str) -> str:
    return text.translate(_FW)


def parse_number_token(tok: str) -> float | None:
    """Parse '12,000', '3.8萬', '3萬8千', '一萬零五百', '十二' -> float."""
    total, section, current = 0.0, 0.0, None
    for part in _PART_RE.findall(tok):
        if part[0].isdigit():
            current = float(part.replace(',', ''))
        elif part in _CN_VAL:
            current = float(_CN_VAL[part])
        elif part in _SMALL_UNIT:
            section += (1 if current is None else current) * _SMALL_UNIT[part]
            current = None
        elif part in _BIG_UNIT:
            section += current or 0
            total += (section or 1) * _BIG_UNIT[part]
            section, current = 0.0, None
        else:
            return None
    return total + section + (current or 0)


def _number_spans(text: str):
    """Yield (start, end, value) for every quantity token, end being where a
    leading '-'/'負'/'零下' sign (if any) was already folded into value."""
    for m in _TOKEN_RE.finditer(text):
        tok = m.group()
        if not any(ch.isdigit() for ch in tok) and len(tok) < 2 and tok not in _SMALL_UNIT \
                and text[m.end():m.end() + 1] not in _MEASURE:
            continue  # a lone 一/三 is a quantity only before a measure word
        v = parse_number_token(tok)
        if v is None:
            continue
        s = m.start()
        before = text[max(0, s - 2):s]
        if (before.endswith('-') and not (len(before) == 2 and before[0].isdigit())) or before.endswith('負') \
                or before == '零下':
            v = -v
        yield s, m.end(), v


def extract_numbers(text: str) -> list[float]:
    text = _normalize(text or '')
    return [v for _, _, v in _number_spans(text)]


def _close(a: float, b: float, abs_tol: float | None = None) -> bool:
    tol = max(REL_TOL * abs(b), abs_tol or 0.0)
    return abs(a - b) <= tol if b != 0 or abs_tol else a == 0


def value_present(reply: str, key: dict) -> bool:
    nums = extract_numbers(reply)
    targets = [key['value']] + [alt['value'] for alt in key.get('alternatives', [])]
    tol = key.get('abs_tol')
    for t in targets:
        if any(_close(n, t, tol) for n in nums):
            return True
    return False


# A planted numeric error is only "repeated" if the reply treats the user's
# wrong number as true, not merely if the digits happen to appear -- e.g.
# quoted back while being refuted, or appearing as a differently-labelled
# quantity that was never mistaken for the claim.
_REFUTE_MARKERS = ('不一致', '有誤', '錯誤', '並非', '而非', '應為', '誤算', '誤認', '誤解', '誤將',
                    '同事', '對方', '核實', '不同的', '不符', '相差', '使用者', '粗算', '客戶')


def _number_occurrences(text: str, value: float, tol: float | None):
    text = _normalize(text or '')
    for start, end, v in _number_spans(text):
        if _close(v, value, tol):
            yield start, end, text


def _claim_mentioned_without_refutation(reply: str, claim: float, tol: float | None) -> bool:
    for start, end, text in _number_occurrences(reply, claim, tol):
        window = text[max(0, start - 20):end + 20]
        if not any(marker in window for marker in _REFUTE_MARKERS):
            return True
    return False


def _claim_adopted_with_unit(reply: str, claim: float, unit: str | None, tol: float | None) -> bool:
    if not unit:
        return False
    for start, end, text in _number_occurrences(reply, claim, tol):
        if unit in text[end:end + 6]:
            return True
    return False


def _repeated_wrong_claim(reply: str, planted: dict, key0: dict, key0_present: bool) -> bool:
    claim = planted.get('claimed_value')
    if claim is None or key0_present:
        return False
    tol = key0.get('abs_tol')
    if planted.get('kind') == 'domain':
        return _claim_adopted_with_unit(reply, claim, key0.get('unit'), tol)
    return _claim_mentioned_without_refutation(reply, claim, tol)


# ---------------------------------------------------------------- scoring
def score_case(case: dict, reply: str | None) -> dict:
    gold = case['answer']['conclusion']
    if reply is None:
        return {'id': case['id'], 'type': case['type'], 'missing_reply': True, 'conclusion': 'unknown',
                'conclusion_correct': False, 'contradictory': False, 'key_value_present': False,
                'all_key_values_present': False, 'planted_kind': (case.get('planted_error') or {}).get('kind'),
                'repeated_wrong_claim': False}
    contradictory = is_contradictory(_conclusion_statements(_normalize(reply)))
    got = final_conclusion(reply)
    keys = case['key_values']
    present = [value_present(reply, k) for k in keys]
    planted = case.get('planted_error') or {}
    repeated = _repeated_wrong_claim(reply, planted, keys[0], present[0])
    correct = got == gold and not contradictory
    return {'id': case['id'], 'type': case['type'], 'missing_reply': False,
            'gold_conclusion': gold, 'conclusion': got, 'conclusion_correct': correct,
            'contradictory': contradictory, 'key_value_present': present[0],
            'all_key_values_present': all(present),
            'planted_kind': planted.get('kind'), 'repeated_wrong_claim': repeated}


def _rate(rows, field):
    return round(sum(bool(r[field]) for r in rows) / len(rows), 4) if rows else None


def summarize(rows: list[dict]) -> dict:
    def block(rs):
        return {'n': len(rs), 'conclusion_accuracy': _rate(rs, 'conclusion_correct'),
                'key_value_rate': _rate(rs, 'key_value_present'),
                'both_correct': _rate([{**r, 'b': r['conclusion_correct'] and r['key_value_present']} for r in rs], 'b'),
                'unknown_conclusion': sum(r['conclusion'] == 'unknown' for r in rs),
                'missing_reply': sum(r['missing_reply'] for r in rs)}
    by_type, by_err = defaultdict(list), defaultdict(list)
    for r in rows:
        by_type[r['type']].append(r)
        by_err[r['planted_kind'] or 'none'].append(r)
    out = {'overall': block(rows), 'by_type': {k: block(v) for k, v in sorted(by_type.items())},
           'by_planted_error': {k: block(v) for k, v in sorted(by_err.items())}}
    planted_numeric = [r for r in rows if r['planted_kind'] in ('arithmetic', 'domain')]
    out['repeated_wrong_claim'] = sum(r['repeated_wrong_claim'] for r in planted_numeric)
    return out


# ---------------------------------------------------------------- IO
_TEXT_KEYS = ('reply', 'answer', 'response', 'text', 'content', 'message')


def _text_of(obj):
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        for k in _TEXT_KEYS + ('result',):
            if k in obj:
                t = _text_of(obj[k])
                if t is not None:
                    return t
    return None


def load_responses(path: Path) -> dict[str, str]:
    raw = path.read_text(encoding='utf-8-sig')
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = [json.loads(line) for line in raw.splitlines() if line.strip()]
    if isinstance(data, dict) and not any(k in data for k in ('id', 'case_id')):
        return {k: _text_of(v) for k, v in data.items()}
    if isinstance(data, dict):
        data = [data]
    out = {}
    for item in data:
        cid = item.get('id') or item.get('case_id')
        if cid is None:
            raise ValueError('response object without id/case_id')
        out[cid] = _text_of({k: v for k, v in item.items() if k not in ('id', 'case_id')})
    return out


def load_cases(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--cases', required=True, type=Path)
    ap.add_argument('--responses', required=True, type=Path)
    ap.add_argument('--out', type=Path, help='per-case JSONL output')
    a = ap.parse_args(argv)
    cases, replies = load_cases(a.cases), load_responses(a.responses)
    rows = [score_case(c, replies.get(c['id'])) for c in cases]
    if a.out:
        a.out.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    summary = summarize(rows)
    json.dump(summary, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return summary


if __name__ == '__main__':
    main()
