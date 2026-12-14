"""Package U-2: deterministic check of numeric comparisons in the final verdict.

Evidence (60 fresh generated questions, 2026-12-14): some replies computed the
right numbers and then stated the comparison backwards ("2,939,543.75 元，超過
預算 328 萬元"; baseline: "37 天…超過客戶要求的 47 天"). Comparing two numbers
the model itself wrote is pure arithmetic, so the program can check it
without trusting any model-made value. Only the final-verdict paragraph is
checked (precision over recall); a wrong relation triggers one short repair
call that rewrites that paragraph, with the program's correct relation given.
"""
import re
from decimal import Decimal, InvalidOperation

_NUM = r'((?:[-−－]|零下\s*)?[0-9０-９][0-9０-９,，]*(?:[.．][0-9０-９]+)?)\s*(萬|億|千)?'
_UNIT = r'\s*(元|天|小時|分鐘|秒|kW|kVA|KW|KVA|人時|°C|℃|°F|℉|%|個|台|件|GB|TB|MB|坪|m²|平方公尺)?'
_GT = r'(?:超過|大於|高於|多於|超出|>|＞)'
_LT = r'(?:小於|低於|少於|不到|未超過|未達|<|＜)'
# "A … 超過 … B": A and B within one clause (no sentence break between them)
_PAIR = re.compile(_NUM + _UNIT + r'[^。；;\n0-9０-９]{0,12}?(' + _GT + '|' + _LT + r')[^。；;\n0-9０-９]{0,12}?' + _NUM + _UNIT)
_MULT = {'萬': Decimal(10000), '億': Decimal(100000000), '千': Decimal(1000)}
_FW = str.maketrans('０１２３４５６７８９．，', '0123456789.,')

# "不到"/"未超過"/"未達" are already complete, self-contained negated phrases in
# _LT above. The bare words (超過/大於/高於/多於/超出/小於/低於/少於) are not --
# "不超過"/"不大於"/"不高於"/"不多於"/"不超出"/"不少於"/"不低於" are all common,
# correct ways to state the OPPOSITE relation, but the regex above matches just
# "超過"/... starting right after the "不", silently dropping the negation and
# reporting a real "68,587.5 不超過 80,000" (true, 68,587.5 <= 80,000) as a
# false "backwards comparison". Checked once by looking at the character(s)
# immediately before the matched word, never applied twice to the
# already-negated compounds above.
_NEGATABLE = {'超過', '大於', '高於', '多於', '超出', '小於', '低於', '少於'}
_NEG_PREFIX_RE = re.compile(r'(?:不|未|沒有|沒)$')


def _val(num, mult):
    neg = num.startswith(('-', '−', '－', '零下'))
    num = num.lstrip('-−－').replace('零下', '').strip()
    try:
        v = Decimal(num.translate(_FW).replace(',', ''))
        v = -v if neg else v
    except InvalidOperation:
        return None
    return v * _MULT[mult] if mult else v


def verdict_paragraph(text):
    i = (text or '').rfind('最終結論')
    if i < 0:
        return ''
    para = text[i:]
    # stop at the system's own appended footnote, if any
    j = para.find('（以上部分數字')
    return para[:j] if j >= 0 else para


def wrong_relations(paragraph):
    """[(a_text, word, b_text, correct_relation_text)] for every stated
    comparison between two numbers in `paragraph` that is arithmetically false."""
    out = []
    for m in _PAIR.finditer(paragraph or ''):
        a, am, ua, word, b, bm, ub = (m.group(1), m.group(2), m.group(3), m.group(4),
                                      m.group(5), m.group(6), m.group(7))
        if not ua or not ub or ua.lower() != ub.lower():
            # only compare two quantities that visibly carry the same unit
            continue
        va, vb = _val(a, am), _val(b, bm)
        if va is None or vb is None:
            continue
        claims_gt = re.fullmatch(_GT, word) is not None
        if word in _NEGATABLE and _NEG_PREFIX_RE.search(paragraph[:m.start(4)]):
            claims_gt = not claims_gt
        ok = va > vb if claims_gt else va < vb
        if not ok:
            rel = '>' if va > vb else ('<' if va < vb else '=')
            out.append((a + (am or ''), word, b + (bm or ''), f'{a}{am or ""} {rel} {b}{bm or ""}'))
    return out


def repair_prompt(question, reply_paragraph, wrong):
    facts = '；'.join(f'你寫「{a} {w} {b}」，但實際上 {c}' for a, w, b, c in wrong)
    return ('以下是你對使用者問題的回答中「最終結論」段落。程式逐一核對數字大小後發現比較方向寫錯：'
            f'{facts}。\n\n使用者問題：{question}\n\n原本的最終結論段落：\n{reply_paragraph}\n\n'
            '請依正確的大小關係重新判斷，只輸出改正後的最終結論段落，第一行以「最終結論：」開頭，'
            '寫出明確判斷與支持判斷的關鍵數字；不要重複分析過程，也不要提到程式核對。')
