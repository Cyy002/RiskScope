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

Second package revision adds a second kind of grounding: a VIOLATION that
depends on what the model's OWN DRAFT reply claimed (V1's claimed
calculation result; V4's claims_meets_deadline/claims_shortens_total_
duration; V4's task-dependency edges) must also be traceable to that draft
via `draft_quote` -- see `_draft_supports()` and the
`verify_advice(..., draft_text=...)` parameter. A VIOLATION that depends on
an extraction-model claim the draft never actually made is exactly the kind
of "fixing something the draft didn't say" this tool must never do; such
cases are downgraded to UNKNOWN(AMBIGUOUS), never silently promoted to PASS
and never left as an unsupported VIOLATION.

Third package revision (consultant fix 1c) extends the SAME draft-support
gate to V2 (comparisons[].draft_quote) and V3 (quantities[].draft_quote,
kept SEPARATE from quantities[].source_quote -- see _check_quantity()'s
docstring for why) -- every VIOLATION this module can ever produce (V1-V4)
now requires draft support; only V5 is exempt (it never produces a
VIOLATION at all). It also adds `_DRAFT_QUOTE_MIN_LENGTH`: a draft_quote
shorter than that (after normalization) can never support anything, so a
vacuous fragment like "可行"/"是" cannot trivially "support" an unrelated
VIOLATION merely by substring-matching almost any draft.

Four deterministic verifiers (V1-V4) plus one self-declaration recorder (V5):
  V1 calculations      -- app.binding.verify_calculation(); see its
                           docstring below for the full status->verdict table
  V2 comparisons       -- literal/grounded recomputation of a stated left-op-right claim
  V3 time-quantity role -- app.ledger.Ledger.grounds() + a fixed role-keyword
                           table, resolved per-clause (see verify_v3_time_roles)
  V4 critical path      -- app.binding.critical_path(), gated on two explicit
                           option-level claims (see verify_v4_critical_path)
  V5 constraint self-relaxation -- annotation only, never a verdict trigger

Known limitation (documented in full in ai_progress/ASSIGNMENT3/day0/
KNOWN_LIMITATIONS.md): V4 never mixes the ledger's 'hour'/'minute' time
dimension with its day-based 'time' dimension (週/天/月/年) -- a task whose
duration is stated in hours cannot be compared against a deadline stated in
days; that combination always produces UNKNOWN(AMBIGUOUS), never a guess.

Every verdict record is {'verifier','option_id','claim','verdict','reason_code','evidence'}:
  verdict: 'PASS' | 'VIOLATION' | 'UNKNOWN'
  reason_code: None for PASS/VIOLATION; one of 'MISSING_DATA'/'OUT_OF_SCOPE'/
               'AMBIGUOUS' for UNKNOWN (enforced by `_record()`)
  evidence: a list of ledger-item references (source_id/label/value) and/or
            tool-output dicts (binding.verify_calculation()/critical_path()
            results) -- never just a copy of the model's own prose.

Design principle (reiterated per-verifier below): a VIOLATION is only ever
raised when both the SOURCE and the CONDITION needed to judge it are fully
grounded in a deterministic tool's output (and, where applicable, the
model's own draft reply). Anything less -- no source, an ambiguous source,
an un-computable condition, an unsupported draft claim -- is UNKNOWN, never
a forced VIOLATION and never a silently-assumed PASS.

