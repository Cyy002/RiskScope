"""Assignment 3 (a3/advice-verify) package 3: regression tests for the
misjudgment-clearing fixes (consultant ruling + Codex independent review
`ai_progress/ASSIGNMENT3/reviews/CODEX_REVIEW_r1.md`, findings R1/R2/R3/R6/
R7 -- R4/R5/R8 are the pipeline loop/exception/timeout issues Codex itself
is fixing separately and are out of scope here).

Two kinds of tests:
  1. Each Codex finding's own minimal reproduction (transcribed from the
     review, using this project's real functions -- no mocking of
     app.advice_verify/app.binding/app.ledger), asserting the FIXED
     outcome.
  2. The real qwen3:8b extraction outputs saved under
     ai_progress/ASSIGNMENT3/day1/smoke_2c_raw/ for every SMOKE_2c case
     that had a VIOLATION (all of which the consultant judged misjudgments
     after reading the binding issues) -- asserting none of those specific
     items is still a VIOLATION after the fix.

Every scenario is either a direct transcription of the review's own
reproduction code or a real saved model output; none of it is BB*/HA*
benchmark-case text.
"""
import json
from decimal import Decimal
from pathlib import Path

from app import advice_verify as av, chat, reasoning

DAY1 = Path(__file__).resolve().parents[1] / 'ai_progress' / 'ASSIGNMENT3' / 'day1'
RAW = DAY1 / 'smoke_2c_raw'

_SCHEDULE_QUESTION = ('供應商表示任務A需要5天、任務B需要9天且必須等任務A完成才能開始，雙方同意的最終交期是12天。'
                      '請評估目前的排程能不能在12天內完成，如果不行要怎麼辦。')
_CAPACITY_QUESTION = ('供應商的產線每天可生產100件，我們這個月需要3000件，交期是30天。'
                      '請評估這樣的產能是否足夠準時交貨。')


def _option(**overrides):
    option = dict(id='O1', summary='方案一', actions=[], claims_feasible='yes',
                  quantities=[], comparisons=[], tasks=[], assumptions=[],
                  calculations=[], modifies_tasks=[])
    option.update(overrides)
    return {'options': [option], 'hard_constraints': []}


def _load_raw_extraction(filename):
    return json.loads((RAW / filename).read_text(encoding='utf-8'))


# ---------------------------------------------------------------------------
# Codex review R1: 25萬元 displayed as 250000.0萬元 in evidence/prompt/note
# ---------------------------------------------------------------------------
def test_r1_evidence_prompt_and_note_show_the_real_sum_never_the_elementary_value():
    question = '採購成本20萬元，安裝成本5萬元，請問這筆支出的總額是多少？'
    draft = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為30萬元。'
    calc = {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元', 'result': '30', 'result_unit': '萬元',
            'result_draft_quote': '總成本約為30萬元'}
    extraction = _option(calculations=[calc])
    violation = av.verify_advice(extraction, question, [], draft)['results'][0]
    assert violation['verdict'] == 'VIOLATION'
    evidence = violation['evidence'][-1]
    assert evidence['recomputed_value'] == '25.0' and evidence['recomputed_unit'] == '萬元'
    note = chat._advice_verify_note([violation])
    repair_prompt = reasoning.build_repair_prompt(question, [], draft, [violation])
    # Package 8 fix (consultant item 4): the note is now plain, user-
    # readable Chinese reusing each record's own human_summary (name: old
    # `重算值=25.0萬元` in BOTH note and repair_prompt; name: new
    # `正確結果應為 25萬元` in the note only; reason: _advice_verify_note()
    # no longer shows the raw "重算值="/"宣稱值=" evidence-field labels --
    # build_repair_prompt() (the v1 repair-prompt builder, append-only,
    # unused by chat.py since package 6) is untouched and still uses the
    # old wording). Package 8 follow-up fix: human_summary's own display
    # number drops the spurious ".0" for integers (_format_display_number())
    # -- the raw evidence['recomputed_value'] above and the old repair
    # prompt are untouched and still show "25.0".
    assert '正確結果應為 25萬元' in note
    assert '重算值=25.0萬元' in repair_prompt
    for text in (note, repair_prompt):
        assert '250000' not in text  # the elementary value must never leak into human-facing text


# ---------------------------------------------------------------------------
# Codex review R2: a V1-verified result compared without its own unit/dimension
# ---------------------------------------------------------------------------
def test_r2_v1_verified_result_keeps_unit_so_3_weeks_correctly_passes_against_2_weeks():
    question = '設計工期1週，測試工期2週。'
    draft = '總工期為3週，總工期 > 2週。'
    extraction = _option(
        calculations=[{
            'name': '總工期', 'formula': 'a+b', 'unit': '週',
            'inputs': {'a': {'value': '1', 'unit': '週', 'meaning': '設計工期'},
                       'b': {'value': '2', 'unit': '週', 'meaning': '測試工期'}},
            'result': '3', 'result_unit': '週', 'result_draft_quote': '總工期為3週'}],
        comparisons=[{'left': '總工期', 'op': '>', 'right': '2週', 'draft_quote': '總工期 > 2週'}])
    results = av.verify_advice(extraction, question, [], draft)['results']
    assert [(r['verifier'], r['verdict']) for r in results] == [('V1', 'PASS'), ('V2', 'PASS')]


