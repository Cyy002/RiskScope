"""Package U-2: deterministic check of comparisons in the final verdict."""
from app import chat, config, verdict_check as v


def test_detects_backwards_comparison_with_same_unit():
    w = v.wrong_relations(v.verdict_paragraph('分析……\n最終結論：超支，總價為2,939,543.75元，超過預算328萬元。'))
    assert w and w[0][3] == '2,939,543.75 < 328萬'
    assert v.wrong_relations('最終結論：不可行，37天超過客戶要求的47天') 


def test_correct_or_unit_mismatched_comparisons_are_left_alone():
    for t in ['最終結論：可行，總費用為 72,000 元，小於主管批准的 80,000 元',
              '最終結論：可行，傳輸時間為 5,000 秒，小於限時的 2 小時（7,200 秒）',
              '最終結論：不合格，因實際測得溫度為 −10.56°C，高於規範要求的 −15°C。',
              '最終結論：合格，−18°C 低於 零下15°C。']:
        assert v.wrong_relations(v.verdict_paragraph(t)) == [], t


def test_only_final_paragraph_is_checked():
    assert v.verdict_paragraph('37天超過47天。沒有結論段') == ''


def test_negated_comparisons_are_not_falsely_flagged():
    # A32 review: '不超過'/'不大於'/'不高於'/'不多於'/'不超出'/'不少於'/'不低於' are all
    # common, CORRECT ways to state the opposite relation, but the bare GT/LT
    # words they're built from (超過/大於/...) have no leading negation check,
    # so e.g. "68,587.5 不超過 80,000" (true, 68,587.5 <= 80,000) was read as a
    # bare "超過" claim and flagged as a false "backwards comparison" -- which
    # would have triggered a pointless (at best) or corrupting (at worst)
    # repair call on an already-correct answer.
    for t in ['最終結論：可行，總價68,587.5元，不超過預算80,000元。',
              '最終結論：可行，65元不大於100元。',
              '最終結論：可行，60元不高於100元。',
              '最終結論：可行，60元不多於100元。',
              '最終結論：可行，65天不超出100天上限。',
              '最終結論：可行，150元不少於100元。',
              '最終結論：可行，150元不低於100元。',
              '最終結論：可行，65元沒有超過100元。',
              '最終結論：可行，65元沒超過100元。']:
        assert v.wrong_relations(v.verdict_paragraph(t)) == [], t


def test_negated_comparisons_that_are_genuinely_wrong_are_still_caught():
    # the negation check must flip the claimed direction, not just silence it
    w = v.wrong_relations(v.verdict_paragraph('最終結論：可行，總價100元不超過預算50元。'))
    assert w and w[0][3] == '100 > 50'


def _run(monkeypatch, replies, flag=True):
    calls = []

    def fake(prompt, timeout=None, **kw):
        calls.append(prompt)
        return replies[min(len(calls) - 1, len(replies) - 1)], {'status': 'success'}

    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', flag)
    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    text, status, _s, ctx = chat._generic_free_form_reply(None, 'p', {'documents': []}, '面積325m²、單價29,900元/坪、預算328萬元，超不超過？')
    return text, ctx, calls


BAD = '計算：325m² = 98.3125 坪，總價 2,939,543.75 元。\n\n最終結論：超支，總價為2,939,543.75元，超過預算328萬元。\n\n（以上部分數字為系統分析時推算）'


def test_repair_replaces_only_the_final_paragraph(monkeypatch):
    good = '最終結論：未超支，總價2,939,543.75元，小於預算328萬元。'
    text, ctx, calls = _run(monkeypatch, [BAD, good])
    assert len(calls) == 2 and '程式逐一核對' in calls[1]
    assert '未超支' in text and '超過預算328萬元' not in text and text.startswith('計算：')
    assert text.rstrip().endswith('（以上部分數字為系統分析時推算）')
    assert ctx['verdict_check']['repaired'] is True


def test_failed_repair_keeps_original(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BAD, '最終結論：超支，2,939,543.75元超過328萬元'])
    assert text == BAD and ctx['verdict_check']['repaired'] is False


def test_flag_off_single_call(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BAD], flag=False)
    assert len(calls) == 1 and text == BAD and 'verdict_check' not in ctx


