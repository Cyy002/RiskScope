"""Deterministic verification tools for Assignment 3's "tool-feedback-driven
advice verification and limited repair" (ai_progress/ASSIGNMENT3/day0/
CALL_CHAIN.md section 3 for the approved integration point/design -- NOT
wired into app/chat.py yet; this module is the standalone verification
engine only).

Day-0 finding (ai_progress/ASSIGNMENT3/day0/EXTRACT_PROBE.md): a model's own
`source_quote` for an extracted quantity is only verbatim-findable in the
original question/documents 39.3% of the time (11/28) -- the rest are the
model's own paraphrase or a derived number, not a real quote. Every
quantity-grounding decision below therefore goes through
`app.ledger.Ledger.grounds(value, unit)` (grounding by VALUE+UNIT, matched
against the literal text), never by trusting a model-supplied source_quote
string. The one exception is `hard_constraints[].source_quote`, which
`validate_extraction()` DOES literal-match against question/documents (see
its docstring) -- but only to decide whether a constraint counts as
"has_source" for V5's annotation-only use, never as grounding evidence for a
VIOLATION verdict.

Four deterministic verifiers (V1-V4) plus one self-declaration recorder (V5):
  V1 calculations      -- app.binding.verify_calculation()
  V2 comparisons       -- literal/grounded recomputation of a stated left-op-right claim
  V3 time-quantity role -- app.ledger.Ledger.grounds() + a fixed role-keyword table
  V4 critical path      -- app.binding.critical_path()
  V5 constraint self-relaxation -- annotation only, never a verdict trigger

Every verdict record is {'verifier','option_id','claim','verdict','reason_code','evidence'}:
  verdict: 'PASS' | 'VIOLATION' | 'UNKNOWN'
  reason_code: None for PASS/VIOLATION; one of 'MISSING_DATA'/'OUT_OF_SCOPE'/
               'AMBIGUOUS' for UNKNOWN (enforced by `_record()`)
  evidence: a list of ledger-item references (source_id/label/value) and/or
            tool-output dicts (binding.verify_calculation()/critical_path()
            results) -- never just a copy of the model's own prose.

Design principle (reiterated per-verifier below): a VIOLATION is only ever
raised when both the SOURCE and the CONDITION needed to judge it are fully
grounded in a deterministic tool's output. Anything less -- no source, an
ambiguous source, an un-computable condition -- is UNKNOWN, never a forced
VIOLATION and never a silently-assumed PASS.

This module never calls a model, never performs network/DB I/O, and only
imports (read-only use of) app.ledger / app.binding, per the task's
authorized-reuse list.
"""
from __future__ import annotations
import re
from decimal import Decimal

from . import binding as binding_mod, ledger as ledger_mod

# ---------------------------------------------------------------------------
# Verdict record
# ---------------------------------------------------------------------------
_VALID_VERDICTS = {'PASS', 'VIOLATION', 'UNKNOWN'}
_VALID_REASON_CODES = {'MISSING_DATA', 'OUT_OF_SCOPE', 'AMBIGUOUS'}


def _record(verifier, option_id, claim, verdict, reason_code, evidence):
    if verdict not in _VALID_VERDICTS:
        raise ValueError(f'invalid verdict {verdict!r}')
    if verdict == 'UNKNOWN' and reason_code not in _VALID_REASON_CODES:
        raise ValueError(f'UNKNOWN verdict requires reason_code in {_VALID_REASON_CODES}, got {reason_code!r}')
    if verdict != 'UNKNOWN' and reason_code is not None:
        raise ValueError(f'{verdict} verdict must have reason_code=None, got {reason_code!r}')
    return {'verifier': verifier, 'option_id': option_id, 'claim': claim,
            'verdict': verdict, 'reason_code': reason_code, 'evidence': list(evidence or [])}


def _quantity_evidence(q):
    return {'source_id': q.get('source_id'), 'label': q.get('label'),
            'value': f"{q.get('value')}{q.get('unit')}", 'ref': q.get('ref')}


# ---------------------------------------------------------------------------
# validate_extraction: schema check for the Day-0 extraction JSON, extended
# with calculations[]/modifies_tasks[]. Never guesses a missing/malformed
# value -- every problem is appended to `errors`, nothing is silently
# defaulted or coerced.
# ---------------------------------------------------------------------------
_CLAIMS_FEASIBLE = {'yes', 'no', 'conditional'}
_QUANTITY_ROLES = {'duration', 'remaining_time', 'deadline', 'lead_time', 'capacity', 'cost', 'other'}


def _is_number_or_str(x):
    return isinstance(x, (str, int, float)) and not isinstance(x, bool)


