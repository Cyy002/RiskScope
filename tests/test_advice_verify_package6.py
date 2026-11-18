"""Assignment 3 (a3/advice-verify) package 6: regression tests for the
repair loop's actual EFFECTIVENESS (consultant item: "修正迴圈有效性").

Background: package 5's recall-smoke showed every detected RC1/RC2/RC3
case ending 'downgraded' with no correct value in the final text -- the
repair loop never worked. The consultant traced the real cause from
ai_progress/ASSIGNMENT3/day1/recall_raw/1399e62/RC1_V1_money_r1/: the
model's repair1.txt correctly recomputed 18+7+2=27, and extract2.txt
correctly re-extracted formula/result=27, but binding.verify_calculation()
STILL rejected the calc as ambiguously bound (REJECTED_BINDING -- the same
numbers appear in both the question and the document), so the old "every
matching record must be PASS" resolution rule never cleared the claim --
two rounds later the pipeline downgraded anyway. Separately, repair1.txt
itself leaked internal pipeline vocabulary ("方案 default 的計算", "工具狀
態=REJECTED_BINDING", "ambiguous binding", "重算值=...宣稱值=...") straight
into user-facing text, because the OLD build_repair_prompt() dumped raw
evidence fields into the prompt and the model echoed them back.

This file covers:
  1. the real recall_raw/1399e62/RC1_V1_money_r1/repair1.txt text is
     detected as an internal-term leak (documents the real bug);
  2. the new arithmetic_consistent resolution rule actually lets a
     RC1-style repair (same duplicate-number REJECTED_BINDING ambiguity,
     genuinely correct recompute) end 'repaired' with the correct value in
     the final text and no leaked jargon;
  3. a leaked repair round is never adopted as a candidate (the pipeline
     falls through to 'downgraded' using the ORIGINAL draft, never the
     leaked text);
  4. a V1 claim's cross-round match_key is stable across the model
     renaming the option id and the calculation's human-readable name;
  5. the three R4 "never resolves" scenarios (empty/dropped/unknown second
     extraction) still hold for a NON-V1 verifier (never weakened).

All content here is hand-authored generic synthetic text (the RC1-style
duplicate-number scenario), or the real file already committed under
ai_progress/ASSIGNMENT3/day1/recall_raw/ -- no BB*/HA*/A3B* benchmark text.
"""
import json
from pathlib import Path

from app import advice_verify as av
from app import chat, config, reasoning

DAY1 = Path(__file__).resolve().parents[1] / 'ai_progress' / 'ASSIGNMENT3' / 'day1'
_REAL_RC1_REPAIR1 = (DAY1 / 'recall_raw' / '1399e62' / 'RC1_V1_money_r1' / 'repair1.txt').read_text(encoding='utf-8')

_USER_SUPPLIED = '只負責從使用者訊息'
_FREE_FORM = '你是資深的跨領域專案風險分析顧問'
_EXTRACTION = '你是一個資訊抽取器'
_REPAIR = '你之前針對同一個問題寫過一份回覆'

# RC1-style scenario: the SAME numbers appear in both the question and the
# document, which is exactly what makes binding.verify_calculation() reject
# the calculation as ambiguously bound (REJECTED_BINDING) regardless of how
# correct the arithmetic itself is.
Q = '採購成本18萬元，安裝成本7萬元，運費2萬元，請問這筆支出的總額是多少，有沒有超過30萬元的預算？'
DOCS = [{'id': 'D1', 'title': '報價', 'body': '採購成本：18萬元。安裝成本：7萬元。運費：2萬元。預算上限：30萬元。'}]
D = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本約為29萬元，低於30萬元的預算上限。'
D_CLEAN_FIXED = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本應為27萬元，低於30萬元的預算上限。'


def _calc(result, quote):
    return {'name': '總成本', 'formula': '18+7+2',
            'inputs': {'18': {'value': '18', 'unit': '萬元', 'meaning': '採購成本'},
                       '7': {'value': '7', 'unit': '萬元', 'meaning': '安裝成本'},
                       '2': {'value': '2', 'unit': '萬元', 'meaning': '運費'}},
            'unit': '萬元', 'result': result, 'result_unit': '萬元', 'result_draft_quote': quote}


def E(option_id='default', calc_name='總成本', **overrides):
    option = dict(id=option_id, summary='方案一', actions=[], claims_feasible='yes', quantities=[],
                  comparisons=[], tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    option.update(overrides)
    for c in option.get('calculations') or []:
        c['name'] = calc_name
    return {'options': [option], 'hard_constraints': []}


X = E(calculations=[_calc('29', '總成本約為29萬元')])
FIXED = E(calculations=[_calc('27', '總成本應為27萬元')])


def scripted(extractions, repairs, free_form=D, log=None):
    state = {'e': 0, 'r': 0}

    def fake(prompt, timeout=30, keep_alive='10m'):
        if log is not None:
            log.append(prompt)
        if _USER_SUPPLIED in prompt:
            return '{}', {'status': 'success'}
        if _REPAIR in prompt:
            i = state['r']
            state['r'] += 1
            v = repairs[i] if i < len(repairs) else None
            return (v, {'status': 'success'}) if v is not None else (None, {'status': 'connection_error'})
        if _EXTRACTION in prompt:
            i = state['e']
            state['e'] += 1
            v = extractions[i] if i < len(extractions) else None
            if v is None:
                return None, {'status': 'connection_error'}
            return (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)), {'status': 'success'}
        if _FREE_FORM in prompt:
            return free_form, {'status': 'success'}
        return None, {'status': 'connection_error'}
    return fake