def test_r2_month_vs_day_and_calc_vs_calc_cross_unit_comparisons():
    # Extra coverage beyond the minimal repro (task requirement: don't only
    # test money, which happens to already canonicalize -- also cover
    # month/day and calc-result-vs-calc-result).
    question = '任務X工期1個月，任務Y工期20天。'
    draft = '任務X需要1個月，任務Y需要20天，任務X的工期 > 任務Y的工期。'
    extraction = _option(
        calculations=[
            {'name': 'x_dur', 'formula': 'a', 'unit': '個月',
             'inputs': {'a': {'value': '1', 'unit': '個月', 'meaning': '任務X工期'}}},
            {'name': 'y_dur', 'formula': 'b', 'unit': '天',
             'inputs': {'b': {'value': '20', 'unit': '天', 'meaning': '任務Y工期'}}},
        ],
        comparisons=[{'left': 'x_dur', 'op': '>', 'right': 'y_dur',
                      'draft_quote': '任務X的工期 > 任務Y的工期'}])
    results = av.verify_advice(extraction, question, [], draft)['results']
    v2 = next(r for r in results if r['verifier'] == 'V2')
    assert v2['verdict'] == 'PASS'  # 1 month (30 canonical days) > 20 days


def test_r2_one_sided_dimension_is_ambiguous_not_silently_comparable():
    # The OLD dimension check (`if left_dim and right_dim and ...`) skipped
    # entirely whenever EITHER side's dimension was falsy/None, silently
    # treating "no known dimension" as "compatible with anything". Directly
    # exercises that asymmetry: a resolvable value with dimension=None
    # (can legitimately arise e.g. for a calc whose declared unit has no
    # ledger factor) must never be compared against a REAL dimensioned
    # quantity as if they matched.
    ldg = av.ledger_mod.build_ledger(['工期為7天。'], [])
    option = {'id': 'O1', 'comparisons': [{'left': 'score', 'op': '>', 'right': '7天'}]}
    verified = {'score': {'canonical': Decimal('3'), 'dimension': None, 'display': Decimal('3'), 'unit': '分'}}
    results = av.verify_v2_comparisons(option, ldg, verified, '')
    assert results[0]['verdict'] == 'UNKNOWN' and results[0]['reason_code'] == 'AMBIGUOUS'


# ---------------------------------------------------------------------------
# Codex review R3: dropped modifies_tasks entry silently falls back to baseline
# ---------------------------------------------------------------------------
def test_r3_incomplete_modifies_tasks_is_missing_data_never_baseline():
    question = '任務A工期10天，調整後工期3天，期限5天。'
    draft = '將任務A由10天改為3天，因此可以趕上5天期限。'
    extraction = av.validate_extraction({
        'options': [{
            'id': 'O1', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
            'quantities': [{'value': '5', 'unit': '天', 'role': 'deadline', 'source_quote': '期限5天'}],
            'comparisons': [], 'tasks': [{'id': 'A', 'duration': '10', 'unit': '天', 'after': []}],
            'assumptions': [], 'calculations': [],
            'modifies_tasks': [{'task_id': 'A', 'new_duration': '3', 'unit': '天'},
                               {'task_id': 'B', 'new_duration': None, 'unit': '天'}],
            'claims_meets_deadline': 'yes', 'claims_meets_deadline_draft_quote': '因此可以趕上5天期限',
        }],
        'hard_constraints': [],
    }, question, [])
    assert extraction['dropped_items']  # the malformed second entry really was dropped
    cleaned_option = extraction['options'][0]
    assert cleaned_option.get('_modifies_tasks_incomplete') is True
    assert cleaned_option['modifies_tasks'] == []  # cascaded away, including the valid A entry

    ldg = av.ledger_mod.build_ledger([question], [])
    v4_results = av.verify_v4_critical_path(cleaned_option, ldg, question, [], draft)
    v4 = next(r for r in v4_results if '趕得上期限' in r['claim'])
    assert v4['verdict'] == 'UNKNOWN' and v4['reason_code'] == 'MISSING_DATA'

    # Control: the SAME option but with the malformed entry never present
    # at all (not dropped) behaves normally -- a genuinely absent
    # modification is still fine to treat as "no modification claimed".
    clean_option = dict(cleaned_option)
    clean_option.pop('_modifies_tasks_incomplete', None)
    clean_option['modifies_tasks'] = [{'task_id': 'A', 'new_duration': '3', 'unit': '天'}]
    v4_control = av.verify_v4_critical_path(clean_option, ldg, question, [], draft)
    v4c = next(r for r in v4_control if '趕得上期限' in r['claim'])
    assert v4c['verdict'] == 'PASS'