def _check_list(val, path, errors, item_checker):
    if not isinstance(val, list):
        errors.append(f'{path}: 缺少欄位或型別不是陣列')
        return
    for i, item in enumerate(val):
        item_checker(item, f'{path}[{i}]', errors)


def _check_quantity(q, path, errors):
    if not isinstance(q, dict):
        errors.append(f'{path}: 必須是物件')
        return
    for field in ('value', 'unit', 'source_quote'):
        if not isinstance(q.get(field), str):
            errors.append(f'{path}.{field}: 缺少欄位或型別不是字串')
    if q.get('role') not in _QUANTITY_ROLES:
        errors.append(f'{path}.role: 缺少欄位或不是允許的角色之一（{"|".join(sorted(_QUANTITY_ROLES))}）')


def _check_comparison(c, path, errors):
    if not isinstance(c, dict):
        errors.append(f'{path}: 必須是物件')
        return
    for field in ('left', 'op', 'right'):
        if not isinstance(c.get(field), str):
            errors.append(f'{path}.{field}: 缺少欄位或型別不是字串')


def _check_task(t, path, errors):
    if not isinstance(t, dict):
        errors.append(f'{path}: 必須是物件')
        return
    if not isinstance(t.get('id'), str):
        errors.append(f'{path}.id: 缺少欄位或型別不是字串')
    if not _is_number_or_str(t.get('duration')):
        errors.append(f'{path}.duration: 缺少欄位或型別不是數字/字串')
    if not isinstance(t.get('unit'), str):
        errors.append(f'{path}.unit: 缺少欄位或型別不是字串')
    if not isinstance(t.get('after'), list) or not all(isinstance(a, str) for a in t.get('after', [])):
        errors.append(f'{path}.after: 缺少欄位或型別不是字串陣列')


def _check_calculation(c, path, errors):
    if not isinstance(c, dict):
        errors.append(f'{path}: 必須是物件')
        return
    if not isinstance(c.get('name'), str):
        errors.append(f'{path}.name: 缺少欄位或型別不是字串')
    if not isinstance(c.get('formula'), str):
        errors.append(f'{path}.formula: 缺少欄位或型別不是字串')
    if not isinstance(c.get('unit'), str):
        errors.append(f'{path}.unit: 缺少欄位或型別不是字串')
    inputs = c.get('inputs')
    if not isinstance(inputs, dict):
        errors.append(f'{path}.inputs: 缺少欄位或型別不是物件')
        return
    for var, spec in inputs.items():
        p = f'{path}.inputs.{var}'
        if not isinstance(spec, dict):
            errors.append(f'{p}: 必須是物件')
            continue
        if not _is_number_or_str(spec.get('value')):
            errors.append(f'{p}.value: 缺少欄位或型別不是數字/字串')
        if not isinstance(spec.get('unit'), str):
            errors.append(f'{p}.unit: 缺少欄位或型別不是字串')
        if not isinstance(spec.get('meaning'), str):
            errors.append(f'{p}.meaning: 缺少欄位或型別不是字串')


def _check_modifies_task(m, path, errors):
    if not isinstance(m, dict):
        errors.append(f'{path}: 必須是物件')
        return
    if not isinstance(m.get('task_id'), str):
        errors.append(f'{path}.task_id: 缺少欄位或型別不是字串')
    if not _is_number_or_str(m.get('new_duration')):
        errors.append(f'{path}.new_duration: 缺少欄位或型別不是數字/字串')
    if not isinstance(m.get('unit'), str):
        errors.append(f'{path}.unit: 缺少欄位或型別不是字串')


def _check_option(opt, path, errors):
    if not isinstance(opt, dict):
        errors.append(f'{path}: 必須是物件')
        return
    if not isinstance(opt.get('id'), str):
        errors.append(f'{path}.id: 缺少欄位或型別不是字串')
    if not isinstance(opt.get('summary'), str):
        errors.append(f'{path}.summary: 缺少欄位或型別不是字串')
    if not isinstance(opt.get('actions'), list) or not all(isinstance(a, str) for a in opt.get('actions', [])):
        errors.append(f'{path}.actions: 缺少欄位或型別不是字串陣列')
    if opt.get('claims_feasible') not in _CLAIMS_FEASIBLE:
        errors.append(f'{path}.claims_feasible: 缺少欄位或不是 yes|no|conditional 之一')
    _check_list(opt.get('quantities'), f'{path}.quantities', errors, _check_quantity)
    _check_list(opt.get('comparisons'), f'{path}.comparisons', errors, _check_comparison)
    _check_list(opt.get('tasks'), f'{path}.tasks', errors, _check_task)
    if not isinstance(opt.get('assumptions'), list) or not all(isinstance(a, str) for a in opt.get('assumptions', [])):
        errors.append(f'{path}.assumptions: 缺少欄位或型別不是字串陣列')
    _check_list(opt.get('calculations'), f'{path}.calculations', errors, _check_calculation)
    _check_list(opt.get('modifies_tasks'), f'{path}.modifies_tasks', errors, _check_modifies_task)


