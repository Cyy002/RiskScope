"""Unit tests for app/advice_verify.py (Assignment 3, phase 2 package A).

Every scenario here is hand-authored and synthetic -- none of it reuses any
BENCHMARK_CASES (BB*) or HUMAN_REVIEW (HA*) question, document, number, or
case id, and no test calls a model or opens a network connection (this
module never does either; see test_advice_verify_makes_no_network_calls and
test_module_source_has_no_benchmark_case_references below for enforcement).
"""
from decimal import Decimal
import re

from app import advice_verify as av
from app.ledger import build_ledger


# ---------------------------------------------------------------------------
# V1: calculations
# ---------------------------------------------------------------------------
def test_v1_pass_when_inputs_are_uniquely_grounded_and_arithmetic_checks_out():
    ldg = build_ledger(['採購成本為20萬元，安裝成本為5萬元。'], [])
    calc = {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, verified = av.verify_v1_calculations(option, ldg)
    assert len(results) == 1
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None
    assert results[0]['evidence']  # not empty, not just model prose
    # Package 3 fix (Codex review R1/R2): verified_values now carries the
    # recomputed value's own dimension/display/unit, not a bare float in
    # binding.py's internal (elementary-for-money) scale.
    assert verified['total_cost'] == {'canonical': Decimal('250000'), 'dimension': 'money',
                                       'display': Decimal('25'), 'unit': '萬元'}


def test_v1_unknown_ambiguous_when_declared_meaning_does_not_match_source():
    # Package 3 ruling: REJECTED_BINDING is no longer a VIOLATION at all --
    # it proves the EXTRACTION's grounding failed (a declared `meaning`
    # that doesn't overlap the source), not that the draft's own
    # conclusion is wrong (was VIOLATION under packages 1-2; see report for
    # why this changed -- real SMOKE_2c false positives).
    ldg = build_ledger(['安裝成本為6萬元。'], [])
    calc = {'name': 'bad_meaning', 'formula': 'a*2',
            'inputs': {'a': {'value': '6', 'unit': '萬元', 'meaning': '完全不相關的文字片語'}},
            'unit': '萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, verified = av.verify_v1_calculations(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    assert results[0]['evidence'][0]['status'] == 'REJECTED_BINDING'
    assert verified == {}


def test_v1_unknown_out_of_scope_when_formula_contains_a_comparison_operator():
    # Package 3 fix (consultant ruling): a formula with a comparison
    # operator is a mis-extracted comparisons[] entry, not a calculation --
    # real SMOKE_2c example: formula="總工期 > 最終交期".
    ldg = build_ledger(['總工期為10天，期限是8天。'], [])
    calc = {'name': 'cmp', 'formula': '總工期 > 期限',
            'inputs': {'總工期': {'value': '10', 'unit': '天', 'meaning': '總工期'},
                       '期限': {'value': '8', 'unit': '天', 'meaning': '期限'}},
            'unit': '天'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, verified = av.verify_v1_calculations(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'OUT_OF_SCOPE'
    assert verified == {}


def test_v1_unknown_ambiguous_when_arithmetic_cannot_be_evaluated():
    # Second package revision: ARITHMETIC_FAILED can no longer prove the
    # draft's own conclusion wrong (binding.py just couldn't evaluate the
    # formula), so it is UNKNOWN(AMBIGUOUS), not VIOLATION (was VIOLATION
    # under the first package -- see report for why this changed).
    ldg = build_ledger(['採購成本為20萬元。'], [])
    calc = {'name': 'divzero', 'formula': 'a/b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '0', 'unit': '萬元', 'meaning': '不存在的數字'}},
            'unit': '萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    assert results[0]['evidence'][0]['status'] == 'ARITHMETIC_FAILED'


def test_v1_violation_when_claimed_result_differs_beyond_tolerance_with_draft_support():
    ldg = build_ledger(['採購成本為20萬元，安裝成本為5萬元。'], [])
    calc = {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元', 'result': '20', 'result_unit': '萬元',
            'result_draft_quote': '總成本約為20萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    draft = '經計算，總成本約為20萬元，應該可以接受。'
    results, _ = av.verify_v1_calculations(option, ldg, draft)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None
    # Package 3 fix (Codex review R1): recomputed_value must be paired with
    # recomputed_unit in a SELF-CONSISTENT scale -- 25萬元 (the real sum),
    # never binding.py's internal elementary 250000 mislabelled as 萬元
    # (the exact bug an earlier, looser `re.search(r'重算值=25', ...)`-style
    # check would have missed, since it also matches "250000.0萬元").
    evidence = results[0]['evidence'][-1]
    assert evidence['recomputed_value'] == '25.0' and evidence['recomputed_unit'] == '萬元'
    assert evidence['recomputed_canonical_value'] == '250000.0'


def test_v1_pass_when_claimed_result_within_tolerance():
    ldg = build_ledger(['採購成本為20萬元，安裝成本為5萬元。'], [])
    calc = {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元', 'result': '24.9', 'result_unit': '萬元',
            'result_draft_quote': '總成本約為24.9萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg, '總成本約為24.9萬元，可以接受。')
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None


def test_v1_unknown_when_claimed_result_has_no_draft_support():
    ldg = build_ledger(['採購成本為20萬元，安裝成本為5萬元。'], [])
    calc = {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元', 'result': '20', 'result_unit': '萬元',
            'result_draft_quote': '這段引文在草稿裡完全不存在'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg, '經計算，總成本約為20萬元。')
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    assert results[0]['evidence'][-1]['draft_support'] is False
    # draft_text='' (the default) must behave the same way -- empty draft
    # means "nothing found", never a VIOLATION.
    results_empty, _ = av.verify_v1_calculations(option, ldg, '')
    assert results_empty[0]['verdict'] == 'UNKNOWN' and results_empty[0]['reason_code'] == 'AMBIGUOUS'


def test_v1_unknown_ambiguous_when_result_unit_dimension_differs_from_calc_unit():
    ldg = build_ledger(['工期為7天。'], [])
    calc = {'name': 'c1', 'formula': 'a', 'inputs': {'a': {'value': '7', 'unit': '天', 'meaning': '工期'}},
            'unit': '天', 'result': '7', 'result_unit': '元', 'result_draft_quote': '結果是7元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg, '結果是7元。')
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v1_unknown_missing_data_when_input_has_no_source():
    ldg = build_ledger(['採購成本為20萬元。'], [])
    calc = {'name': 'guess', 'formula': 'a*2',
            'inputs': {'a': {'value': '999', 'unit': '週', 'meaning': '不存在的數字'}}, 'unit': '週'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, verified = av.verify_v1_calculations(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'MISSING_DATA'
    assert verified == {}


# ---------------------------------------------------------------------------
# V2: comparisons
# ---------------------------------------------------------------------------
def test_v2_pass_when_grounded_comparison_actually_holds():
    ldg = build_ledger(['抽樣數50個，允收數1個。'], [])
    option = {'id': 'O1', 'comparisons': [{'left': '50', 'op': '>', 'right': '1'}]}
    results = av.verify_v2_comparisons(option, ldg, {})
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None


def test_v2_violation_when_grounded_comparison_does_not_hold_and_is_draft_supported():
    # Third package revision (consultant fix 1c): a failed comparison is
    # only a VIOLATION when the draft itself actually made that comparison
    # (was VIOLATION unconditionally before -- see report for the rename).
    ldg = build_ledger(['抽樣數50個，允收數1個。'], [])
    option = {'id': 'O1', 'comparisons': [{'left': '1', 'op': '>', 'right': '50',
                                            'draft_quote': '我們判斷抽樣數1個大於允收數50個'}]}
    draft = '我們判斷抽樣數1個大於允收數50個，所以這個方案可行。'
    results = av.verify_v2_comparisons(option, ldg, {}, draft)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None


def test_v2_unknown_when_grounded_comparison_does_not_hold_but_has_no_draft_support():
    ldg = build_ledger(['抽樣數50個，允收數1個。'], [])
    option = {'id': 'O1', 'comparisons': [{'left': '1', 'op': '>', 'right': '50'}]}
    results = av.verify_v2_comparisons(option, ldg, {})
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    assert results[0]['evidence'][-1]['draft_support'] is False


def test_v2_unknown_missing_data_when_a_side_is_ungrounded():
    ldg = build_ledger(['抽樣數50個。'], [])
    option = {'id': 'O1', 'comparisons': [{'left': '999', 'op': '>', 'right': '1'}]}
    results = av.verify_v2_comparisons(option, ldg, {})
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'MISSING_DATA'


def test_v2_unknown_ambiguous_when_dimensions_are_not_comparable():
    ldg = build_ledger(['工期為7天，預算為3萬元。'], [])
    option = {'id': 'O1', 'comparisons': [{'left': '7天', 'op': '>', 'right': '3萬元'}]}
    results = av.verify_v2_comparisons(option, ldg, {})
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v2_can_cite_an_already_verified_v1_calculation_by_name():
    ldg = build_ledger(['可用能量為10萬焦耳。'], [])
    option = {'id': 'O1',
              'calculations': [{'name': 'required_energy', 'formula': 'a*2',
                                 'inputs': {'a': {'value': '10', 'unit': '萬元', 'meaning': '可用能量'}},
                                 'unit': '萬元'}],
              'comparisons': [{'left': 'required_energy', 'op': '>', 'right': '10'}]}
    v1_results, verified = av.verify_v1_calculations(option, ldg)
    assert v1_results[0]['verdict'] == 'PASS'
    results = av.verify_v2_comparisons(option, ldg, verified)
    assert results[0]['verdict'] == 'PASS'  # required_energy=200000 > the same grounded quantity's canonical 100000


# ---------------------------------------------------------------------------
# V3: time-quantity role
# ---------------------------------------------------------------------------
def test_v3_pass_when_declared_role_matches_the_unique_role_word_in_context():
    ldg = build_ledger(['目前工程還有5天可用，必須提早完成後續收尾工作。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '5', 'unit': '天', 'role': 'remaining_time', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None


def test_v3_violation_when_declared_role_contradicts_the_unique_role_word_and_is_draft_supported():
    # Package 3 revision: "交期" alone now maps to the SET {deadline,
    # lead_time} (consultant item 5), so it can no longer uniquely
    # contradict anything -- this test now uses "工期" (-> {duration}
    # only) as the unique, singleton role word a declared role of
    # 'deadline' genuinely contradicts. A contradicted role is only a
    # VIOLATION when the draft itself actually assigned that role to this
    # quantity (consultant fix 1c).
    ldg = build_ledger(['供應商工期為9天，不含驗收。'], [])
    # the source text clearly calls this a duration ("工期"), not a deadline
    option = {'id': 'O1', 'quantities': [{'value': '9', 'unit': '天', 'role': 'deadline', 'source_quote': 'x',
                                           'draft_quote': '我們把9天視為最終的到期日'}]}
    draft = '我們把9天視為最終的到期日，所以評估結果如下。'
    results = av.verify_v3_time_roles(option, ldg, draft)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None


def test_v3_unknown_when_declared_role_contradicts_the_unique_role_word_but_has_no_draft_support():
    ldg = build_ledger(['供應商工期為9天，不含驗收。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '9', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    assert results[0]['evidence'][-1]['draft_support'] is False


def test_v3_unknown_ambiguous_when_declared_role_is_in_a_multi_role_word_set():
    # Package 3 fix (consultant item 5 + Codex review): "交期" alone is
    # compatible with EITHER deadline or lead_time -- a declared role that
    # is one of those two is never confidently PASS or VIOLATION, only
    # UNKNOWN(AMBIGUOUS), since the text doesn't uniquely pin down which.
    ldg = build_ledger(['供應商交期為9天，不含驗收。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '9', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v3_unknown_ambiguous_for_a_relative_deadline_phrase_r7():
    # Codex review R7: "N天後到期" is compatible with EITHER deadline or
    # remaining_time for the SAME number -- never a conflict between them.
    # UNKNOWN(AMBIGUOUS) is chosen over PASS here (rule, stated explicitly
    # per the task's request): the text proves the two roles are NOT in
    # conflict, but does not by itself prove the model picked exactly one
    # of them -- a deterministic tool cannot promote that to a confident
    # PASS, only confirm it is not a VIOLATION.
    ldg = build_ledger(['專案將於9天後到期。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '9', 'unit': '天', 'role': 'remaining_time', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    # the declared role (deadline would work identically) must never be
    # judged a VIOLATION purely because the clause also said "到期"
    option_deadline = {'id': 'O1', 'quantities': [{'value': '9', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}]}
    results_deadline = av.verify_v3_time_roles(option_deadline, ldg)
    assert results_deadline[0]['verdict'] == 'UNKNOWN' and results_deadline[0]['reason_code'] == 'AMBIGUOUS'


def test_v3_skips_non_time_dimension_quantities_entirely():
    # Package 3 fix: a quantity whose unit is not a time dimension (here
    # "件", dimension='count') is never V3's concern at all, even if its
    # declared role is a time-ish one -- real SMOKE_2c example: "3000件"
    # mislabelled role=deadline produced a false VIOLATION under the old
    # behaviour. No record at all is produced now.
    ldg = build_ledger(['我們這個月需要3000件。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '3000', 'unit': '件', 'role': 'deadline', 'source_quote': 'x'}]}
    assert av.verify_v3_time_roles(option, ldg) == []


def test_v3_unknown_missing_data_when_quantity_has_no_source():
    ldg = build_ledger(['供應商交期為9天。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '12345', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'MISSING_DATA'


def test_v3_unknown_ambiguous_when_no_role_word_is_present():
    ldg = build_ledger(['設備本體7天到貨，不含安裝調試。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '7', 'unit': '天', 'role': 'duration', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v3_pass_not_confused_by_a_role_word_in_a_different_clause():
    # "剩餘10天，工期3天" -- the 3-day quantity's OWN clause ("工期3天") says
    # duration; "剩餘" belongs to the OTHER clause (10天) and must not leak
    # across the clause boundary and force a VIOLATION.
    ldg = build_ledger(['剩餘10天，工期3天。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '3', 'unit': '天', 'role': 'duration', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None


def test_v3_unknown_ambiguous_when_role_word_is_separated_by_another_quantity_in_the_same_clause():
    # "需要" was removed from the role-word table (package 3, too generic a
    # source of false role assignments) -- "工期" is used here instead to
    # keep testing the SAME mechanism (an intervening number invalidates an
    # otherwise-usable role word).
    ldg = build_ledger(['設備工期10天與3天的零件同時到貨'], [])
    option = {'id': 'O1', 'quantities': [{'value': '3', 'unit': '天', 'role': 'duration', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v3_duplicate_sources_with_consistent_role_are_judged_normally():
    ldg = build_ledger(['工期是5天。進度報告指出工期為5天。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '5', 'unit': '天', 'role': 'duration', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert len(results[0]['evidence']) == 2  # both duplicate sources cited, not collapsed silently
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None


def test_v3_duplicate_sources_with_conflicting_roles_are_ambiguous():
    ldg = build_ledger(['工期是5天。交期5天。'], [])
    option = {'id': 'O1', 'quantities': [{'value': '5', 'unit': '天', 'role': 'duration', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


# ---------------------------------------------------------------------------
# V4: critical path (second package revision: claims_meets_deadline /
# claims_shortens_total_duration gate VIOLATION, not claims_feasible; each
# `after` edge needs its own draft-supported draft_quote)
# ---------------------------------------------------------------------------
_V4_QUESTION = '任務A工期4天，任務B工期6天，B須等A完成才能開始。專案期限是8天。'
_V4_DRAFT = '任務A需要4天，任務B需要6天，B必須等A完成才能開始。我們判斷這個計畫趕得上8天的期限。'
_AFTER_A = {'id': 'A', 'draft_quote': 'B必須等A完成才能開始'}


def _v4_option(b_duration='6', modifies_tasks=None, claims_meets_deadline=None,
               claims_shortens_total_duration=None):
    option = {
        'id': 'O1', 'claims_feasible': 'yes',
        'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
        'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                  {'id': 'B', 'duration': b_duration, 'unit': '天', 'after': [_AFTER_A]}],
        'modifies_tasks': modifies_tasks or [],
    }
    if claims_meets_deadline is not None:
        option['claims_meets_deadline'] = claims_meets_deadline
        option['claims_meets_deadline_draft_quote'] = '我們判斷這個計畫趕得上8天的期限'
    if claims_shortens_total_duration is not None:
        option['claims_shortens_total_duration'] = claims_shortens_total_duration
        option['claims_shortens_total_duration_draft_quote'] = '調整後可以縮短總工期'
    return option


def test_v4_no_violation_when_only_feasibility_is_claimed_not_the_deadline():
    # claims_feasible='yes' alone (no claims_meets_deadline) must NOT be
    # read as a deadline claim -- second package revision explicitly
    # decouples the two.
    ldg = build_ledger([_V4_QUESTION], [])
    results = av.verify_v4_critical_path(_v4_option(), ldg, _V4_QUESTION, [], _V4_DRAFT)
    assert results == []
    assert all(r['verdict'] != 'VIOLATION' for r in results)


def test_v4_violation_when_claims_meets_deadline_yes_and_exceeds_with_draft_support():
    ldg = build_ledger([_V4_QUESTION], [])
    option = _v4_option(claims_meets_deadline='yes')
    results = av.verify_v4_critical_path(option, ldg, _V4_QUESTION, [], _V4_DRAFT)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None


def test_v4_pass_when_claims_meets_deadline_yes_and_total_meets_deadline():
    question = '任務A工期4天，任務B工期3天，B須等A完成才能開始。專案期限是8天。'
    draft = '任務A需要4天，任務B需要3天，B必須等A完成才能開始。我們判斷這個計畫趕得上8天的期限。'
    ldg = build_ledger([question], [])
    option = _v4_option(b_duration='3', claims_meets_deadline='yes')
    results = av.verify_v4_critical_path(option, ldg, question, [], draft)
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None


def test_v4_no_violation_when_claims_meets_deadline_yes_but_draft_text_is_empty():
    # Rule 4: draft_text='' means "nothing found" -- a VIOLATION that
    # depends on a draft claim must never fire without a real draft_text.
    ldg = build_ledger([_V4_QUESTION], [])
    option = _v4_option(claims_meets_deadline='yes')
    results = av.verify_v4_critical_path(option, ldg, _V4_QUESTION, [], '')
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    assert all(r['verdict'] != 'VIOLATION' for r in results)


def test_v4_unknown_ambiguous_when_claims_meets_deadline_conditional():
    ldg = build_ledger([_V4_QUESTION], [])
    option = _v4_option(claims_meets_deadline='conditional')
    results = av.verify_v4_critical_path(option, ldg, _V4_QUESTION, [], _V4_DRAFT)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v4_violation_when_claims_shortens_duration_yes_but_only_slack_tasks_modified():
    # Critical path is A->B (4+6=10); C (1 day, no predecessor) has
    # positive float (slack) -- shortening only C cannot shorten the
    # project total, so claiming it does is a VIOLATION.
    question = '任務A工期4天，任務B工期6天，B須等A完成才能開始。期限是20天。另外任務C工期1天，無前置。' \
               '我們把任務C的工期縮短為0.5天。'
    draft = ('任務A需要4天，任務B需要6天，B必須等A完成才能開始。任務C需要1天，沒有前置。'
             '我們把任務C的工期縮短為0.5天，調整後可以縮短總工期。')
    ldg = build_ledger([question], [])
    option = {
        'id': 'O1',
        'quantities': [{'value': '20', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
        'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                  {'id': 'B', 'duration': '6', 'unit': '天', 'after': [_AFTER_A]},
                  {'id': 'C', 'duration': '1', 'unit': '天', 'after': []}],
        'modifies_tasks': [{'task_id': 'C', 'new_duration': '0.5', 'unit': '天'}],
        'claims_shortens_total_duration': 'yes',
        'claims_shortens_total_duration_draft_quote': '調整後可以縮短總工期',
    }
    results = av.verify_v4_critical_path(option, ldg, question, [], draft)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None


def test_v4_unknown_ambiguous_when_claims_shortens_duration_yes_without_modifies_tasks():
    ldg = build_ledger([_V4_QUESTION], [])
    option = _v4_option(claims_shortens_total_duration='yes')
    results = av.verify_v4_critical_path(option, ldg, _V4_QUESTION, [], _V4_DRAFT)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v4_unknown_ambiguous_when_question_mentions_a_resource_constraint():
    question = '同一人須負責任務A與任務B，工期皆為4天。專案期限是8天。'
    draft = '同一人需要負責任務A與任務B，工期皆為4天。我們判斷趕得上8天的期限。'
    ldg = build_ledger([question], [])
    option = {
        'id': 'O1', 'claims_meets_deadline': 'yes',
        'claims_meets_deadline_draft_quote': '我們判斷趕得上8天的期限',
        'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
        'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                  {'id': 'B', 'duration': '4', 'unit': '天', 'after': []}],
        'modifies_tasks': [],
    }
    results = av.verify_v4_critical_path(option, ldg, question, [], draft)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v4_unknown_when_after_edge_has_no_draft_support():
    ldg = build_ledger([_V4_QUESTION], [])
    option = _v4_option(claims_meets_deadline='yes')
    option['tasks'][1]['after'] = [{'id': 'A', 'draft_quote': '這段文字在草稿裡完全不存在'}]
    results = av.verify_v4_critical_path(option, ldg, _V4_QUESTION, [], _V4_DRAFT)
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'
    assert all(r['verdict'] != 'VIOLATION' for r in results)


def test_v4_two_tasks_with_identical_durations_are_no_longer_globally_unknown():
    # Second package revision: grounds() returning >1 hits that all agree
    # on (value, unit, dimension) must not make the whole option UNKNOWN.
    question = '任務A工期5天，任務B工期5天，B須等A完成才能開始。期限是8天。'
    draft = '任務A需要5天，任務B需要5天，B必須等A完成才能開始。我們判斷趕得上8天的期限。'
    ldg = build_ledger([question], [])
    option = {
        'id': 'O1', 'claims_meets_deadline': 'yes',
        'claims_meets_deadline_draft_quote': '我們判斷趕得上8天的期限',
        'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
        'tasks': [{'id': 'A', 'duration': '5', 'unit': '天', 'after': []},
                  {'id': 'B', 'duration': '5', 'unit': '天', 'after': [_AFTER_A]}],
        'modifies_tasks': [],
    }
    results = av.verify_v4_critical_path(option, ldg, question, [], draft)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None  # 5+5=10 > 8


def test_v4_produces_no_record_when_option_has_no_tasks():
    ldg = build_ledger([_V4_QUESTION], [])
    option = {'id': 'O1', 'claims_meets_deadline': 'yes', 'tasks': []}
    assert av.verify_v4_critical_path(option, ldg, _V4_QUESTION, [], _V4_DRAFT) == []


# ---------------------------------------------------------------------------
# V5: constraint self-relaxation (annotation only)
# ---------------------------------------------------------------------------
def test_v5_flags_overlapping_assumption_as_unknown_out_of_scope_never_violation():
    option = {'id': 'O1', 'assumptions': ['假設可以放寬預算上限五百萬元的限制']}
    hard_constraints = [{'text': '預算上限五百萬元不得超過', 'source_quote': 'x', 'status': 'has_source'}]
    results = av.verify_v5_constraint_relaxation(option, hard_constraints)
    assert len(results) == 1
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'OUT_OF_SCOPE'


def test_v5_produces_no_records_when_assumptions_do_not_overlap_any_constraint():
    option = {'id': 'O1', 'assumptions': ['裝置為恆定負載']}
    hard_constraints = [{'text': '預算上限五百萬元不得超過', 'source_quote': 'x', 'status': 'has_source'}]
    assert av.verify_v5_constraint_relaxation(option, hard_constraints) == []


def test_hard_constraint_without_source_never_causes_a_violation():
    """A hard_constraint whose source_quote cannot be found verbatim in the
    question/documents (validate_extraction -> status 'model_asserted') must
    never be usable as grounding evidence for a VIOLATION -- V5 only ever
    annotates (UNKNOWN/OUT_OF_SCOPE), regardless of the constraint's
    has_source status."""
    extraction = {
        'options': [{'id': 'O1', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
                     'quantities': [], 'comparisons': [], 'tasks': [],
                     'assumptions': ['假設可以放寬預算上限五百萬元的限制'],
                     'calculations': [], 'modifies_tasks': []}],
        'hard_constraints': [{'text': '預算上限五百萬元不得超過', 'source_quote': '這段文字在原文裡完全不存在'}],
    }
    question = '這是一個完全不提及預算的問題。'
    validation = av.validate_extraction(extraction, question, [])
    assert validation['valid'] is True
    hc = validation['hard_constraints'][0]
    assert hc['has_source'] is False and hc['status'] == 'model_asserted'
    results = av.verify_v5_constraint_relaxation(extraction['options'][0], validation['hard_constraints'])
    assert len(results) == 1
    assert results[0]['verdict'] == 'UNKNOWN'
    assert all(r['verdict'] != 'VIOLATION' for r in results)


# ---------------------------------------------------------------------------
# validate_extraction
# ---------------------------------------------------------------------------
def test_validate_extraction_reports_missing_fields_without_guessing():
    bad = {'options': [{'id': 'O1'}], 'hard_constraints': []}
    v = av.validate_extraction(bad)
    assert v['valid'] is False
    assert any('summary' in e for e in v['errors'])
    assert any('claims_feasible' in e for e in v['errors'])
    assert any('quantities' in e for e in v['errors'])


def test_validate_extraction_rejects_invalid_quantity_role():
    obj = {'options': [{'id': 'O1', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
                         'quantities': [{'value': '5', 'unit': '天', 'role': 'not_a_real_role', 'source_quote': 'x'}],
                         'comparisons': [], 'tasks': [], 'assumptions': [], 'calculations': [], 'modifies_tasks': []}],
           'hard_constraints': []}
    v = av.validate_extraction(obj)
    assert v['valid'] is False
    assert any('role' in e for e in v['errors'])


def test_validate_extraction_hard_constraint_source_quote_matches_with_normalization():
    # Fullwidth digits/punctuation + an inserted space in the quote must
    # still match the halfwidth, space-free original text.
    extraction = {'options': [], 'hard_constraints': [{'text': 't', 'source_quote': '預算上限５００ 萬元'}]}
    question = '本專案預算上限500萬元，不得超支。'
    v = av.validate_extraction(extraction, question, [])
    assert v['valid'] is True
    assert v['hard_constraints'][0]['status'] == 'has_source'


def test_validate_extraction_hard_constraint_without_match_is_model_asserted():
    extraction = {'options': [], 'hard_constraints': [{'text': 't', 'source_quote': '完全對不上的一段話'}]}
    v = av.validate_extraction(extraction, '這是問題內容。', [{'id': 'D1', 'body': '這是文件內容。'}])
    assert v['hard_constraints'][0]['status'] == 'model_asserted'


# ---------------------------------------------------------------------------
# summarize()
# ---------------------------------------------------------------------------
_BANNED_OVERALL_CLAIM_WORDS = ('可行', '安全', '已驗證可行', '保證', '沒有風險', '沒有問題')


def test_summarize_counts_correctly():
    results = [
        {'verdict': 'PASS', 'reason_code': None},
        {'verdict': 'VIOLATION', 'reason_code': None},
        {'verdict': 'UNKNOWN', 'reason_code': 'MISSING_DATA'},
        {'verdict': 'UNKNOWN', 'reason_code': 'AMBIGUOUS'},
    ]
    summary = av.summarize(results)
    assert summary['counts']['verdict'] == {'PASS': 1, 'VIOLATION': 1, 'UNKNOWN': 2}
    assert summary['counts']['reason_code']['MISSING_DATA'] == 1
    assert summary['counts']['reason_code']['AMBIGUOUS'] == 1


def test_summarize_text_never_contains_a_banned_overall_claim():
    scenarios = [
        [],
        [{'verdict': 'PASS', 'reason_code': None}] * 5,
        [{'verdict': 'VIOLATION', 'reason_code': None}] * 3,
        [{'verdict': 'UNKNOWN', 'reason_code': 'OUT_OF_SCOPE'}] * 2,
        [{'verdict': 'PASS', 'reason_code': None}, {'verdict': 'VIOLATION', 'reason_code': None},
         {'verdict': 'UNKNOWN', 'reason_code': 'MISSING_DATA'}],
    ]
    for results in scenarios:
        text = av.summarize(results)['text']
        for banned in _BANNED_OVERALL_CLAIM_WORDS:
            assert banned not in text, f'{banned!r} must never appear in summarize() text, got: {text!r}'


# ---------------------------------------------------------------------------
# verify_advice(): end-to-end orchestration
# ---------------------------------------------------------------------------
def test_verify_advice_end_to_end_on_a_valid_synthetic_extraction():
    question = '任務A工期4天，任務B工期6天，B須等A完成才能開始。專案期限是8天。'
    draft = '任務A需要4天，任務B需要6天，B必須等A完成才能開始。我們判斷這個計畫趕得上8天的期限。'
    extraction = {
        'options': [{
            'id': 'O1', 'summary': '依序執行任務A與任務B', 'actions': ['執行A', '執行B'],
            'claims_feasible': 'yes',
            'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
            'comparisons': [], 'assumptions': [],
            'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                      {'id': 'B', 'duration': '6', 'unit': '天', 'after': [_AFTER_A]}],
            'calculations': [], 'modifies_tasks': [],
            'claims_meets_deadline': 'yes',
            'claims_meets_deadline_draft_quote': '我們判斷這個計畫趕得上8天的期限',
        }],
        'hard_constraints': [],
    }
    out = av.verify_advice(extraction, question, [], draft)
    assert out['valid_extraction'] is True
    assert out['validation_errors'] == []
    verdicts = {r['verifier']: r['verdict'] for r in out['results']}
    assert verdicts['V4'] == 'VIOLATION'  # 4+6=10 > 8-day deadline, draft-supported claim
    assert out['summary']['counts']['verdict']['VIOLATION'] == 1


def test_verify_advice_without_draft_text_never_produces_a_draft_dependent_violation():
    # Backward-compatible call (package-1 shape: no draft_text argument) --
    # the same extraction that produces a VIOLATION with draft_text must
    # downgrade to UNKNOWN without it.
    question = '任務A工期4天，任務B工期6天，B須等A完成才能開始。專案期限是8天。'
    extraction = {
        'options': [{
            'id': 'O1', 'summary': '依序執行任務A與任務B', 'actions': ['執行A', '執行B'],
            'claims_feasible': 'yes',
            'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
            'comparisons': [], 'assumptions': [],
            'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                      {'id': 'B', 'duration': '6', 'unit': '天', 'after': [_AFTER_A]}],
            'calculations': [], 'modifies_tasks': [],
            'claims_meets_deadline': 'yes',
            'claims_meets_deadline_draft_quote': '我們判斷這個計畫趕得上8天的期限',
        }],
        'hard_constraints': [],
    }
    out = av.verify_advice(extraction, question, [])
    assert out['valid_extraction'] is True
    assert all(r['verdict'] != 'VIOLATION' for r in out['results'])


def _v1_to_v4_violation_extraction():
    """One option whose V1/V2/V3/V4 each have exactly one item that is a
    VIOLATION when `draft_text` genuinely supports it -- used by the two
    tests below to prove (a) with draft support, each verifier really can
    produce a VIOLATION on this fixture, and (b) with draft_text='', none
    of them do."""
    return {
        'options': [{
            'id': 'O1', 'summary': '方案一', 'actions': [], 'claims_feasible': 'yes',
            # V4 needs EXACTLY ONE quantities[] entry with role='deadline' --
            # the second quantity here (value=9) uses role='lead_time'
            # instead, purely to give V3 a mismatch target ("工期" in the
            # source text means duration, a SINGLETON role set, unlike
            # "交期" which package 3 maps to {deadline,lead_time} and can
            # therefore never uniquely contradict anything) without
            # colliding with V4's single-deadline-quantity precondition.
            'quantities': [
                {'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'},
                {'value': '9', 'unit': '天', 'role': 'lead_time', 'source_quote': 'x',
                 'draft_quote': '我們把供應商的9天也算進本方案裡'},
            ],
            'comparisons': [{'left': '1', 'op': '>', 'right': '50',
                              'draft_quote': '我們判斷抽樣數1個大於允收數50個'}],
            'assumptions': [],
            'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                      {'id': 'B', 'duration': '6', 'unit': '天', 'after': [_AFTER_A]}],
            'calculations': [{
                'name': 'total_cost', 'formula': 'a+b',
                'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                           'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
                'unit': '萬元', 'result': '20', 'result_unit': '萬元',
                'result_draft_quote': '總成本約為20萬元',
            }],
            'modifies_tasks': [],
            'claims_meets_deadline': 'yes',
            'claims_meets_deadline_draft_quote': '我們判斷這個計畫趕得上8天的期限',
        }],
        'hard_constraints': [],
    }


_V1_TO_V4_QUESTION = ('任務A工期4天，任務B工期6天，B須等A完成才能開始。專案期限是8天，另有供應商工期9天。'
                      '採購成本為20萬元，安裝成本為5萬元。抽樣數50個，允收數1個。')
_V1_TO_V4_DRAFT = ('任務A需要4天，任務B需要6天，B必須等A完成才能開始。我們判斷這個計畫趕得上8天的期限。'
                   '我們把供應商的9天也算進本方案裡。總成本約為20萬元。我們判斷抽樣數1個大於允收數50個。')


def test_v1_to_v4_each_produce_a_violation_when_draft_text_supports_them():
    # Sanity check for the fixture used by the empty-draft_text test below
    # -- with a real, supporting draft_text, V1/V2/V3/V4 each genuinely
    # produce (at least) one VIOLATION on this extraction.
    out = av.verify_advice(_v1_to_v4_violation_extraction(), _V1_TO_V4_QUESTION, [], _V1_TO_V4_DRAFT)
    assert out['valid_extraction'] is True
    verdicts_by_verifier = {}
    for r in out['results']:
        verdicts_by_verifier.setdefault(r['verifier'], []).append(r['verdict'])
    for verifier in ('V1', 'V2', 'V3', 'V4'):
        assert 'VIOLATION' in verdicts_by_verifier.get(verifier, []), f'{verifier} never produced a VIOLATION'


def test_verify_advice_with_empty_draft_text_never_produces_any_violation_across_v1_to_v4():
    out = av.verify_advice(_v1_to_v4_violation_extraction(), _V1_TO_V4_QUESTION, [], '')
    assert out['valid_extraction'] is True
    assert out['results'], 'expected V1-V4 to each still produce a record (downgraded, not omitted)'
    assert all(r['verdict'] != 'VIOLATION' for r in out['results'])


def test_draft_supports_rejects_quotes_shorter_than_the_minimum_length():
    draft = '是的，這個方案可行，數字是50。'
    # "是" alone normalizes to 1 character -- well under
    # av._DRAFT_QUOTE_MIN_LENGTH -- and must never "support" anything, even
    # though it is trivially a literal substring of almost any draft.
    assert av._draft_supports(draft, '是') is False
    assert av._draft_supports(draft, '可行') is False
    # A quote at or above the minimum length that is genuinely present
    # still works normally.
    assert av._draft_supports(draft, '這個方案可行') is True


def test_verify_advice_runs_no_verifier_when_extraction_is_invalid():
    out = av.verify_advice({'options': [{'id': 'O1'}], 'hard_constraints': []}, '問題', [])
    assert out['valid_extraction'] is False
    assert out['results'] == []
    assert out['validation_errors']


# ---------------------------------------------------------------------------
# No model / network calls, no benchmark-case references
# ---------------------------------------------------------------------------
def test_verify_advice_makes_no_network_calls(monkeypatch):
    import socket

    def _blocked(*a, **k):
        raise AssertionError('app.advice_verify must never open a network connection')
    monkeypatch.setattr(socket.socket, 'connect', _blocked)

    question = '任務A工期4天，任務B工期6天，B須等A完成才能開始。專案期限是8天。'
    draft = '任務A需要4天，任務B需要6天，B必須等A完成才能開始。我們判斷這個計畫趕得上8天的期限。'
    extraction = {
        'options': [{
            'id': 'O1', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
            'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
            'comparisons': [], 'assumptions': [],
            'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                      {'id': 'B', 'duration': '6', 'unit': '天', 'after': [_AFTER_A]}],
            'calculations': [], 'modifies_tasks': [],
            'claims_meets_deadline': 'yes',
            'claims_meets_deadline_draft_quote': '我們判斷這個計畫趕得上8天的期限',
        }],
        'hard_constraints': [],
    }
    out = av.verify_advice(extraction, question, [], draft)
    assert out['valid_extraction'] is True


def test_module_source_has_no_benchmark_case_references():
    import app.advice_verify as mod
    source = open(mod.__file__, encoding='utf-8').read()
    assert not re.search(r'\bBB\d+\b', source)
    assert not re.search(r'\bHA\d+\b', source)
    assert not re.search(r'\bA3B\d+\b', source)