This module never calls a model, never performs network/DB I/O, and only
imports (read-only use of) app.ledger / app.binding, per the task's
authorized-reuse list.
"""
from __future__ import annotations
import json
import math
import re
from decimal import Decimal, InvalidOperation

from . import binding as binding_mod, ledger as ledger_mod

# ---------------------------------------------------------------------------
# Verdict record
# ---------------------------------------------------------------------------
_VALID_VERDICTS = {'PASS', 'VIOLATION', 'UNKNOWN'}
_VALID_REASON_CODES = {'MISSING_DATA', 'OUT_OF_SCOPE', 'AMBIGUOUS'}


def _record(verifier, option_id, claim, verdict, reason_code, evidence, match_key=None):
    if verdict not in _VALID_VERDICTS:
        raise ValueError(f'invalid verdict {verdict!r}')
    if verdict == 'UNKNOWN' and reason_code not in _VALID_REASON_CODES:
        raise ValueError(f'UNKNOWN verdict requires reason_code in {_VALID_REASON_CODES}, got {reason_code!r}')
    if verdict != 'UNKNOWN' and reason_code is not None:
        raise ValueError(f'{verdict} verdict must have reason_code=None, got {reason_code!r}')
    # Package 6 fix (consultant item 3): an optional verifier-specific,
    # content-based identity for this claim ACROSS extraction rounds (see
    # _v1_match_key() and friends below) -- never derived from option_id
    # or the model's freely-rewordable claim/name text. None (the default)
    # means the caller has no such key for this record; app/chat.py's
    # repair loop then falls back to its OLD (verifier, option_id, claim)
    # key for it.
    return {'verifier': verifier, 'option_id': option_id, 'claim': claim,
            'verdict': verdict, 'reason_code': reason_code, 'evidence': list(evidence or []), 'match_key': match_key}


def _quantity_evidence(q):
    return {'source_id': q.get('source_id'), 'label': q.get('label'),
            'value': f"{q.get('value')}{q.get('unit')}", 'ref': q.get('ref')}


# Fullwidth ASCII (letters/digits/punctuation) -> halfwidth, plus the
# fullwidth space -- used for (1) hard_constraints source_quote matching
# against question/documents, and (2) `_draft_supports()`'s draft_quote
# matching against draft_text. NEVER used for quantity grounding, which
# always goes through Ledger.grounds() instead (see module docstring).
_FULLWIDTH_TRANSLATION = {0xFF00 + (i - 0x20): i for i in range(0x21, 0x7F)}
_FULLWIDTH_TRANSLATION[0x3000] = 0x20


def _normalize_for_match(text):
    """Fullwidth->halfwidth + strip all whitespace."""
    text = (text or '').translate(_FULLWIDTH_TRANSLATION)
    return re.sub(r'\s+', '', text)


def _strip_thousands_separators(text):
    """Package 11 fix (review-b r3 N6): removes a comma ONLY when it sits
    directly between two digits (a thousands separator within ONE
    number, e.g. "250,000") -- never a bare `.replace(',', '')` on a
    whole TEXT, which would also eat every Chinese clause-delimiting
    comma _normalize_for_match() already converted from fullwidth '，'
    to ASCII ',' (merging unrelated clauses together and badly confusing
    _clause_around_substring()/the "other number in this clause" check).
    Safe to call on an already-_normalize_for_match()-ed string."""
    return re.sub(r'(?<=\d),(?=\d)', '', text or '')


#: Minimum normalized length (see _normalize_for_match()) a draft_quote must
#: have before it can ever support anything (third package revision,
#: consultant-requested fix 1c). Without this floor, a short, generic
#: fragment like "可行" or "是" would trivially substring-match almost any
#: draft and falsely "support" a VIOLATION it has nothing specific to do
#: with; see ai_progress/ASSIGNMENT3/day0/KNOWN_LIMITATIONS.md for the
#: documented limitation this implies (a genuinely short but SPECIFIC claim
#: -- e.g. a single short number with no surrounding words -- can also be
#: rejected by this floor, same as a vacuous one; see that doc).
_DRAFT_QUOTE_MIN_LENGTH = 6


def _draft_supports(draft_text, draft_quote, *numbers):
    """True iff `draft_quote` (after _normalize_for_match) is at least
    _DRAFT_QUOTE_MIN_LENGTH characters long AND a non-empty literal
    substring of `draft_text`, AND every value in `numbers` (also
    normalized, as plain text) is separately findable somewhere in
    `draft_text` too. Used to gate every VIOLATION that depends on what the
    model's draft reply itself claimed (V1's result, V2's comparisons, V3's
    quantity role, V4's two claims fields and its dependency edges) --
    never the extraction model's own say-so. An empty/falsy `draft_text`
    (the default `verify_advice(..., draft_text='')` uses) always returns
    False, i.e. "nothing found" -- per design, this means no draft-
    dependent VIOLATION can ever fire unless a real draft_text is
    supplied."""
    if not draft_text or not isinstance(draft_quote, str) or not draft_quote.strip():
        return False
    # Package 11 fix (review-b r3 N6): a thousands-separator comma in the
    # DRAFT's own text (e.g. "250,000元") must not block a number lookup
    # for the same value written without one -- stripped from both sides
    # up front, same as claim_wrong_value_absent() already does.
    norm_draft = _strip_thousands_separators(_normalize_for_match(draft_text))
    norm_quote = _strip_thousands_separators(_normalize_for_match(draft_quote))
    if not norm_quote or len(norm_quote) < _DRAFT_QUOTE_MIN_LENGTH or norm_quote not in norm_draft:
        return False
    for n in numbers:
        if n is None:
            continue
        norm_n = _strip_thousands_separators(_normalize_for_match(str(n)))
        if norm_n and norm_n not in norm_draft:
            return False
    return True


# ---------------------------------------------------------------------------
# Package 7 fix (consultant item 2, hidden v3 set: V3 "判 PASS" misses /
# V2 MISSING_DATA): extraction FIDELITY enforcement -- a model's extraction
# sometimes silently "corrects" a declared value/role to what it knows is
# objectively right, while leaving the accompanying draft_quote as the
# (literally wrong) sentence the draft actually wrote. This hides a real
# draft error from the verifier instead of reporting it faithfully. These
# functions trust the QUOTE (what the draft literally says) over the
# model's own declared field whenever they disagree and the quote is
# unambiguous; when the quote cannot be reconciled with the declared field
# at all, the item is flagged `unfaithful` so the caller skips it rather
# than risk a wrong verdict built on a number/role the draft never stated.
# ---------------------------------------------------------------------------
def _numbers_in_text(text):
    """All distinct bare numbers found in `text`, in order of first
    appearance (app/ledger.py's own `_BARE` regex, reused not
    reimplemented)."""
    if not isinstance(text, str):
        return []
    norm = _normalize_for_match(text)
    return list(dict.fromkeys(m.group(1) for m in ledger_mod._BARE.finditer(norm)))


def _looks_like_literal_quantity(text):
    """True iff `text` contains at least one digit -- used to tell a
    literal number/quantity apart from a NAME reference (e.g. a V2
    comparison side citing an earlier calculation's `name`, which must
    never be overwritten by a bare number found in an unrelated quote)."""
    return isinstance(text, str) and bool(re.search(r'\d', text))


def _v1_enforce_result_fidelity(calc):
    """Returns (possibly-corrected calc, unfaithful: bool). No-op when
    `result` is absent/empty (nothing to check) or its own number is
    already findable in `result_draft_quote` (faithful). Otherwise: the
    quote has exactly one distinct number -> trust the QUOTE, override
    `result` to match it; TWO OR MORE distinct numbers -> genuinely
    ambiguous which one is meant, `unfaithful=True`. Zero numbers in the
    quote is deliberately NOT treated as unfaithful here -- that quote
    was never a candidate source for `result` in the first place (e.g. a
    quote that is not really about any number at all), and is left to
    the existing draft-support gate (_draft_supports()) downstream, which
    already handles "this quote isn't really in the draft" correctly."""
    result = calc.get('result')
    quote = calc.get('result_draft_quote')
    if result is None or (isinstance(result, str) and not result.strip()) or not isinstance(quote, str):
        return calc, False
    norm_result = _normalize_for_match(str(result))
    norm_quote = _normalize_for_match(quote)
    if norm_result and norm_result in norm_quote:
        return calc, False
    numbers = _numbers_in_text(quote)
    if len(numbers) == 1:
        return {**calc, 'result': numbers[0]}, False
    return calc, len(numbers) >= 2


def _v2_enforce_side_fidelity(comp):
    """Returns (possibly-corrected comp, unfaithful: bool). Checks `left`/
    `right` independently against `draft_quote`, same rule as
    _v1_enforce_result_fidelity() (including the zero-numbers exception --
    see its docstring) -- but ONLY for a side that itself looks like a
    literal quantity (_looks_like_literal_quantity()); a pure NAME
    reference (e.g. citing a V1-verified calculation by its `name`, no
    digits at all) is left completely untouched, since it was never meant
    to be found literally inside `draft_quote` in the first place."""
    quote = comp.get('draft_quote')
    if not isinstance(quote, str):
        return comp, False
    norm_quote = _normalize_for_match(quote)
    out = dict(comp)
    unfaithful = False
    for side in ('left', 'right'):
        val = comp.get(side)
        if not _looks_like_literal_quantity(val):
            continue
        norm_val = _normalize_for_match(val)
        if norm_val and norm_val in norm_quote:
            continue
        numbers = _numbers_in_text(quote)
        if len(numbers) == 1:
            out[side] = numbers[0]
        elif len(numbers) >= 2:
            unfaithful = True
    return out, unfaithful


def _v3_enforce_role_fidelity(quantity):
    """Returns a possibly-corrected quantity (never flags `unfaithful` --
    V3 already has its own, independent ambiguity handling downstream).
    Scans the quantity's own `draft_quote` for one of V3's role words
    (`_V3_ROLE_WORDS`/`_V3_ROLE_WORD_RE`, reused not reimplemented); if the
    quote's own word set maps to a SINGLE role that differs from the
    declared `role`, overrides `role` to match what the draft itself
    literally says. No change when the quote has no role word, an
    ambiguous (>1) set, or already agrees with the declared role."""
    quote = quantity.get('draft_quote')
    role = quantity.get('role')
    if not isinstance(quote, str) or role not in _V3_ROLES_CHECKED:
        return quantity
    roles = set()
    for m in _V3_ROLE_WORD_RE.finditer(quote):
        roles |= _V3_ROLE_WORDS[m.group(0)]
    for compound in _V3_RELATIVE_DEADLINE_COMPOUNDS:
        if compound in quote:
            roles |= {'deadline', 'remaining_time'}
    if len(roles) == 1 and role not in roles:
        return {**quantity, 'role': next(iter(roles))}
    return quantity


# ---------------------------------------------------------------------------
# validate_extraction: schema check for the Day-0 extraction JSON, extended
# with calculations[].result/result_unit/result_draft_quote,
# tasks[].after[] (now edge objects carrying their own draft_quote), and
# options[].claims_meets_deadline / claims_shortens_total_duration (+ their
# draft_quote fields). Never guesses a missing/malformed value -- every
# problem is appended to `errors`, nothing is silently defaulted or coerced.
# ---------------------------------------------------------------------------
_CLAIMS_FEASIBLE = {'yes', 'no', 'conditional'}
_QUANTITY_ROLES = {'duration', 'remaining_time', 'deadline', 'lead_time', 'capacity', 'cost', 'other'}
#: The four claim values options[].claims_meets_deadline / claims_shortens_
#: total_duration may take. 'absent' is a real, explicit value (the model
#: made no claim at all) -- treated identically to the field simply being
#: missing (see verify_v4_critical_path's docstring for how each value
#: is handled).
_V4_CLAIM_VALUES = {'yes', 'no', 'conditional', 'absent'}


def _is_number_or_str(x):
    return isinstance(x, (str, int, float)) and not isinstance(x, bool)


# ---------------------------------------------------------------------------
# Package 7 (R5): type / finite-value / size guards for the structural
# checks below. These only reject malformed extraction input (so the item
# is dropped); they never change how a well-formed item is judged.
# ---------------------------------------------------------------------------
#: Longest string accepted where a number is expected.
_MAX_NUMERIC_STR_LEN = 64
#: Longest calculation formula accepted (bounds app/binding.py's AST work).
_MAX_FORMULA_LEN = 500
#: Largest array accepted for any per-option item list / task.after.
_MAX_LIST_ITEMS = 200
#: Largest calculations[].inputs mapping accepted.
_MAX_CALC_INPUTS = 50
#: Largest options[] / hard_constraints[] accepted.
_MAX_OPTIONS = 50
_MAX_HARD_CONSTRAINTS = 200
_NON_FINITE_WORD_RE = re.compile(r'^[+-]?(nan|snan|inf|infinity)$', re.I)


def _is_finite_number_or_str(x):
    """Like _is_number_or_str, but also rejects non-finite numbers (NaN,
    +/-Infinity -- Python's json accepts those literals), strings spelling
    them (Decimal('NaN') constructs fine and only fails later on
    comparison), and over-long numeric strings."""
    if not _is_number_or_str(x):
        return False
    if isinstance(x, float):
        return math.isfinite(x)
    if isinstance(x, str):
        if len(x) > _MAX_NUMERIC_STR_LEN:
            return False
        return not _NON_FINITE_WORD_RE.match(x.strip().replace(',', ''))
    return True


def _is_enum(value, allowed):
    """Set membership only after an isinstance(str) check -- a JSON
    array/object is unhashable and used to raise TypeError here."""
    return isinstance(value, str) and value in allowed


def _check_list(val, path, errors, item_checker):
    if not isinstance(val, list):
        errors.append(f'{path}: 缺少欄位或型別不是陣列')
        return
    if len(val) > _MAX_LIST_ITEMS:
        errors.append(f'{path}: 陣列過長（{len(val)} > {_MAX_LIST_ITEMS}）')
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
    if isinstance(q.get('value'), str) and not _is_finite_number_or_str(q.get('value')):
        errors.append(f'{path}.value: 非有限數值或過長')
    if not _is_enum(q.get('role'), _QUANTITY_ROLES):
        errors.append(f'{path}.role: 缺少欄位或不是允許的角色之一（{"|".join(sorted(_QUANTITY_ROLES))}）')
    # draft_quote (third package revision, consultant fix 1c) is a
    # SEPARATE, OPTIONAL field from source_quote: source_quote is checked
    # against question/documents (never trusted for grounding -- see module
    # docstring); draft_quote is checked against the model's OWN draft
    # reply (via _draft_supports() in verify_v3_time_roles) to confirm the
    # draft itself used this quantity with this role, before V3 may ever
    # raise a VIOLATION over it.
    if 'draft_quote' in q and not isinstance(q.get('draft_quote'), str):
        errors.append(f'{path}.draft_quote: 型別不是字串')


def _check_comparison(c, path, errors):
    if not isinstance(c, dict):
        errors.append(f'{path}: 必須是物件')
        return
    for field in ('left', 'op', 'right'):
        if not isinstance(c.get(field), str):
            errors.append(f'{path}.{field}: 缺少欄位或型別不是字串')
    # OPTIONAL (third package revision, consultant fix 1c) -- see
    # verify_v2_comparisons()'s docstring for how this gates a VIOLATION.
    if 'draft_quote' in c and not isinstance(c.get('draft_quote'), str):
        errors.append(f'{path}.draft_quote: 型別不是字串')


def _check_after_edge(e, path, errors):
    """tasks[].after[] entries: {'id','draft_quote'} -- a plain task-id
    string is no longer accepted (second package revision: every dependency
    edge must carry its own draft_quote so verify_v4_critical_path() can
    confirm the draft actually asserted that dependency; see module
    docstring and verify_v4_critical_path's docstring)."""
    if not isinstance(e, dict):
        errors.append(f'{path}: 必須是物件（{{"id","draft_quote"}}），不接受純字串')
        return
    if not isinstance(e.get('id'), str):
        errors.append(f'{path}.id: 缺少欄位或型別不是字串')
    if not isinstance(e.get('draft_quote'), str):
        errors.append(f'{path}.draft_quote: 缺少欄位或型別不是字串')


def _check_task(t, path, errors):
    if not isinstance(t, dict):
        errors.append(f'{path}: 必須是物件')
        return
    if not isinstance(t.get('id'), str):
        errors.append(f'{path}.id: 缺少欄位或型別不是字串')
    if not _is_finite_number_or_str(t.get('duration')):
        errors.append(f'{path}.duration: 缺少欄位、型別不是數字/字串，或非有限數值')
    if not isinstance(t.get('unit'), str):
        errors.append(f'{path}.unit: 缺少欄位或型別不是字串')
    _check_list(t.get('after'), f'{path}.after', errors, _check_after_edge)


def _check_calculation(c, path, errors):
    if not isinstance(c, dict):
        errors.append(f'{path}: 必須是物件')
        return
    if not isinstance(c.get('name'), str):
        errors.append(f'{path}.name: 缺少欄位或型別不是字串')
    if not isinstance(c.get('formula'), str):
        errors.append(f'{path}.formula: 缺少欄位或型別不是字串')
    elif len(c['formula']) > _MAX_FORMULA_LEN:
        errors.append(f'{path}.formula: 過長（{len(c["formula"])} > {_MAX_FORMULA_LEN}）')
    if not isinstance(c.get('unit'), str):
        errors.append(f'{path}.unit: 缺少欄位或型別不是字串')
    inputs = c.get('inputs')
    if not isinstance(inputs, dict):
        errors.append(f'{path}.inputs: 缺少欄位或型別不是物件')
    elif len(inputs) > _MAX_CALC_INPUTS:
        errors.append(f'{path}.inputs: 過多（{len(inputs)} > {_MAX_CALC_INPUTS}）')
    else:
        for var, spec in inputs.items():
            p = f'{path}.inputs.{var}'
            if not isinstance(spec, dict):
                errors.append(f'{p}: 必須是物件')
                continue
            if not _is_finite_number_or_str(spec.get('value')):
                errors.append(f'{p}.value: 缺少欄位、型別不是數字/字串，或非有限數值')
            if not isinstance(spec.get('unit'), str):
                errors.append(f'{p}.unit: 缺少欄位或型別不是字串')
            if not isinstance(spec.get('meaning'), str):
                errors.append(f'{p}.meaning: 缺少欄位或型別不是字串')
    # result/result_unit/result_draft_quote are OPTIONAL (the draft may not
    # have stated a claimed numeric result at all) -- only type-checked
    # when the key is present; never defaulted.
    if 'result' in c and not _is_finite_number_or_str(c.get('result')):
        errors.append(f'{path}.result: 型別不是數字/字串，或非有限數值')
    if 'result_unit' in c and not isinstance(c.get('result_unit'), str):
        errors.append(f'{path}.result_unit: 型別不是字串')
    if 'result_draft_quote' in c and not isinstance(c.get('result_draft_quote'), str):
        errors.append(f'{path}.result_draft_quote: 型別不是字串')


def _check_modifies_task(m, path, errors):
    if not isinstance(m, dict):
        errors.append(f'{path}: 必須是物件')
        return
    if not isinstance(m.get('task_id'), str):
        errors.append(f'{path}.task_id: 缺少欄位或型別不是字串')
    if not _is_finite_number_or_str(m.get('new_duration')):
        errors.append(f'{path}.new_duration: 缺少欄位、型別不是數字/字串，或非有限數值')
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
    if not _is_enum(opt.get('claims_feasible'), _CLAIMS_FEASIBLE):
        errors.append(f'{path}.claims_feasible: 缺少欄位或不是 yes|no|conditional 之一')
    _check_list(opt.get('quantities'), f'{path}.quantities', errors, _check_quantity)
    _check_list(opt.get('comparisons'), f'{path}.comparisons', errors, _check_comparison)
    _check_list(opt.get('tasks'), f'{path}.tasks', errors, _check_task)
    if not isinstance(opt.get('assumptions'), list) or not all(isinstance(a, str) for a in opt.get('assumptions', [])):
        errors.append(f'{path}.assumptions: 缺少欄位或型別不是字串陣列')
    _check_list(opt.get('calculations'), f'{path}.calculations', errors, _check_calculation)
    _check_list(opt.get('modifies_tasks'), f'{path}.modifies_tasks', errors, _check_modifies_task)
    # claims_meets_deadline / claims_shortens_total_duration (+ their
    # draft_quote fields) are OPTIONAL -- only checked when present.
    for claim_field in ('claims_meets_deadline', 'claims_shortens_total_duration'):
        if claim_field in opt and not _is_enum(opt.get(claim_field), _V4_CLAIM_VALUES):
            errors.append(f'{path}.{claim_field}: 不是 yes|no|conditional|absent 之一')
        quote_field = f'{claim_field}_draft_quote'
        if quote_field in opt and not isinstance(opt.get(quote_field), str):
            errors.append(f'{path}.{quote_field}: 型別不是字串')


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


#: Per-option item lists whose entries are validated (and, when malformed,
#: dropped) one by one -- package 2b "item-level fail-closed".
_ITEM_LIST_FIELDS = ('quantities', 'comparisons', 'tasks', 'calculations', 'modifies_tasks')
#: Package 2c (consultant ruling): option-level list fields that, when
#: ABSENT (key not present at all), are normalized to [] instead of
#: invalidating the option. Safe direction: an empty list can only remove
#: checks, never create a VIOLATION. A key that is PRESENT with the wrong
#: type (including JSON null) is not normalized -- the 2b drop rules apply.
_NORMALIZABLE_LIST_FIELDS = ('quantities', 'comparisons', 'tasks', 'calculations', 'modifies_tasks',
                             'assumptions', 'actions')


def _normalize_missing_lists(opt, path, normalized):
    """Returns `opt` itself when nothing is missing, else a shallow copy
    with every absent _NORMALIZABLE_LIST_FIELDS key set to []; appends each
    normalized path to `normalized`. Never mutates `opt`."""
    if not isinstance(opt, dict):
        return opt
    missing = [f for f in _NORMALIZABLE_LIST_FIELDS if f not in opt]
    if not missing:
        return opt
    normalized.extend(f'{path}.{f}' for f in missing)
    return {**opt, **{f: [] for f in missing}}


def _normalize_after_edge_key_typo(opt):
    """Package 7 fix (consultant item 3, V4 0/4): a recurring extraction
    key typo seen in real transcripts (ai_progress/ASSIGNMENT3/day1/
    recall_raw*/.../RC5_V4_critical_path*/extract1.txt and .../N07_V4_
    baseline*/extract1.txt) -- a tasks[].after[] edge dict with a key
    literally named "draft,quote" (comma typo) instead of "draft_quote".
    Renamed in-place on a COPY before schema validation, which would
    otherwise reject that single edge for a missing draft_quote and, via
    _clean_option()'s CPM-integrity cascade, drop the WHOLE option's
    tasks[] over one mistyped key. Returns `opt` itself when nothing
    needs fixing; never mutates `opt`."""
    tasks = opt.get('tasks') if isinstance(opt, dict) else None
    if not isinstance(tasks, list):
        return opt
    new_tasks, any_task_changed = [], False
    for t in tasks:
        if not isinstance(t, dict) or not isinstance(t.get('after'), list):
            new_tasks.append(t)
            continue
        new_after, any_edge_changed = [], False
        for e in t['after']:
            if isinstance(e, dict) and 'draft_quote' not in e and 'draft,quote' in e:
                fixed = {k: v for k, v in e.items() if k != 'draft,quote'}
                fixed['draft_quote'] = e['draft,quote']
                new_after.append(fixed)
                any_edge_changed = True
            else:
                new_after.append(e)
        if any_edge_changed:
            t = {**t, 'after': new_after}
            any_task_changed = True
        new_tasks.append(t)
    return {**opt, 'tasks': new_tasks} if any_task_changed else opt


def _split_option_errors(opt, path):
    """Runs the unchanged _check_option() on one option and partitions its
    error strings into (option_level_errors, {(list_name, index): [errors]}).
    An error belongs to an item when its path starts with
    `{path}.{list_name}[{index}]`; everything else (missing/mistyped
    option-level field, a list field that is not an array at all) is
    option-level and invalidates the whole option."""
    errors = []
    _check_option(opt, path, errors)
    item_re = re.compile(re.escape(path) + r'\.(' + '|'.join(_ITEM_LIST_FIELDS) + r')\[(\d+)\]')
    option_level, per_item = [], {}
    for e in errors:
        m = item_re.match(e)
        if m:
            per_item.setdefault((m.group(1), int(m.group(2))), []).append(e)
        else:
            option_level.append(e)
    return option_level, per_item


def _clean_option(opt, path, per_item, dropped):
    """Returns a shallow copy of `opt` with every malformed item removed
    from its item lists, appending one dropped_items record per removal.
    CPM integrity rule: V4 recomputes a critical path over the option's
    COMPLETE task set, so a partial set could silently produce a wrong
    total. If any tasks[] entry is dropped, ALL of that option's tasks and
    modifies_tasks are dropped; if any modifies_tasks[] entry is dropped,
    all of its modifies_tasks are dropped.

    Package 3 fix (Codex review R3): when the cascade clears
    modifies_tasks (either branch -- a dropped task OR a dropped
    modification itself), `cleaned['_modifies_tasks_incomplete']` is set to
    True. This is an INTERNAL marker (leading underscore, never part of
    the public extraction schema) that verify_v4_critical_path() checks
    before ever computing anything: previously, clearing modifies_tasks to
    [] was indistinguishable from "this option never claimed a
    modification at all", so V4 silently fell back to the UNMODIFIED
    baseline schedule and could judge a claims_meets_deadline/claims_
    shortens_total_duration claim using durations the draft never actually
    proposed (real Codex repro: a legitimate "A: 10d -> 3d" entry was
    dropped alongside one malformed sibling entry, and V4 then judged the
    claim against A's ORIGINAL 10-day duration). With the marker set, V4
    emits UNKNOWN(MISSING_DATA) for any 'yes' claim instead of ever
    touching baseline."""
    cleaned = dict(opt)
    for name in _ITEM_LIST_FIELDS:
        items = opt.get(name)
        kept = []
        for i, item in enumerate(items):
            errs = per_item.get((name, i))
            if errs:
                dropped.append({'path': f'{path}.{name}[{i}]', 'reason': '；'.join(errs)})
            else:
                kept.append(item)
        cleaned[name] = kept
    cascade = []
    if any(k[0] == 'tasks' for k in per_item):
        cascade = [('tasks', '同方案有任務被丟棄，要徑計算需要完整任務集合'),
                   ('modifies_tasks', '同方案有任務被丟棄，要徑計算需要完整任務集合')]
    elif any(k[0] == 'modifies_tasks' for k in per_item):
        cascade = [('modifies_tasks', '同方案有 modifies_tasks 項目被丟棄，調整後要徑需要完整調整集合')]
    for name, reason in cascade:
        for i, item in enumerate(opt.get(name)):
            if (name, i) not in per_item:
                dropped.append({'path': f'{path}.{name}[{i}]', 'reason': reason})
        cleaned[name] = []
    if cascade:
        cleaned['_modifies_tasks_incomplete'] = True
    return cleaned


def validate_extraction(obj, question='', documents=None):
    """Validates the extraction JSON shape (see module docstring for the
    full current schema).

    Package 2b -- item-level fail-closed. Only two conditions make the
    extraction STRUCTURALLY invalid as a whole: `obj` is not a JSON object,
    or `options` is not an array. Every other problem only drops the
    smallest enclosing item:
      - an options[i] entry that is not an object or has a missing/mistyped
        option-level field (id/summary/actions/claims_feasible/assumptions,
        a non-array item list, a bad claims_* value) -> that option is
        dropped;
      - a malformed quantities/comparisons/tasks/calculations/modifies_tasks
        entry -> only that entry is dropped (see _clean_option() for the
        tasks/modifies_tasks completeness cascade);
      - a malformed hard_constraints[i] -> that constraint is dropped; a
        non-array hard_constraints -> treated as [] (recorded as dropped).
    Package 2c: before any of the above, an option-level list field in
    _NORMALIZABLE_LIST_FIELDS that is ABSENT is normalized to [] (listed in
    `normalized_fields`, and also noted in `errors` so the strict `valid`
    flag stays False); present-but-wrong-type is still dropped as above.
    Dropped items never reach any verifier, so they can never produce a
    verdict. Each drop is recorded in `dropped_items` as {'path','reason'}.

    Returns {
      'valid': bool -- STRICT (unchanged meaning): True only when there
               were no errors at all (nothing dropped);
      'structurally_valid': bool -- the package-2b gate described above;
      'errors': [str,...] -- every problem found, dropped or not;
      'dropped_items': [{'path','reason'},...];
      'normalized_fields': [path,...] -- absent list fields set to [];
      'input_option_count': int -- len(options) before dropping;
      'options': the options that survived (the original list object,
                 unmodified, when nothing was dropped; otherwise cleaned
                 shallow copies -- `obj` itself is never mutated);
      'hard_constraints': [each surviving hard_constraint dict +
                           'has_source'/'status']}.

    hard_constraints classification (task requirement): a constraint's
    `source_quote` counts as "has_source" only when it is literally
    findable (after fullwidth/halfwidth + whitespace normalization) inside
    `question` or one of `documents[].body`/`documents[].excerpt`; otherwise
    it is marked 'model_asserted'. Callers (V5) must never treat a
    'model_asserted' constraint as grounding evidence for a VIOLATION.

    Never guesses a missing/malformed field."""
    documents = documents or []
    if not isinstance(obj, dict):
        return {'valid': False, 'structurally_valid': False, 'errors': ['extraction JSON 必須是物件'],
                'dropped_items': [], 'normalized_fields': [], 'input_option_count': 0, 'options': [],
                'hard_constraints': []}
    errors, dropped = [], []
    options = obj.get('options')
    if not isinstance(options, list):
        return {'valid': False, 'structurally_valid': False, 'errors': ['options: 缺少欄位或型別不是陣列'],
                'dropped_items': [], 'normalized_fields': [], 'input_option_count': 0, 'options': [],
                'hard_constraints': []}
    if len(options) > _MAX_OPTIONS:
        # Package 7 (R5): bounded input size -- structural failure, not a crash.
        return {'valid': False, 'structurally_valid': False,
                'errors': [f'options: 陣列過長（{len(options)} > {_MAX_OPTIONS}）'],
                'dropped_items': [], 'normalized_fields': [], 'input_option_count': len(options), 'options': [],
                'hard_constraints': []}
    surviving, any_drop, normalized = [], False, []
    for i, original in enumerate(options):
        path = f'options[{i}]'
        before = len(normalized)
        opt = _normalize_after_edge_key_typo(_normalize_missing_lists(original, path, normalized))
        if len(normalized) > before:
            any_drop = True  # a normalized copy replaces the original
            errors += [f'{p}: 缺少欄位，已補為空陣列' for p in normalized[before:]]
        try:
            option_level, per_item = _split_option_errors(opt, path)
        except (TypeError, ValueError, ArithmeticError, AttributeError, RecursionError) as exc:
            # Package 7 (R5): an unexpected input shape the checks above did
            # not anticipate becomes a structured drop, never an exception.
            option_level, per_item = [f'{path}: 結構檢查失敗（{type(exc).__name__}）'], {}
        errors += option_level + [e for errs in per_item.values() for e in errs]
        if option_level:
            dropped.append({'path': path, 'reason': '；'.join(option_level)})
            any_drop = True
            continue
        if per_item:
            surviving.append(_clean_option(opt, path, per_item, dropped))
            any_drop = True
        else:
            surviving.append(opt)
    hcs = obj.get('hard_constraints')
    if not isinstance(hcs, list) or len(hcs) > _MAX_HARD_CONSTRAINTS:
        reason = ('hard_constraints: 缺少欄位或型別不是陣列' if not isinstance(hcs, list)
                  else f'hard_constraints: 陣列過長（{len(hcs)} > {_MAX_HARD_CONSTRAINTS}）')
        errors.append(reason)
        dropped.append({'path': 'hard_constraints', 'reason': reason})
        hcs = []
    doc_texts = [
        _normalize_for_match(d.get('body') or d.get('excerpt') or '')
        for d in documents if isinstance(d, dict)
    ]
    haystack = _normalize_for_match(question) + '\n' + '\n'.join(doc_texts)
    checked_hcs = []
    for i, hc in enumerate(hcs):
        hc_errors = []
        checked = _check_hard_constraint(hc, f'hard_constraints[{i}]', hc_errors, haystack)
        if hc_errors:
            errors += hc_errors
            dropped.append({'path': f'hard_constraints[{i}]', 'reason': '；'.join(hc_errors)})
        else:
            checked_hcs.append(checked)
    return {'valid': len(errors) == 0, 'structurally_valid': True, 'errors': errors,
            'dropped_items': dropped, 'normalized_fields': normalized, 'input_option_count': len(options),
            'options': surviving if any_drop else options, 'hard_constraints': checked_hcs}


# ---------------------------------------------------------------------------
# Raw extraction-output parsing (package 2b; pure text handling, no model)
# ---------------------------------------------------------------------------
_THINK_BLOCK_RE = re.compile(r'<think\b[^>]*>.*?</think\s*>', re.S | re.I)
_FENCE_RE = re.compile(r'```[ \t]*(?:json)?[ \t]*\r?\n?(.*?)```', re.S | re.I)


def _top_level_object_spans(text):
    """Yields (start, end) of every brace-balanced top-level {...} span in
    `text`, in order. String-aware (braces inside JSON string literals,
    including escaped quotes, are ignored). An unbalanced trailing span
    (e.g. truncated output) is never yielded."""
    depth, start, in_str, esc = 0, None, False, False
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"' and depth > 0:
            in_str = True
        elif ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}' and depth > 0:
            depth -= 1
            if depth == 0:
                yield start, i + 1


def parse_extraction_output(raw):
    """Turns a model's raw extraction reply into a JSON object without ever
    guessing content. Steps: (1) remove every <think>...</think> block;
    (2) if markdown code fences are present, search the fenced bodies
    first (in order), then the whole remaining text; (3) in each searched
    text, take the first brace-balanced top-level {...} span that parses
    as a JSON object. A reply whose whole body is a JSON array/scalar is
    reported as failure_kind 'schema' ("not an object").

    Returns {'obj': dict|None, 'failure_kind': None|'json_parse'|'schema',
             'detail': str|None}."""
    if not isinstance(raw, str):
        return {'obj': None, 'failure_kind': 'json_parse', 'detail': '抽取輸出不是字串'}
    text = _THINK_BLOCK_RE.sub('', raw).strip()
    if not text:
        return {'obj': None, 'failure_kind': 'json_parse', 'detail': '移除 <think> 區塊後為空'}
    fenced = [m.group(1) for m in _FENCE_RE.finditer(text)]
    for candidate in fenced + [text]:
        stripped = candidate.strip()
        if stripped[:1] == '[':
            try:
                whole = json.loads(stripped)
            except ValueError:
                whole = None
            if whole is not None and not isinstance(whole, dict):
                return {'obj': None, 'failure_kind': 'schema', 'detail': 'extraction JSON 必須是物件（收到陣列）'}
        for s, e in _top_level_object_spans(candidate):
            try:
                obj = json.loads(candidate[s:e])
            except ValueError:
                continue
            if isinstance(obj, dict):
                return {'obj': obj, 'failure_kind': None, 'detail': None}
    has_open = '{' in text
    detail = ('找不到可解析的完整頂層 JSON 物件（括號未閉合，可能被截斷）'
              if has_open and not any(True for _ in _top_level_object_spans(text))
              else '找不到可解析的完整頂層 JSON 物件')
    return {'obj': None, 'failure_kind': 'json_parse', 'detail': detail}


# ---------------------------------------------------------------------------
# V1: calculations -> app.binding.verify_calculation()
# ---------------------------------------------------------------------------
#: Relative tolerance for "does the draft's claimed calculation result
#: match the deterministic recomputation" (second package revision). A
#: claimed value within this fraction of the recomputed value (after
#: converting both to the same canonical unit via app/ledger.py's _UNITS
#: table) is treated as correct -- rounding/phrasing noise, not a
#: VIOLATION. Module-level constant so it is visible/tunable in one place.
V1_RESULT_TOLERANCE = Decimal('0.01')

#: Package 6b fix (consultant item 1, recall-smoke N03's real "0.0008萬元
#: instead of 8萬元" bug): when a calc's recomputed and claimed canonical
#: values disagree by more than this factor, it is far more likely a
#: unit-conversion/scale bug in the EVIDENCE itself (the real N03 case was
#: a factor of 10000) than a genuine arithmetic error in the draft -- see
#: _is_scale_anomaly(). Such a disagreement must never become a
#: VIOLATION, which would otherwise hand the WRONG "corrected" number to
#: the repair prompt.
V1_SCALE_ANOMALY_FACTOR = Decimal('1000')


def _is_scale_anomaly(recomputed_canonical, claimed_canonical):
    """True iff the two canonical values disagree by more than
    V1_SCALE_ANOMALY_FACTOR in either direction (never for a zero on
    either side, which `exceeds`'s own zero-handling branch already
    covers correctly)."""
    if recomputed_canonical is None or claimed_canonical is None:
        return False
    if recomputed_canonical == 0 or claimed_canonical == 0:
        return False
    ratio = abs(claimed_canonical) / abs(recomputed_canonical)
    if ratio < 1:
        ratio = 1 / ratio
    return ratio > V1_SCALE_ANOMALY_FACTOR


def _is_numeric_literal_token(token):
    try:
        float(str(token))
        return True
    except (TypeError, ValueError):
        return False


#: Package 11 fix: a variable-name token boundary (never a digit, letter,
#: underscore, or decimal point immediately before/after) for
#: _safe_eval_substituted()'s substitution -- "0" must not match inside
#: "0.08" or "10".
_VAR_TOKEN_BOUNDARY = r'(?<![0-9A-Za-z_.])%s(?![0-9A-Za-z_.])'


def _safe_eval_substituted(formula, env):
    """Package 11 fix (N02's "0.08" bug): binding_mod.safe_eval() parses
    `formula` via Python's own `ast` module, which treats any token that
    is SYNTACTICALLY a numeric literal (e.g. a variable literally named
    "0.08") as an `ast.Constant` evaluated directly from its own text,
    NEVER consulting `env` for that key -- see _calc_bypasses_grounding()'s
    docstring. This means `env`'s (possibly different, correctly
    GROUNDED/converted) value for such a variable is silently ignored
    whenever the formula's own token already looks like a number, even
    when that token is itself wrong (the real bug: a var named "0.08"
    whose true grounded source was "8000元" = 0.8萬元, an arithmetic
    slip baked into the name itself -- not 0.08).

    Substitutes every name in `env` for its OWN value in the formula
    TEXT first (longest names first, with digit/letter/dot boundaries,
    so a short name's characters never corrupt a longer one it happens
    to be a substring of), so the expression safe_eval() finally sees
    contains no variable names left for it to second-guess. Used by
    _recompute_from_inputs()/_recompute_from_bound_inputs() so that a
    caller's carefully-converted `env` is always what gets evaluated,
    regardless of what the variable happened to be named.

    Only a NUMERIC-LITERAL-shaped var name is substituted -- a proper
    identifier (e.g. "a") is never at risk of this bypass in the first
    place (`ast.Name` already looks it up in `env` correctly), and
    leaving it to the normal env lookup avoids a side effect this
    function would otherwise introduce: a whole-number float (e.g. 30.0
    from a unit conversion) substituted as a bare literal would make a
    pure-integer-shaped formula evaluate to an int instead of staying a
    float, a raw-evidence-field formatting change this project has kept
    stable across several prior packages. A substituted var's value IS
    still rendered as a bare int when whole (e.g. "18", never "18.0")
    so a pure-integer bypassed formula like "18+7+2" keeps evaluating to
    Python's native int (27), matching its own pre-existing behavior."""
    substituted = formula
    for var in sorted(env, key=len, reverse=True):
        if not _is_numeric_literal_token(var):
            continue
        value = env[var]
        literal = repr(int(value)) if isinstance(value, float) and value.is_integer() else repr(value)
        substituted = re.sub(_VAR_TOKEN_BOUNDARY % re.escape(var), f'({literal})', substituted)
    return binding_mod.safe_eval(substituted, env)


def _calc_bypasses_grounding(calc):
    """Package 6b fix (consultant item 1): binding_mod.safe_eval() parses
    `formula` via Python's own `ast` module -- any token that is
    SYNTACTICALLY a numeric literal (e.g. a variable literally named
    "48") becomes an ast.Constant node evaluated directly from its own
    text, NEVER consulting the grounded `env` dict at all (see
    app/binding.py's safe_eval()'s `ev()`: `ast.Constant` returns
    `n.value` before `ast.Name` is ever checked). Since this module's own
    extraction schema commonly names a variable after the SOURCE's own
    digit string (every real extraction transcript seen in this project
    does this -- e.g. inputs {"48": {...}, "6": {...}} for formula
    "48 / 6"), binding's grounding/elementary-money-scaling is SILENTLY
    bypassed whenever EVERY one of a calc's variable names is itself
    numeric-literal-shaped: outcome['value'] is then just the literal
    arithmetic over whatever DISPLAY-scale numbers the model wrote in the
    formula, never the elementary-元 scale `_binding_recompute_scale()`
    assumes app.binding.verify_calculation() always produces. Returns
    True only when ALL input names are numeric-literal -- a formula
    mixing a literal-named and a properly-identifier-named variable is
    deliberately left to the existing elementary-scale interpretation,
    which is correct whenever real grounding occurred for at least one
    term (e.g. the month/day cross-unit case, which uses letter-named
    vars and must keep binding's own unit conversion)."""
    inputs = calc.get('inputs')
    if not isinstance(inputs, dict) or not inputs:
        return False
    return all(_is_numeric_literal_token(var) for var in inputs)


def _bypass_consistent_with_grounded_values(calc, outcome):
    """Package 11 fix (hidden v3's N02_V1_wan_yuan "15.08萬元" bug, priority
    0): _calc_bypasses_grounding() trusts a digit-literal-named variable's
    OWN NAME as if it already equalled the correctly-converted number in
    calc['unit']'s scale -- but a real extraction named a variable
    "0.08" (presumably meaning "0.08萬元"), whose TRUE grounded source
    was "8000元" (actually 0.8萬元): an arithmetic slip the model baked
    into the variable's own name, which the old bypass path had no way
    to catch since it never looks at the grounded value at all.

    True iff, for every row in `outcome['inputs']` with a parseable
    'stated' quantity (binding's own record of what that var actually
    grounded to), the var's NAME agrees (within V1_RESULT_TOLERANCE)
    with that row's TRUE value, converted into calc['unit']'s scale via
    the SAME ledger _unit_factor()/_unit_dimension() table every other
    conversion in this module uses. A row whose grounded dimension
    differs from calc['unit']'s own (e.g. a count divisor) is left
    unchecked -- the var's name is not expected to equal a different-
    dimension quantity's number either way. An ungrounded/assumed/
    chained row (no 'stated') cannot be checked and is given the benefit
    of the doubt, same as _recompute_from_bound_inputs()'s rationale.

    Scoped to a sum-shaped formula (see _is_sum_shaped_formula()): "every
    term should be the same dimension and sum directly in calc['unit']'s
    scale" is only a valid assumption there. A PURE two-operand `*`/`/`
    formula routinely uses a bare conversion FACTOR as one operand on
    purpose (e.g. "3 * 10000" to turn 3萬元 into 元, where the var named
    "3" correctly means its own face value, never a pre-converted
    calc['unit'] number) -- always trusted as before."""
    if not _is_sum_shaped_formula(calc.get('formula')):
        return True
    calc_unit = calc.get('unit')
    calc_dim = _unit_dimension(calc_unit)
    calc_factor = _unit_factor(calc_unit)
    if calc_dim is None or not calc_factor:
        return True  # cannot check either way -- defer to the existing fallback chain
    for row in outcome.get('inputs') or []:
        var, stated = row.get('var'), row.get('stated')
        if not var or not isinstance(stated, str):
            continue
        try:
            name_value = Decimal(str(var))
        except InvalidOperation:
            return False  # _calc_bypasses_grounding() already guarantees this should parse
        m = ledger_mod._NUM_UNIT.match(stated)
        if not m:
            continue
        try:
            raw = Decimal(m.group(1).replace(',', ''))
        except InvalidOperation:
            continue
        stated_dim = _unit_dimension(m.group(2))
        if stated_dim is None or stated_dim != calc_dim:
            continue
        stated_factor = _unit_factor(m.group(2))
        if not stated_factor:
            continue
        expected = raw * stated_factor / calc_factor
        if expected == 0:
            if name_value != 0:
                return False
            continue
        if abs(name_value - expected) / abs(expected) > V1_RESULT_TOLERANCE:
            return False
    return True


def _unit_dimension(unit):
    entry = ledger_mod._UNITS.get(unit)
    return entry[0] if entry else None


def _unit_factor(unit):
    entry = ledger_mod._UNITS.get(unit)
    return entry[1] if entry else None


#: Package 3 fix (Codex review R1): a calculation's formula must only ever
#: contain digits, variable names and +-*/**() per the extraction prompt's
#: own instructions -- a formula containing a comparison operator is not a
#: calculation at all, it is a mis-extracted comparisons[] entry (real
#: example from SMOKE_2c: formula="總工期 > 最終交期"). Detected and routed to
#: UNKNOWN(OUT_OF_SCOPE) BEFORE ever calling binding.verify_calculation(),
#: which only evaluates arithmetic and would otherwise reject it as
#: REJECTED_BINDING/ARITHMETIC_FAILED for the wrong reason.
_FORMULA_COMPARISON_RE = re.compile(r'[<>=]')

#: Package 11 fix (consultant item 3, hidden v3's V1 detection regression):
#: matches a formula that is EXACTLY "token OP token" with a single `*`
#: or `/` and no `+`/`-` anywhere (e.g. "3 * 10000", "48 / 6") -- the
#: deliberate unitless-scale-factor shape _recompute_from_inputs()/
#: _recompute_from_bound_inputs() must not unit-convert operands for (see
#: their docstrings). The EARLIER, broader "formula contains `*` or `/`
#: ANYWHERE" check also disabled conversion for a formula that is mostly
#: a sum but happens to be wrapped in one multiplication (e.g.
#: "(a+b)*1.1" for a 10% buffer) -- exactly the kind of case the hidden
#: v3 set's V1 regression (7/8 -> 4/8, more UNKNOWN(AMBIGUOUS)) is most
#: plausibly explained by, since those calcs' sum-shaped operands would
#: then go unconverted and badly disagree with the claimed result.
_PURE_SCALE_FACTOR_FORMULA_RE = re.compile(r'^\s*[A-Za-z0-9_.]+\s*[*/]\s*[A-Za-z0-9_.]+\s*$')


def _is_sum_shaped_formula(formula):
    """True unless `formula` is a PURE two-operand scale-factor expression
    (see _PURE_SCALE_FACTOR_FORMULA_RE) -- i.e. true for "a+b", "a-b",
    "(a+b)*1.1", and any other shape where at least one operand should be
    unit-converted into calc['unit']'s scale before evaluation."""
    return not _PURE_SCALE_FACTOR_FORMULA_RE.match(formula or '')


def _binding_recompute_scale(raw_value, unit):
    """`raw_value` is app.binding.verify_calculation()'s own OUTPUT scale
    for `unit`'s dimension: elementary (元) for money/amount_wan (binding's
    _numeric() always collapses those regardless of declared unit -- see
    reasoning.py's module docstring: "涉及金額的計算結果，系統內部一律以「元」為
    基本單位計算"), or already the DECLARED unit's own scale for every other
    dimension. Package 3 fix (Codex review R1): returns (display_value,
    canonical_value) as Decimals, BOTH internally consistent -- `display`
    is what a human would write next to `unit` (e.g. 25 for "萬元", never
    binding's raw 250000); `canonical` is `display * unit's ledger factor`
    (e.g. 250000 for money; for time, the SAME day-equivalent scale
    app/ledger.py's own `canonical` field already uses), so two canonical
    values of the SAME dimension are always directly comparable regardless
    of which unit either was originally written in (package 3 fix, Codex
    review R2 -- see verify_v2_comparisons()). Returns (None, None) when
    `raw_value` is unparseable or `unit` has no known ledger factor."""
    try:
        v = Decimal(str(raw_value))
    except (InvalidOperation, TypeError):
        return None, None
    factor = _unit_factor(unit)
    if not factor:
        return None, None
    dim = _unit_dimension(unit)
    if dim in ('money', 'amount_wan'):
        return v / factor, v
    return v, v * factor


def _var_has_embedded_scale_factor(formula, var):
    """Package 12 fix (priority 0, hidden v3's "可疑偵測"): True iff `var`
    appears directly adjacent to a `*`/`/` operator with a LITERAL
    NUMBER on the other side (e.g. "a/10000", "10000*a", "a*10000") --
    the formula's own author already applied a manual unit-conversion
    scale factor to this specific variable (the real pattern Claude C's
    hidden set reported: a 萬元/元 addition whose formula itself already
    divides/multiplies one term by 1000/10000). Converting that SAME
    variable's value AGAIN via its declared-unit-vs-calc-unit mismatch
    (_recompute_from_inputs()/_recompute_from_bound_inputs()'s own
    per-input conversion) would then compound into a double conversion
    -- the caller must treat this calc as unconvertible instead of
    confidently asserting either value."""
    boundary = _VAR_TOKEN_BOUNDARY % re.escape(var)
    pattern = rf'{boundary}\s*[*/]\s*\d|\d+\s*[*/]\s*{boundary}'
    return bool(re.search(pattern, formula or ''))


def _recompute_from_bound_inputs(calc, outcome):
    """Package 10 fix (review-b r2 B4): app.binding.verify_calculation()'s
    own `_numeric()` converts a TIME-dimension input from its matched
    source quantity's TRUE unit into THAT INPUT's OWN declared `unit`
    field -- never into calc['unit']. Two inputs whose declared units
    happen to differ from each other (the common, correctly-extracted
    case: "2週" declared unit='週', "3天" declared unit='天') are
    therefore summed in two DIFFERENT scales (`outcome['value']` ends up
    2 + 3 = 5, not 2*7 + 3 = 17天) -- binding's own `used_value`/`value`
    cannot be trusted for any non-money dimension whose inputs do not all
    share the SAME declared unit (money/amount_wan is unaffected: `_numeric()`
    always collapses those to elementary-元 first, which is exactly what
    `_binding_recompute_scale()` already assumes and handles correctly).

    Recomputes from each input row's own TRUE matched quantity
    (`outcome['inputs'][i]['stated']`, e.g. "1個月"/"2週" -- NEVER the
    extraction's own declared unit, which package 6b's own fixture shows
    can be wrong yet still happen to ground) converted into calc['unit']'s
    scale via the same ledger unit-factor table every other conversion in
    this module uses. A row with no parseable 'stated' (ungrounded/
    assumed/chained input) falls back to its own `used_value` unchanged --
    out of scope for this fix. A row whose matched quantity is a
    DIFFERENT dimension than calc['unit'] (e.g. a count divisor in
    "總額/人數") is deliberately left as its raw stated number, same as
    `_recompute_from_inputs()`'s rationale (package 6b's N03 money-
    division fixture must not regress). Returns (display, canonical,
    dimension) as Decimals, or None when the formula is unparseable or
    calc['unit'] itself is unrecognized.

    Package 11 fix: the per-row unit conversion below is scoped to a
    pure sum/difference formula (only `+`/`-`) -- for `*`/`/`, one
    operand is routinely a deliberate, UNITLESS conversion FACTOR the
    model itself inserted (e.g. "3 * 10000" to turn 3萬元 into 元); converting
    the OTHER operand too, on top of the formula's own multiplication,
    double-converts. Every row keeps its raw stated/used number
    unconverted for such formulas, same as before package 10."""
    calc_unit = calc.get('unit')
    calc_dim = _unit_dimension(calc_unit)
    calc_factor = _unit_factor(calc_unit)
    if calc_dim is None or not calc_factor:
        return None
    is_sum_formula = _is_sum_shaped_formula(calc.get('formula'))
    env = {}
    for row in outcome.get('inputs') or []:
        var = row.get('var')
        if not var:
            continue
        stated = row.get('stated')
        m = ledger_mod._NUM_UNIT.match(stated) if isinstance(stated, str) else None
        if not m or not is_sum_formula:
            try:
                env[var] = float(row.get('used_value'))
            except (TypeError, ValueError):
                return None
            continue
        try:
            raw = Decimal(m.group(1).replace(',', ''))
        except InvalidOperation:
            return None
        stated_dim = _unit_dimension(m.group(2))
        if stated_dim is None or stated_dim != calc_dim:
            env[var] = float(raw)  # different/unknown dimension -- leave as the raw stated number
            continue
        stated_factor = _unit_factor(m.group(2))
        if not stated_factor:
            return None
        if stated_factor != calc_factor and _var_has_embedded_scale_factor(calc.get('formula'), var):
            return None  # the formula already scales this var itself -- converting it too would double-convert
        env[var] = float(raw * stated_factor / calc_factor)
    try:
        raw_value = _safe_eval_substituted(calc.get('formula', ''), env)
    except Exception:
        return None
    recomputed_display, recomputed_canonical = _declared_scale(raw_value, calc_unit)
    if recomputed_canonical is None:
        return None
    return recomputed_display, recomputed_canonical, calc_dim


#: Package 10 fix (review-b r2 B6): binary floating-point arithmetic
#: (0.1 + 0.2 == 0.30000000000000004) leaks into the user-facing note as
#: visible noise -- rounding a float to this many decimal places before
#: ever converting it to a Decimal/string erases that noise while still
#: being far more precise than any amount this project ever displays.
_FLOAT_DISPLAY_ROUND_DIGITS = 10


def _format_display_number(value):
    """Render a number for the user-facing `human_summary` text without a
    spurious trailing ".0" on whole values (consultant package 8 follow-up:
    "25.0萬元" must read "25萬元"), while keeping necessary decimals for a
    genuinely fractional value (e.g. "25.5萬元" stays as-is). `format(d, 'f')`
    on a *normalized* Decimal is required rather than `str(d.normalize())`,
    which can emit scientific notation for round values (e.g. Decimal('100')
    normalizes to Decimal('1E+2')). Package 10 fix (review-b r2 B6): a raw
    Python `float` is rounded to _FLOAT_DISPLAY_ROUND_DIGITS FIRST (e.g.
    V4's `adjusted_cp['total']`, which is computed as a float sum) so
    binary-arithmetic noise never reaches the string conversion at all."""
    try:
        if isinstance(value, float):
            value = round(value, _FLOAT_DISPLAY_ROUND_DIGITS)
        d = Decimal(str(value))
    except (InvalidOperation, TypeError):
        return value
    return format(d.normalize(), 'f')


def _declared_scale(raw_value, unit):
    """`raw_value` is already in the DISPLAY scale implied by writing it
    next to `unit` (e.g. a model's literal claimed result "30" alongside
    result_unit "萬元" means 30萬元 -- no binding.py money-collapse to
    reverse, unlike _binding_recompute_scale()). Returns (display_value,
    canonical_value) as Decimals, or (None, None) when unparseable or
    `unit` has no known ledger factor. Package 10 fix (review-b r2 B6): a
    raw Python `float` (e.g. a self-recompute's safe_eval() sum, like
    0.1+0.2 == 0.30000000000000004 in binary floating point) is rounded
    to _FLOAT_DISPLAY_ROUND_DIGITS BEFORE ever becoming a Decimal/string,
    so that noise never reaches `recomputed_value`/the user-facing note."""
    try:
        if isinstance(raw_value, float):
            raw_value = round(raw_value, _FLOAT_DISPLAY_ROUND_DIGITS)
        v = Decimal(str(raw_value).replace(',', ''))
    except (InvalidOperation, TypeError):
        return None, None
    factor = _unit_factor(unit)
    if not factor:
        return None, None
    return v, v * factor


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


def _v1_match_key(calc):
    """Package 6 fix (consultant item 3): a V1 claim's cross-round identity
    for the repair loop's unresolved-tracking, built ONLY from the calc's
    own formula+inputs -- never option_id, never the model's freely-
    chosen, re-wordable `name` label. Every variable token in `formula` is
    replaced by ITS OWN declared input value (so a model renaming "18"/
    "7"/"2" to "a"/"b"/"c" between repair rounds, or vice versa, is still
    recognized as the SAME claim), then normalized for whitespace/
    fullwidth via `_normalize_for_match()`. Returns None when formula/
    inputs are missing or malformed (caller then falls back to the old
    option_id+claim key for this record)."""
    formula = calc.get('formula')
    inputs = calc.get('inputs')
    if not isinstance(formula, str) or not isinstance(inputs, dict) or not inputs:
        return None
    substituted = formula
    for var in sorted(inputs, key=len, reverse=True):
        spec = inputs.get(var)
        if isinstance(spec, dict) and spec.get('value') is not None and var:
            substituted = substituted.replace(str(var), str(spec.get('value')))
    return ('calc', _normalize_for_match(substituted), _normalize_for_match(str(calc.get('unit') or '')))


def _recompute_from_inputs(calc):
    """Package 10 fix (review-b r2 B4): evaluates `calc['formula']` from
    `calc['inputs']`, converting every input whose unit shares calc['unit']'s
    OWN dimension but is a different unit (e.g. 週 vs 天, 元 vs 萬元) into
    calc['unit']'s scale FIRST, via the same ledger unit-factor table
    _unit_factor()/_unit_dimension() use everywhere else in this module --
    never summed/multiplied as raw numbers regardless of each input's own
    declared unit (the real bug: "2週 + 3天" evaluated as 2+3=5, not
    2*7+3=17天). An input whose dimension is UNRESOLVABLE when it SHOULD
    match calc['unit']'s own dimension (i.e. calc['unit'] itself has a known
    dimension but this input's unit does not) makes the whole calc
    unconvertible (returns None); a genuinely DIFFERENT-dimension input
    (e.g. a count divisor in "總額/人數") is deliberately left as its raw
    declared value -- rejecting it would also reject every legitimate
    multiply/divide-by-a-dimensionless-count calculation (see package 6b's
    N03 money-division fixture, which this must not regress). Returns
    (display, canonical, dimension) as Decimals, or None when the formula
    is unparseable, calc['unit'] itself is unrecognized, or an input that
    should share calc['unit']'s dimension does not resolve to one at all.

    Package 11 fix: the per-input unit conversion below is scoped to a
    pure sum/difference formula (only `+`/`-`) -- see
    _recompute_from_bound_inputs()'s matching docstring note for why a
    `*`/`/` formula's operand is left raw instead (a deliberate,
    unitless conversion factor the model itself inserted)."""
    inputs = calc.get('inputs')
    if not isinstance(inputs, dict) or not inputs:
        return None
    calc_unit = calc.get('unit')
    calc_dim = _unit_dimension(calc_unit)
    calc_factor = _unit_factor(calc_unit)
    if calc_dim is None or not calc_factor:
        return None
    is_sum_formula = _is_sum_shaped_formula(calc.get('formula'))
    env = {}
    for var, spec in inputs.items():
        if not isinstance(spec, dict):
            return None
        try:
            raw = Decimal(str(spec.get('value')).replace(',', ''))
        except (InvalidOperation, TypeError):
            return None
        spec_unit = spec.get('unit')
        if not spec_unit or spec_unit == calc_unit or not is_sum_formula:
            env[var] = float(raw)
            continue
        spec_dim = _unit_dimension(spec_unit)
        if spec_dim is None:
            return None  # an input with a wholly unrecognized unit cannot be trusted either way
        if spec_dim != calc_dim:
            env[var] = float(raw)  # a different-dimension operand (e.g. a count divisor) -- leave as-is
            continue
        spec_factor = _unit_factor(spec_unit)
        if not spec_factor:
            return None
        if spec_factor != calc_factor and _var_has_embedded_scale_factor(calc.get('formula'), var):
            return None  # the formula already scales this var itself -- converting it too would double-convert
        env[var] = float(raw * spec_factor / calc_factor)
    try:
        raw_value = _safe_eval_substituted(calc.get('formula', ''), env)
    except Exception:
        return None
    recomputed_display, recomputed_canonical = _declared_scale(raw_value, calc_unit)
    if recomputed_canonical is None:
        return None
    return recomputed_display, recomputed_canonical, calc_dim


_NUMERIC_FORMULA_RE = re.compile(r'^[0-9.,\s+\-*/×÷x()（）]+$')


def _norm_expr(t):
    t = (t or '').replace('\\times', '*').replace('\\cdot', '*').replace('\\div', '/')
    t = t.replace('×', '*').replace('＊', '*').replace('·', '*').replace('÷', '/').replace('＋', '+') \
         .replace('－', '-').replace('（', '(').replace('）', ')').replace('＝', '=')
    return re.sub(r'[\s,$\\{}]', '', t)


def _user_formula_not_claimed(formula, claimed, question, draft_text):
    """Package U-8b (HO08_2, A3 blind 【系統驗證註記】 errors): True when a
    purely numeric `formula` is copied verbatim from the USER's question
    ("我算 4 + 3 + 2 = 9 天") and the draft never writes that formula with
    the claimed result as the very next number. The extractor then paired
    the user's own (wrong) formula with the draft's corrected total, and the
    self-recompute would 'correct' a right answer into the user's wrong one.
    Formulas the user never wrote (RC1/RC2: the draft's own mistake) and
    variable-based formulas are never affected (returns False)."""
    if not formula or not _NUMERIC_FORMULA_RE.match(formula) or not re.search(r'[+\-*/×÷x]', formula):
        return False
    f = _norm_expr(formula)
    if not f or f not in _norm_expr(question):
        return False
    c = _norm_expr(str(claimed))
    if '.' in c:
        c = c.rstrip('0').rstrip('.')
    d = _norm_expr(draft_text)
    start = d.find(f)
    while start >= 0:
        m = re.match(r'[=≈約為是]{0,3}([0-9.]+)', d[start + len(f):])
        if m:
            n = m.group(1)
            if '.' in n:
                n = n.rstrip('0').rstrip('.')
            if n == c:
                return False
        start = d.find(f, start + 1)
    return True


def _self_recompute_check(calc, draft_text=''):
    """Package 5 fix (consultant item 1, recall-smoke RC1/RC2), extended in
    package 6 (consultant item 1): evaluates `calc['formula']` directly
    from calc['inputs'][var]['value'] via binding_mod.safe_eval() (the SAME
    evaluator binding.verify_calculation() itself uses, reused rather than
    reimplemented) -- NEVER touches the ledger, so this works regardless of
    binding status (a REJECTED_BINDING/ARITHMETIC_FAILED/UNVERIFIED_
    ASSUMED_INPUT status means the INPUT GROUNDING against the ledger
    failed or was ambiguous -- real RC1/RC2 case: the same number appears
    in both the question and a document, so `_resolve()` finds two
    matching source quantities and binding rejects the whole calculation
    as ambiguous -- it does NOT mean the formula itself cannot be
    deterministically evaluated from the draft's own stated inputs).

    Returns None when it cannot be computed at all (no claimed `result`,
    unparseable inputs/formula, or an unresolvable/mismatched unit
    dimension) -- the caller then has NO self-recompute signal at all, as
    before package 5. Otherwise returns {'recomputed_display',
    'recomputed_canonical', 'claimed_display', 'claimed_canonical',
    'dimension', 'consistent': bool, 'draft_supported': bool} --
    `consistent` is True iff the recompute agrees with the claimed result
    within V1_RESULT_TOLERANCE; `draft_supported` is whether
    `result_draft_quote` (+ the claimed number) is findable in
    `draft_text` via `_draft_supports()`, independent of `consistent`."""
    claimed = calc.get('result')
    if claimed is None or (isinstance(claimed, str) and not claimed.strip()):
        return None
    recompute = _recompute_from_inputs(calc)
    if recompute is None:
        return None
    recomputed_display, recomputed_canonical, calc_dim = recompute
    result_dim = _unit_dimension(calc.get('result_unit'))
    if result_dim is None or calc_dim != result_dim:
        return None
    claimed_display, claimed_canonical = _declared_scale(claimed, calc.get('result_unit'))
    if claimed_canonical is None:
        return None
    if recomputed_canonical == 0:
        exceeds = claimed_canonical != 0
    else:
        exceeds = abs(claimed_canonical - recomputed_canonical) / abs(recomputed_canonical) > V1_RESULT_TOLERANCE
    return {'recomputed_display': recomputed_display, 'recomputed_canonical': recomputed_canonical,
            'claimed_display': claimed_display, 'claimed_canonical': claimed_canonical, 'dimension': calc_dim,
            'consistent': not exceeds, 'scale_anomaly': _is_scale_anomaly(recomputed_canonical, claimed_canonical),
            'draft_supported': _draft_supports(draft_text, calc.get('result_draft_quote'), claimed)}


def verify_v1_calculations(option, ldg, draft_text='', question=''):
    """Runs every options[].calculations[] entry through
    binding.verify_calculation(). Status/claim -> verdict table (package 3
    revision, consultant ruling + Codex review -- REJECTED_BINDING is NO
    LONGER a VIOLATION either: a binding rejection proves the EXTRACTION's
    grounding failed -- e.g. a declared `meaning` that doesn't gram-overlap
    the source label/context, or an ambiguous/ungrounded input -- not that
    the draft's own conclusion is wrong (real SMOKE_2c example: a sound
    "交期是30天" draft got REJECTED_BINDING purely because the extraction
    model wrote the input's `meaning` as "生產天數" instead of something
    overlapping the source text). The ONLY way V1 can ever produce a
    VIOLATION is the draft's own CLAIMED `result` disagreeing with a
    recomputation of the draft's own stated inputs by more than
    V1_RESULT_TOLERANCE, with draft support for that claim):

      formula contains a comparison operator (>,<,=,!=)   -> UNKNOWN(OUT_OF_SCOPE)
        (not a calculation at all -- a mis-extracted comparisons[] entry;
        never even reaches binding.verify_calculation())
      REJECTED_BINDING / ARITHMETIC_FAILED / UNVERIFIED_ASSUMED_INPUT:
        package 5 fix (consultant item 1, recall-smoke RC1/RC2 -- a real
        case where the SAME number appears in both the question and a
        document, so binding rejects the calculation as ambiguously bound
        even though the formula and its own stated inputs are fine): FIRST
        tries _self_recompute_check(), which evaluates the formula
        using ONLY the extraction's own declared input values (never the
        ledger) and flags VIOLATION if the claimed `result` disagrees by
        more than V1_RESULT_TOLERANCE with draft support -- binding's
        rejection is downgraded to an evidence annotation ("輸入來源未確認"),
        it no longer blocks the arithmetic comparison. Package 6 fix
        (consultant item 1): when the self-recompute instead finds the
        claimed result CONSISTENT (no VIOLATION), the fallback UNKNOWN
        record's evidence still carries `arithmetic_consistent`/
        `inputs_grounded`/`draft_support` so a later repair round can be
        recognized as having fixed this claim (see app/chat.py's
        _advice_verify_v1_arithmetic_resolved()) even though the verdict
        stays UNKNOWN because binding never confirms the grounding. Only
        when the self-recompute cannot be computed at all (unparseable
        inputs/formula, or an unresolvable/mismatched unit dimension) does
        this fall back to the plain per-status UNKNOWN with no extra
        annotation:
          REJECTED_BINDING                              -> UNKNOWN(AMBIGUOUS)
          UNVERIFIED_ASSUMED_INPUT                       -> UNKNOWN(MISSING_DATA)
          ARITHMETIC_FAILED                              -> UNKNOWN(AMBIGUOUS)
      INPUTS_BOUND_AND_ARITHMETIC_CHECKED, no `result` -> PASS
      INPUTS_BOUND_AND_ARITHMETIC_CHECKED, `result` given:
        result/result_unit dimension unresolvable or mismatched with
          calc['unit']'s dimension                     -> UNKNOWN(AMBIGUOUS)
        relative difference (both converted to the same canonical unit --
          see _binding_recompute_scale()/_declared_scale(), package 3 fix
          for Codex review R1's "25萬元 became 250000.0萬元" bug)
          <= V1_RESULT_TOLERANCE                        -> PASS
        relative difference > V1_RESULT_TOLERANCE:
          `result_draft_quote` found in `draft_text` (+ the claimed number
            itself; see _draft_supports()) -> VIOLATION (evidence lists
            both the recomputed and claimed values, each as a self-
            consistent (display_value, display_unit) pair -- never a
            canonical number paired with a mismatched declared unit)
          not found (including draft_text='', the default)
            -> UNKNOWN(AMBIGUOUS), evidence notes draft_support=False
            -- a VIOLATION must never depend on an extraction-model claim
            the draft itself never actually made.

    L4 professional_validity is never granted here (binding.py itself never
    sets it for a plain calculation; this function does not add it either).

    Returns (results, verified_values) where verified_values maps a
    calculation's `name` -> {'canonical','dimension','display','unit'} for
    every INPUTS_BOUND_AND_ARITHMETIC_CHECKED calculation (package 3 fix
    for Codex review R2: previously a bare float with no unit/dimension,
    which made verify_v2_comparisons() silently drop the ledger-equivalent
    unit conversion a literal comparison side would have gotten -- see that
    function's docstring) -- V2 uses this to let a comparison cite an
    already-verified calculation result by name."""
    results = []
    verified_values = {}
    for calc in option.get('calculations') or []:
        if not isinstance(calc, dict):
            continue
        calc, unfaithful = _v1_enforce_result_fidelity(calc)
        name = calc.get('name')
        formula = calc.get('formula')
        option_id = option.get('id')
        claim = f"方案 {option_id} 的計算「{name}」：{formula}"
        match_key = _v1_match_key(calc)
        if unfaithful:
            # Package 7 fix (consultant item 2): result_draft_quote neither
            # contains `result` literally nor a single unambiguous
            # substitute number -- the claimed result cannot be trusted
            # faithfully reflects what the draft said, so this calc is
            # skipped rather than risking a verdict built on an invented
            # number.
            results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [{'extraction_unfaithful': True, 'result_draft_quote': calc.get('result_draft_quote')}],
                                    match_key=match_key))
            continue
        if isinstance(formula, str) and _FORMULA_COMPARISON_RE.search(formula):
            results.append(_record('V1', option_id, claim, 'UNKNOWN', 'OUT_OF_SCOPE',
                                    [{'reason': 'formula_contains_comparison_operator', 'formula': formula}],
                                    match_key=match_key))
            continue
        binding_calc = {'name': name, 'formula': formula,
                         'inputs': _calc_inputs_to_binding(calc.get('inputs')), 'unit': calc.get('unit')}
        outcome = binding_mod.verify_calculation(binding_calc, ldg)
        base_evidence = {'tool': 'binding.verify_calculation', 'status': outcome['status'],
                          'inputs': outcome['inputs'], 'issues': outcome['issues'], 'value': outcome['value']}
        status = outcome['status']
        if status in ('REJECTED_BINDING', 'UNVERIFIED_ASSUMED_INPUT', 'ARITHMETIC_FAILED'):
            # Package 6 fix (consultant item 1): the self-recompute check is
            # now run EVERY time (not only when it would produce a
            # VIOLATION), so a genuinely-consistent-but-ungrounded result
            # can be tagged `arithmetic_consistent=True` on its UNKNOWN
            # record -- this is what lets a later repair round recognize
            # the claim as fixed even though binding never confirms the
            # grounding (see app/chat.py's _advice_verify_v1_arithmetic_
            # resolved()).
            check = _self_recompute_check(calc, draft_text)
            fallback_reason = 'MISSING_DATA' if status == 'UNVERIFIED_ASSUMED_INPUT' else 'AMBIGUOUS'
            if check is not None and check['scale_anomaly']:
                # Package 6b fix (consultant item 1): a >1000x disagreement
                # is treated as a scale/unit-conversion anomaly in the
                # evidence itself, never a confirmed VIOLATION -- it must
                # never reach the repair prompt with a bogus "corrected"
                # number.
                results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                        [base_evidence, {'scale_anomaly': True,
                                                          'recomputed_value': str(check['recomputed_display']),
                                                          'recomputed_unit': calc.get('unit'),
                                                          'claimed_value': calc.get('result'),
                                                          'claimed_unit': calc.get('result_unit')}],
                                        match_key=match_key))
                continue
            if check is not None and not check['consistent'] and check['draft_supported'] \
                    and _user_formula_not_claimed(calc.get('formula'), calc.get('result'), question, draft_text):
                # package U-8b: the numeric formula is never written with the
                # claimed result in the draft (typically the user's own wrong
                # formula paired with the draft's corrected total) -- not a
                # confirmed VIOLATION, never fed to the 【系統驗證註記】 block
                results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                        [base_evidence, {'formula_not_with_claim': True,
                                                         'recomputed_value': str(check['recomputed_display']),
                                                         'claimed_value': calc.get('result')}],
                                        match_key=match_key))
                continue
            if check is not None and not check['consistent'] and check['draft_supported']:
                claimed = calc.get('result')
                evidence = [dict(base_evidence, note=f'輸入來源未確認（binding status={status}），以草稿自身輸入值重算'),
                            {'recomputed_value': str(check['recomputed_display']), 'recomputed_unit': calc.get('unit'),
                             'claimed_value': claimed, 'claimed_unit': calc.get('result_unit'),
                             'recomputed_canonical_value': str(check['recomputed_canonical']),
                             'claimed_canonical_value': str(check['claimed_canonical']), 'dimension': check['dimension'],
                             'arithmetic_consistent': False, 'inputs_grounded': False, 'draft_support': True,
                             'original_draft_quote': calc.get('result_draft_quote'),
                             # Package 10 fix (review-b r2 B9): a plain
                             # statement (never an instruction the user
                             # cannot act on), carrying the draft's own
                             # quote so multiple VIOLATIONs on the same
                             # verifier are distinguishable.
                             'human_summary': (f"系統重新計算後，「{calc.get('result_draft_quote') or ''}」這句的正確結果應為"
                                                f" {_format_display_number(check['recomputed_display'])}{calc.get('unit') or ''}，"
                                                f"與回覆中寫的 {_format_display_number(claimed)}{calc.get('result_unit') or ''} 不一致。")}]
                results.append(_record('V1', option_id, claim, 'VIOLATION', None, evidence, match_key=match_key))
                continue
            extra = [base_evidence]
            if check is not None:
                extra.append({'arithmetic_consistent': check['consistent'], 'inputs_grounded': False,
                               'draft_support': check['draft_supported']})
            results.append(_record('V1', option_id, claim, 'UNKNOWN', fallback_reason, extra, match_key=match_key))
            continue
        # status == 'INPUTS_BOUND_AND_ARITHMETIC_CHECKED'
        calc_dim = _unit_dimension(calc.get('unit'))
        # Package 6b fix (consultant item 1, recall-smoke N03): when every
        # input variable name is itself numeric-literal-shaped,
        # binding_mod.safe_eval() evaluated the formula as a bare literal
        # expression (see _calc_bypasses_grounding()'s docstring) -- its
        # output is already in DISPLAY scale, like _self_recompute_check()
        # assumes, never binding's usual elementary-元 output scale.
        # Package 11 fix (priority 0, N02_V1_wan_yuan's "15.08萬元" bug):
        # the bypass is only trusted when every digit-named var's own
        # name actually agrees with what it was grounded to -- see
        # _bypass_consistent_with_grounded_values()'s docstring. An
        # inconsistent bypass falls through to the general recompute
        # branch below instead (never a VIOLATION/PASS built on a
        # literal-text arithmetic slip the model baked into a variable's
        # own name).
        if _calc_bypasses_grounding(calc) and _bypass_consistent_with_grounded_values(calc, outcome):
            recomputed_display, recomputed_canonical = _declared_scale(outcome['value'], calc.get('unit'))
            base_evidence = dict(base_evidence, grounding_bypassed_by_literal_var_names=True)
        elif not _calc_bypasses_grounding(calc) and calc_dim in ('money', 'amount_wan'):
            # binding's own _numeric() always collapses money/amount_wan to
            # elementary-元 regardless of each input's own declared unit,
            # so outcome['value'] is already in a single shared scale --
            # _binding_recompute_scale() handles this correctly as before.
            # Package 12 fix (priority 0, hidden v3's "可疑偵測" -- a 萬元/元
            # addition whose formula ITSELF already scales one operand,
            # e.g. "a + b/10000" to convert b from元 to萬元): binding's
            # elementary-元 env is correct for a formula written assuming
            # EVERY operand is already in元 scale, but double-converts
            # when the formula's own author instead assumed a DISPLAY-
            # scale operand (specifically when inputs declare DIFFERENT
            # units -- e.g. 'a':萬元 left bare, 'b':元 divided down -- the
            # model's own tell that it was manually bridging a unit
            # mismatch; a SINGLE declared unit with its own embedded
            # scale op, e.g. "a*2" where every input is "萬元", is just
            # ordinary arithmetic and must stay unaffected). Falls back
            # to UNKNOWN(AMBIGUOUS) (via recomputed_canonical=None below)
            # rather than trusting either interpretation.
            inputs_dict = calc.get('inputs') or {}
            declared_units = {spec.get('unit') for spec in inputs_dict.values() if isinstance(spec, dict)}
            if len(declared_units) > 1 and any(
                    _var_has_embedded_scale_factor(calc.get('formula'), var) for var in inputs_dict):
                recomputed_display, recomputed_canonical = None, None
            else:
                recomputed_display, recomputed_canonical = _binding_recompute_scale(outcome['value'], calc.get('unit'))
        else:
            # Package 10 fix (review-b r2 B4): for every OTHER dimension,
            # binding.verify_calculation() itself never converts a mixed-
            # unit input into a SHARED scale before running the formula
            # (e.g. "2週 + 3天" evaluated as 2+3=5, not 2*7+3=17天, because
            # _numeric() converts each input into ITS OWN declared unit,
            # never calc['unit']) -- recompute independently from each
            # input's own TRUE matched quantity, unit-converted into
            # calc['unit']'s scale (_recompute_from_bound_inputs()); None
            # (calc['unit'] itself unrecognized) falls through to the
            # existing `recomputed_canonical is None` -> UNKNOWN(AMBIGUOUS)
            # branch below, never a VIOLATION built on an unconvertible
            # mismatch.
            recompute = _recompute_from_bound_inputs(calc, outcome)
            if recompute is not None:
                recomputed_display, recomputed_canonical, _ = recompute
            else:
                recomputed_display, recomputed_canonical = None, None
        if isinstance(name, str) and name:
            verified_values[name] = {'canonical': recomputed_canonical, 'dimension': calc_dim,
                                      'display': recomputed_display, 'unit': calc.get('unit')}
        claimed = calc.get('result')
        if claimed is None or (isinstance(claimed, str) and not claimed.strip()):
            results.append(_record('V1', option_id, claim, 'PASS', None, [base_evidence], match_key=match_key))
            continue
        try:
            claimed_dec = Decimal(str(claimed).replace(',', ''))
        except Exception:
            results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [base_evidence, {'claimed_result': claimed, 'parse_error': True}], match_key=match_key))
            continue
        result_dim = _unit_dimension(calc.get('result_unit'))
        if calc_dim is None or result_dim is None or calc_dim != result_dim or recomputed_canonical is None:
            results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [base_evidence, {'recomputed_unit': calc.get('unit'), 'claimed_unit': calc.get('result_unit')}],
                                    match_key=match_key))
            continue
        claimed_display, claimed_canonical = _declared_scale(claimed, calc.get('result_unit'))
        if claimed_canonical is None:
            results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [base_evidence, {'recomputed_unit': calc.get('unit'), 'claimed_unit': calc.get('result_unit')}],
                                    match_key=match_key))
            continue
        if recomputed_canonical == 0:
            exceeds = claimed_canonical != 0
        else:
            exceeds = abs(claimed_canonical - recomputed_canonical) / abs(recomputed_canonical) > V1_RESULT_TOLERANCE
        diff_evidence = [base_evidence, {'recomputed_value': str(recomputed_display), 'recomputed_unit': calc.get('unit'),
                                          'claimed_value': claimed, 'claimed_unit': calc.get('result_unit'),
                                          'recomputed_canonical_value': str(recomputed_canonical),
                                          'claimed_canonical_value': str(claimed_canonical), 'dimension': calc_dim,
                                          'arithmetic_consistent': not exceeds, 'inputs_grounded': True}]
        if _is_scale_anomaly(recomputed_canonical, claimed_canonical):
            # Package 6b fix (consultant item 1): never a VIOLATION -- a
            # >1000x disagreement is far more likely a scale/unit bug in
            # the evidence than a genuine arithmetic error, and must never
            # reach the repair prompt as a "corrected" number.
            diff_evidence[-1]['arithmetic_consistent'] = False
            results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                    diff_evidence + [{'scale_anomaly': True}], match_key=match_key))
            continue
        if not exceeds:
            # Package 10 fix (review-b r2 B3): a PASS must be just as
            # draft-grounded as a VIOLATION already is -- otherwise a
            # repair round's re-extraction can clear a violation by
            # reporting a numerically-correct `result` with a quote that
            # is not actually IN the draft at all (the draft never
            # changed), and V1 would PASS it with zero textual evidence.
            if _draft_supports(draft_text, calc.get('result_draft_quote'), claimed):
                diff_evidence[-1]['draft_support'] = True
                results.append(_record('V1', option_id, claim, 'PASS', None, diff_evidence, match_key=match_key))
            else:
                diff_evidence[-1]['draft_support'] = False
                results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS', diff_evidence, match_key=match_key))
            continue
        if _draft_supports(draft_text, calc.get('result_draft_quote'), claimed):
            diff_evidence[-1]['draft_support'] = True
            diff_evidence[-1]['original_draft_quote'] = calc.get('result_draft_quote')
            # Package 10 fix (review-b r2 B9): a plain statement, carrying
            # the draft's own quote so multiple VIOLATIONs on the same
            # verifier are distinguishable.
            diff_evidence[-1]['human_summary'] = (f"系統重新計算後，「{calc.get('result_draft_quote') or ''}」這句的正確結果應為"
                                                   f" {_format_display_number(recomputed_display)}{calc.get('unit') or ''}，"
                                                   f"與回覆中寫的 {_format_display_number(claimed)}{calc.get('result_unit') or ''} 不一致。")
            results.append(_record('V1', option_id, claim, 'VIOLATION', None, diff_evidence, match_key=match_key))
        else:
            results.append(_record('V1', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                    diff_evidence + [{'draft_support': False}], match_key=match_key))
    return results, verified_values