def test_repair_uses_the_last_verdict_when_the_model_restates_it(monkeypatch):
    # A32 review: a repair reply that echoes the still-wrong line before
    # giving the corrected one ("最終結論：超支...\n\n最終結論：未超支...") used
    # to be spliced in from its FIRST occurrence (find(), not rfind()),
    # reintroducing both the old wrong statement and the new correct one --
    # the exact multi-verdict self-contradiction U-1b's keep_final_verdict
    # exists to prevent, just reintroduced one call later.
    restated = ('最終結論：超支，2,939,543.75元超過328萬元。\n\n'
                '最終結論：未超支，總價2,939,543.75元，小於預算328萬元。')
    text, ctx, calls = _run(monkeypatch, [BAD, restated])
    assert ctx['verdict_check']['repaired'] is True
    assert text.count('最終結論') == 1 and '超過328萬元' not in text and '未超支' in text


def test_repair_echoing_the_original_footnote_is_not_rejected_by_its_own_stray_figures(monkeypatch):
    # A32 review: validating against the whole raw `fixed` string (instead of
    # just its own verdict paragraph) meant that if the repair echoed the
    # original reply's "（以上部分數字…)" footnote verbatim, any stray digit
    # pattern in there could in principle trip a spurious comparison and veto
    # an otherwise-correct repair. Scoping to verdict_paragraph(fixed) (which
    # strips that same footnote, like the very first check on `text` does)
    # removes that risk.
    good_with_echoed_footer = ('最終結論：未超支，總價2,939,543.75元，小於預算328萬元。\n\n'
                                '（以上部分數字為系統分析時推算，包括：328萬元、低於54萬元，請自行核實後採用。）')
    text, ctx, calls = _run(monkeypatch, [BAD, good_with_echoed_footer])
    assert ctx['verdict_check']['repaired'] is True and '未超支' in text


def test_repair_with_unrelated_trailing_remark_safely_falls_back(monkeypatch):
    # Known, documented limitation (see _verdict_check_repair's comment): a
    # repair whose correct verdict is followed, in the SAME paragraph with no
    # footer/blank-line boundary, by unrelated prose containing its own bad
    # comparison has no reliable cut point -- the repair is discarded and the
    # ORIGINAL (still wrong) text is kept. This asserts that fallback stays
    # safe (the original, not some spliced-together mix) rather than silently
    # claiming the broader case is fixed.
    noisy = ('最終結論：未超支，總價2,939,543.75元，小於預算328萬元。'
             '順帶一提，上次的案子37天超過客戶要求的47天。')
    text, ctx, calls = _run(monkeypatch, [BAD, noisy])
    assert text == BAD and ctx['verdict_check']['repaired'] is False


def test_polarity_conflict_detected_and_negations_respected():
    assert v.polarity_conflict('最終結論：不可行，需要約 10.67 小時，小於 14 小時的時窗，因此 **夠**。') == ('夠', '不可行')
    for t in ['最終結論：可行，總費用 72,000 元，未超過預算，不會超支。',
              '最終結論：不可行，2人×6小時僅 60 人時，無法足夠支持需求',
              '最終結論：不會撐得住，變壓器過載',
              '最終結論：若 14:36 前出發則來得及，否則來不及。',
              '最終結論：不可行，自付金額不足。']:
        assert v.polarity_conflict(t) is None, t


CONFLICT = '計算：10.67 小時。\n\n最終結論：不可行，需要約 10.67 小時，小於 14 小時的時窗，因此夠。'


def test_conflict_repaired(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [CONFLICT, '最終結論：可行，約 10.67 小時，小於 14 小時的時窗。'])
    assert len(calls) == 2 and '相反的判斷' in calls[1]
    assert text.endswith('最終結論：可行，約 10.67 小時，小於 14 小時的時窗。') and ctx['verdict_check']['conflict'] == ['夠', '不可行']


def test_conflicting_repair_rejected(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [CONFLICT, '最終結論：不可行，但時間足夠'])
    assert text == CONFLICT and ctx['verdict_check']['repaired'] is False