# Fullwidth ASCII (letters/digits/punctuation) -> halfwidth, plus the
# fullwidth space -- used ONLY for the hard_constraints source_quote
# verbatim-match below, per the task's "允許空白、全形半形正規化" instruction.
_FULLWIDTH_TRANSLATION = {0xFF00 + (i - 0x20): i for i in range(0x21, 0x7F)}
_FULLWIDTH_TRANSLATION[0x3000] = 0x20


def _normalize_for_match(text):
    """Fullwidth->halfwidth + strip all whitespace. Used ONLY to decide
    whether a hard_constraint's source_quote is verbatim-findable in
    question/documents text -- NEVER used for quantity grounding, which
    always goes through Ledger.grounds() instead (see module docstring)."""
    text = (text or '').translate(_FULLWIDTH_TRANSLATION)
    return re.sub(r'\s+', '', text)


def _check_hard_constraint(hc, path, errors, haystack):
    if not isinstance(hc, dict):
        errors.append(f'{path}: 必須是物件')
        return {'text': None, 'source_quote': None, 'has_source': False, 'status': 'model_asserted'}
    ok_quote = isinstance(hc.get('source_quote'), str)
    if not isinstance(hc.get('text'), str):
        errors.append(f'{path}.text: 缺少欄位或型別不是字串')
    if not ok_quote:
        errors.append(f'{path}.source_quote: 缺少欄位或型別不是字串')
    has_source = False
    if ok_quote:
        normalized_quote = _normalize_for_match(hc['source_quote'])
        has_source = bool(normalized_quote) and normalized_quote in haystack
    return {**hc, 'has_source': has_source, 'status': 'has_source' if has_source else 'model_asserted'}


def validate_extraction(obj, question='', documents=None):
    """Validates the Day-0 extraction JSON shape, extended with
    options[].calculations[] and options[].modifies_tasks[] (see module
    docstring). Returns {'valid': bool, 'errors': [str,...],
    'options': obj.get('options', []) (pass-through, unmodified),
    'hard_constraints': [each hard_constraint dict + 'has_source'/'status']}.

    hard_constraints classification (task requirement): a constraint's
    `source_quote` counts as "has_source" only when it is literally
    findable (after fullwidth/halfwidth + whitespace normalization) inside
    `question` or one of `documents[].body`/`documents[].excerpt`; otherwise
    it is marked 'model_asserted'. Callers (V5) must never treat a
    'model_asserted' constraint as grounding evidence for a VIOLATION.

    Never guesses a missing/malformed field: every problem becomes one
    entry in `errors`, and `valid` is False whenever `errors` is non-empty.
    Does not mutate `obj`."""
    documents = documents or []
    if not isinstance(obj, dict):
        return {'valid': False, 'errors': ['extraction JSON 必須是物件'], 'options': [], 'hard_constraints': []}
    errors = []
    options = obj.get('options')
    if not isinstance(options, list):
        errors.append('options: 缺少欄位或型別不是陣列')
        options = []
    for i, opt in enumerate(options):
        _check_option(opt, f'options[{i}]', errors)
    hcs = obj.get('hard_constraints')
    if not isinstance(hcs, list):
        errors.append('hard_constraints: 缺少欄位或型別不是陣列')
        hcs = []
    doc_texts = [
        _normalize_for_match(d.get('body') or d.get('excerpt') or '')
        for d in documents if isinstance(d, dict)
    ]
    haystack = _normalize_for_match(question) + '\n' + '\n'.join(doc_texts)
    checked_hcs = [_check_hard_constraint(hc, f'hard_constraints[{i}]', errors, haystack) for i, hc in enumerate(hcs)]
    return {'valid': len(errors) == 0, 'errors': errors, 'options': options, 'hard_constraints': checked_hcs}


# ---------------------------------------------------------------------------
# V1: calculations -> app.binding.verify_calculation()
# ---------------------------------------------------------------------------
def _calc_inputs_to_binding(inputs):
    """Adapts this module's extraction schema (task spec: inputs[var] =
    {'value','unit','meaning'}) to app.binding.verify_calculation()'s own
    input-spec shape (its docstring: {var: 'Q3' | 12 | {'ref':...,
    'meaning':...,'unit':...}}). The two are NOT the same shape -- binding's
    `ref` is either a ledger id ("Q3") or a literal value `_resolve()` looks
    up BY VALUE as a fallback. Passing this schema's numeric `value` through
    as `ref` lands on exactly that fallback path, i.e. grounds the input by
    (value, unit, meaning) against the ledger -- the same grounding every
    other verifier in this module uses, and consistent with the Day-0
    finding that a model's own source_quote cannot be trusted (see module
    docstring): `meaning`/`value`/`unit` are used, but no source_quote."""
    out = {}
    for var, spec in (inputs or {}).items():
        if not isinstance(spec, dict):
            continue
        out[var] = {'ref': spec.get('value'), 'unit': spec.get('unit'), 'meaning': spec.get('meaning')}
    return out


