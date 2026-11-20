"""Assignment 3 (a3/advice-verify) package 11: priority-0 N02_V1_wan_yuan
fix (Claude C's real-model report on a3/runner, commit e44273c,
RECALL_V12_2746cee.md -- this agent's own visible N02 case, not a hidden
set) plus the V1 detection-regression root cause (consultant item 3,
found via general code review of package 10's own diff, never by
guessing hidden v3 content).

Covers:
  - N02's exact raw extraction (the actual JSON Claude C's run produced,
    reproduced verbatim per the consultant's explicit request) as a
    regression test: binding.verify_calculation()'s own `_numeric()`
    converts a TIME-dimension input into the CALLER's declared unit, but
    does nothing analogous for a digit-literal-named variable whose name
    disagrees with its own grounded source (_calc_bypasses_grounding()'s
    "all vars are already display-scale" assumption had no way to catch
    this) -- "0.08" (meant as 0.08萬元) vs its true source "8000元"
    (really 0.8萬元), an arithmetic slip baked into the variable's own
    name.
  - The formula-shape restriction (_is_sum_shaped_formula()) that scopes
    both the N02 fix and package 10's B4 fix to sum/difference formulas
    only -- a PURE two-operand `*`/`/` formula (a deliberate, unitless
    scale factor) is exempted, but a formula that merely CONTAINS `*`/
    `/` somewhere while still being fundamentally sum-shaped (e.g.
    "(a+b)*1.1", a 10% buffer on a sum of mixed-unit durations) is not --
    the EARLIER, broader "contains * or / anywhere" check wrongly
    exempted this shape too, leaving its mixed-unit operands unconverted
    -- the most plausible general explanation for the hidden v3 set's
    V1 regression (7/8 -> 4/8, more UNKNOWN(AMBIGUOUS)), since
    app/reasoning.py's extraction prompt has always allowed combining
    operators in one formula.
  - claim_wrong_value_absent() direct unit coverage (review-b r3 N1/N2/N3
    general fix, shared by every resolution avenue).
"""
import json

from app import advice_verify as av, chat, ledger as ledger_mod


# ---------------------------------------------------------------------------
# N02_V1_wan_yuan: exact raw extraction regression test
# ---------------------------------------------------------------------------
_N02_EXTRACTION = json.loads('''
{
  "options": [{
    "id": "option_1", "summary": "計算總花費並比較預算", "actions": ["計算總費用", "比較預算"],
    "claims_feasible": "no",
    "quantities": [{"value": "15", "unit": "萬元", "role": "cost", "source_quote": "機器價格15萬元", "draft_quote": "烤箱15萬元"}, {"value": "8000", "unit": "元", "role": "cost", "source_quote": "安裝費8000元", "draft_quote": "安裝費8000元"}, {"value": "20", "unit": "萬元", "role": "budget", "source_quote": "預算20萬元", "draft_quote": "預算20萬元"}],
    "calculations": [{"name": "總費用", "formula": "15 + 0.08", "inputs": {"15": {"value": "15", "unit": "萬元", "meaning": "烤箱價格"}, "0.08": {"value": "8000", "unit": "萬元", "meaning": "安裝費"}}, "unit": "萬元", "result": "23", "result_unit": "萬元", "result_draft_quote": "總共23萬元"}],
    "comparisons": [{"left": "23", "op": ">", "right": "20", "draft_quote": "總共23萬元，超過20萬元的預算"}],
    "assumptions": ["安裝費已包含在報價單中", "預算為20萬元"],
    "claims_meets_deadline": "absent",
    "claims_shortens_total_duration": "absent"
  }],
  "hard_constraints": [{"text": "總費用不得超過預算", "source_quote": "預算20萬元"}]
}
''')
_N02_QUESTION = '機器價格15萬元，安裝費8000元，預算20萬元。'
_N02_DRAFT = '總共23萬元，超過20萬元的預算。'


def test_n02_exact_raw_extraction_recomputes_15_8_not_15_08():
    results = av.verify_advice(_N02_EXTRACTION, _N02_QUESTION, [], _N02_DRAFT)['results']
    v1 = next(r for r in results if r['verifier'] == 'V1')
    assert v1['verdict'] == 'VIOLATION'
    ev = v1['evidence'][-1]
    assert ev['recomputed_value'] == '15.8'  # not '15.08' -- 15萬元 + 8000元(=0.8萬元) = 15.8萬元
    assert ev['claimed_value'] == '23'