def test_polarity_conflict_handles_double_negation_quotes_and_hedges():
    # A33 review: each of these is a real, correct (internally consistent)
    # sentence pattern that the original word-list scan would have
    # misjudged as a polarity conflict and sent off for a pointless (or
    # risky) repair call.
    for t in [
        '最終結論：並非不可行，而是可行。',                           # double negation ("並非X")
        '最終結論：並非不可行，雖然有些風險但可以執行。',
        '最終結論：可行，並非來不及，時間充裕。',
        '最終結論：可行，雖然同事說『不可行』但其實數字是夠的。',      # quoting someone else's claim
        '最終結論：視情況而定，資料齊全時可行，資料不足則不可行。',    # conditional wording not in the original trigger list
        '最終結論：可行，資料齊全時夠用，資料不全時則不足，需視情況而定。',
        '最終結論：可行，雖然無法確定確切的稅後金額，但保守估計仍在預算內。',  # 無法+確定: a numeric hedge, not infeasibility
        '最終結論：不合格，因為溫度超過規範且未達到最低合格線。',      # 合格線 is a noun, not a repeated positive claim
        '最終結論：可行，本方案不至於超支。',                         # 不至於超支: same family as 不會超支/未超支
    ]:
        assert v.polarity_conflict(t) is None, t
    # negation must flip/suppress the claim, not just silence the whole check:
    # a genuine conflict elsewhere in the same sentence is still caught.
    assert v.polarity_conflict(
        '最終結論：不可行，需要約 10.67 小時，小於 14 小時的時窗，因此 **夠**。') == ('夠', '不可行')


def test_polarity_conflict_and_wrong_relation_together_safely_falls_back(monkeypatch):
    # Known, documented limitation: when a verdict paragraph has BOTH a
    # backwards numeric comparison AND a polarity conflict, only one repair
    # call is made (wrong_relations takes priority; its prompt only
    # mentions the numeric issue), but the repair result is validated
    # against BOTH checks. A repair that correctly fixes just the numeric
    # issue it was asked about, while leaving the untouched polarity
    # conflict exactly as before, is therefore rejected as a whole. This is
    # safe (falls back to the original, not a partial splice) but not
    # maximally effective -- same trade-off as A32's unrelated-trailing-
    # remark case, not silently claimed as fixed here.
    both = ('計算：10.67 小時。\n\n最終結論：不可行，需要約 10.67 小時，小於 14 小時的時窗，因此夠，'
            '總價293.95萬元超過預算3,280,000元。\n\n（以上部分數字為系統分析時推算）')
    numeric_only_repair = ('最終結論：不可行，需要約10.67小時，小於14小時的時窗，因此夠，'
                            '總價293.95萬元小於預算3,280,000元。')
    text, ctx, calls = _run(monkeypatch, [both, numeric_only_repair])
    assert text == both and ctx['verdict_check']['repaired'] is False


def test_lacks_support():
    assert v.lacks_support('最終結論：可行。')
    assert v.lacks_support('最終結論：')
    assert not v.lacks_support('最終結論：可行，總費用 72,000 元 ＜ 預算 80,000 元。')
    assert not v.lacks_support('最終結論：資訊不足，無法判斷（缺少出發時間）。')
    assert not v.lacks_support('最終結論：超出本系統範圍，本系統不代為下單。')


BARE = '計算：總費用 72,000 元，預算 80,000 元。\n\n最終結論：可行。\n\n（以上部分數字為系統分析時推算）'


def test_bare_verdict_gets_supported(monkeypatch):
    good = '最終結論：可行，總費用 72,000 元 ＜ 預算 80,000 元。'
    text, ctx, calls = _run(monkeypatch, [BARE, good])
    assert len(calls) == 2 and '沒有寫出支持判斷的數字' in calls[1] and '72,000' in calls[1]
    assert '72,000 元 ＜ 預算 80,000 元' in text and text.rstrip().endswith('（以上部分數字為系統分析時推算）')
    assert ctx['verdict_check']['unsupported'] is True and ctx['verdict_check']['repaired'] is True


def test_still_bare_repair_rejected(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BARE, '最終結論：可行。'])
    assert text == BARE and ctx['verdict_check']['repaired'] is False