def verify_v1_calculations(option, ldg):
    """Runs every options[].calculations[] entry through
    binding.verify_calculation(). Status -> verdict mapping (task spec):
      REJECTED_BINDING                       -> VIOLATION
      ARITHMETIC_FAILED ("算術重算不符" --    -> VIOLATION
        this schema has no model-claimed result field to compare a
        recomputed value against, so "the recompute doesn't check out" is
        interpreted as binding.py's own ARITHMETIC_FAILED status, i.e. the
        formula could not be deterministically evaluated at all; see the
        report's "實際介面與本指令描述不同之處" for this interpretation call)
      UNVERIFIED_ASSUMED_INPUT               -> UNKNOWN(MISSING_DATA)
      INPUTS_BOUND_AND_ARITHMETIC_CHECKED    -> PASS
    L4 professional_validity is never granted here (binding.py itself never
    sets it for a plain calculation; this function does not add it either).

    Returns (results, verified_values) where verified_values maps a
    calculation's `name` -> its recomputed numeric value, for every PASS
    only -- V2 uses this to let a comparison cite an already-verified
    calculation result by name."""
    results = []
    verified_values = {}
    for calc in option.get('calculations') or []:
        if not isinstance(calc, dict):
            continue
        name = calc.get('name')
        claim = f"方案 {option.get('id')} 的計算「{name}」：{calc.get('formula')}"
        binding_calc = {'name': name, 'formula': calc.get('formula'),
                         'inputs': _calc_inputs_to_binding(calc.get('inputs')), 'unit': calc.get('unit')}
        outcome = binding_mod.verify_calculation(binding_calc, ldg)
        evidence = [{'tool': 'binding.verify_calculation', 'status': outcome['status'],
                     'inputs': outcome['inputs'], 'issues': outcome['issues'], 'value': outcome['value']}]
        status = outcome['status']
        if status in ('REJECTED_BINDING', 'ARITHMETIC_FAILED'):
            results.append(_record('V1', option.get('id'), claim, 'VIOLATION', None, evidence))
        elif status == 'UNVERIFIED_ASSUMED_INPUT':
            results.append(_record('V1', option.get('id'), claim, 'UNKNOWN', 'MISSING_DATA', evidence))
        else:  # INPUTS_BOUND_AND_ARITHMETIC_CHECKED
            results.append(_record('V1', option.get('id'), claim, 'PASS', None, evidence))
            if isinstance(name, str) and name:
                verified_values[name] = outcome['value']
    return results, verified_values


# ---------------------------------------------------------------------------
# V2: comparisons -- literal/grounded recomputation of a stated claim
# ---------------------------------------------------------------------------
_OPS = {
    '>': lambda a, b: a > b, '<': lambda a, b: a < b,
    '>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b,
    '=': lambda a, b: a == b, '==': lambda a, b: a == b,
    '!=': lambda a, b: a != b, '≥': lambda a, b: a >= b, '≤': lambda a, b: a <= b,
}


def _resolve_comparison_side(text, ldg, verified_calc_values):
    """Resolves one side of a comparison to (Decimal value, dimension, evidence).
    Dimension is None when the value came from an already-V1-verified
    calculation (a bare number with no ledger unit of its own) -- see
    verify_v2_comparisons()'s dimension-check for how that is handled.
    Returns (None, None, []) when the side cannot be grounded at all."""
    text = (text or '').strip()
    if text in verified_calc_values:
        value = verified_calc_values[text]
        if value is None:
            return None, None, []
        return Decimal(str(value)), None, [{'source': 'V1_verified_calculation', 'name': text, 'value': value}]
    m = ledger_mod._NUM_UNIT.search(text)
    if m:
        value_str, unit = m.group(1), m.group(2)
        hits = ldg.grounds(value_str, unit)
        if hits:
            q = hits[0]
            return Decimal(q['canonical']), q['dimension'], [_quantity_evidence(h) for h in hits]
        return None, None, []
    if re.fullmatch(r'-?\d+(?:\.\d+)?', text):
        hits = ldg.grounds(text)
        if hits:
            q = hits[0]
            return Decimal(q['canonical']), q['dimension'], [_quantity_evidence(h) for h in hits]
        return None, None, []
    return None, None, []