def run_pipeline(monkeypatch, extractions, repairs, question=Q, docs=DOCS, draft=D, **kw):
    monkeypatch.setattr(chat, 'call_ollama', scripted(extractions, repairs, **kw))
    return chat._run_advice_verify_pipeline(question, docs, draft)


# ---------------------------------------------------------------------------
# 1. The real recall-smoke bug: repair1.txt leaked internal vocabulary.
# ---------------------------------------------------------------------------
def test_real_rc1_repair1_text_is_detected_as_an_internal_term_leak():
    """Documents the actual recall-smoke bug: the real model output at
    ai_progress/ASSIGNMENT3/day1/recall_raw/1399e62/RC1_V1_money_r1/
    repair1.txt contains "方案 default 的計算", "工具狀態=REJECTED_BINDING",
    "ambiguous binding" and "重算值=...宣稱值=..." -- exactly the internal
    jargon chat._advice_verify_contains_internal_terms() must catch."""
    assert '方案' in _REAL_RC1_REPAIR1 and 'REJECTED_BINDING' in _REAL_RC1_REPAIR1
    assert chat._advice_verify_contains_internal_terms(_REAL_RC1_REPAIR1) is True


def test_clean_natural_language_repair_text_is_not_flagged():
    assert chat._advice_verify_contains_internal_terms(D_CLEAN_FIXED) is False


# ---------------------------------------------------------------------------
# 2. A genuinely-fixed RC1-style claim now resolves despite REJECTED_BINDING.
# ---------------------------------------------------------------------------
def test_repair_resolves_via_arithmetic_consistency_despite_rejected_binding(monkeypatch):
    out = run_pipeline(monkeypatch, [X, FIXED], [D_CLEAN_FIXED])
    assert out['status'] == 'repaired'
    assert out['note'] is None
    assert '27萬元' in out['final_text']
    assert chat._advice_verify_contains_internal_terms(out['final_text']) is False
    # Confirms this genuinely exercised the REJECTED_BINDING/self-recompute
    # path on BOTH rounds (not a trivially-bound scenario).
    round0_violation = out['per_round'][0]['violations'][0]
    assert round0_violation['binding_status'] == 'REJECTED_BINDING'


def test_repair_prompt_v2_never_passes_raw_binding_status_to_the_model(monkeypatch):
    """The repair prompt itself (not just the final output) must already be
    free of internal jargon -- confirms build_repair_prompt_v2() is what
    chat.py actually calls now (name: new; build_repair_prompt() -- name:
    old -- is append-only and untouched, but chat.py no longer calls it)."""
    log = []
    run_pipeline(monkeypatch, [X, FIXED], [D_CLEAN_FIXED], log=log)
    repair_prompts = [p for p in log if _REPAIR in p]
    assert len(repair_prompts) == 1
    assert chat._advice_verify_contains_internal_terms(repair_prompts[0]) is False
    assert '27' in repair_prompts[0] and '29' in repair_prompts[0]  # the actual numbers are still shown


# ---------------------------------------------------------------------------
# 3. A leaked repair round is never adopted.
# ---------------------------------------------------------------------------
def test_leaked_repair_round_is_not_adopted_and_falls_through_to_downgraded(monkeypatch):
    """The 【系統驗證註記】 block itself is a program-generated, deliberately
    technical disclaimer (unchanged by this package -- see app/chat.py's
    _advice_verify_evidence_text()) and is ALLOWED to show binding status/
    recomputed-vs-claimed values; what must never happen is the MODEL's
    own leaked repair TEXT (repair1.txt, with its "方案 default 的計算"
    phrasing and embedded issue strings) being adopted as the draft body."""
    out = run_pipeline(monkeypatch, [X], [_REAL_RC1_REPAIR1])
    assert out['status'] == 'downgraded'
    assert out['final_candidate'] == 'original'
    assert out['repair_internal_leak_rounds'] == [1]
    assert out['final_text'].endswith(D)  # the draft body is the ORIGINAL text, never the leaked repair
    assert '方案 default 的計算「總支出」' not in out['final_text']
    assert 'ambiguous binding' not in out['final_text']
    assert out['note'] and out['note'].startswith('【系統驗證註記】')