# ---------------------------------------------------------------------------
# Codex review R6: floating-point noise misjudges "exactly on time" as late
# ---------------------------------------------------------------------------
def test_r6_floating_point_noise_does_not_misjudge_an_exact_deadline_match():
    question = '任務A工期0.1天，任務B工期0.2天，期限0.3天。'
    draft = '任務A完成後才開始任務B，兩項依序完成恰好能趕上0.3天期限。'
    extraction = _option(
        tasks=[{'id': 'A', 'duration': '0.1', 'unit': '天', 'after': []},
               {'id': 'B', 'duration': '0.2', 'unit': '天',
                'after': [{'id': 'A', 'draft_quote': '任務A完成後才開始任務B'}]}],
        quantities=[{'value': '0.3', 'unit': '天', 'role': 'deadline', 'source_quote': '期限0.3天'}],
        claims_meets_deadline='yes',
        claims_meets_deadline_draft_quote='兩項依序完成恰好能趕上0.3天期限')
    v4 = next(r for r in av.verify_advice(extraction, question, [], draft)['results'] if r['verifier'] == 'V4')
    assert v4['verdict'] == 'PASS' and v4['reason_code'] is None


def test_r6_a_genuine_small_overage_is_still_a_violation():
    # The tolerance must not swallow a REAL overage -- only the ~1e-17
    # binary-float noise band.
    question = '任務A工期0.1天，任務B工期0.21天，期限0.3天。'
    draft = '任務A完成後才開始任務B，兩項依序完成略微超過0.3天的期限。'
    extraction = _option(
        tasks=[{'id': 'A', 'duration': '0.1', 'unit': '天', 'after': []},
               {'id': 'B', 'duration': '0.21', 'unit': '天',
                'after': [{'id': 'A', 'draft_quote': '任務A完成後才開始任務B'}]}],
        quantities=[{'value': '0.3', 'unit': '天', 'role': 'deadline', 'source_quote': '期限0.3天'}],
        claims_meets_deadline='yes',
        claims_meets_deadline_draft_quote='兩項依序完成略微超過0.3天的期限')
    v4 = next(r for r in av.verify_advice(extraction, question, [], draft)['results'] if r['verifier'] == 'V4')
    assert v4['verdict'] == 'VIOLATION' and v4['reason_code'] is None


# ---------------------------------------------------------------------------
# Codex review R7: "9天後到期" vs "剩餘9天" treated as conflicting
# ---------------------------------------------------------------------------
def test_r7_relative_deadline_phrase_is_not_a_conflict_with_remaining_time():
    extraction = _option(quantities=[{'value': '9', 'unit': '天', 'role': 'remaining_time',
                                       'source_quote': '專案將於9天後到期', 'draft_quote': '目前剩餘時間為9天'}])
    results = av.verify_advice(extraction, '專案將於9天後到期。', [], '目前剩餘時間為9天。')['results']
    assert [(r['verifier'], r['verdict']) for r in results] == [('V3', 'UNKNOWN')]
    assert results[0]['reason_code'] == 'AMBIGUOUS'


# ---------------------------------------------------------------------------
# SMOKE_2c real-model regression: every item that was EVER judged VIOLATION
# in the package-2c real qwen3:8b run (all ruled misjudgments by the
# consultant after reading the binding issues) must no longer be one.
# draft_text='' is used throughout -- every one of these real VIOLATIONs
# came from REJECTED_BINDING, a mis-extracted comparison-as-formula, a
# self-comparison, or a non-time-dimension/multi-role-set V3 case, NONE of
# which depend on draft support, so the real draft text is not needed to
# prove the fix (see report for why).
# ---------------------------------------------------------------------------
def _assert_no_violations(question, raw_filename):
    extraction = _load_raw_extraction(raw_filename)
    out = av.verify_advice(extraction, question, [], '')
    violations = [r for r in out['results'] if r['verdict'] == 'VIOLATION']
    assert violations == [], f'{raw_filename}: still VIOLATION -> {violations}'


def test_smoke_2c_capacity_round0_no_longer_violates():
    _assert_no_violations(_CAPACITY_QUESTION, 'orig_capacity_r1_extract1.txt')


def test_smoke_2c_capacity_round1_no_longer_violates():
    _assert_no_violations(_CAPACITY_QUESTION, 'orig_capacity_r1_extract2.txt')


def test_smoke_2c_capacity_r2_round0_no_longer_violates():
    _assert_no_violations(_CAPACITY_QUESTION, 'orig_capacity_r2_extract1.txt')


def test_smoke_2c_capacity_r2_round1_no_longer_violates():
    _assert_no_violations(_CAPACITY_QUESTION, 'orig_capacity_r2_extract2.txt')


def test_smoke_2c_capacity_r2_round2_no_longer_violates():
    _assert_no_violations(_CAPACITY_QUESTION, 'orig_capacity_r2_extract3.txt')


def test_smoke_2c_schedule_r2_round0_no_longer_violates():
    _assert_no_violations(_SCHEDULE_QUESTION, 'orig_schedule_r2_extract1.txt')


def test_no_benchmark_case_references_in_this_file():
    import re
    source = open(__file__, encoding='utf-8').read()
    assert not re.search(r'\bBB\d+\b', source)
    assert not re.search(r'\bHA\d+\b', source)
    assert not re.search(r'\bA3B\d+\b', source)