def verify_v2_comparisons(option, ldg, verified_calc_values=None):
    """For each options[].comparisons[] {'left','op','right'}: resolves both
    sides (grounded ledger quantity by value+unit, or an already-V1-verified
    calculation result referenced by name) and recomputes `left op right`
    deterministically.
      both sides grounded, same dimension (or one/both are bare verified-
        calculation numbers), comparison holds   -> PASS
      ... comparison does not hold                -> VIOLATION
      either side ungrounded, OR both grounded but dimensions differ and
        are not convertible                       -> UNKNOWN
          (MISSING_DATA when a side is simply ungrounded; AMBIGUOUS when
          both are grounded but not comparable, or `op` is not recognized)"""
    verified_calc_values = verified_calc_values or {}
    results = []
    for comp in option.get('comparisons') or []:
        if not isinstance(comp, dict):
            continue
        left_text, op, right_text = comp.get('left'), comp.get('op'), comp.get('right')
        claim = f"方案 {option.get('id')} 的比較聲稱：{left_text} {op} {right_text}"
        left_val, left_dim, left_ev = _resolve_comparison_side(left_text, ldg, verified_calc_values)
        right_val, right_dim, right_ev = _resolve_comparison_side(right_text, ldg, verified_calc_values)
        evidence = left_ev + right_ev
        if left_val is None or right_val is None:
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'MISSING_DATA', evidence))
            continue
        if left_dim and right_dim and left_dim != right_dim and {left_dim, right_dim} != {'money', 'amount_wan'}:
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS', evidence))
            continue
        fn = _OPS.get((op or '').strip())
        if fn is None:
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS', evidence))
            continue
        verdict = 'PASS' if fn(left_val, right_val) else 'VIOLATION'
        results.append(_record('V2', option.get('id'), claim, verdict, None, evidence))
    return results


# ---------------------------------------------------------------------------
# V3: time-quantity role check
# ---------------------------------------------------------------------------
#: Generic (domain-agnostic) role keywords, grouped by the role they imply.
#: Full text (task requirement to list in full here):
#:   remaining_time: 剩餘、尚餘、還有
#:   deadline:       期限、截止、到期、須於
#:   duration:       工期、耗時、需要、所需
#:   lead_time:      交期、前置時間
_V3_ROLE_WORDS = {
    '剩餘': 'remaining_time', '尚餘': 'remaining_time', '還有': 'remaining_time',
    '期限': 'deadline', '截止': 'deadline', '到期': 'deadline', '須於': 'deadline',
    '工期': 'duration', '耗時': 'duration', '需要': 'duration', '所需': 'duration',
    '交期': 'lead_time', '前置時間': 'lead_time',
}
_V3_ROLES_CHECKED = {'duration', 'remaining_time', 'deadline', 'lead_time'}


def verify_v3_time_roles(option, ldg):
    """For each quantity in options[].quantities[] whose declared `role` is
    one of duration/remaining_time/deadline/lead_time, finds its source via
    Ledger.grounds(value, unit) (never the model's own source_quote) and
    checks whether the source text's label/context uniquely implies a
    DIFFERENT role than the one claimed.
      exactly one grounded source, its label/context contains role words
        that all map to the SAME role, and that role != the claimed role
                                                        -> VIOLATION
      ... that role == the claimed role                -> PASS
      zero grounded sources                             -> UNKNOWN(MISSING_DATA)
      more than one grounded source (ambiguous which is the real one),
        OR the label/context has no role word, OR it has role words that
        map to more than one distinct role               -> UNKNOWN(AMBIGUOUS)"""
    results = []
    for q in option.get('quantities') or []:
        if not isinstance(q, dict):
            continue
        role = q.get('role')
        if role not in _V3_ROLES_CHECKED:
            continue
        value, unit = q.get('value'), q.get('unit')
        claim = f"方案 {option.get('id')} 聲稱 {value}{unit or ''} 的角色是 {role}"
        hits = ldg.grounds(value, unit)
        if not hits:
            results.append(_record('V3', option.get('id'), claim, 'UNKNOWN', 'MISSING_DATA', []))
            continue
        if len(hits) > 1:
            results.append(_record('V3', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [_quantity_evidence(h) for h in hits]))
            continue
        hit = hits[0]
        haystack = (hit.get('label') or '') + (hit.get('context') or '')
        found_roles = {r for w, r in _V3_ROLE_WORDS.items() if w in haystack}
        if len(found_roles) != 1:
            results.append(_record('V3', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [_quantity_evidence(hit)]))
            continue
        actual_role = next(iter(found_roles))
        verdict = 'PASS' if actual_role == role else 'VIOLATION'
        results.append(_record('V3', option.get('id'), claim, verdict, None, [_quantity_evidence(hit)]))
    return results