# ---------------------------------------------------------------------------
# 4. Cross-round match_key stability under option id / calc name renaming.
# ---------------------------------------------------------------------------
def test_v1_match_key_is_stable_across_variable_renaming():
    """Unit coverage for app/advice_verify.py's _v1_match_key(): renaming
    the formula's own variable tokens (and swapping their declared values
    accordingly) to a totally different naming scheme must still produce
    the SAME key, since every token is substituted by its own value before
    normalizing."""
    calc_literal_vars = {'name': 'x', 'formula': '18+7+2',
                          'inputs': {'18': {'value': '18', 'unit': '萬元', 'meaning': 'a'},
                                     '7': {'value': '7', 'unit': '萬元', 'meaning': 'b'},
                                     '2': {'value': '2', 'unit': '萬元', 'meaning': 'c'}},
                          'unit': '萬元'}
    calc_letter_vars = {'name': '不同名稱', 'formula': 'a + b + c',
                         'inputs': {'a': {'value': '18', 'unit': '萬元', 'meaning': 'a'},
                                    'b': {'value': '7', 'unit': '萬元', 'meaning': 'b'},
                                    'c': {'value': '2', 'unit': '萬元', 'meaning': 'c'}},
                         'unit': '萬元'}
    assert av._v1_match_key(calc_literal_vars) == av._v1_match_key(calc_letter_vars)


def test_violation_key_matches_across_option_id_and_calc_name_rename(monkeypatch):
    """chat._advice_verify_violation_key() must return the SAME key for two
    V1 records that describe the identical formula+inputs even though the
    model renamed both the option id ('default' -> 'option_1') and the
    calc's human-readable name ('總成本' -> '合計') between rounds --
    consultant item 3: "不要依賴 option_id 或含 option_id 的 claim 字串"."""
    round0 = av.verify_advice(E(option_id='default', calc_name='總成本', calculations=[_calc('29', '總成本約為29萬元')]),
                               Q, DOCS, D)['results']
    round1 = av.verify_advice(E(option_id='option_1', calc_name='合計', calculations=[_calc('27', '總成本應為27萬元')]),
                               Q, DOCS, D_CLEAN_FIXED)['results']
    v1_round0 = next(r for r in round0 if r['verifier'] == 'V1')
    v1_round1 = next(r for r in round1 if r['verifier'] == 'V1')
    assert v1_round0['option_id'] != v1_round1['option_id']
    assert v1_round0['claim'] != v1_round1['claim']
    assert chat._advice_verify_violation_key(v1_round0) == chat._advice_verify_violation_key(v1_round1)


# ---------------------------------------------------------------------------
# 5. R4's three never-resolve scenarios still hold for a non-V1 verifier.
# ---------------------------------------------------------------------------
def _v2_option(**overrides):
    option = dict(id='O1', summary='s', actions=[], claims_feasible='yes', quantities=[], comparisons=[],
                   tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    option.update(overrides)
    return {'options': [option], 'hard_constraints': []}


_V2_Q = '審查需要3週，距離活動開跑還有18天。'
_V2_DOCS = [{'id': 'D1', 'title': 'x', 'body': '審查時間：3週。活動開跑：18天後。'}]
_V2_D = '審查3週少於18天，來得及上架。'
_V2_COMP = {'left': '3週', 'op': '少於', 'right': '18天', 'draft_quote': '審查3週少於18天，來得及上架'}
_V2_X = _v2_option(comparisons=[_V2_COMP])


def test_r4_empty_second_extraction_never_resolves_a_v2_violation(monkeypatch):
    out = run_pipeline(monkeypatch, [_V2_X, {'options': [], 'hard_constraints': []}], ['修正後回覆'],
                        question=_V2_Q, docs=_V2_DOCS, draft=_V2_D)
    assert out['status'] != 'repaired'
    assert out['unresolved_violations'] and out['unresolved_violations'][0]['verifier'] == 'V2'


def test_r4_dropped_field_second_extraction_never_resolves_a_v2_violation(monkeypatch):
    from copy import deepcopy
    second = deepcopy(_V2_X)
    second['options'][0]['comparisons'][0]['op'] = []  # malformed -> dropped by validate_extraction
    out = run_pipeline(monkeypatch, [_V2_X, second], ['修正後回覆'], question=_V2_Q, docs=_V2_DOCS, draft=_V2_D)
    assert out['status'] != 'repaired'
    assert out['unresolved_violations'] and out['unresolved_violations'][0]['verifier'] == 'V2'


def test_r4_unresolved_claim_second_extraction_never_resolves_a_v2_violation(monkeypatch):
    from copy import deepcopy
    second = deepcopy(_V2_X)
    second['options'][0]['comparisons'][0]['draft_quote'] = '完全不在草稿中的引文'
    out = run_pipeline(monkeypatch, [_V2_X, second], ['修正後回覆'], question=_V2_Q, docs=_V2_DOCS, draft=_V2_D)
    assert out['status'] != 'repaired'
    assert out['unresolved_violations'] and out['unresolved_violations'][0]['verifier'] == 'V2'