# --- package U-5 -----------------------------------------------------------
Q_CLAIM = '碳粉匣單價11850元，要採購58個，總預算只有58萬元，會不會超?（我自己算出來是428,966元，應該預算夠吧?）'


def test_claimed_figures_and_repeat_detection():
    assert v.claimed_figures(Q_CLAIM) == ['428966']
    assert v.claimed_figures('人力估算：5人 × 每日7.5小時') == []  # tiny counts are not claims
    assert v.repeats_user_claim(Q_CLAIM, '最終結論：可行   總採購成本 428,966 元 ＜ 預算上限 580,000 元') == '428966'
    assert v.repeats_user_claim(Q_CLAIM, '最終結論：不可行，687,300 元 ＞ 580,000 元，使用者的 428,966 元有誤。') is None
    assert v.repeats_user_claim('預算 58 萬元夠嗎？', '最終結論：可行，428,966 元 ＜ 580,000 元') is None


def test_u5_polarity_words_and_exclusions():
    assert v.polarity_conflict('最終結論：不可行，因為傳輸時間為 3440 秒，小於 5400 秒，因此是可以完成的。') == ('可以完成', '不可行')
    for t in ['最終結論：不可行，總人時不足，僅能完成 2160 小時，未達 2340 小時的目標',
              '最終結論：不可行，團隊在 4 週內最多只能完成 1,440 小時，不足所需的 1,630 小時',
              '最終結論：可行，變壓器容量足夠，但建議進行功率因數校正以避免過載風險。']:
        assert v.polarity_conflict(t) is None, t


def test_claim_repair_end_to_end(monkeypatch):
    calls = []
    bad = '分析……\n\n最終結論：可行   總採購成本 428,966 元 ＜ 預算上限 580,000 元'
    good = '最終結論：不可行，11,850 × 58 = 687,300 元 ＞ 預算 580,000 元，使用者的 428,966 元有誤。'

    def fake(prompt, timeout=None, **kw):
        calls.append(prompt)
        return (bad if len(calls) == 1 else good), {'status': 'success'}

    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', True)
    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    text, status, _s, ctx = chat._generic_free_form_reply(None, 'p', {'documents': []}, Q_CLAIM)
    assert len(calls) == 2 and '自己算出的數字 428966' in calls[1]
    assert '687,300' in text and ctx['verdict_check']['user_claim'] == '428966' and ctx['verdict_check']['repaired']


# --- package U-6 -----------------------------------------------------------
def test_polarity_of_and_majority():
    assert v.polarity_of('x\n最終結論：可行，72,000 元 ＜ 80,000 元。') == '+'
    assert v.polarity_of('x\n最終結論：不可行，23 天 ＞ 22 天。') == '-'
    assert v.polarity_of('x\n最終結論：資訊不足，無法判斷。') is None
    assert v.polarity_of('x\n最終結論：若 14:36 前出發則來得及，否則來不及。') is None
    a, b, c = '最終結論：可行。', '最終結論：不可行。', '最終結論：不可行，超過。'
    assert v.majority_index([a, b, c]) == 1
    assert v.majority_index([a, b]) == 0
    assert v.majority_index([b, a, a]) == 1


def _vote_run(monkeypatch, replies):
    calls = []

    def fake(prompt, timeout=None, options=None, **kw):
        calls.append(options)
        return replies[len(calls) - 1], {'status': 'success'}

    monkeypatch.setattr(config, 'RS_VERDICT_VOTE', True)
    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', False)
    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    text, status, _s, ctx = chat._generic_free_form_reply(None, 'p', {'documents': []}, '這個方案可行嗎？')
    return text, ctx, calls


def test_vote_agree_two_calls(monkeypatch):
    text, ctx, calls = _vote_run(monkeypatch, ['A\n最終結論：可行，1 元 ＜ 2 元。', 'B\n最終結論：可行，1 元 ＜ 2 元。'])
    assert len(calls) == 2 and text.startswith('A') and ctx['verdict_vote']['kept'] == 0


def test_vote_disagree_takes_majority(monkeypatch):
    text, ctx, calls = _vote_run(monkeypatch, ['A\n最終結論：可行。', 'B\n最終結論：不可行。', 'C\n最終結論：不可行，超過。'])
    assert len(calls) == 3 and text.startswith('B') and ctx['verdict_vote']['polarities'] == ['+', '-', '-']


