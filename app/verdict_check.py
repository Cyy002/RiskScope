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


# ---------------------------------------------------------------------------
# Package U-2b: the first sentence of the final verdict must not assert both
# a positive and a negative judgement (real case: "最終結論：不可行，…需要約
# 10.67 小時，小於 14 小時的時窗，因此夠。"). Conditional sentences are skipped.
_POS_NEGATED = ('不會超支', '未超支', '沒有超支', '不至於超支', '不會過載', '未過載', '不至於過載',
                '不會超過', '未超過', '不超過')
_NEG_WORDS = ('不可行', '不合格', '來不及', '趕不上', '不夠', '不足', '撐不住', '無法', '不能', '超支', '過載')
_POS_WORDS = ('可行', '合格', '來得及', '趕得上', '足夠', '夠', '撐得住', '可以完成', '能夠完成', '能完成', '可完成', '傳得完')
_LIMITING_RE = re.compile(r'(僅|只|最多|才|頂多)\S{0,2}$')
_CONDITIONAL = re.compile(r'(若|如果|假設|除非|條件|前提|否則|但若|一旦|視.{0,6}而定|視情況|端看|取決於|分情況)')
# A28–A31 review (double negation): "並非不可行"/"並非來不及" asserts the OPPOSITE
# of the bare word that follows -- counting it as that word's own polarity is
# exactly backwards.
_DOUBLE_NEG_RE = re.compile(r'(並非|並不是|絕非|從不|從來不)$')
# A28 review: a reply routinely quotes the user's/colleague's original (often
# wrong) claim before refuting it ("同事說『不可行』但其實夠的") -- a quoted
# mention is not the system's own assertion.
_QUOTE_RE = re.compile(r'[『「"“][^』」"”]{0,12}[』」"”]')
# "無法"/"不能" are the two bare NEG words generic enough to prefix almost any
# verb, not just a feasibility claim -- "無法確定/確認/得知/保證/估計…" hedges
# about NUMERIC certainty, not about whether the plan itself works.
_EPISTEMIC_HEDGE_RE = re.compile(r'(確定|確認|得知|保證|估計|算出|預測|排除)')


def first_verdict_sentence(paragraph):
    p = re.sub(r'^\W*最終結論\W*', '', paragraph or '')
    m = re.search(r'[。！\n]', p.strip())
    return p.strip()[:m.start()] if m else p.strip()


def _strip_quotes(s):
    return _QUOTE_RE.sub(lambda m: '＿' * len(m.group()), s)


def polarity_conflict(paragraph):
    """(positive_word, negative_word) when the first verdict sentence says
    both, else None."""
    s = first_verdict_sentence(paragraph).replace('*', '')
    if not s or _CONDITIONAL.search(s):
        return None
    masked = _strip_quotes(s)
    pos = neg = None
    for w in _POS_NEGATED:
        if w in masked:
            pos = pos or w
            masked = masked.replace(w, '＿' * len(w))
    for w in _NEG_WORDS:
        for m in re.finditer(re.escape(w), masked):
            # Context is read from `s` (the real, pre-mask text), not
            # `masked` -- every substitution above preserves length, so
            # positions still line up, but by now `masked` may have already
            # blanked out an earlier NEG_WORDS match (e.g. 無法 immediately
            # before 足夠, checked in the POS_WORDS pass below) that the
            # exclusion checks still need to see.
            before = s[max(0, m.start() - 4):m.start()]
            if _DOUBLE_NEG_RE.search(before):
                continue  # "並非不可行": asserts the opposite, not a NEG claim
            if re.search(r'(避免|防止|預防|以免|降低|減少)\S{0,2}$', before):
                continue  # "避免過載風險": a precaution, not a negative verdict (U-5)
            if w in ('無法', '不能') and _EPISTEMIC_HEDGE_RE.match(s[m.end():m.end() + 2]):
                continue  # "無法確定/確認/...": a numeric hedge, not infeasibility
            neg = neg or w
        masked = masked.replace(w, '＿' * len(w))
    for w in _POS_WORDS:
        for m in re.finditer(re.escape(w), masked):
            before = s[max(0, m.start() - 4):m.start()]
            after = s[m.end():m.end() + 2]
            if re.search(r'(是否|無法|不會|不能|不)$', before) or re.search(r'(是否|無法)', before) \
                    or _DOUBLE_NEG_RE.search(before) or _LIMITING_RE.search(before):
                continue  # "無法足夠" / "是否可行" / "不會撐得住" / "並非不可行": not a positive claim
            if w == '合格' and re.match(r'(線|證|率|標準|者)', after):
                continue  # "合格線/合格證/合格率": a noun, not an assertion
            pos = pos or w
        masked = masked.replace(w, '＿' * len(w))
    return (pos, neg) if pos and neg else None


