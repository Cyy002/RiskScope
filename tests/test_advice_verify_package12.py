"""Assignment 3 (a3/advice-verify) package 12: V1 "重算值≠正確值" guard
(priority 0), based on Claude C's hidden v3 recall set statistics for
package 11 (a3/runner's RECALL_V3_a5583e5.md -- aggregate counts and a
MECHANISM-LEVEL description only, no case content read or guessed at):

"可疑偵測是 1/13。類別：萬元與元混用的加總題。如果模型抽出的公式本身已經含
單位換算係數（例如 ÷1000 或 ×10000），工具重算時仍會再套一次換算比例，結果
重算值的倍率錯誤。" (one run mis-scaled into a false VIOLATION; another was
caught by the existing >1000x _is_scale_anomaly() safety net and fell back
to UNKNOWN).

Root cause: when a calc sums inputs declared in DIFFERENT money units
(e.g. 'a':萬元, 'b':元) and the model's OWN formula already embeds a
manual scale factor for one of them (e.g. "a + b/10000", converting b
from元 to萬元 itself), re-converting that SAME input via its declared-
unit-vs-calc-unit mismatch (package 10/11's own per-input conversion,
or binding's own elementary-元 collapse for the money/amount_wan
dimension) compounds into a double conversion. New
_var_has_embedded_scale_factor() detects a variable directly adjacent to
a `*`/`/` with a literal number in the formula; combined with "more
than one DISTINCT declared unit among this calc's inputs" (the tell
that a manual unit bridge was attempted at all -- a single-unit formula
like "a*2" is just ordinary arithmetic, never a unit conversion), this
routes the calc to UNKNOWN(AMBIGUOUS) instead of a confident VIOLATION/
PASS built on an ambiguous double-scaled number, in all three paths
that can produce a VIOLATION (the bound money/amount_wan branch, the
bound non-money branch's _recompute_from_bound_inputs(), and the
self-recompute branch's _recompute_from_inputs()).
"""
from app import advice_verify as av, ledger as ledger_mod

_Q = '採購成本20萬元，額外費用50000元，總計多少萬元？'
_DRAFT_25 = '依據計算，採購成本20萬元加額外費用50000元，總計為25萬元。'


def _ldg():
    return ledger_mod.build_ledger([_Q], [])


def _calc(formula, result, meanings=('採購成本', '額外費用')):
    return {'name': '總計', 'formula': formula, 'unit': '萬元', 'result': result, 'result_unit': '萬元',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': meanings[0]},
                       'b': {'value': '50000', 'unit': '元', 'meaning': meanings[1]}},
            'result_draft_quote': f'總計為{result}萬元'}


def _verify(calc, draft=_DRAFT_25, ldg=None):
    option = {'id': 'O1', 'calculations': [calc]}
    results, _ = av.verify_v1_calculations(option, ldg or _ldg(), draft)
    return results[0]


# ---------------------------------------------------------------------------
# The exact mechanism Claude C described: double conversion -> UNKNOWN,
# never a confident (and wrong) VIOLATION or PASS.
# ---------------------------------------------------------------------------
def test_division_direction_double_conversion_is_unknown_not_violation():
    """"a + b/10000": binding's own elementary-元 env already correctly
    collapses both to元 (200000+50000=250000元=25萬元, matching the
    claim) -- but the FORMULA's own embedded "/10000" on top of that
    double-converts (200000 + 50000/10000 = 200005, wrong by a huge
    margin). Must stay UNKNOWN, never VIOLATION built on that bogus
    "20.0005萬元"."""
    r = _verify(_calc('a + b/10000', '25'))
    assert r['verdict'] == 'UNKNOWN' and r['reason_code'] == 'AMBIGUOUS'


def test_multiplication_direction_double_conversion_is_unknown():
    """"a*10000 + b": the opposite direction (scaling 'a' UP instead of
    scaling 'b' down) -- same ambiguous pattern, same guard."""
    r = _verify(_calc('a*10000 + b', '25'))
    assert r['verdict'] == 'UNKNOWN' and r['reason_code'] == 'AMBIGUOUS'