# ---------------------------------------------------------------------------
# V4: critical path
# ---------------------------------------------------------------------------
#: Generic resource-constraint keywords (task's full list). Their presence
#: anywhere in `question`/`documents` means the unconstrained finish-to-start
#: critical_path() model (see app/binding.py's critical_path() docstring,
#: assumption "resources are not constrained") may not actually apply, so
#: V4 withholds judgment entirely rather than compute a number that assumes
#: away a real-world constraint the text itself raised.
_V4_RESOURCE_WORDS = ('同一人', '同一台', '人力不足', '資源限制', '不能同時', '無法並行', '重疊', '部分重疊')


def _ground_quantity_unique(value, unit, ldg):
    """Grounds (value, unit) via Ledger.grounds(); returns the single
    matching Quantity dict, or None when there are zero or more than one
    match -- V4 needs an UNAMBIGUOUS single source for every task duration/
    deadline; more than one match is exactly as unusable here as zero."""
    hits = ldg.grounds(value, unit)
    if len(hits) != 1:
        return None
    return hits[0]


def _documents_text(documents):
    return '\n'.join((d.get('body') or d.get('excerpt') or '') for d in (documents or []) if isinstance(d, dict))


def verify_v4_critical_path(option, ldg, question=None, documents=None):
    """Schedule-feasibility check via binding.critical_path(). Runs ONLY
    when every precondition below holds; any failure makes the WHOLE
    option-level V4 check a single UNKNOWN record (never a guessed
    VIOLATION/PASS):
      - every task's duration, and the option's single declared deadline
        (a quantities[] entry with role='deadline'), must be uniquely
        groundable via Ledger.grounds() -- else UNKNOWN(MISSING_DATA)
      - every task's `after` predecessor id must exist among this option's
        own tasks -- else UNKNOWN(MISSING_DATA)
      - question/documents must not contain a resource-constraint keyword
        (see _V4_RESOURCE_WORDS) -- else UNKNOWN(AMBIGUOUS)
      - task durations and the deadline must share the same Ledger time
        dimension (e.g. 週/天/月/年 all canonicalize to 'time'=day-
        equivalent via app/ledger.py's _UNITS table; 小時/分鐘 is a SEPARATE
        'hour'/'minute' dimension, never silently mixed in) -- else
        UNKNOWN(AMBIGUOUS)
      - every options[].modifies_tasks[] entry must reference a real task id
        and have a uniquely-groundable new_duration -- else UNKNOWN(MISSING_DATA)

    When all of the above hold, durations/deadline are converted to Ledger's
    canonical (day-equivalent, for the 'time' dimension) unit and handed to
    binding.critical_path() twice -- once for the baseline tasks, once with
    modifies_tasks applied (if any):
      claims_feasible == 'yes' and the adjusted total > deadline  -> VIOLATION
      claims_feasible == 'yes', modifies_tasks given, and EVERY modified
        task had positive float (slack) in the BASELINE critical path (i.e.
        none of them were ever on the critical path, so adjusting only them
        cannot shorten the project)                                -> VIOLATION
      claims_feasible == 'yes', neither of the above                -> PASS
      claims_feasible == 'conditional' (condition not formalized enough to
        verify deterministically)                                   -> UNKNOWN(AMBIGUOUS)
      claims_feasible == 'no' (nothing is being asserted as feasible,
        so there is nothing for this check to contest)              -> PASS

    Options with no tasks[] produce no V4 record at all (nothing to check)."""
    option_id = option.get('id')
    tasks = [t for t in (option.get('tasks') or []) if isinstance(t, dict)]
    claim = f'方案 {option_id} 的關鍵路徑／期限可行性'
    if not tasks:
        return []
    hit_words = [w for w in _V4_RESOURCE_WORDS if w in ((question or '') + '\n' + _documents_text(documents))]
    if hit_words:
        return [_record('V4', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                         [{'resource_constraint_words_found': hit_words}])]
    task_ids = {t.get('id') for t in tasks}
    grounded = {}
    dims = set()
    for t in tasks:
        tid = t.get('id')
        for pred in (t.get('after') or []):
            if pred not in task_ids:
                return [_record('V4', option_id, claim, 'UNKNOWN', 'MISSING_DATA',
                                 [{'missing_predecessor': pred, 'task_id': tid}])]
        q = _ground_quantity_unique(t.get('duration'), t.get('unit'), ldg)
        if q is None:
            return [_record('V4', option_id, claim, 'UNKNOWN', 'MISSING_DATA',
                             [{'ungrounded_task_duration': {'task_id': tid, 'value': t.get('duration'), 'unit': t.get('unit')}}])]
        grounded[tid] = q
        dims.add(q['dimension'])

    deadline_qs = [q for q in (option.get('quantities') or []) if isinstance(q, dict) and q.get('role') == 'deadline']
    if len(deadline_qs) != 1:
        return [_record('V4', option_id, claim, 'UNKNOWN',
                         'MISSING_DATA' if not deadline_qs else 'AMBIGUOUS',
                         [{'deadline_quantities_declared': len(deadline_qs)}])]
    deadline_q = _ground_quantity_unique(deadline_qs[0].get('value'), deadline_qs[0].get('unit'), ldg)
    if deadline_q is None:
        return [_record('V4', option_id, claim, 'UNKNOWN', 'MISSING_DATA', [{'deadline': 'not_uniquely_grounded'}])]
    dims.add(deadline_q['dimension'])
    if len(dims) > 1:
        return [_record('V4', option_id, claim, 'UNKNOWN', 'AMBIGUOUS', [{'mixed_time_dimensions': sorted(dims)}])]

    deadline = Decimal(deadline_q['canonical'])
    baseline_tasks = [{'id': t.get('id'), 'duration': float(Decimal(grounded[t.get('id')]['canonical'])),
                        'after': list(t.get('after') or [])} for t in tasks]
    try:
        baseline_cp = binding_mod.critical_path(baseline_tasks)
    except ValueError as e:
        return [_record('V4', option_id, claim, 'UNKNOWN', 'MISSING_DATA', [{'critical_path_error': str(e)}])]

    modifies = [m for m in (option.get('modifies_tasks') or []) if isinstance(m, dict)]
    modified_durations = {tid: Decimal(q['canonical']) for tid, q in grounded.items()}
    for m in modifies:
        tid = m.get('task_id')
        if tid not in task_ids:
            return [_record('V4', option_id, claim, 'UNKNOWN', 'MISSING_DATA', [{'modifies_unknown_task': tid}])]
        mq = _ground_quantity_unique(m.get('new_duration'), m.get('unit'), ldg)
        if mq is None:
            return [_record('V4', option_id, claim, 'UNKNOWN', 'MISSING_DATA',
                             [{'modifies_task_without_quantified_duration': tid}])]
        if mq['dimension'] != deadline_q['dimension']:
            return [_record('V4', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                             [{'modifies_task_dimension_mismatch': tid}])]
        modified_durations[tid] = Decimal(mq['canonical'])

    if modifies:
        modified_tasks = [{'id': t.get('id'), 'duration': float(modified_durations[t.get('id')]),
                            'after': list(t.get('after') or [])} for t in tasks]
        try:
            adjusted_cp = binding_mod.critical_path(modified_tasks)
        except ValueError as e:
            return [_record('V4', option_id, claim, 'UNKNOWN', 'MISSING_DATA', [{'critical_path_error': str(e)}])]
    else:
        adjusted_cp = baseline_cp

    tool_evidence = [{'tool': 'binding.critical_path', 'baseline_total_canonical': baseline_cp['total'],
                       'adjusted_total_canonical': adjusted_cp['total'], 'deadline_canonical': str(deadline),
                       'baseline_float': baseline_cp['float'], 'time_dimension': deadline_q['dimension']}]
    claims_feasible = option.get('claims_feasible')
    if claims_feasible == 'conditional':
        return [_record('V4', option_id, claim, 'UNKNOWN', 'AMBIGUOUS', tool_evidence)]
    if claims_feasible != 'yes':
        return [_record('V4', option_id, claim, 'PASS', None, tool_evidence)]
    if Decimal(str(adjusted_cp['total'])) > deadline:
        return [_record('V4', option_id, claim, 'VIOLATION', None, tool_evidence)]
    if modifies and all(baseline_cp['float'].get(m.get('task_id'), 0) > 0 for m in modifies):
        return [_record('V4', option_id, claim, 'VIOLATION', None, tool_evidence)]
    return [_record('V4', option_id, claim, 'PASS', None, tool_evidence)]


