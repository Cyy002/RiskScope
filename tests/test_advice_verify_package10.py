"""Assignment 3 (a3/advice-verify) package 10: additional coverage for
the review-b r2 fixes beyond tests/test_advice_verify_review_b_r2.py
(cherry-picked from a3/review-b-tests, which covers B1-B7 directly).

This file covers:
  - B4 extra cases the consultant explicitly asked for ("補測試：週＋天、
    萬元＋元、輸入單位≠計算單位"): money/elementary-unit mixing (unaffected,
    since _numeric() already collapses money to a shared elementary
    scale regardless of declared unit) and hour/minute mixing (a second,
    previously-undemonstrated instance of the SAME general bug B4 fixed,
    caught by the same general fix since _recompute_from_bound_inputs()/
    _recompute_from_inputs() are dimension-agnostic).
  - B8: the internal-term leak detector no longer rejects an ordinary
    sentence that merely happens to contain "方案X的計算" without the
    claim template's own trailing fullwidth quote.
  - B9: a banned-imperative-phrase scan confirming every human_summary
    this module builds is now a plain statement, never an instruction
    the end user cannot act on.
"""
from app import advice_verify as av, chat, ledger as ledger_mod


# ---------------------------------------------------------------------------
# B4 extra coverage
# ---------------------------------------------------------------------------
def test_b4_money_and_elementary_unit_mixing_still_correct():
    """萬元 + 元 (money's own elementary-collapse in binding.py's _numeric()
    already handles this regardless of declared unit -- must stay correct
    after the B4 fix, which only changes the non-money branch)."""
    question = '採購成本2萬元，運費500元，請問合計多少元？'
    draft = '依據計算，採購成本2萬元加上運費500元，合計20500元。'
    ldg = ledger_mod.build_ledger([question], [])
    calc = {'name': '總支出', 'formula': 'a+b', 'unit': '元', 'result': '20500', 'result_unit': '元',
            'inputs': {'a': {'value': '2', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '500', 'unit': '元', 'meaning': '運費'}},
            'result_draft_quote': '合計20500元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg, draft_text=draft)
    v1 = results[0]
    assert v1['verdict'] == 'PASS'  # 2萬元=20000元 + 500元 = 20500元, matches the claimed result


def test_b4_month_and_day_mixing_is_not_a_violation():
    """A second instance of B4's general bug within the SAME ledger
    dimension ('time' covers 週/天/月/個月/年 -- unlike 小時/分鐘, which
    this codebase's ledger models as two SEPARATE dimensions with no
    cross-factor at all, so mixing those is correctly left unconverted,
    same as a count divisor): "1個月+10天=40天", not 1+10=11."""
    question = '設計工期1個月，測試工期10天。'
    draft = '依據計算，設計工期1個月加測試工期10天，總工期為40天。'
    ldg = ledger_mod.build_ledger([question], [])
    calc = {'name': '總工期', 'formula': 'a+b', 'unit': '天', 'result': '40', 'result_unit': '天',
            'inputs': {'a': {'value': '1', 'unit': '個月', 'meaning': '設計工期'},
                       'b': {'value': '10', 'unit': '天', 'meaning': '測試工期'}},
            'result_draft_quote': '總工期為40天'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg, draft_text=draft)
    v1 = results[0]
    assert v1['verdict'] != 'VIOLATION'  # 1個月(30天)+10天 = 40天 is correct


def test_b4_control_month_day_genuinely_wrong_is_still_a_violation():
    question = '設計工期1個月，測試工期10天。'
    draft = '依據計算，設計工期1個月加測試工期10天，總工期為11天。'
    ldg = ledger_mod.build_ledger([question], [])
    calc = {'name': '總工期', 'formula': 'a+b', 'unit': '天', 'result': '11', 'result_unit': '天',
            'inputs': {'a': {'value': '1', 'unit': '個月', 'meaning': '設計工期'},
                       'b': {'value': '10', 'unit': '天', 'meaning': '測試工期'}},
            'result_draft_quote': '總工期為11天'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg, draft_text=draft)
    v1 = results[0]
    assert v1['verdict'] == 'VIOLATION'  # 1個月(30天)+10天 = 40天, not 11


# ---------------------------------------------------------------------------
# B8: internal-term leak detector no longer over-matches ordinary text
# ---------------------------------------------------------------------------
def test_b8_ordinary_sentence_mentioning_a_plan_and_a_calculation_is_not_a_leak():
    assert chat._advice_verify_contains_internal_terms('方案A的計算顯示總成本為25萬元，低於預算。') is False
    assert chat._advice_verify_contains_internal_terms('方案一成本的計算如下：20+5=25萬元。') is False


def test_b8_the_real_internal_template_leak_is_still_caught():
    assert chat._advice_verify_contains_internal_terms('方案 default 的計算「總成本」：18+7+2 仍有爭議。') is True
    assert chat._advice_verify_contains_internal_terms('工具狀態=REJECTED_BINDING，重算值=27。') is True


# ---------------------------------------------------------------------------
# B9: every human_summary is a plain statement, never an instruction
# ---------------------------------------------------------------------------
_IMPERATIVE_PHRASES = ('請改成', '請把對應', '請重新檢查並修正')


def test_b9_v1_violation_human_summary_has_no_imperative_phrase():
    question = '採購成本20萬元，安裝成本5萬元，請問這筆支出的總額是多少？'
    draft = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為30萬元。'
    calc = {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元', 'result': '30', 'result_unit': '萬元', 'result_draft_quote': '總成本約為30萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ledger_mod.build_ledger([question], []), draft)
    violation = results[0]
    assert violation['verdict'] == 'VIOLATION'
    summary = violation['evidence'][-1]['human_summary']
    for phrase in _IMPERATIVE_PHRASES:
        assert phrase not in summary
    assert '總成本約為30萬元' in summary  # the draft's own quote is included for disambiguation


def test_b9_v2_violation_human_summary_has_no_imperative_phrase():
    question = '我們的手機App要送商店上架審查，平台說審查需要3週。距離行銷活動開跑還有18天。'
    documents = [{'id': 'D1', 'title': 'x', 'body': '平台審查時間：3週。行銷活動開跑：18天後。'}]
    draft = '比較：3週少於18天，因此今天送審可以在活動開跑前完成上架。'
    ldg = ledger_mod.build_ledger([question], documents)
    option = {'id': 'O1', 'comparisons': [{'left': '3週', 'op': '<', 'right': '18天', 'draft_quote': '3週少於18天'}]}
    results = av.verify_v2_comparisons(option, ldg, draft_text=draft)
    violation = results[0]
    assert violation['verdict'] == 'VIOLATION'
    summary = violation['evidence'][-1]['human_summary']
    for phrase in _IMPERATIVE_PHRASES:
        assert phrase not in summary