def test_self_recompute_path_also_guards_against_double_conversion():
    """The SAME formula shape, but forced through the REJECTED_BINDING/
    self-recompute branch (via an unrelated `meaning`) instead of the
    bound-money branch -- _recompute_from_inputs() has its own
    independent copy of this guard and must behave identically."""
    calc = _calc('a + b/10000', '25', meanings=('zzz不相關', 'zzz不相關2'))
    r = _verify(calc)
    assert r['verdict'] == 'UNKNOWN' and r['reason_code'] == 'AMBIGUOUS'


# ---------------------------------------------------------------------------
# Positive controls: the guard must not over-trigger.
# ---------------------------------------------------------------------------
def test_mixed_units_without_embedded_scale_factor_still_detects_real_violation():
    """"a + b" (no manual scale factor at all): binding's own elementary-
    元 collapse ALREADY makes mixed declared units correct automatically
    -- a genuinely wrong claim here must still be a VIOLATION, not
    swallowed by the new guard."""
    r_correct = _verify(_calc('a + b', '25'))
    assert r_correct['verdict'] == 'PASS'
    r_wrong = _verify(_calc('a + b', '30'), draft='依據計算，採購成本20萬元加額外費用50000元，總計為30萬元。')
    assert r_wrong['verdict'] == 'VIOLATION'
    assert r_wrong['evidence'][-1]['recomputed_value'] == '25.0'


def test_single_declared_unit_with_embedded_scale_factor_is_unaffected():
    """"a*2" with every input declared in the SAME unit (萬元) -- ordinary
    arithmetic, never a unit-bridging attempt (regression guard for
    tests/test_advice_verify.py::test_v2_can_cite_an_already_verified_v1_
    calculation_by_name, whose fixture is exactly this shape)."""
    ldg = ledger_mod.build_ledger(['可用能量為10萬焦耳。'], [])
    calc = {'name': 'required_energy', 'formula': 'a*2',
            'inputs': {'a': {'value': '10', 'unit': '萬元', 'meaning': '可用能量'}}, 'unit': '萬元'}
    results, _ = av.verify_v1_calculations({'id': 'O1', 'calculations': [calc]}, ldg)
    assert results[0]['verdict'] == 'PASS'  # no claimed result -> PASS by design, never AMBIGUOUS


def test_genuinely_wrong_calculation_with_no_conversion_at_all_is_still_violation():
    """A completely ordinary same-unit addition with a real arithmetic
    error -- confirms the guard has not become generally over-cautious."""
    question = '採購成本18萬元，安裝成本7萬元，運費2萬元。'
    draft = '依據計算，總成本約為29萬元。'
    calc = {'name': '總成本', 'formula': 'a+b+c', 'unit': '萬元', 'result': '29', 'result_unit': '萬元',
            'inputs': {'a': {'value': '18', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '7', 'unit': '萬元', 'meaning': '安裝成本'},
                       'c': {'value': '2', 'unit': '萬元', 'meaning': '運費'}},
            'result_draft_quote': '總成本約為29萬元'}
    ldg = ledger_mod.build_ledger([question], [])
    r = _verify(calc, draft=draft, ldg=ldg)
    assert r['verdict'] == 'VIOLATION'
    assert r['evidence'][-1]['recomputed_value'] == '27.0'


# ---------------------------------------------------------------------------
# _var_has_embedded_scale_factor(): direct unit coverage
# ---------------------------------------------------------------------------
def test_var_has_embedded_scale_factor_detects_both_operand_orders():
    assert av._var_has_embedded_scale_factor('a + b/10000', 'b') is True
    assert av._var_has_embedded_scale_factor('10000*a + b', 'a') is True
    assert av._var_has_embedded_scale_factor('a*2', 'a') is True


def test_var_has_embedded_scale_factor_false_for_plain_sum():
    assert av._var_has_embedded_scale_factor('a + b', 'a') is False
    assert av._var_has_embedded_scale_factor('a + b', 'b') is False


def test_var_has_embedded_scale_factor_does_not_cross_match_other_vars():
    # "ab/10000" must never match a lone var "a" or "b" -- token
    # boundaries, not substring search.
    assert av._var_has_embedded_scale_factor('ab/10000', 'a') is False
    assert av._var_has_embedded_scale_factor('a1/10000', 'a') is False