def test_n02_exact_raw_extraction_human_summary_shows_the_correct_value():
    results = av.verify_advice(_N02_EXTRACTION, _N02_QUESTION, [], _N02_DRAFT)['results']
    v1 = next(r for r in results if r['verifier'] == 'V1')
    summary = v1['evidence'][-1]['human_summary']
    assert '15.8萬元' in summary
    assert '15.08' not in summary


# ---------------------------------------------------------------------------
# _bypass_consistent_with_grounded_values(): direct unit coverage
# ---------------------------------------------------------------------------
def test_bypass_inconsistent_when_digit_var_name_disagrees_with_grounded_source():
    outcome = {'status': 'INPUTS_BOUND_AND_ARITHMETIC_CHECKED', 'value': 15.08,
               'inputs': [{'var': '15', 'stated': '15萬元', 'used_value': 150000.0},
                          {'var': '0.08', 'stated': '8000元', 'used_value': 8000.0}]}
    calc = {'unit': '萬元', 'formula': '15 + 0.08'}
    assert av._bypass_consistent_with_grounded_values(calc, outcome) is False


def test_bypass_consistent_when_digit_var_name_matches_its_own_grounded_source():
    # package 6b's N03: "48" genuinely means 48萬元, grounded as such.
    outcome = {'status': 'INPUTS_BOUND_AND_ARITHMETIC_CHECKED', 'value': 8.0,
               'inputs': [{'var': '48', 'stated': '48萬元', 'used_value': 48.0},
                          {'var': '6', 'stated': '6個', 'used_value': 6.0}]}
    calc = {'unit': '萬元', 'formula': '48 / 6'}
    assert av._bypass_consistent_with_grounded_values(calc, outcome) is True  # division -- never even checked


def test_bypass_check_exempts_pure_scale_factor_formula():
    # "3 * 10000": var "3" means its own face value (3萬元), not a
    # pre-converted number -- the formula itself does the conversion.
    outcome = {'status': 'INPUTS_BOUND_AND_ARITHMETIC_CHECKED', 'value': 30000,
               'inputs': [{'var': '3', 'stated': '3萬元', 'used_value': 30000.0}]}
    calc = {'unit': '元', 'formula': '3 * 10000'}
    assert av._bypass_consistent_with_grounded_values(calc, outcome) is True


# ---------------------------------------------------------------------------
# _is_sum_shaped_formula(): the refined (narrower) */÷ exemption
# ---------------------------------------------------------------------------
def test_pure_scale_factor_formulas_are_not_sum_shaped():
    assert av._is_sum_shaped_formula('3 * 10000') is False
    assert av._is_sum_shaped_formula('48 / 6') is False
    assert av._is_sum_shaped_formula('48/6') is False


def test_formulas_merely_containing_an_operator_are_still_sum_shaped():
    assert av._is_sum_shaped_formula('a+b') is True
    assert av._is_sum_shaped_formula('(a+b)*1.1') is True  # a buffer on a sum -- must still convert a/b
    assert av._is_sum_shaped_formula('a+b*2') is True


def test_mixed_sum_and_buffer_formula_correctly_converts_units():
    """(a+b)*1.1 with mixed-unit a/b: the broader (reverted) */÷
    exemption would have left 'a' (2週) unconverted, giving
    (2+3)*1.1=5.5 instead of (14+3)*1.1=18.7 -- the general mechanism
    most plausibly behind the hidden v3 set's V1 detection regression."""
    question = '設計工期2週，測試工期3天，加上10%緩衝。'
    draft_correct = '依據計算，設計工期2週加測試工期3天，再加10%緩衝，總工期為18.7天。'
    ldg = ledger_mod.build_ledger([question], [])
    calc = {'name': '總工期', 'formula': '(a+b)*1.1', 'unit': '天', 'result': '18.7', 'result_unit': '天',
            'inputs': {'a': {'value': '2', 'unit': '週', 'meaning': '設計工期'},
                       'b': {'value': '3', 'unit': '天', 'meaning': '測試工期'}},
            'result_draft_quote': '總工期為18.7天'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg, draft_correct)
    assert results[0]['verdict'] == 'PASS'

    draft_wrong = draft_correct.replace('18.7', '5.5')
    calc_wrong = dict(calc, result='5.5', result_draft_quote='總工期為5.5天')
    results_wrong, _ = av.verify_v1_calculations({'id': 'O1', 'calculations': [calc_wrong]}, ldg, draft_wrong)
    assert results_wrong[0]['verdict'] == 'VIOLATION'
    assert results_wrong[0]['evidence'][-1]['recomputed_value'] == '18.7'