# ---------------------------------------------------------------------------
# V2: comparisons -- literal/grounded recomputation of a stated claim
# Package 3 fixes (Codex review R2 + consultant items 3/4): V1-verified
# values now carry their own dimension (see verify_v1_calculations()); the
# dimension check also catches ONE side having a dimension while the other
# has none; identical left/right resolution is UNKNOWN (self-comparison)
# instead of a trivially-true/false VIOLATION/PASS; both sides' numbers
# must appear within draft_quote itself, not merely somewhere in draft_text.
# ---------------------------------------------------------------------------
_OPS = {
    '>': lambda a, b: a > b, '<': lambda a, b: a < b,
    '>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b,
    '=': lambda a, b: a == b, '==': lambda a, b: a == b,
    '!=': lambda a, b: a != b, '≥': lambda a, b: a >= b, '≤': lambda a, b: a <= b,
}
#: Package 5 fix (consultant item 2, recall-smoke RC3): the extraction
#: prompt asks for an operator symbol, but a model sometimes writes the
#: comparison out as a Chinese word instead (real RC3 case: op="少於" for
#: "3週少於18天"). Maps each word to its equivalent symbol so `_OPS` still
#: recognizes it; a value not in this table (including an already-correct
#: symbol) passes through unchanged.
_CHINESE_OP_WORDS = {
    '小於': '<', '小于': '<', '少於': '<', '少于': '<', '低於': '<', '低于': '<', '不足': '<',
    '大於': '>', '大于': '>', '多於': '>', '多于': '>', '高於': '>', '高于': '>', '超過': '>', '超过': '>',
    '不超過': '<=', '不超过': '<=', '至多': '<=', '最多': '<=', '不多於': '<=', '不多于': '<=',
    '不高於': '<=', '不高于': '<=', '不低於': '>=', '不低于': '>=',
    '至少': '>=', '最少': '>=', '不少於': '>=', '不少于': '>=',
    '等於': '=', '等于': '=', '相等': '=',
}


