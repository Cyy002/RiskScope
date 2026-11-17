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
    assert verified['total_cost'] == 250000.0


def test_v1_violation_when_declared_meaning_does_not_match_source():
    ldg = build_ledger(['安裝成本為6萬元。'], [])
    calc = {'name': 'bad_meaning', 'formula': 'a*2',
            'inputs': {'a': {'value': '6', 'unit': '萬元', 'meaning': '完全不相關的文字片語'}},
            'unit': '萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, verified = av.verify_v1_calculations(option, ldg)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None
    assert results[0]['evidence'][0]['status'] == 'REJECTED_BINDING'
    assert verified == {}


def test_v1_violation_when_formula_cannot_be_evaluated():
    ldg = build_ledger(['採購成本為20萬元。'], [])
    calc = {'name': 'divzero', 'formula': 'a/b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '0', 'unit': '萬元', 'meaning': '不存在的數字'}},
            'unit': '萬元'}
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg)
    assert results[0]['verdict'] == 'VIOLATION'
    assert results[0]['evidence'][0]['status'] == 'ARITHMETIC_FAILED'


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


def test_v2_violation_when_grounded_comparison_does_not_hold():
    ldg = build_ledger(['抽樣數50個，允收數1個。'], [])
    option = {'id': 'O1', 'comparisons': [{'left': '1', 'op': '>', 'right': '50'}]}
    results = av.verify_v2_comparisons(option, ldg, {})
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None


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


def test_v3_violation_when_declared_role_contradicts_the_unique_role_word():
    ldg = build_ledger(['供應商交期為9天，不含驗收。'], [])
    # the source text clearly calls this a lead_time ("交期"), not a deadline
    option = {'id': 'O1', 'quantities': [{'value': '9', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}]}
    results = av.verify_v3_time_roles(option, ldg)
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None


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


# ---------------------------------------------------------------------------
# V4: critical path
# ---------------------------------------------------------------------------
_V4_QUESTION = '任務A工期4天，任務B工期6天，B須等A完成才能開始。專案期限是8天。'


def _v4_option(claims_feasible='yes', b_duration='6', modifies_tasks=None):
    return {
        'id': 'O1', 'claims_feasible': claims_feasible,
        'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
        'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                  {'id': 'B', 'duration': b_duration, 'unit': '天', 'after': ['A']}],
        'modifies_tasks': modifies_tasks or [],
    }


def test_v4_violation_when_recomputed_total_exceeds_deadline():
    ldg = build_ledger([_V4_QUESTION], [])
    results = av.verify_v4_critical_path(_v4_option(), ldg, _V4_QUESTION, [])
    assert results[0]['verdict'] == 'VIOLATION' and results[0]['reason_code'] is None


def test_v4_pass_when_recomputed_total_meets_deadline():
    question = '任務A工期4天，任務B工期3天，B須等A完成才能開始。專案期限是8天。'
    ldg = build_ledger([question], [])
    results = av.verify_v4_critical_path(_v4_option(b_duration='3'), ldg, question, [])
    assert results[0]['verdict'] == 'PASS' and results[0]['reason_code'] is None


def test_v4_unknown_ambiguous_when_question_mentions_a_resource_constraint():
    question = '同一人須負責任務A與任務B，工期皆為4天。專案期限是8天。'
    ldg = build_ledger([question], [])
    option = {
        'id': 'O1', 'claims_feasible': 'yes',
        'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
        'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                  {'id': 'B', 'duration': '4', 'unit': '天', 'after': []}],
        'modifies_tasks': [],
    }
    results = av.verify_v4_critical_path(option, ldg, question, [])
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


def test_v4_produces_no_record_when_option_has_no_tasks():
    ldg = build_ledger([_V4_QUESTION], [])
    option = {'id': 'O1', 'claims_feasible': 'yes', 'tasks': []}
    assert av.verify_v4_critical_path(option, ldg, _V4_QUESTION, []) == []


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
    extraction = {
        'options': [{
            'id': 'O1', 'summary': '依序執行任務A與任務B', 'actions': ['執行A', '執行B'],
            'claims_feasible': 'yes',
            'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
            'comparisons': [], 'assumptions': [],
            'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                      {'id': 'B', 'duration': '6', 'unit': '天', 'after': ['A']}],
            'calculations': [], 'modifies_tasks': [],
        }],
        'hard_constraints': [],
    }
    out = av.verify_advice(extraction, question, [])
    assert out['valid_extraction'] is True
    assert out['validation_errors'] == []
    verdicts = {r['verifier']: r['verdict'] for r in out['results']}
    assert verdicts['V4'] == 'VIOLATION'  # 4+6=10 > 8-day deadline
    assert out['summary']['counts']['verdict']['VIOLATION'] == 1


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
    extraction = {
        'options': [{
            'id': 'O1', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
            'quantities': [{'value': '8', 'unit': '天', 'role': 'deadline', 'source_quote': 'x'}],
            'comparisons': [], 'assumptions': [],
            'tasks': [{'id': 'A', 'duration': '4', 'unit': '天', 'after': []},
                      {'id': 'B', 'duration': '6', 'unit': '天', 'after': ['A']}],
            'calculations': [], 'modifies_tasks': [],
        }],
        'hard_constraints': [],
    }
    out = av.verify_advice(extraction, question, [])
    assert out['valid_extraction'] is True


def test_module_source_has_no_benchmark_case_references():
    import app.advice_verify as mod
    source = open(mod.__file__, encoding='utf-8').read()
    assert not re.search(r'\bBB\d+\b', source)
    assert not re.search(r'\bHA\d+\b', source)
    assert not re.search(r'\bA3B\d+\b', source)