def conflict_prompt(question, reply_paragraph, conflict):
    pos, neg = conflict
    return ('以下是你對使用者問題的回答中「最終結論」段落。程式發現這段的第一句同時寫了相反的判斷'
            f'（「{neg}」與「{pos}」）。\n\n使用者問題：{question}\n\n原本的最終結論段落：\n{reply_paragraph}\n\n'
            '請依你在這段中寫出的數字與大小關係，給出一個一致的判斷；只輸出改正後的最終結論段落，'
            '第一行以「最終結論：」開頭，寫出明確判斷與支持判斷的關鍵數字；不要提到程式核對。')


# ---------------------------------------------------------------------------
# Package U-3: a final verdict must carry the number(s) it rests on.
# Real U-2b run (seed 20261215): 7 of 13 imperfect replies ended with a bare
# "最終結論：可行。" (or an empty verdict) although the analysis above had
# computed the deciding figure; a user cannot check such a verdict, and the
# missing figure is also where wrong verdicts hide. The repair asks the model
# to restate the verdict from ITS OWN analysis (no number from the program),
# with both sides of the comparison in the threshold's unit.
_NO_NUMBER_OK = re.compile(r'(資訊不足|無法判斷|超出本系統範圍|超出系統範圍)')
_DIGIT = re.compile(r'[0-9０-９]')


def lacks_support(paragraph):
    """True when the verdict paragraph states a judgement without any number
    (or is empty). Verdicts that are explicitly 'information missing' or
    'out of scope' need no number."""
    body = re.sub(r'^\W*最終結論\W*', '', paragraph or '').strip()
    if _NO_NUMBER_OK.search(body):
        return False
    return not _DIGIT.search(body)


def support_prompt(question, reply_text, reply_paragraph):
    analysis = (reply_text or '')[-3000:]
    return ('以下是你對使用者問題的完整回答（節錄最後部分），其中「最終結論」只寫了判斷、沒有寫出支持判斷的數字。'
            f'\n\n使用者問題：{question}\n\n你的回答：\n{analysis}\n\n原本的最終結論段落：\n{reply_paragraph}\n\n'
            '請只根據你在上面分析中已經算出的數字，重寫最終結論段落：第一行以「最終結論：」開頭並給出明確判斷，'
            '接著寫出決定判斷的關鍵數字，並把計算結果換成與題目門檻（期限、預算、上限或規範值）相同的單位，'
            '以「A ＞ B」或「A ＜ B」的形式和門檻比較；若比較結果與原判斷不同，以數字為準。'
            '不要新增分析中沒有的數字，不要提到程式核對。')


# ---------------------------------------------------------------------------
# Package U-5: the final verdict must not rest on a figure the USER computed.
# Real U-3 run (seed 20261215, 00028): the user wrote "我自己算出來是428,966元"
# (wrong; the right total is 687,300) and the verdict compared exactly that
# figure with the budget. Whether a user's own arithmetic is right is unknown,
# so when the verdict paragraph repeats such a claimed figure without calling
# it wrong, one repair call asks for an independent recomputation from the
# question's original data.
_CLAIM_RE = re.compile(r'(算出來|算出|算起來|算是|粗算|估算|估計|試算|算了一下|說是|說|認為|結果是|大概是)'
                       r'[^0-9０-９。？?！!\n]{0,6}' + _NUM)
_DISMISSED = re.compile(r'(有誤|錯誤|不正確|算錯|不對|誤算|並非|不是正確)')


def _norm(num):
    return num.translate(_FW).replace(',', '').lstrip('-−－').rstrip('.')


def claimed_figures(question):
    """Numbers the user presents as their own (or a colleague's) result."""
    out = []
    for m in _CLAIM_RE.finditer(question or ''):
        n = _norm(m.group(2))
        if n and len(n.replace('.', '')) >= 3 and n not in out:  # skip tiny counts like "5人"
            out.append(n)
    return out