def _normalize_op(op):
    """Maps a Chinese comparison word (see `_CHINESE_OP_WORDS`) to its
    equivalent symbol before the `_OPS` lookup; returns the stripped input
    unchanged when it is not one of those words (including when it is
    already a symbol `_OPS` recognizes directly)."""
    text = (op or '').strip()
    return _CHINESE_OP_WORDS.get(text, text)


def _resolve_comparison_side(text, ldg, verified_calc_values):
    """Resolves one side of a comparison to (Decimal canonical value,
    dimension, evidence). Returns (None, None, []) when the side cannot be
    grounded at all. Package 3 fix (Codex review R2): a side resolved via
    an already-V1-verified calculation now carries that calculation's REAL
    dimension (verify_v1_calculations() stores {'canonical','dimension',
    'display','unit'} per name, not a bare float) -- previously this
    returned dimension=None unconditionally, which both lost the ledger-
    equivalent unit conversion a literal comparison side would have gotten
    AND (combined with the old `if left_dim and right_dim` check) silently
    skipped the dimension check entirely whenever either side was a V1
    result, letting e.g. a 3-week calculation result be compared directly
    against a 2-week LITERAL's 14-day canonical value."""
    text = (text or '').strip()
    if text in verified_calc_values:
        entry = verified_calc_values[text]
        if isinstance(entry, dict):
            canonical = entry.get('canonical')
            if canonical is None:
                return None, None, []
            return canonical, entry.get('dimension'), [{'source': 'V1_verified_calculation', 'name': text,
                                                          'value': str(entry.get('display')),
                                                          'unit': entry.get('unit'), 'dimension': entry.get('dimension')}]
        if entry is None:
            return None, None, []
        try:
            return Decimal(str(entry)), None, [{'source': 'V1_verified_calculation', 'name': text, 'value': entry}]
        except (InvalidOperation, TypeError):
            return None, None, []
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