# ---------------------------------------------------------------------------
# V5: constraint self-relaxation (annotation only -- never a verdict trigger)
# ---------------------------------------------------------------------------
def verify_v5_constraint_relaxation(option, hard_constraints):
    """Scans options[].assumptions[] (the only free-text field this schema
    gives a model to say "I'm relaxing constraint X" in) for text that
    overlaps a hard_constraint's `text` by >=3 two-character grams (same
    bigram-overlap heuristic app/binding.py's own `_grams()` helper already
    uses for its `meaning` vs source label/context check -- reused here
    rather than re-implemented).

    Every match is recorded as an ANNOTATION ONLY: verdict is always
    UNKNOWN(OUT_OF_SCOPE), regardless of whether the matched hard_constraint
    itself has a real source (`has_source`/`status` from validate_extraction)
    -- deciding whether relaxing a constraint is actually acceptable is a
    human/business call, and this verifier must never be read as a
    VIOLATION/PASS verdict or used to trigger an automatic repair."""
    results = []
    option_id = option.get('id')
    for assumption in option.get('assumptions') or []:
        if not isinstance(assumption, str) or not assumption.strip():
            continue
        agrams = binding_mod._grams(assumption)
        for hc in hard_constraints or []:
            hc_text = hc.get('text') if isinstance(hc, dict) else None
            if not hc_text:
                continue
            if len(agrams & binding_mod._grams(hc_text)) >= 3:
                results.append(_record(
                    'V5', option_id,
                    f'方案自述假設「{assumption}」疑似涉及放寬約束「{hc_text}」',
                    'UNKNOWN', 'OUT_OF_SCOPE',
                    [{'assumption': assumption, 'hard_constraint': hc_text,
                      'hard_constraint_status': hc.get('status')}]))
    return results


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------
def verify_option(option, ldg, hard_constraints=(), question=None, documents=None):
    """Runs V1-V5 for one options[] entry, in order (V2 depends on V1's
    verified_calc_values; the others are independent). Returns a flat list
    of verdict records."""
    results = []
    v1_results, verified_values = verify_v1_calculations(option, ldg)
    results += v1_results
    results += verify_v2_comparisons(option, ldg, verified_values)
    results += verify_v3_time_roles(option, ldg)
    results += verify_v4_critical_path(option, ldg, question, documents)
    results += verify_v5_constraint_relaxation(option, hard_constraints)
    return results


