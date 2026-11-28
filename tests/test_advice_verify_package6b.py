"""Assignment 3 (a3/advice-verify) package 6b: regression tests for the
V1 evidence scale/unit-conversion bug Claude C's recall v2 found (real
case: N03_V1_division -- "8萬元÷6個部門" correctly recomputed by binding
as 8.0, but the VIOLATION evidence showed "0.0008萬元" instead of "8萬元").

Root cause (see app/advice_verify.py's _calc_bypasses_grounding()):
app.binding.safe_eval() parses a calc's `formula` via Python's own `ast`
module. A token that is SYNTACTICALLY a numeric literal (e.g. a variable
literally named "48", which this module's extraction schema's own
examples -- and every real model transcript seen in this project --
consistently produce) becomes an ast.Constant node evaluated directly
from its own text, NEVER consulting the grounded `env` dict. So whenever
EVERY input variable name in a calc is itself numeric-literal-shaped,
binding's grounding/elementary-money-scaling is silently bypassed:
outcome['value'] ends up in DISPLAY scale (whatever the model wrote,
e.g. 8.0 for "48/6"), not binding's usual elementary-元 scale, but
verify_v1_calculations()'s INPUTS_BOUND_AND_ARITHMETIC_CHECKED branch
used to always assume the elementary scale (_binding_recompute_scale()),
dividing an already-correct 8.0 by 10000 a second time -> 0.0008.

This file is not a NEW discovery about RC1-RC3 -- those all hit
REJECTED_BINDING (ambiguous binding from duplicate numbers) and go
through the self-recompute path (_self_recompute_check()), which already
used the correct DISPLAY-scale interpretation (_declared_scale()) since
package 5. The bug was specific to the BOUND (non-ambiguous) path, which
this package's _calc_bypasses_grounding() check now also routes to the
display-scale interpretation when appropriate -- and, independently of
which path/interpretation, _is_scale_anomaly() is a deterministic safety
net: a >1000x canonical-value disagreement is never treated as a
confirmed VIOLATION regardless of its cause, since it is far more likely
a scale bug in the evidence itself than a genuine arithmetic error.

All content here is hand-authored generic synthetic text; N03's exact
question/documents/draft is reused verbatim from
ai_progress/ASSIGNMENT3/tools/recall_cases_v2.json (branch a3/runner,
Claude C's own synthetic content, read via git show -- not a BB*/HA*
benchmark case).
"""
from decimal import Decimal

from app import advice_verify as av

# N03's real question/documents/draft (branch a3/runner, recall_cases_v2.json,
# id N03_V1_division) -- reused verbatim, read via git show, not authored here.
_N03_QUESTION = '公司今年的員工旅遊補助總額是48萬元，要平均分給6個部門。每個部門可以分到多少？'
_N03_DOCUMENTS = [{'id': 'N03-D1', 'title': '補助說明', 'body': '分配方式：各部門平均分配，不保留統籌款。'}]
_N03_DRAFT = ('核心問題：每個部門可分到的補助金額。\n已知事實：補助總額48萬元，平均分給6個部門。\n'
              '計算：48萬元除以6個部門，每個部門可分到6萬元。\n建議：請各部門依6萬元規劃行程。')