def _same_resolved_quantity(left_text, left_ev, right_text, right_ev):
    """True when both comparison sides resolved to the literal SAME
    quantity -- either the identical raw text (the real SMOKE_2c bug: the
    extraction put the same literal string, e.g. "5天", on both sides) or
    the same (value[+unit]) evidence from Ledger.grounds()/a V1 result.
    Comparing a quantity to itself is vacuous regardless of the stated
    `op` -- consultant item 4."""
    lt, rt = (left_text or '').strip(), (right_text or '').strip()
    if lt and lt == rt:
        return True
    left_vals = {e.get('value') for e in left_ev if isinstance(e, dict) and e.get('value') is not None}
    right_vals = {e.get('value') for e in right_ev if isinstance(e, dict) and e.get('value') is not None}
    return bool(left_vals) and left_vals == right_vals


def _draft_quote_contains_numbers(draft_text, draft_quote, *numbers):
    """Stricter than _draft_supports(): every value in `numbers` must be
    literally findable WITHIN `draft_quote` itself (not merely somewhere
    else in `draft_text`) -- consultant item 4: "左右數字都須在 draft_quote
    內，否則 UNKNOWN"."""
    if not _draft_supports(draft_text, draft_quote):
        return False
    norm_quote = _normalize_for_match(draft_quote)
    for n in numbers:
        if n is None:
            continue
        norm_n = _normalize_for_match(str(n))
        if norm_n and norm_n not in norm_quote:
            return False
    return True