def repeats_user_claim(question, paragraph):
    """The claimed figure the verdict paragraph relies on, or None. A
    paragraph that explicitly calls the user's figure wrong is fine."""
    claims = claimed_figures(question)
    if not claims or not paragraph or _DISMISSED.search(paragraph):
        return None
    nums = {_norm(m.group(1)) for m in re.finditer(_NUM, paragraph)}
    for c in claims:
        if c in nums:
            return c
    return None


def claim_prompt(question, reply_text, reply_paragraph, claim):
    analysis = (reply_text or '')[-3000:]
    return (f'以下是你對使用者問題的回答。你的最終結論直接採用了使用者（或其同事）自己算出的數字 {claim}，'
            '但這個數字是否正確尚未經過驗證。\n\n'
            f'使用者問題：{question}\n\n你的回答（節錄）：\n{analysis}\n\n原本的最終結論段落：\n{reply_paragraph}\n\n'
            '請只用題目給的原始數據（不要用使用者算出的結果）一步一步重新計算決定判斷的數字，'
            '然後重寫最終結論段落：第一行以「最終結論：」開頭並給出明確判斷，寫出你自己算出的關鍵數字，'
            '換成與門檻相同的單位，以「A ＞ B」或「A ＜ B」和門檻比較；若你算出的數字與使用者的不同，'
            '指出使用者的數字有誤。只輸出最終結論段落，不要提到程式核對。')


# ---------------------------------------------------------------------------
# Package U-6: answer-level self-consistency on the final verdict.
def polarity_of(text):
    """'+', '-', or None (no verdict, conditional, mixed, missing info, out of
    scope) for the final-verdict paragraph of `text`."""
    para = verdict_paragraph(text or '')
    if not para:
        return None
    s = first_verdict_sentence(para).replace('*', '')
    if not s or _CONDITIONAL.search(s) or _NO_NUMBER_OK.search(s) or polarity_conflict(para):
        return None
    masked = _strip_quotes(s)
    for w in _POS_NEGATED:
        if w in masked:
            return '+'
    for w in _NEG_WORDS:
        for m in re.finditer(re.escape(w), masked):
            before = s[max(0, m.start() - 4):m.start()]
            if _DOUBLE_NEG_RE.search(before) or re.search(r'(避免|防止|預防|以免|降低|減少)\S{0,2}$', before):
                continue
            if w in ('無法', '不能') and _EPISTEMIC_HEDGE_RE.match(s[m.end():m.end() + 2]):
                continue
            return '-'
    for w in _POS_WORDS:
        if w in masked:
            return '+'
    return None


def majority_index(texts):
    """Index of the reply to keep: the first reply whose verdict polarity is
    the majority among replies that have one; 0 when there is no majority."""
    pols = [polarity_of(t) for t in texts]
    votes = [p for p in pols if p]
    if not votes:
        return 0
    plus, minus = votes.count('+'), votes.count('-')
    if plus == minus:
        return 0
    win = '+' if plus > minus else '-'
    return pols.index(win)


# ---------------------------------------------------------------------------
# Package U-8: an empty final verdict. C's grading of the Assignment-3 blind
# set (A3BLIND_FINAL.md) found several replies whose "最終結論：" label was
# followed directly by the next section or by nothing. Only the text up to the
# next heading / separator / footer counts as the verdict body here.
_SECTION_BREAK = re.compile(r'\n\s*(?:#{1,6}\s|-{3,}|【|（以上部分數字)')


def empty_verdict(text):
    """True when the last 最終結論 label has no judgement before the next
    section break (or the end of the reply)."""
    t = text or ''
    i = t.rfind('最終結論')
    if i < 0:
        return False
    body = t[i + len('最終結論'):]
    m = _SECTION_BREAK.search(body)
    if m:
        body = body[:m.start()]
    core = re.sub(r'[\s*#>：:。，,、\-—_()（）]', '', body)
    return len(core) < 2


def empty_prompt(question, reply_text):
    analysis = (reply_text or '')[-3500:]
    return ('以下是你對使用者問題的回答（節錄最後部分），其中「最終結論：」後面是空的。'
            f'\n\n使用者問題：{question}\n\n你的回答：\n{analysis}\n\n'
            '請依你上面的分析，只輸出最終結論段落：第一行以「最終結論：」開頭並給出明確判斷'
            '（或「資訊不足，無法判斷」並列出缺少的資訊、或「超出本系統範圍」），'
            '有數字時寫出決定判斷的關鍵數字並和門檻比較；不要新增分析中沒有的數字，不要提到程式核對。')