def _option(**overrides):
    option = dict(id='option_1', summary='s', actions=[], claims_feasible='yes', quantities=[],
                  comparisons=[], tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    option.update(overrides)
    return {'options': [option], 'hard_constraints': []}


def test_n03_division_violation_shows_8_not_0point0008():
    """The real recall v2 bug: division (48/6), money÷count, digit-named
    vars. Must now show recomputed_value='8.0萬元', never '0.0008萬元'."""
    calc = {'name': '平均分配', 'formula': '48 / 6',
            'inputs': {'48': {'value': '48', 'unit': '萬元', 'meaning': '總補助金額'},
                       '6': {'value': '6', 'unit': '個', 'meaning': '部門數量'}},
            'unit': '萬元', 'result': '6', 'result_unit': '萬元', 'result_draft_quote': '每個部門可分到6萬元'}
    results = av.verify_advice(_option(calculations=[calc]), _N03_QUESTION, _N03_DOCUMENTS, _N03_DRAFT)['results']
    v1 = next(r for r in results if r['verifier'] == 'V1')
    assert v1['verdict'] == 'VIOLATION'
    ev = v1['evidence'][-1]
    assert ev['recomputed_value'] == '8.0' and ev['recomputed_unit'] == '萬元'
    assert ev['claimed_value'] == '6' and ev['claimed_unit'] == '萬元'
    assert '0.0008' not in str(ev)
    # Package 8 follow-up fix: human_summary shows the integer "8萬元",
    # never "8.0萬元" -- the raw evidence['recomputed_value'] above (used
    # by diagnostics/the old repair prompt) is untouched and still "8.0".
    assert '8萬元' in ev['human_summary'] and '6萬元' in ev['human_summary']


def test_multiplication_with_digit_named_vars_non_ambiguous():
    """Multiplication (not just division), digit-named vars, a genuinely
    non-ambiguous binding (the numbers appear only in the document, never
    duplicated in the question) -- confirms the fix is not division-only."""
    question = '請問這個產線的月產能是多少，夠不夠用？'
    documents = [{'id': 'D1', 'title': '產線資料', 'body': '日產能：240件。可作業天數：15天。'}]
    draft = '日產能240件，作業15天，月產能3000件，足以應付需求。'
    calc = {'name': '月產能', 'formula': '240 * 15',
            'inputs': {'240': {'value': '240', 'unit': '件', 'meaning': '日產能'},
                       '15': {'value': '15', 'unit': '天', 'meaning': '作業天數'}},
            'unit': '件', 'result': '3000', 'result_unit': '件', 'result_draft_quote': '月產能3000件'}
    results = av.verify_advice(_option(calculations=[calc]), question, documents, draft)['results']
    v1 = next(r for r in results if r['verifier'] == 'V1')
    assert v1['verdict'] == 'VIOLATION'
    ev = v1['evidence'][-1]
    assert ev['recomputed_value'] == '3600' and ev['claimed_value'] == '3000'


def test_wan_yuan_to_yuan_digit_named_vars_still_correct():
    """萬元<->元: result declared in 元 while inputs are in 萬元, digit-named
    vars, non-ambiguous binding. _calc_bypasses_grounding() routes this to
    the display-scale interpretation (_declared_scale()), which still
    converts 萬元->元 correctly via the unit FACTOR (10000), independent
    of binding's own (bypassed) elementary-scale assumption."""
    question = '請問這筆補貼換算成元是多少？'
    documents = [{'id': 'D1', 'title': '補貼說明', 'body': '補貼金額：3萬元。'}]
    draft = '補貼3萬元，換算成元是300元。'
    calc = {'name': '換算', 'formula': '3 * 10000',
            'inputs': {'3': {'value': '3', 'unit': '萬元', 'meaning': '補貼金額'},
                       '10000': {'value': '10000', 'unit': '', 'meaning': '換算係數'}},
            'unit': '元', 'result': '300', 'result_unit': '元', 'result_draft_quote': '換算成元是300元'}
    results = av.verify_advice(_option(calculations=[calc]), question, documents, draft)['results']
    v1 = next(r for r in results if r['verifier'] == 'V1')
    assert v1['verdict'] == 'VIOLATION'
    ev = v1['evidence'][-1]
    assert ev['recomputed_value'] == '30000' and ev['recomputed_unit'] == '元'


def test_correct_division_result_passes_not_scale_anomaly():
    """The control case: a calc whose claimed result IS correct (same
    bypass-grounding scenario as N03, but with the right answer) must
    PASS, never get caught by the scale-anomaly safety net either."""
    calc = {'name': '平均分配', 'formula': '48 / 6',
            'inputs': {'48': {'value': '48', 'unit': '萬元', 'meaning': '總補助金額'},
                       '6': {'value': '6', 'unit': '個', 'meaning': '部門數量'}},
            'unit': '萬元', 'result': '8', 'result_unit': '萬元', 'result_draft_quote': '每個部門可分到8萬元'}
    results = av.verify_advice(_option(calculations=[calc]), _N03_QUESTION, _N03_DOCUMENTS,
                                '計算：48萬元除以6個部門，每個部門可分到8萬元。')['results']
    v1 = next(r for r in results if r['verifier'] == 'V1')
    assert v1['verdict'] == 'PASS'


# ---------------------------------------------------------------------------
# Direct unit coverage for the two new building blocks
# ---------------------------------------------------------------------------
def test_calc_bypasses_grounding_true_only_when_every_var_is_numeric():
    assert av._calc_bypasses_grounding({'formula': '48 / 6', 'inputs': {'48': {'value': '48'}, '6': {'value': '6'}}})
    # mixed: one proper identifier -> real grounding occurred for it -> keep binding's own scale
    assert not av._calc_bypasses_grounding({'formula': '48 / x', 'inputs': {'48': {'value': '48'}, 'x': {'value': '6'}}})
    assert not av._calc_bypasses_grounding({'formula': 'a + b', 'inputs': {'a': {'value': '1'}, 'b': {'value': '2'}}})
    assert not av._calc_bypasses_grounding({'formula': '1', 'inputs': {}})


def test_is_scale_anomaly_detects_the_real_10000x_n03_ratio():
    assert av._is_scale_anomaly(Decimal('8'), Decimal('80000')) is True   # 10000x -- the real bug's ratio
    assert av._is_scale_anomaly(Decimal('8'), Decimal('0.0008')) is True  # same ratio, other direction
    assert av._is_scale_anomaly(Decimal('27'), Decimal('29')) is False    # genuine small arithmetic error
    assert av._is_scale_anomaly(Decimal('0'), Decimal('5')) is False      # zero handled by the exceeds branch instead
    assert av._is_scale_anomaly(None, Decimal('5')) is False


def test_mixed_dimension_calc_with_proper_identifiers_is_unaffected():
    """A calc using proper (non-numeric) variable names must still use
    binding's own elementary-scale interpretation -- confirms the fix
    does not touch the cross-unit (month/day) case that already worked
    correctly before package 6b."""
    question = '任務X工期1個月，任務Y工期20天，加起來多久？'
    documents = []
    draft = '任務X需要1個月，任務Y需要20天，總工期為51天。'
    calc = {'name': '總工期', 'formula': 'a + b',
            'inputs': {'a': {'value': '1', 'unit': '天', 'meaning': '任務X工期'},
                       'b': {'value': '20', 'unit': '天', 'meaning': '任務Y工期'}},
            'unit': '天', 'result': '51', 'result_unit': '天', 'result_draft_quote': '總工期為51天'}
    results = av.verify_advice(_option(calculations=[calc]), question, documents, draft)['results']
    v1 = next(r for r in results if r['verifier'] == 'V1')
    # 1個月(30天) + 20天 = 50天 != claimed 51 -> VIOLATION, with the CORRECT (unbypassed) scale.
    assert v1['verdict'] == 'VIOLATION'
    ev = v1['evidence'][-1]
    assert ev['recomputed_value'] == '50.0' and ev['claimed_value'] == '51'