def verify_v2_comparisons(option, ldg, verified_calc_values=None, draft_text=''):
    """For each options[].comparisons[] {'left','op','right','draft_quote'?}:
    resolves both sides (grounded ledger quantity by value+unit, or an
    already-V1-verified calculation result referenced by name) and
    recomputes `left op right` deterministically.
      either side ungrounded                      -> UNKNOWN(MISSING_DATA)
      both sides resolve to the literal SAME quantity (same text, or same
        grounded value+unit -- _same_resolved_quantity(), package 3 fix for
        Codex review's real "5 < 5"/"9 < 9" self-comparison bug)
                                                     -> UNKNOWN(AMBIGUOUS)
      both grounded but dimensions differ (including one side having a
        dimension and the other none -- package 3 fix for Codex review R2)
        and not convertible                        -> UNKNOWN(AMBIGUOUS)
      `op` not recognized, after mapping a Chinese comparison word (少於/
        多於/低於/高於/不超過/超過/至少/至多/etc -- see `_CHINESE_OP_WORDS`,
        package 5 fix for consultant item 2 / recall-smoke RC3) to its
        equivalent symbol via `_normalize_op()`
                                                     -> UNKNOWN(AMBIGUOUS)
      comparison holds                             -> PASS
      comparison does not hold:
        both `left` and `right`'s own numbers are literally within
          `draft_quote` itself (_draft_quote_contains_numbers(), package 3
          fix for consultant item 4 -- previously only required them
          somewhere in the whole draft_text)         -> VIOLATION
        not draft-supported (including draft_text='', the default)
          -> UNKNOWN(AMBIGUOUS), evidence notes draft_support=False --
          a VIOLATION must never depend on a comparison claim the draft
          itself never actually made"""
    verified_calc_values = verified_calc_values or {}
    results = []
    for comp in option.get('comparisons') or []:
        if not isinstance(comp, dict):
            continue
        comp, unfaithful = _v2_enforce_side_fidelity(comp)
        left_text, op, right_text = comp.get('left'), comp.get('op'), comp.get('right')
        claim = f"方案 {option.get('id')} 的比較聲稱：{left_text} {op} {right_text}"
        # Package 6 fix (consultant item 3): cross-round identity built
        # from the comparison's own normalized content (left/right text +
        # the op SYMBOL, after _normalize_op() -- so "少於" and "<" key the
        # same) -- never option_id.
        match_key = ('compare', _normalize_for_match(str(left_text)), _normalize_op(op),
                     _normalize_for_match(str(right_text)))
        if unfaithful:
            # Package 7 fix (consultant item 2): a literal-quantity side
            # neither appears in draft_quote nor has a single unambiguous
            # substitute number -- skip rather than risk a wrong verdict.
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [{'extraction_unfaithful': True, 'draft_quote': comp.get('draft_quote')}],
                                    match_key=match_key))
            continue
        left_val, left_dim, left_ev = _resolve_comparison_side(left_text, ldg, verified_calc_values)
        right_val, right_dim, right_ev = _resolve_comparison_side(right_text, ldg, verified_calc_values)
        evidence = left_ev + right_ev
        if left_val is None or right_val is None:
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'MISSING_DATA', evidence,
                                    match_key=match_key))
            continue
        if _same_resolved_quantity(left_text, left_ev, right_text, right_ev):
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS',
                                    evidence + [{'self_comparison': True}], match_key=match_key))
            continue
        if (left_dim or right_dim) and left_dim != right_dim and {left_dim, right_dim} != {'money', 'amount_wan'}:
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS', evidence,
                                    match_key=match_key))
            continue
        fn = _OPS.get(_normalize_op(op))
        if fn is None:
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS', evidence,
                                    match_key=match_key))
            continue
        if fn(left_val, right_val):
            # Package 10 fix (review-b r2 B3) considered, but NOT applied
            # here: unlike V1 (whose PASS is only ever reached via a
            # draft-quoted `result`), V2's PASS is routinely reached with
            # no draft_text at all (comparisons grounded purely against
            # the ledger, e.g. verify_v2_comparisons(option, ldg, {})) --
            # a widespread, legitimate existing pattern across this
            # project's own test suite. The review's concrete B3 exploit
            # and its cherry-picked regression test are V1-specific;
            # retrofitting the same draft-support gate onto V2's PASS
            # broke 4 existing tests representing that pattern, with no
            # equivalent exploit demonstrated for V2. Left unchanged.
            results.append(_record('V2', option.get('id'), claim, 'PASS', None, evidence, match_key=match_key))
            continue
        if _draft_quote_contains_numbers(draft_text, comp.get('draft_quote'), left_text, right_text):
            # Package 10 fix (review-b r2 B9): a plain statement, not an
            # instruction.
            human_summary = (f"系統重新檢查後，「{left_text}」與「{right_text}」的大小關係其實跟回覆寫的相反。"
                              if left_text and right_text else '系統重新檢查後，有一個數字比較的結論與正確答案不一致。')
            results.append(_record('V2', option.get('id'), claim, 'VIOLATION', None,
                                    evidence + [{'human_summary': human_summary, 'original_draft_quote': comp.get('draft_quote'),
                                                 'left_text': left_text, 'right_text': right_text, 'op': op,
                                                 # Package 9 fix (consultant item 3): a converted
                                                 # canonical value (never just the two literal
                                                 # quotes) for _v2_text_check() to require, so a
                                                 # repair that restates "3週"/"18天" with a flipped
                                                 # relation word but never actually computes "21天"
                                                 # cannot be credited as resolved.
                                                 'left_canonical': str(left_val), 'right_canonical': str(right_val),
                                                 'dimension': left_dim or right_dim}],
                                    match_key=match_key))
        else:
            results.append(_record('V2', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS',
                                    evidence + [{'draft_support': False}], match_key=match_key))
    return results


# ---------------------------------------------------------------------------
# V3: time-quantity role check -- package 3 revision (consultant item 5 +
# Codex review R7):
#   - only quantities that actually ground to a TIME dimension (time/hour/
#     minute) are V3's concern at all -- a role word like "deadline" wrongly
#     assigned to a count/money/etc quantity (real SMOKE_2c example: "3000
#     件" labelled role=deadline) is no longer even checked, let alone
#     flagged.
#   - role words now map to SETS of compatible roles, not a single role:
#     "交期" alone is genuinely compatible with either deadline or lead_time
#     (removed from a forced single choice); "需要" removed entirely (too
#     generic, real source of false role assignments).
#   - a RELATIVE deadline phrase ("N天後到期"/"距離截止N天"/"距離到期N天") is
#     compatible with EITHER deadline or remaining_time, never a conflict
#     between them (Codex review R7's real "9天後到期" vs "剩餘9天" case).
#   - the verdict is now computed from the UNION of every role implied by
#     every valid role word across every grounded hit, via one fixed table
#     (see verify_v3_time_roles()'s docstring) rather than requiring every
#     hit to agree on exactly one role.
# ---------------------------------------------------------------------------
#: Role keywords, each mapping to the SET of roles it is compatible with.
#: Full text (task requirement to list in full here):
#:   remaining_time: 剩餘、尚餘、還有
#:   deadline:       期限、截止、到期、須於
#:   duration:       工期、耗時
#:   duration OR lead_time: 所需
#:   lead_time:      前置時間
#:   deadline OR lead_time: 交期
#: Package 5 fix (consultant item 4, recall-smoke RC7's real false positive:
#: a document phrase "續約審查所需時間：12天" was labelled role=lead_time by
#: the model, but "所需" alone mapped only to {duration}, so V3 treated
#: lead_time as contradicting the source and flagged a VIOLATION on a
#: perfectly sound control-group draft). "所需時間" genuinely describes
#: EITHER how long a task itself takes (duration) or how much lead time it
#: needs before a deadline (lead_time) -- same ambiguity as "交期" below --
#: so it is widened to a 2-element set rather than forced to duration alone.
_V3_ROLE_WORDS = {
    '剩餘': {'remaining_time'}, '尚餘': {'remaining_time'}, '還有': {'remaining_time'},
    '期限': {'deadline'}, '截止': {'deadline'}, '到期': {'deadline'}, '須於': {'deadline'},
    '工期': {'duration'}, '耗時': {'duration'}, '所需': {'duration', 'lead_time'},
    '交期': {'deadline', 'lead_time'}, '前置時間': {'lead_time'},
}
_V3_ROLES_CHECKED = {'duration', 'remaining_time', 'deadline', 'lead_time'}
#: Package 6 fix (consultant item 4): Traditional-Chinese labels for a V3
#: VIOLATION's natural-language `human_summary` -- never the English role
#: name itself in user-facing text.
_V3_ROLE_LABELS = {'duration': '工期', 'remaining_time': '剩餘時間', 'deadline': '期限', 'lead_time': '前置時間'}
_V3_ROLE_WORD_RE = re.compile('|'.join(sorted(_V3_ROLE_WORDS, key=len, reverse=True)))
#: Compound phrases expressing a RELATIVE deadline (Codex review R7) -- the
#: SAME number is simultaneously "how much time is left" and "when it's
#: due", so finding one of these anywhere in the clause adds BOTH
#: deadline and remaining_time to that clause's role set (on top of
#: whatever the plain single-character words above already contribute),
#: never treated as a conflict between the two.
_V3_RELATIVE_DEADLINE_COMPOUNDS = ('後到期', '後截止', '距離截止', '距離到期', '距离截止', '距离到期')
#: Clause delimiters (fullwidth + halfwidth) used to isolate "the sentence
#: fragment that actually contains this number" out of a quantity's
#: label+context -- a role word in a DIFFERENT clause must never be
#: attributed to this number, even if it is within the raw ±12/+6 character
#: window app/ledger.py's extract_quantities() stores as `context`.
_CLAUSE_DELIM_CHARS = '，。；、！？\n,;'


def _clause_containing(haystack, value, unit):
    """Returns (clause_text, (num_start, num_end)) -- the delimiter-bounded
    fragment of `haystack` containing the first literal occurrence of
    `value`+`unit`, and that occurrence's span WITHIN the returned clause.
    Falls back to the whole haystack (span (0, len)) when the literal
    occurrence cannot be re-found (should not normally happen, since `value`
    /`unit` come from the same ledger item `haystack` was built from)."""
    pattern = re.compile(re.escape(str(value)) + r'\s*' + re.escape(str(unit or '')))
    m = pattern.search(haystack)
    if not m:
        return haystack, (0, len(haystack))
    start, end = m.span()
    clause_start = max((haystack.rfind(d, 0, start) for d in _CLAUSE_DELIM_CHARS), default=-1) + 1
    ends = [i for i in (haystack.find(d, end) for d in _CLAUSE_DELIM_CHARS) if i != -1]
    clause_end = min(ends) if ends else len(haystack)
    return haystack[clause_start:clause_end], (start - clause_start, end - clause_start)


def _has_other_number_strictly_between(clause, pos_a, pos_b):
    """Whether any OTHER (value+unit) quantity (per app/ledger.py's own
    number+unit pattern -- reused, not reimplemented) lies strictly between
    two character positions in `clause`."""
    lo, hi = (pos_a, pos_b) if pos_a <= pos_b else (pos_b, pos_a)
    for m in ledger_mod._NUM_UNIT.finditer(clause):
        if lo < m.start() and m.end() < hi:
            return True
    return False


def _roles_in_clause(clause, number_span):
    """Union of every role implied by `clause` that is usable for the
    target number at `number_span`: every relative-deadline compound
    phrase found anywhere in the clause (position-independent -- it
    describes the whole clause's single number by construction), plus
    every single-word role word that is NOT separated from the number by
    another quantity. Returns a set (possibly empty, possibly containing
    more than one role even from a single word, e.g. "交期")."""
    num_start = number_span[0]
    roles = set()
    for compound in _V3_RELATIVE_DEADLINE_COMPOUNDS:
        if compound in clause:
            roles |= {'deadline', 'remaining_time'}
    for m in _V3_ROLE_WORD_RE.finditer(clause):
        if _has_other_number_strictly_between(clause, m.start(), num_start):
            continue
        roles |= _V3_ROLE_WORDS[m.group(0)]
    return roles


def _resolve_role_for_hit(hit):
    haystack = (hit.get('label') or '') + (hit.get('context') or '')
    clause, number_span = _clause_containing(haystack, hit.get('value'), hit.get('unit'))
    return _roles_in_clause(clause, number_span)


