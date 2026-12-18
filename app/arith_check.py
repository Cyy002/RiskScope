"""Package U-7: deterministic check of the model's own written arithmetic.

Evidence (all recorded replies, 2026-12-18): the 8B model sometimes writes a
product or quotient and then a wrong result, e.g. "1,280 × 12 × 9 = 153,600"
(right: 138,240; held-out HO01 failed 3/3 in every version because of it),
"11,850 × 58 = 428,966" (687,300), "118 × 9900 = 11,148,000" (1,168,200).
Multiplying and dividing the numbers the model itself wrote is pure
arithmetic, so the program can check it without trusting any model value.

Precision over recall: only plain chains of × and ÷ between written numbers
(optionally followed by a count or money unit), a single '=' and a plain
result are checked; anything with parentheses, + or -, percentages, 萬,
exponents, or data-rate / power / time-of-transfer units is skipped (those
need unit semantics the program cannot see in a bare equation). On 880
recorded equations of this shape the check flagged 28, of which the clear
majority were real errors; the remaining shapes are excluded below.
"""
import re
from decimal import Decimal, InvalidOperation

_N = r'\d[\d,]*(?:\.\d+)?'
# units that do not change the arithmetic (counts, money, area, calendar time)
_SAFE_UNIT = r'(?:\s*(?:元|天|人|台|個|件|晚|趟|週|月|年|坪|次|箱|片|張|塊|組|小時/天|小時/日|天/週|元/月|元/坪|元/台|元/個|元/件|元/晚|元/趟|人時|工時))?'
_EXPR = re.compile(r'(' + _N + _SAFE_UNIT + r'(?:\s*[×*＊÷]\s*' + _N + _SAFE_UNIT + r'){1,4})\s*[=＝]\s*(' + _N + r')')
_BAD_BEFORE = set('×*＊÷/+-−－(（.,0123456789^¹²³⁴⁵⁶⁷⁸⁹⁰')
_BAD_AFTER = re.compile(r'^(?:[\d.,]|\s*[%萬億千¹²³⁰⁴⁵⁶⁷⁸⁹^×*＊÷/+\-−－]|\s*[^\s\d×*＊÷/+\-−－=。，；]{0,4}\s*[×*＊÷/+\-−－])')


def _dec(s):
    try:
        return Decimal(s.replace(',', ''))
    except InvalidOperation:
        return None


def _evaluate(lhs):
    val, op = None, '*'
    for tok in re.findall(_N + r'|[×*＊÷]', lhs):
        if tok[0].isdigit():
            x = _dec(tok)
            if x is None:
                return None
            if val is None:
                val = x
            elif op == '*':
                val = val * x
            else:
                if x == 0:
                    return None
                val = val / x
        else:
            op = '*' if tok in '×*＊' else '/'
    return val


def _fmt(v, like):
    """Format v the way the model wrote its (wrong) result."""
    decimals = len(like.split('.')[1]) if '.' in like else 0
    q = v.quantize(Decimal(1).scaleb(-decimals)) if decimals else v.quantize(Decimal(1))
    s = f'{q:,.{decimals}f}' if ',' in like else f'{q:.{decimals}f}'
    return s


def wrong_equations(text):
    """[(written_equation, wrong_result, correct_result_text)] for every
    checked equation whose stated result is off by more than 1% (and more
    than 0.5 absolute)."""
    out, seen = [], set()
    for m in _EXPR.finditer(text or ''):
        before = text[max(0, m.start() - 12):m.start()].rstrip()
        if before and before[-1] in _BAD_BEFORE:
            continue  # a tail of a longer chain ("29 × 10 × 4 = …" read from "10")
        if _BAD_AFTER.match(text[m.end():m.end() + 8]):
            continue
        lhs, rhs = m.group(1), m.group(2)
        if rhs.endswith(',') or '\n' in rhs:
            continue
        v, r = _evaluate(lhs), _dec(rhs)
        if v is None or r is None:
            continue
        if abs(v - r) > max(abs(r) * Decimal('0.011'), Decimal('0.51')):
            key = (re.sub(r'\s+', '', lhs), rhs)
            if key in seen:
                continue
            seen.add(key)
            out.append((re.sub(r'\s+', ' ', m.group(0)).strip(), rhs, _fmt(v, rhs)))
    return out


def repair_prompt(original_prompt, reply, wrong):
    facts = '；'.join(f'「{eq}」的正確結果是 {right}（不是 {bad}）' for eq, bad, right in wrong)
    return (original_prompt + '\n\n【你上一版回答的計算錯誤】程式逐一重算你寫出的算式後發現：' + facts +
            '。請改正這些計算，並把所有用到錯誤結果的後續數字與結論一併改正後，重新寫出完整回答；'
            '格式要求與上面相同，不要提到程式核對。\n\n【你上一版的回答】\n' + (reply or '')[-4000:])