def test_vote_flag_off_single_call(monkeypatch):
    monkeypatch.setattr(config, 'RS_VERDICT_VOTE', False)
    calls = []
    monkeypatch.setattr(chat, 'call_ollama', lambda p, timeout=None, options=None, **kw: (calls.append(1) or ('最終結論：可行。', {'status': 'success'})))
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', False)
    chat._generic_free_form_reply(None, 'p', {'documents': []}, '可行嗎？')
    assert len(calls) == 1


def test_verdict_check_reported_in_reasoning_diag(monkeypatch):
    """U-6b: chat_turn exposes verdict-check outcomes in llm_diagnostic.reasoning."""
    import inspect
    src = inspect.getsource(chat.chat_turn)
    assert "'verdict_check', 'verdict_vote', 'unit_reference'" in src


# --- package U-8 -----------------------------------------------------------
def test_empty_verdict_detection():
    assert v.empty_verdict('分析……\n\n最終結論：\n\n---\n【排程計算】\n不適用')
    assert v.empty_verdict('分析……\n最終結論：  ')
    assert v.empty_verdict('分析……\n### 最終結論：\n\n（以上部分數字為系統分析時推算）')
    assert not v.empty_verdict('分析……\n最終結論：可行，72,000 元 ＜ 80,000 元。\n\n---\n【排程計算】')
    assert not v.empty_verdict('沒有結論標籤的回覆')


def test_empty_verdict_repaired_and_rest_kept(monkeypatch):
    empty = '分析：總費用 72,000 元，預算 80,000 元。\n\n最終結論：\n\n---\n【排程計算】\n不適用'
    text, ctx, calls = _run(monkeypatch, [empty, '最終結論：可行，72,000 元 ＜ 80,000 元。'])
    assert len(calls) == 2 and '後面是空的' in calls[1]
    assert '最終結論：可行，72,000 元 ＜ 80,000 元。' in text and text.startswith('分析：') and '【排程計算】' in text
    assert ctx['verdict_check']['empty'] is True and ctx['verdict_check']['repaired'] is True


def test_full_analysis_rule_removed_u8b():
    # U-8's rule 0 cost 5/60 conclusions on seed 20261216 (hypothetical
    # conditions turned feasible cases infeasible) and doubled latency.
    from app import unit_reference as ur
    assert '完整寫出' not in ur.SINGLE_VERDICT_INSTRUCTION


def test_user_formula_not_claimed_u8b():
    from app import advice_verify as av
    q = '我算 4 + 3 + 2 = 9 天，來得及吧？'
    draft = '你算的 4 + 3 + 2 = 9 天忽略了 C。關鍵路徑 A→C→D：4 + 5 + 2 = 11 天，超過 10 天。'
    # the user's own formula paired with the draft's corrected total
    assert av._user_formula_not_claimed('4 + 3 + 2', '11', q, draft) is True
    # the draft really wrote the user's formula with this (wrong) result
    assert av._user_formula_not_claimed('4 + 3 + 2', '11', q, '4 + 3 + 2 = 11 天') is False
    # formula not from the user (RC2-style draft mistake) -> untouched
    assert av._user_formula_not_claimed('240 * 15', '3000', '日產能240件，作業15天', '合計可完成3000件') is False
    # variable-based formulas are not judged here
    assert av._user_formula_not_claimed('a * b', '7', 'a * b', 'x') is False


def test_relation_repair_without_numbers_is_rejected_u8d(monkeypatch):
    # HO08_2 (U-8): a wrong-comparison verdict was "repaired" into a bare
    # "最終結論：來得及" -- no number left to check, so it passed and flipped
    # the correct analysis. A repair must keep a supporting number.
    text, ctx, calls = _run(monkeypatch, [BAD, '最終結論：未超支'])
    assert len(calls) == 2 and ctx['verdict_check']['repaired'] is False
    assert '超過預算328萬元' in text


def test_relation_repair_to_insufficient_info_still_allowed_u8d(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BAD, '最終結論：資訊不足，無法判斷。缺少：坪數換算依據。'])
    assert ctx['verdict_check']['repaired'] is True and '資訊不足' in text