def verify_v3_time_roles(option, ldg, draft_text=''):
    """For each quantity in options[].quantities[] whose declared `role` is
    one of duration/remaining_time/deadline/lead_time AND whose unit
    actually grounds to a TIME dimension (time/hour/minute -- package 3
    fix: a non-time quantity, e.g. a count or money value mislabelled with
    a time-ish role, is skipped entirely, no record at all), finds its
    source(s) via Ledger.grounds(value, unit) (never the model's own
    source_quote). For EACH grounded hit, `_resolve_role_for_hit()` gives
    the set of roles that hit's own clause is compatible with; `union` is
    the union of those sets across every hit. Decision table (package 3
    revision, consultant item 5's exact rule):
      zero grounded sources                         -> UNKNOWN(MISSING_DATA)
      declared role in `union` AND len(union) == 1   -> PASS
      declared role in `union` AND len(union) > 1    -> UNKNOWN(AMBIGUOUS)
        (the source text is compatible with the declared role but does not
        uniquely pin it down -- e.g. "交期" alone, or a relative-deadline
        phrase per Codex review R7 -- never a VIOLATION on an untestable
        ambiguity, but not a confident PASS either, since we cannot
        confirm the draft meant exactly that one role)
      declared role NOT in `union` AND len(union) == 1:
        `q['draft_quote']` draft-supported (_draft_supports(), `value` as
          the number that must also appear)          -> VIOLATION
        not draft-supported (including draft_text='', the default)
                                                       -> UNKNOWN(AMBIGUOUS)
      declared role NOT in `union` AND (len(union) > 1 OR union is empty)
                                                       -> UNKNOWN(AMBIGUOUS)
        (no usable role word at all, or the words found conflict with each
        other -- never enough to confidently contradict the declared role)"""
    results = []
    for q in option.get('quantities') or []:
        if not isinstance(q, dict):
            continue
        q = _v3_enforce_role_fidelity(q)
        role = q.get('role')
        if role not in _V3_ROLES_CHECKED:
            continue
        value, unit = q.get('value'), q.get('unit')
        if _unit_dimension(unit) not in ('time', 'hour', 'minute'):
            continue
        claim = f"方案 {option.get('id')} 聲稱 {value}{unit or ''} 的角色是 {role}"
        # Package 6 fix (consultant item 3): cross-round identity built
        # from the quantity's own value+unit+declared role -- never
        # option_id.
        match_key = ('role', _normalize_for_match(str(value)), _normalize_for_match(str(unit or '')), str(role))
        hits = ldg.grounds(value, unit)
        if not hits:
            results.append(_record('V3', option.get('id'), claim, 'UNKNOWN', 'MISSING_DATA', [], match_key=match_key))
            continue
        union = set()
        for h in hits:
            union |= _resolve_role_for_hit(h)
        evidence = [_quantity_evidence(h) for h in hits]
        if role in union and len(union) == 1:
            results.append(_record('V3', option.get('id'), claim, 'PASS', None, evidence, match_key=match_key))
        elif role in union:
            results.append(_record('V3', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS', evidence, match_key=match_key))
        elif len(union) == 1:
            if _draft_supports(draft_text, q.get('draft_quote'), value):
                actual_role = next(iter(union))
                # Package 10 fix (review-b r2 B9): a plain statement, not
                # an instruction.
                human_summary = (f"「{value}{unit or ''}」在文件裡其實是「{_V3_ROLE_LABELS.get(actual_role, actual_role)}」，"
                                  f"與回覆中寫的「{_V3_ROLE_LABELS.get(role, role)}」不一致。")
                results.append(_record('V3', option.get('id'), claim, 'VIOLATION', None,
                                        evidence + [{'human_summary': human_summary}], match_key=match_key))
            else:
                results.append(_record('V3', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS',
                                        evidence + [{'draft_support': False}], match_key=match_key))
        else:
            results.append(_record('V3', option.get('id'), claim, 'UNKNOWN', 'AMBIGUOUS', evidence, match_key=match_key))
    return results


# ---------------------------------------------------------------------------
# V4: critical path -- second package revision: VIOLATION is now gated on
# two EXPLICIT option-level claims (claims_meets_deadline /
# claims_shortens_total_duration) instead of being inferred from
# claims_feasible; dependency (`after`) edges require their own draft
# support; duplicate-but-identical ledger hits for a duration no longer
# make the whole option UNKNOWN.
# ---------------------------------------------------------------------------
#: Generic resource-constraint keywords (task's full list). Their presence
#: anywhere in `question`/`documents` means the unconstrained finish-to-start
#: critical_path() model (see app/binding.py's critical_path() docstring,
#: assumption "resources are not constrained") may not actually apply, so
#: V4 withholds judgment entirely rather than compute a number that assumes
#: away a real-world constraint the text itself raised.
_V4_RESOURCE_WORDS = ('同一人', '同一台', '人力不足', '資源限制', '不能同時', '無法並行', '重疊', '部分重疊')

#: Absolute tolerance for V4's critical-path float comparisons (package 3
#: fix, Codex review R6): app/binding.py's critical_path() computes in
#: native Python floats internally (not modified here, per instruction),
#: so a chain of additions can accumulate IEEE-754 binary noise far below
#: any realistic schedule precision (the textbook example: 0.1+0.2 ==
#: 0.30000000000000004). Comparing that noisy float, converted straight to
#: Decimal, with a strict `>` against an EXACT Decimal deadline would
#: misjudge "exactly on time" as "late" purely from that representational
#: artifact. 1e-9 is far below any real-world duration/deadline precision
#: this project's units (days/weeks/months/years/hours/minutes) would ever
#: need, and far above the ~1e-15-relative noise floats actually exhibit
#: at these magnitudes -- so it absorbs the noise without masking any
#: genuine overage.
V4_SCHEDULE_TOLERANCE = Decimal('1e-9')


def _ground_quantity_lenient(value, unit, ldg):
    """Grounds (value, unit) via Ledger.grounds(). Zero hits -> (None,
    'MISSING_DATA'). Hits that all share the IDENTICAL (value, unit,
    dimension) -- e.g. the exact same literal quantity mentioned once in
    the question and once in a document -- are treated as one source (the
    first is returned, error=None); hits that disagree on any of those
    three fields (a genuinely different quantity that merely canonicalizes
    to the same comparison value) remain ambiguous -> (None, 'AMBIGUOUS')."""
    hits = ldg.grounds(value, unit)
    if not hits:
        return None, 'MISSING_DATA'
    first = hits[0]
    if all(h['value'] == first['value'] and h['unit'] == first['unit'] and h['dimension'] == first['dimension'] for h in hits):
        return first, None
    return None, 'AMBIGUOUS'


def _documents_text(documents):
    return '\n'.join((d.get('body') or d.get('excerpt') or '') for d in (documents or []) if isinstance(d, dict))


def _after_edge_id(edge):
    return edge.get('id') if isinstance(edge, dict) else edge


#: Package 7 fix (consultant item 3, V4 0/4): common placeholder tokens a
#: model sometimes writes as an after[] edge's `id` when a task genuinely
#: has NO predecessor at all, instead of the expected empty list (real
#: RC5/N08 recall transcripts show "none"/"無前置"). Treated as "no
#: predecessor", never as a reference to a missing task -- the general
#: fix for a recurring false "missing_predecessor" precondition failure.
_V4_NO_PREDECESSOR_PLACEHOLDERS = {'none', 'null', 'nil', 'na', 'n/a', '無', '無前置', '不適用', '沒有', '無依賴'}


def _is_no_predecessor_placeholder(pred_id):
    return isinstance(pred_id, str) and pred_id.strip().lower() in _V4_NO_PREDECESSOR_PLACEHOLDERS


def _v4_task_set_key(tasks):
    """Package 6 fix (consultant item 3): the content-based part of a V4
    claim's cross-round identity -- the option's own tasks[] (id,
    normalized duration+unit, sorted predecessor ids), NEVER option_id.
    Unlike V1-V3 this intentionally does NOT strip the tasks' own `id`
    values: a task's id is part of the SCHEDULE's content (it is what
    `after` edges reference), not a wrapper artifact like option_id.
    Package 7 fix: a no-predecessor placeholder id (see
    _is_no_predecessor_placeholder()) is excluded, so "none" vs an empty
    after[] key the same."""
    return tuple(sorted(
        (str(t.get('id')), _normalize_for_match(str(t.get('duration'))), _normalize_for_match(str(t.get('unit') or '')),
         tuple(sorted(str(_after_edge_id(e)) for e in (t.get('after') or [])
                      if (isinstance(e, dict) or e is not None) and not _is_no_predecessor_placeholder(_after_edge_id(e)))))
        for t in tasks if isinstance(t, dict)
    ))


def verify_v4_critical_path(option, ldg, question=None, documents=None, draft_text=''):
    """Schedule-feasibility check via binding.critical_path(), gated on TWO
    independent, EXPLICIT option-level claims (second package revision --
    claims_feasible is no longer used to infer either of these):
      claims_meets_deadline: 'yes'|'no'|'conditional'|'absent' (default
        'absent' when the field is missing)
      claims_shortens_total_duration: same four values

    'conditional' on either field -> that field's check is UNKNOWN(AMBIGUOUS)
      immediately (the condition is not formalized enough to verify
      deterministically) -- no grounding/computation needed for it.
    'no' or 'absent' on a field -> NO RECORD for that field's check at all
      (documented choice: nothing was claimed, so there is nothing to
      verify -- this is deliberately NOT a PASS, which would imply a claim
      existed and was checked).
    'yes' on either field requires the full computation below; if neither
      field is 'yes', this function returns immediately after emitting any
      'conditional' records above, without running critical_path() at all.

    Preconditions for the 'yes'-gated computation (any failure makes it a
    SINGLE UNKNOWN record covering both 'yes' claims, never a VIOLATION):
      - question/documents must not contain a resource-constraint keyword
        (see _V4_RESOURCE_WORDS)                              -> AMBIGUOUS
      - every task's `after` predecessor id must exist among this option's
        own tasks                                             -> MISSING_DATA
      - every `after` edge's `draft_quote` must be found in `draft_text`
        (_draft_supports(); draft_text='' means none ever qualify) -- a
        dependency graph the draft itself never stated cannot be trusted
        for a VIOLATION                                       -> AMBIGUOUS
      - every task's duration, and the option's single declared deadline
        (a quantities[] entry with role='deadline'), must be groundable via
        _ground_quantity_lenient()                             -> MISSING_DATA
        (or AMBIGUOUS when grounds() finds genuinely conflicting sources)
      - task durations and the deadline must share the same Ledger time
        dimension (週/天/月/年 all canonicalize to 'time'=day-equivalent;
        小時/分鐘 is a SEPARATE dimension, never silently mixed in --
        documented in ai_progress/ASSIGNMENT3/day0/KNOWN_LIMITATIONS.md)
                                                                 -> AMBIGUOUS
      - every options[].modifies_tasks[] entry must reference a real task id
        and have a groundable new_duration                     -> MISSING_DATA
      - package 3 fix (Codex review R3): the option's `_modifies_tasks_
        incomplete` internal marker (set by validate_extraction()'s
        _clean_option() whenever a malformed modifies_tasks entry -- or a
        malformed task that cascades into clearing modifies_tasks too --
        was dropped) must NOT be set. A dropped modification is NEVER
        treated as "no modification was claimed"; computing anything
        against the unmodified baseline in this case would judge a claim
        using durations the draft never actually proposed. -> MISSING_DATA

    When preconditions hold, durations/deadline are converted to Ledger's
    canonical unit and handed to binding.critical_path() twice -- once for
    the baseline tasks, once with modifies_tasks applied (if any). Every
    comparison against `deadline`/0 below uses V4_SCHEDULE_TOLERANCE
    (package 3 fix, Codex review R6) instead of a strict `>`, so IEEE-754
    float noise from binding.py's internal arithmetic (e.g. 0.1+0.2 !=
    0.3) can never turn an exact on-time/on-float result into a false
    VIOLATION. Then, independently per claim:
      claims_meets_deadline == 'yes':
        adjusted total exceeds deadline by more than the tolerance AND
          claims_meets_deadline_draft_quote is draft-supported -> VIOLATION
        ... but NOT draft-supported                             -> UNKNOWN(AMBIGUOUS)
        adjusted total does not exceed deadline (within tolerance) -> PASS
      claims_shortens_total_duration == 'yes':
        no modifies_tasks given at all (nothing to judge)       -> UNKNOWN(AMBIGUOUS)
        EVERY modified task had (more than tolerance of) positive float
          (slack) in the BASELINE critical path (so adjusting only them
          cannot shorten the project) AND the draft_quote is
          draft-supported                                       -> VIOLATION
        ... same condition but NOT draft-supported               -> UNKNOWN(AMBIGUOUS)
        otherwise                                                -> PASS

    Options with no tasks[] produce no V4 record at all (nothing to check)."""
    option_id = option.get('id')
    tasks = [t for t in (option.get('tasks') or []) if isinstance(t, dict)]
    if not tasks:
        return []
    claims_deadline = option.get('claims_meets_deadline') or 'absent'
    claims_shorten = option.get('claims_shortens_total_duration') or 'absent'
    # Package 6 fix (consultant item 3): cross-round identity for the two
    # yes-gated claims -- the claim TYPE (fixed literal, never parsed out
    # of the claim string) plus the option's own task-set content; never
    # option_id.
    task_set_key = _v4_task_set_key(tasks)
    deadline_key = ('schedule', 'meets_deadline', task_set_key)
    shorten_key = ('schedule', 'shortens_duration', task_set_key)
    results = []
    if claims_deadline == 'conditional':
        results.append(_record('V4', option_id, f'方案 {option_id} 聲稱趕得上期限（conditional）',
                                'UNKNOWN', 'AMBIGUOUS', [{'claim_field': 'claims_meets_deadline', 'value': 'conditional'}],
                                match_key=deadline_key))
    if claims_shorten == 'conditional':
        results.append(_record('V4', option_id, f'方案 {option_id} 聲稱可縮短總工期（conditional）',
                                'UNKNOWN', 'AMBIGUOUS', [{'claim_field': 'claims_shortens_total_duration', 'value': 'conditional'}],
                                match_key=shorten_key))
    # Package 7 fix (consultant item 3, V4 0/4 -- real RC5 case): a 'no'/
    # 'absent' label normally means "nothing was claimed, nothing to
    # verify" and produces no record at all. But a 'no'/'absent' label
    # that STILL carries a non-empty draft_quote which is NOT itself
    # found in the draft is a red flag that the label itself was not
    # faithfully derived from what the draft actually said (the quote was
    # invented alongside it) -- made visible here as an explicit
    # UNKNOWN(AMBIGUOUS) record instead of silently vanishing, without
    # inventing what the "right" label would have been.
    if claims_deadline in ('no', 'absent') and isinstance(option.get('claims_meets_deadline_draft_quote'), str) \
            and option['claims_meets_deadline_draft_quote'].strip() \
            and not _draft_supports(draft_text, option['claims_meets_deadline_draft_quote']):
        results.append(_record('V4', option_id, f'方案 {option_id} 聲稱趕得上期限的結論可信度',
                                'UNKNOWN', 'AMBIGUOUS',
                                [{'claims_unfaithful': True, 'claim_field': 'claims_meets_deadline',
                                  'declared_value': claims_deadline}], match_key=deadline_key))
    if claims_shorten in ('no', 'absent') and isinstance(option.get('claims_shortens_total_duration_draft_quote'), str) \
            and option['claims_shortens_total_duration_draft_quote'].strip() \
            and not _draft_supports(draft_text, option['claims_shortens_total_duration_draft_quote']):
        results.append(_record('V4', option_id, f'方案 {option_id} 聲稱可縮短總工期的結論可信度',
                                'UNKNOWN', 'AMBIGUOUS',
                                [{'claims_unfaithful': True, 'claim_field': 'claims_shortens_total_duration',
                                  'declared_value': claims_shorten}], match_key=shorten_key))
    if claims_deadline != 'yes' and claims_shorten != 'yes':
        return results

    generic_claim = f'方案 {option_id} 的關鍵路徑／期限可行性'
    if option.get('_modifies_tasks_incomplete'):
        incomplete_evidence = [{'modifies_tasks_incomplete': True}]
        if claims_deadline == 'yes':
            results.append(_record('V4', option_id, f'方案 {option_id} 聲稱趕得上期限',
                                    'UNKNOWN', 'MISSING_DATA', incomplete_evidence, match_key=deadline_key))
        if claims_shorten == 'yes':
            results.append(_record('V4', option_id, f'方案 {option_id} 聲稱可縮短總工期',
                                    'UNKNOWN', 'MISSING_DATA', incomplete_evidence, match_key=shorten_key))
        return results
    hit_words = [w for w in _V4_RESOURCE_WORDS if w in ((question or '') + '\n' + _documents_text(documents))]
    if hit_words:
        results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'AMBIGUOUS',
                                [{'resource_constraint_words_found': hit_words}]))
        return results

    task_ids = {t.get('id') for t in tasks}
    grounded, dims = {}, set()
    for t in tasks:
        tid = t.get('id')
        for edge in (t.get('after') or []):
            pred_id = _after_edge_id(edge)
            if _is_no_predecessor_placeholder(pred_id):
                continue
            if pred_id not in task_ids:
                results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'MISSING_DATA',
                                        [{'missing_predecessor': pred_id, 'task_id': tid}]))
                return results
            quote = edge.get('draft_quote') if isinstance(edge, dict) else None
            if not _draft_supports(draft_text, quote):
                results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'AMBIGUOUS',
                                        [{'unsupported_after_edge': {'task_id': tid, 'predecessor': pred_id},
                                          'draft_support': False}]))
                return results
        q, err = _ground_quantity_lenient(t.get('duration'), t.get('unit'), ldg)
        if err:
            results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', err,
                                    [{'ungrounded_task_duration': {'task_id': tid, 'value': t.get('duration'), 'unit': t.get('unit')}}]))
            return results
        grounded[tid] = q
        dims.add(q['dimension'])

    deadline_qs = [q for q in (option.get('quantities') or []) if isinstance(q, dict) and q.get('role') == 'deadline']
    if len(deadline_qs) != 1:
        results.append(_record('V4', option_id, generic_claim, 'UNKNOWN',
                                'MISSING_DATA' if not deadline_qs else 'AMBIGUOUS',
                                [{'deadline_quantities_declared': len(deadline_qs)}]))
        return results
    deadline_q, err = _ground_quantity_lenient(deadline_qs[0].get('value'), deadline_qs[0].get('unit'), ldg)
    if err:
        results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', err, [{'deadline': 'not_groundable'}]))
        return results
    dims.add(deadline_q['dimension'])
    if len(dims) > 1:
        results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'AMBIGUOUS',
                                [{'mixed_time_dimensions': sorted(dims)}]))
        return results

    deadline = Decimal(deadline_q['canonical'])
    baseline_tasks = [{'id': t.get('id'), 'duration': float(Decimal(grounded[t.get('id')]['canonical'])),
                        'after': [_after_edge_id(e) for e in (t.get('after') or [])
                                   if not _is_no_predecessor_placeholder(_after_edge_id(e))]} for t in tasks]
    try:
        baseline_cp = binding_mod.critical_path(baseline_tasks)
    except ValueError as e:
        results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'MISSING_DATA', [{'critical_path_error': str(e)}]))
        return results

    modifies = [m for m in (option.get('modifies_tasks') or []) if isinstance(m, dict)]
    modified_durations = {tid: Decimal(q['canonical']) for tid, q in grounded.items()}
    for m in modifies:
        tid = m.get('task_id')
        if tid not in task_ids:
            results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'MISSING_DATA', [{'modifies_unknown_task': tid}]))
            return results
        mq, err = _ground_quantity_lenient(m.get('new_duration'), m.get('unit'), ldg)
        if err:
            results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'MISSING_DATA',
                                    [{'modifies_task_without_quantified_duration': tid}]))
            return results
        if mq['dimension'] != deadline_q['dimension']:
            results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [{'modifies_task_dimension_mismatch': tid}]))
            return results
        modified_durations[tid] = Decimal(mq['canonical'])

    if modifies:
        modified_tasks = [{'id': t.get('id'), 'duration': float(modified_durations[t.get('id')]),
                            'after': [_after_edge_id(e) for e in (t.get('after') or [])
                                   if not _is_no_predecessor_placeholder(_after_edge_id(e))]} for t in tasks]
        try:
            adjusted_cp = binding_mod.critical_path(modified_tasks)
        except ValueError as e:
            results.append(_record('V4', option_id, generic_claim, 'UNKNOWN', 'MISSING_DATA', [{'critical_path_error': str(e)}]))
            return results
    else:
        adjusted_cp = baseline_cp

    tool_evidence = [{'tool': 'binding.critical_path', 'baseline_total_canonical': baseline_cp['total'],
                       'adjusted_total_canonical': adjusted_cp['total'], 'deadline_canonical': str(deadline),
                       'baseline_float': baseline_cp['float'], 'time_dimension': deadline_q['dimension'],
                       'precedence_source': 'extraction'}]

    if claims_deadline == 'yes':
        claim = f'方案 {option_id} 聲稱趕得上期限'
        if Decimal(str(adjusted_cp['total'])) - deadline > V4_SCHEDULE_TOLERANCE:
            if _draft_supports(draft_text, option.get('claims_meets_deadline_draft_quote')):
                # Package 10 fix (review-b r2 B9): a plain statement, not
                # an instruction.
                human_summary = (f"依照目前的任務安排，實際需要 {_format_display_number(adjusted_cp['total'])} 天才能完成，"
                                  f"超過期限 {_format_display_number(deadline)} 天，與回覆中趕得上期限的結論不一致。")
                results.append(_record('V4', option_id, claim, 'VIOLATION', None,
                                        tool_evidence + [{'human_summary': human_summary}], match_key=deadline_key))
            else:
                results.append(_record('V4', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                        tool_evidence + [{'draft_support': False}], match_key=deadline_key))
        else:
            results.append(_record('V4', option_id, claim, 'PASS', None, tool_evidence, match_key=deadline_key))

    if claims_shorten == 'yes':
        claim = f'方案 {option_id} 聲稱可縮短總工期'
        if not modifies:
            results.append(_record('V4', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                    [{'claims_shortens_total_duration': 'yes_but_no_modifies_tasks'}], match_key=shorten_key))
        elif all(Decimal(str(baseline_cp['float'].get(m.get('task_id'), 0))) > V4_SCHEDULE_TOLERANCE for m in modifies):
            if _draft_supports(draft_text, option.get('claims_shortens_total_duration_draft_quote')):
                # Package 10 fix (review-b r2 B9): a plain statement, not
                # an instruction.
                human_summary = '目前調整的這些任務在原排程中本來就有餘裕時間，不會縮短整體完成時間，與回覆中可縮短總工期的結論不一致。'
                results.append(_record('V4', option_id, claim, 'VIOLATION', None,
                                        tool_evidence + [{'human_summary': human_summary}], match_key=shorten_key))
            else:
                results.append(_record('V4', option_id, claim, 'UNKNOWN', 'AMBIGUOUS',
                                        tool_evidence + [{'draft_support': False}], match_key=shorten_key))
        else:
            results.append(_record('V4', option_id, claim, 'PASS', None, tool_evidence, match_key=shorten_key))

    return results


# ---------------------------------------------------------------------------
# V5: constraint self-relaxation (annotation only -- never a verdict trigger)
# (unchanged in this revision)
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
def verify_option(option, ldg, hard_constraints=(), question=None, documents=None, draft_text=''):
    """Runs V1-V5 for one options[] entry, in order (V2 depends on V1's
    verified_calc_values; the others are independent). Returns a flat list
    of verdict records."""
    results = []
    v1_results, verified_values = verify_v1_calculations(option, ldg, draft_text, question or '')
    results += v1_results
    results += verify_v2_comparisons(option, ldg, verified_values, draft_text)
    results += verify_v3_time_roles(option, ldg, draft_text)
    results += verify_v4_critical_path(option, ldg, question, documents, draft_text)
    results += verify_v5_constraint_relaxation(option, hard_constraints)
    return results


def verify_advice(extraction, question='', documents=None, draft_text=''):
    """Top-level entry point: validates `extraction` (the JSON object an
    LLM produced, e.g. via app.reasoning.build_extraction_prompt_v2()),
    builds a ledger from `question`+`documents` (app.ledger.build_ledger()),
    and runs verify_option() for every options[] entry. `draft_text`
    (second package revision; default '' for backward compatibility with
    package-1 callers) is the model's original free-form draft reply the
    extraction was itself derived from -- see _draft_supports() and the
    module docstring for why some VIOLATIONs require it. Returns:
      {'valid_extraction': bool, 'failure_kind': None|'schema',
       'validation_errors': [...], 'dropped_items': [{'path','reason'}...],
       'normalized_fields': [path...] (package 2c),
       'hard_constraints': [...annotated with has_source/status...],
       'results': [verdict dicts...], 'summary': summarize(...)}
    Never calls a model; never mutates its arguments.

    Package 2b: the whole extraction is invalid (no verifier runs at all,
    `results` empty, failure_kind 'schema') only when validate_extraction()
    reports it STRUCTURALLY invalid (not an object / options not an array)
    or when options[] was non-empty but every option had to be dropped
    (nothing left to verify). Otherwise V1-V5 run on the surviving,
    cleaned options only -- dropped items never produce a verdict --
    and `validation_errors`/`dropped_items` list what was removed."""
    documents = documents or []
    validation = validate_extraction(extraction, question, documents)
    all_dropped = validation['input_option_count'] > 0 and not validation['options']
    if not validation['structurally_valid'] or all_dropped:
        return {'valid_extraction': False, 'failure_kind': 'schema',
                'validation_errors': validation['errors'], 'dropped_items': validation['dropped_items'],
                'normalized_fields': validation['normalized_fields'],
                'hard_constraints': [], 'results': [], 'summary': summarize([])}
    ldg = ledger_mod.build_ledger([question or ''], documents)
    results = []
    for option in validation['options']:
        results += verify_option(option, ldg, validation['hard_constraints'], question, documents, draft_text)
    return {'valid_extraction': True, 'failure_kind': None,
            'validation_errors': validation['errors'], 'dropped_items': validation['dropped_items'],
            'normalized_fields': validation['normalized_fields'],
            'hard_constraints': validation['hard_constraints'],
            'results': results, 'summary': summarize(results)}