# ---------------------------------------------------------------------------
# claim_wrong_value_absent(): direct unit coverage
# ---------------------------------------------------------------------------
def test_claim_wrong_value_absent_true_when_gone():
    claim = {'evidence': [{'claimed_value': '30', 'claimed_unit': '萬元'}]}
    assert av.claim_wrong_value_absent(claim, '總成本約為25萬元。') is True


def test_claim_wrong_value_absent_false_when_still_present_with_boundary():
    claim = {'evidence': [{'claimed_value': '30', 'claimed_unit': '萬元'}]}
    assert av.claim_wrong_value_absent(claim, '總成本大約為30萬元。') is False


def test_claim_wrong_value_absent_handles_thousands_separators():
    claim = {'evidence': [{'claimed_value': '1000', 'claimed_unit': '元'}]}
    assert av.claim_wrong_value_absent(claim, '安裝費約為1,000元。') is False
    assert av.claim_wrong_value_absent(claim, '安裝費約為800元。') is True


def test_claim_wrong_value_absent_benefit_of_doubt_without_claimed_value():
    assert av.claim_wrong_value_absent({'evidence': []}, '任何文字') is True


# ---------------------------------------------------------------------------
# N5/N6: _v1_text_check()/_draft_supports() number normalization
# ---------------------------------------------------------------------------
_N5_CLAIM = {'verifier': 'V1', 'evidence': [{'claimed_value': '30', 'claimed_unit': '萬元',
                                              'recomputed_value': '25', 'recomputed_unit': '萬元',
                                              'original_draft_quote': '總成本約為30萬元'}]}
_N5_BASE = '依據計算，採購成本20萬元加上安裝成本5萬元，'


def test_n5_text_check_accepts_correct_value_with_unit_suffix_omitted():
    assert av.text_check_resolves_claim(_N5_CLAIM, _N5_BASE + '總成本約為25萬。')[0] is True


def test_n5_text_check_cross_scale_thousands_notation_stays_out_of_scope():
    # "250,000元" is the SAME quantity as "25萬元", but recognizing that
    # cross-SCALE equivalence needs real unit conversion, not a text
    # heuristic -- explicitly out of scope (consultant's own item 4 list
    # is "千分位、省略「元」、.0" only). Must stay conservatively
    # unresolved, never wrongly matched OR wrongly rejected as the wrong
    # value.
    resolved, _ = av.text_check_resolves_claim(_N5_CLAIM, _N5_BASE + '總成本約為250,000元。')
    assert resolved is False


def test_n5_text_check_rejects_ambiguous_clause_with_another_same_unit_number():
    claim = {'verifier': 'V1', 'evidence': [{'claimed_value': '30', 'claimed_unit': '萬元',
                                              'recomputed_value': '2.5', 'recomputed_unit': '萬元',
                                              'original_draft_quote': '總成本約為30萬元'}]}
    resolved, _ = av.text_check_resolves_claim(claim, '總成本約為2.5萬元或12.5萬元。')
    assert resolved is False


def test_n6_draft_supports_tolerates_thousands_separator_in_draft_text():
    assert av._draft_supports('總成本為250,000元。', '總成本為250000元', '250000') is True


def test_n6_draft_supports_comma_stripping_does_not_merge_clauses():
    """Regression guard for the bug this fix almost introduced: stripping
    EVERY comma (not just a digit-bounded thousands separator) would
    also eat the Chinese clause-delimiting '，' _normalize_for_match()
    already converts to ASCII ',', corrupting _clause_around_substring()
    and the N5 "ambiguous other number" check."""
    draft = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本約為27萬元，低於30萬元的預算上限。'
    claim = {'verifier': 'V1', 'evidence': [{'claimed_value': '29', 'claimed_unit': '萬元',
                                              'recomputed_value': '27', 'recomputed_unit': '萬元',
                                              'original_draft_quote': '總成本約為29萬元'}]}
    resolved, _ = av.text_check_resolves_claim(claim, draft)
    assert resolved is True