def verify_advice(extraction, question='', documents=None):
    """Top-level entry point: validates `extraction` (the JSON object an
    LLM produced, e.g. via app.reasoning.build_extraction_prompt()), builds
    a ledger from `question`+`documents` (app.ledger.build_ledger()), and
    runs verify_option() for every options[] entry. Returns:
      {'valid_extraction': bool, 'validation_errors': [...],
       'hard_constraints': [...annotated with has_source/status...],
       'results': [verdict dicts...], 'summary': summarize(...)}
    Never calls a model; never mutates its arguments. When the extraction
    fails schema validation, no verifier runs at all (fail-closed, same
    philosophy app/chat.py's M7 already uses) -- `results` is empty and
    `summary` reflects zero checks."""
    documents = documents or []
    validation = validate_extraction(extraction, question, documents)
    if not validation['valid']:
        return {'valid_extraction': False, 'validation_errors': validation['errors'],
                'hard_constraints': [], 'results': [], 'summary': summarize([])}
    ldg = ledger_mod.build_ledger([question or ''], documents)
    results = []
    for option in validation['options']:
        results += verify_option(option, ldg, validation['hard_constraints'], question, documents)
    return {'valid_extraction': True, 'validation_errors': [],
            'hard_constraints': validation['hard_constraints'],
            'results': results, 'summary': summarize(results)}


def summarize(results):
    """Deterministic, non-judgmental rollup: counts only. The summary text
    MUST NEVER contain an overall feasibility/safety claim ("可行"/"安全"/
    "已驗證可行"/"保證" etc) -- tests/test_advice_verify.py asserts this with
    a banned-phrase scan. The entire reason this module exists is that only
    a PER-CLAIM verdict (PASS/VIOLATION/UNKNOWN) is ever deterministically
    justified; an aggregate verdict over an option or the whole advice is
    exactly the kind of unsupported claim app/chat.py's M7
    (_reply_is_trustworthy, see ai_progress/ASSIGNMENT3/day0/CALL_CHAIN.md)
    already exists to catch a MODEL making -- this tool must not
    reintroduce the same failure mode in its own output."""
    verdict_counts = {'PASS': 0, 'VIOLATION': 0, 'UNKNOWN': 0}
    reason_counts = {'MISSING_DATA': 0, 'OUT_OF_SCOPE': 0, 'AMBIGUOUS': 0}
    for r in results:
        verdict_counts[r['verdict']] = verdict_counts.get(r['verdict'], 0) + 1
        if r['verdict'] == 'UNKNOWN' and r.get('reason_code') in reason_counts:
            reason_counts[r['reason_code']] += 1
    total = len(results)
    reason_parts = '、'.join(f'{code}:{count}' for code, count in reason_counts.items() if count)
    text = f"已檢查 {total} 項：通過 {verdict_counts['PASS']}、違反 {verdict_counts['VIOLATION']}、無法驗證 {verdict_counts['UNKNOWN']}"
    if reason_parts:
        text += f"（原因：{reason_parts}）"
    text += '。'
    return {'counts': {'verdict': verdict_counts, 'reason_code': reason_counts}, 'text': text}