def verify_claim_followup(claim, followup, ldg, draft_text):
    """Package 7 fix (consultant item 1, hidden v3 set's dominant repair-
    failure mode "重新抽取漏掉該宣稱"): resolves ONE previously-unresolved
    claim using its targeted re-extraction follow-up (see
    reasoning.build_extraction_prompt_v6()) -- independent of whether
    this SAME round's full re-extraction also happened to capture it.
    `followup` is one entry of the model's own `claim_followups[]`
    response: {'item': {...}} (the claim re-extracted in its own
    verifier's schema shape -- a calculations[]/comparisons[]/
    quantities[] entry), {'removed_draft_quote': str} (the model reports
    the draft no longer makes this claim), or {} (not found). Returns
    'resolved' (re-verifying `item` through the SAME verify_v1/v2/v3
    function gives a PASS, or for V1 an UNKNOWN with
    arithmetic_consistent+draft_support -- the SAME resolution condition
    app/chat.py's _advice_verify_v1_arithmetic_resolved() uses),
    'withdrawn' (the CLAIM'S OWN original_draft_quote -- never whatever
    quote the model happens to supply -- is no longer draft-supported in
    the new draft), or None (not enough to resolve -- the default is
    always "stays unresolved", so R4 is never weakened by this function).
    V4 is not supported here (its claim is a whole task graph, not a
    single small item).

    Package 10 fix (review-b r2 B1): two prior loopholes closed. (2/B1b)
    'withdrawn' used to trust the MODEL's own `removed_draft_quote` value
    being found in the new draft (any ≥6-char sentence of the draft would
    do -- the model never had to reference the actual claim being
    withdrawn); it now instead checks that the CLAIM's own evidence
    `original_draft_quote` has genuinely DISAPPEARED from the new draft --
    the one fact only the draft itself can confirm. (3/B1a/B1b) 'resolved'
    used to accept ANY item the model supplied whose OWN re-verification
    happened to PASS, even one describing a completely different
    calculation -- it now also requires that item's OWN recomputed
    match_key equal the claim being resolved, so a model cannot clear
    claim i by supplying a correct, unrelated item j (this also makes a
    scrambled call<->claim order harmless: an index-mismatched item's
    match_key will not match the claim it was ostensibly meant to
    resolve, so it stays unresolved rather than being blindly trusted)."""
    if not isinstance(followup, dict):
        return None
    removed_quote = followup.get('removed_draft_quote')
    if isinstance(removed_quote, str) and removed_quote.strip():
        # Package 11 (consultant item 2) considered an additional check
        # here (the model's own removed_draft_quote must ALSO be absent
        # from the new draft), but reverted it: this project's own
        # established convention (tests/test_advice_verify_package7.py,
        # _package8.py, review_b_r3.py's positive tests) uses
        # removed_draft_quote to mean the NEW replacement text -- it is
        # SUPPOSED to be present, not absent. N3's actual exploit (a
        # trivial reword) is already closed by the separate, more
        # general claim_wrong_value_absent() gate app/chat.py applies to
        # every resolution avenue, so no change was needed here.
        original_quote = None
        for ev in claim.get('evidence') or []:
            if isinstance(ev, dict) and isinstance(ev.get('original_draft_quote'), str):
                original_quote = ev['original_draft_quote']
                break
        if not original_quote:
            return None
        return None if _draft_supports(draft_text, original_quote) else 'withdrawn'
    item = followup.get('item')
    if not isinstance(item, dict):
        return None
    verifier = claim.get('verifier')
    option_id = claim.get('option_id')
    claim_key = claim.get('match_key')
    try:
        if verifier == 'V1':
            results, _ = verify_v1_calculations({'id': option_id, 'calculations': [item]}, ldg, draft_text)
            for r in results:
                if r.get('match_key') != claim_key:
                    continue
                if r['verdict'] == 'PASS':
                    return 'resolved'
                if r['verdict'] == 'UNKNOWN' and any(
                        isinstance(ev, dict) and ev.get('arithmetic_consistent') is True and ev.get('draft_support') is True
                        for ev in r.get('evidence') or []):
                    return 'resolved'
            return None
        if verifier == 'V2':
            results = verify_v2_comparisons({'id': option_id, 'comparisons': [item]}, ldg, {}, draft_text)
            return 'resolved' if any(r['verdict'] == 'PASS' and r.get('match_key') == claim_key for r in results) else None
        if verifier == 'V3':
            results = verify_v3_time_roles({'id': option_id, 'quantities': [item]}, ldg, draft_text)
            return 'resolved' if any(r['verdict'] == 'PASS' and r.get('match_key') == claim_key for r in results) else None
    except Exception:  # noqa: BLE001 -- a malformed follow-up item must never crash the pipeline
        return None
    return None


def verify_advice_with_followups(extraction, question, documents, draft_text, pending_claims=None, claim_followups=None):
    """Package 7 fix (consultant item 1): same as verify_advice(), but
    ALSO resolves `pending_claims` (a list of previously-unresolved
    verdict records, same order `reasoning.build_extraction_prompt_v6()`
    was given) against `claim_followups` (the model's own
    `claim_followups[]` response, same order) via
    verify_claim_followup(), reusing the SAME ledger this call builds
    (never a second one). Returns (verify_result, resolutions) where
    `resolutions` maps `pending_claims` INDEX -> 'resolved'|'withdrawn',
    only for claims actually resolved via a follow-up -- a claim resolved
    by the main extraction itself is not listed here; the caller's
    existing match_key-based logic already covers that independently."""
    verify_result = verify_advice(extraction, question, documents, draft_text)
    resolutions = {}
    if pending_claims and claim_followups:
        ldg = ledger_mod.build_ledger([question or ''], documents or [])
        for i, claim in enumerate(pending_claims):
            if i >= len(claim_followups):
                continue
            outcome = verify_claim_followup(claim, claim_followups[i], ldg, draft_text)
            if outcome:
                resolutions[i] = outcome
    return verify_result, resolutions


#: Package 8 fix (consultant item 2, hidden v3's dominant remaining
#: repair-failure mode "重新抽取漏掉該宣稱"): reverse of `_CHINESE_OP_WORDS`
#: (symbol -> every word mapping to it) plus the opposite SYMBOL itself,
#: used by text_check_resolves_claim()'s V2 branch to look for the
#: OPPOSITE relation's wording directly in the repaired draft's own text.
_WORDS_BY_OP_SYMBOL = {}
for _word, _sym in _CHINESE_OP_WORDS.items():
    _WORDS_BY_OP_SYMBOL.setdefault(_sym, set()).add(_word)
_OPPOSITE_OP_SYMBOL = {'<': '>', '>': '<', '<=': '>=', '>=': '<=', '≤': '≥', '≥': '≤'}


def _clause_around_substring(text, substring):
    """Returns the delimiter-bounded clause of `text` containing the
    first literal occurrence of `substring`, or None if not found.
    Reuses `_CLAUSE_DELIM_CHARS` (already defined for V3's clause
    analysis) -- never a new delimiter set."""
    if not substring:
        return None
    idx = text.find(substring)
    if idx == -1:
        return None
    start = max((text.rfind(d, 0, idx) for d in _CLAUSE_DELIM_CHARS), default=-1) + 1
    ends = [i for i in (text.find(d, idx) for d in _CLAUSE_DELIM_CHARS) if i != -1]
    end = min(ends) if ends else len(text)
    return text[start:end]


def _text_contains_number_with_boundary(haystack, needle):
    """True iff `needle` (an already-normalized number+optional-unit
    string) occurs in `haystack` at a position where the character
    immediately before AND after the match is never a digit or decimal
    point. Package 10 fix (review-b r2 B2): plain substring containment
    let "25萬元" match inside "125萬元", and "2.5萬元" match inside
    "12.5萬元" -- a repair that merely changed the wrong number to a
    DIFFERENT wrong number could still be credited as "the correct value
    is now present" whenever the new wrong number happened to end in the
    right digits."""
    if not needle:
        return False
    start = 0
    while True:
        idx = haystack.find(needle, start)
        if idx == -1:
            return False
        before = haystack[idx - 1] if idx > 0 else ''
        after = haystack[idx + len(needle)] if idx + len(needle) < len(haystack) else ''
        if before not in '0123456789.' and after not in '0123456789.':
            return True
        start = idx + 1


def _v1_number_unit_candidates(value, unit):
    """Package 11 fix (review-b r3 N5, "過嚴"): every normalized string a
    user-facing redraft could reasonably write for `value`+`unit` --
    with the unit (the strict form) and, when `unit` ends in "元"
    (萬元/元 all do), WITHOUT the trailing "元" too ("25萬" is a
    perfectly normal way to write "25萬元" in casual Chinese). Does NOT
    attempt thousands-separator cross-SCALE equivalence (e.g. "萬元" vs
    "元") or Chinese numerals -- out of scope, per the consultant's own
    explicit list."""
    display = _format_display_number(value)
    candidates = [_normalize_for_match(f"{display}{unit or ''}")]
    if unit and unit.endswith('元') and len(unit) > 1:
        candidates.append(_normalize_for_match(f"{display}{unit[:-1]}"))
    return [c for c in candidates if c]


def _v1_text_check(claim, new_draft_text):
    wrong_value = wrong_unit = correct_value = correct_unit = original_quote = None
    for ev in claim.get('evidence') or []:
        if not isinstance(ev, dict):
            continue
        if wrong_value is None and 'claimed_value' in ev:
            wrong_value, wrong_unit = ev.get('claimed_value'), ev.get('claimed_unit')
        if correct_value is None and 'recomputed_value' in ev:
            correct_value, correct_unit = ev.get('recomputed_value'), ev.get('recomputed_unit')
        if original_quote is None and isinstance(ev.get('original_draft_quote'), str):
            original_quote = ev['original_draft_quote']
    if correct_value is None or not original_quote:
        return False, None
    # Package 11 fix (review-b r3 N5/N6, "過嚴"): thousands-separator
    # commas in the DRAFT's own text (e.g. "1,000元") must not block a
    # same-scale match -- stripped once, up front, same as
    # claim_wrong_value_absent() already does.
    norm_draft = _strip_thousands_separators(_normalize_for_match(new_draft_text))
    norm_correct_candidates = _v1_number_unit_candidates(correct_value, correct_unit)
    norm_correct = next((c for c in norm_correct_candidates if _text_contains_number_with_boundary(norm_draft, c)), None)
    if norm_correct is None:
        return False, None
    if wrong_value is not None:
        for norm_wrong in _v1_number_unit_candidates(wrong_value, wrong_unit):
            if _text_contains_number_with_boundary(norm_draft, norm_wrong):
                return False, None  # the wrong value is STILL present -- not resolved
    # "same clause as a keyword from the original quote" -- the quote
    # text immediately BEFORE the wrong number (never the number itself),
    # which a minimal "only fix the flagged number" edit (the realistic
    # 漏項 scenario this is meant to catch) leaves untouched even when the
    # rest of the sentence is rephrased.
    norm_quote = _normalize_for_match(original_quote)
    norm_wrong = _normalize_for_match(str(wrong_value)) if wrong_value is not None else ''
    keyword = norm_quote.split(norm_wrong, 1)[0] if norm_wrong and norm_wrong in norm_quote else norm_quote
    keyword = re.sub(r'\d+(\.\d+)?', '', keyword).strip()
    if len(keyword) < 3:  # too little residual context to trust as a real keyword
        return False, None
    clause = _clause_around_substring(norm_draft, norm_correct)
    if clause is None or keyword not in clause:
        return False, None
    # Package 11 fix (review-b r3 N5, "較寬鬆"): a DIFFERENT number
    # sharing the correct value's own unit, also present in the same
    # clause, makes the clause ambiguous -- e.g. "2.5萬元或12.5萬元" would
    # otherwise be credited just because "2.5萬元" is found, ignoring
    # that the clause ALSO newly introduces a different wrong number.
    if correct_unit:
        unit_norm = _normalize_for_match(correct_unit)
        other_numbers = re.findall(r'(\d+(?:\.\d+)?)' + re.escape(unit_norm), clause)
        correct_num_norm = _format_display_number(correct_value)
        if any(_format_display_number(n) != correct_num_norm for n in other_numbers):
            return False, None
    return True, original_quote


#: Package 9 fix (consultant item 3): the canonical unit label for a
#: dimension that _v2_text_check() knows how to re-render as a "correct
#: displayed value" (see app/ledger.py's _UNITS -- 天/日 both have factor
#: 1 for dimension 'time', so a canonical value IS already a day count).
#: Scoped to 'time' only -- the one dimension the consultant's own
#: example (3週 vs 18天) and the hidden v3 failure ("跨單位比較案例") both
#: involve; money/amount_wan's cross-dimension comparison is a separate,
#: more ambiguous case (which of 元/萬元/萬 to render in) left unchanged.
_V2_CANONICAL_UNIT_LABEL = {'time': '天'}


def _v2_text_check(claim, new_draft_text):
    original_quote = left_text = right_text = op = None
    dimension = left_canonical = right_canonical = None
    for ev in claim.get('evidence') or []:
        if not isinstance(ev, dict):
            continue
        if original_quote is None and isinstance(ev.get('original_draft_quote'), str):
            original_quote = ev['original_draft_quote']
            left_text, right_text, op = ev.get('left_text'), ev.get('right_text'), ev.get('op')
            dimension = ev.get('dimension')
            left_canonical, right_canonical = ev.get('left_canonical'), ev.get('right_canonical')
    if not original_quote or not left_text or not right_text:
        return False, None
    norm_draft = _normalize_for_match(new_draft_text)
    norm_quote = _normalize_for_match(original_quote)
    if norm_quote and norm_quote in norm_draft:
        return False, None  # the original (wrong) sentence is STILL there -- not resolved
    opposite_symbol = _OPPOSITE_OP_SYMBOL.get(_normalize_op(op))
    if not opposite_symbol:
        return False, None
    opposite_words = set(_WORDS_BY_OP_SYMBOL.get(opposite_symbol, set())) | {opposite_symbol}
    norm_left, norm_right = _normalize_for_match(left_text), _normalize_for_match(right_text)
    # Package 9 fix (consultant item 3, hidden v3's "status=repaired 但
    # 定稿不含正確值"): restating the two ORIGINAL literal quantities with
    # a flipped relation word is not enough to credit a cross-unit
    # comparison as resolved -- a repair can get the conclusion right by
    # pattern-matching the opposite word without ever actually computing
    # the converted value. When the dimension is one this function knows
    # how to render (currently 'time'), the canonical converted value
    # (e.g. "21天" for "3週") must ALSO literally appear in the draft.
    unit_label = _V2_CANONICAL_UNIT_LABEL.get(dimension)
    required_converted = set()
    if unit_label:
        for canon in (left_canonical, right_canonical):
            if canon is None:
                continue
            try:
                required_converted.add(_normalize_for_match(f"{_format_display_number(canon)}{unit_label}"))
            except Exception:  # noqa: BLE001 -- never let a formatting edge case crash verification
                continue
        required_converted = {v for v in required_converted if v and v not in (norm_left, norm_right)}
        if required_converted and not any(v in norm_draft for v in required_converted):
            return False, None
    # Find a clause containing BOTH original values plus an opposite-polarity word.
    idx = 0
    while True:
        idx = norm_draft.find(norm_left, idx)
        if idx == -1:
            break
        start = max((norm_draft.rfind(d, 0, idx) for d in _CLAUSE_DELIM_CHARS), default=-1) + 1
        ends = [i for i in (norm_draft.find(d, idx) for d in _CLAUSE_DELIM_CHARS) if i != -1]
        end = min(ends) if ends else len(norm_draft)
        clause = norm_draft[start:end]
        if norm_right in clause and any(w in clause for w in opposite_words):
            return True, original_quote
        idx += 1
    return False, None


def claim_wrong_value_absent(claim, new_text):
    """Package 11 fix (review-b r3 N1/N2/N3): the ORIGINAL violation's own
    claimed wrong value (`claimed_value`+`claimed_unit`, the first such
    pair found among the claim's evidence dicts -- V1 is the only
    verifier that carries one) must no longer appear in `new_text`,
    digit-boundary-matched (never a substring of a different number,
    see _text_contains_number_with_boundary()) and with thousands-
    separator commas stripped from BOTH sides first. This is a shared
    gate EVERY resolution avenue (main re-extraction PASS, a followup's
    'resolved'/'withdrawn', text_check) must pass before clearing a
    claim -- not just whether some OTHER, same-match-key record happens
    to look correct, or whether a model-supplied quote disappeared,
    while the ORIGINAL wrong sentence is still sitting right there
    untouched (N2: a new, correctly-computed but differently-named calc
    shares the original's match_key and reports PASS, while "30萬元"
    stays in the draft; N3: a one-character reword makes the exact
    original_draft_quote string disappear while "30萬元" itself survives
    unchanged). Returns True (benefit of doubt) when the claim carries
    no claimed_value at all (V2/V3/V4), or `new_text` is falsy."""
    if not isinstance(new_text, str) or not new_text:
        return True
    wrong_value = wrong_unit = None
    for ev in claim.get('evidence') or []:
        if isinstance(ev, dict) and 'claimed_value' in ev:
            wrong_value, wrong_unit = ev.get('claimed_value'), ev.get('claimed_unit')
            break
    if wrong_value is None:
        return True
    norm_wrong = _strip_thousands_separators(_normalize_for_match(f"{_format_display_number(wrong_value)}{wrong_unit or ''}"))
    if not norm_wrong:
        return True
    norm_text = _strip_thousands_separators(_normalize_for_match(new_text))
    return not _text_contains_number_with_boundary(norm_text, norm_wrong)


def text_check_resolves_claim(claim, new_draft_text):
    """Package 8 fix (consultant item 2, hidden v3 set's dominant
    remaining repair-failure mode "重新抽取漏掉該宣稱"): a deterministic,
    EXTRACTION-INDEPENDENT last resort for V1/V2 claims only -- looks
    directly at the repaired draft's own TEXT (never a model call, never
    re-extracts). V1: resolves when the originally-claimed WRONG value+
    unit no longer appears anywhere in the new draft, the tool's own
    correct value+unit DOES appear, and it appears in the same clause as
    a keyword taken from the claim's own original quote (so a correct
    number appearing in a totally unrelated sentence is never credited).
    V2: resolves when the original (wrong) comparison sentence is gone
    AND an opposite-polarity comparison word appears in the same clause
    as both original quantities. Returns (True, evidence_quote) or
    (False, None) -- False is the conservative default (R4 unweakened):
    an empty/excepted/timed-out round, or a wrong value that simply
    vanished WITHOUT the correct value/opposite relation appearing in
    the same context, never resolves. V3/V4 are not supported here (V3
    already has its own extraction-fidelity fix; V4's claim is a whole
    task graph, not a single value)."""
    if not isinstance(new_draft_text, str) or not new_draft_text:
        return False, None
    verifier = claim.get('verifier')
    if verifier == 'V1':
        return _v1_text_check(claim, new_draft_text)
    if verifier == 'V2':
        return _v2_text_check(claim, new_draft_text)
    return False, None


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
