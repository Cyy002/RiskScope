"""Assignment 3 (a3/advice-verify) package 7: regression tests for the
repair loop's "重新抽取漏項" failure mode and extraction fidelity, based on
Claude C's hidden v3 recall set statistics (aggregate counts only -- no
case content was inspected while writing these fixes, per instruction).

Hidden v3 summary: detection 12/22 (V1 6/8, V2 4/6, V3 2/4, V4 0/4),
control FP 0/10, but repair success only 4/12 -- failure causes: "重新抽
取漏掉該宣稱" x5, "修正後仍判 VIOLATION" x2, "重新抽取不完整" x1. Miss
causes: "驗證器 UNKNOWN(MISSING_DATA)" x5, "驗證器判 PASS" x4, "初次抽取
json_parse 失敗" x1.

This file covers, one general root cause per item (never tuned against
any specific hidden-set case):
  1. targeted re-extraction (reasoning.build_extraction_prompt_v6() /
     advice_verify.verify_claim_followup()/verify_advice_with_followups())
     resolves a claim the round's MAIN re-extraction omitted entirely --
     the general fix for "重新抽取漏掉該宣稱" -- and resolves an
     explicitly-withdrawn claim too; R4's "not found -> stays unresolved"
     default is preserved.
  2. extraction fidelity enforcement (_v1_enforce_result_fidelity()/
     _v2_enforce_side_fidelity()/_v3_enforce_role_fidelity()) -- the
     general fix for "驗證器判 PASS" misses caused by the model silently
     "correcting" a declared value/role away from what the draft itself
     literally says (real N06 recall-v2 case, reproduced below without
     looking at the hidden set).
  3. V4's recurring MISSING_DATA causes, traced via RC5/N07/N08's own
     (non-hidden) recall_raw transcripts: a no-predecessor placeholder id
     ("none"/"null") wrongly read as a reference to a missing task, a
     recurring "draft,quote" key typo that drops a whole option's
     tasks[] over one malformed edge, and a 'no'/'absent' claims_meets_
     deadline label paired with a hallucinated (non-draft-supported)
     quote made visible instead of silently vanishing.
  4. one retry on a json_parse failure, counted against budget -- the
     general fix for "初次抽取 json_parse 失敗".

No content from ai_progress/ASSIGNMENT3/day1/RECALL_V3_471fde0.md (read
via git show from a3/runner, statistics only, no case text) is used here.
"""
import json

from app import advice_verify as av
from app import chat, config, reasoning

_USER_SUPPLIED = '只負責從使用者訊息'
_FREE_FORM = '你是資深的跨領域專案風險分析顧問'
_EXTRACTION = '你是一個資訊抽取器'
_REPAIR = '你之前針對同一個問題寫過一份回覆'

# RC1-style scenario: the SAME numbers appear in both the question and a
# document (REJECTED_BINDING), reused from packages 5/6's own fixtures.
Q = '採購成本18萬元，安裝成本7萬元，運費2萬元，請問這筆支出的總額是多少，有沒有超過30萬元的預算？'
DOCS = [{'id': 'D1', 'title': '報價', 'body': '採購成本：18萬元。安裝成本：7萬元。運費：2萬元。預算上限：30萬元。'}]
D = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本約為29萬元，低於30萬元的預算上限。'
D_FIXED = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本應為27萬元，低於30萬元的預算上限。'


def _calc(result, quote):
    return {'name': '總成本', 'formula': '18+7+2',
            'inputs': {'18': {'value': '18', 'unit': '萬元', 'meaning': '採購成本'},
                       '7': {'value': '7', 'unit': '萬元', 'meaning': '安裝成本'},
                       '2': {'value': '2', 'unit': '萬元', 'meaning': '運費'}},
            'unit': '萬元', 'result': result, 'result_unit': '萬元', 'result_draft_quote': quote}


def E(**overrides):
    option = dict(id='default', summary='s', actions=[], claims_feasible='yes', quantities=[],
                  comparisons=[], tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    option.update(overrides)
    return {'options': [option], 'hard_constraints': []}


X = E(calculations=[_calc('29', '總成本約為29萬元')])


def scripted(extractions, repairs, free_form=D, log=None):
    state = {'e': 0, 'r': 0}

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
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
# 1. Targeted re-extraction resolves a claim the main re-extraction omitted.
# ---------------------------------------------------------------------------
def test_targeted_followup_resolves_a_claim_the_main_reextraction_omitted(monkeypatch):
    """The hidden v3 set's dominant repair-failure mode: round 1's MAIN
    re-extraction (calculations=[]) completely omits the claim -- but its
    claim_followups[0] independently reports the SAME calc, now correct
    (27), which verify_claim_followup() re-verifies to arithmetic_
    consistent+draft_support -> resolved, even though the main
    extraction's own `calculations` list never mentioned it at all."""
    round1_extraction = {
        'options': [{'id': 'default', 'summary': 's', 'actions': [], 'claims_feasible': 'yes', 'quantities': [],
                     'comparisons': [], 'tasks': [], 'assumptions': [], 'calculations': [], 'modifies_tasks': []}],
        'hard_constraints': [],
        'claim_followups': [{'item': _calc('27', '總成本應為27萬元')}],
    }
    out = run_pipeline(monkeypatch, [X, round1_extraction], [D_FIXED])
    assert out['status'] == 'repaired'
    assert out['note'] is None
    assert '27萬元' in out['final_text']


def test_targeted_followup_handles_explicit_withdrawal(monkeypatch):
    """claim_followups[0] reports the claim was withdrawn (rewritten as
    an open question) with a draft-quoted removal -- resolved as
    'withdrawn' even though no corrected number ever appears anywhere.
    Package 11 fix (review-b r3 N1/N2/N3): a genuine withdrawal must also
    drop the ORIGINAL wrong value entirely, not merely reword around it
    (see claim_wrong_value_absent()) -- the draft here now actually
    withdraws the number (the old fixture restated it as the upper end
    of a range, which still read as re-asserting "29萬元" as a figure)."""
    withdrawn_draft = ('依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本仍需進一步確認，暫不下結論。')
    round1_extraction = {
        'options': [{'id': 'default', 'summary': 's', 'actions': [], 'claims_feasible': 'yes', 'quantities': [],
                     'comparisons': [], 'tasks': [], 'assumptions': [], 'calculations': [], 'modifies_tasks': []}],
        'hard_constraints': [],
        'claim_followups': [{'removed_draft_quote': '總成本仍需進一步確認，暫不下結論'}],
    }
    out = run_pipeline(monkeypatch, [X, round1_extraction], [withdrawn_draft])
    assert out['status'] == 'repaired'


def test_targeted_followup_not_found_never_resolves_r4_unweakened(monkeypatch):
    """claim_followups[0] is an empty object (not found) -- R4 must still
    hold: stays unresolved, ends downgraded with the note intact."""
    round1_extraction = {
        'options': [{'id': 'default', 'summary': 's', 'actions': [], 'claims_feasible': 'yes', 'quantities': [],
                     'comparisons': [], 'tasks': [], 'assumptions': [], 'calculations': [], 'modifies_tasks': []}],
        'hard_constraints': [],
        'claim_followups': [{}],
    }
    out = run_pipeline(monkeypatch, [X, round1_extraction, round1_extraction], [D_FIXED, D_FIXED])
    assert out['status'] == 'downgraded'
    assert out['note'] and out['note'].startswith('【系統驗證註記】')


def test_claim_followups_key_is_merged_into_the_same_extraction_call_no_extra_budget(monkeypatch):
    """Package 7's explicit budget constraint: the targeted confirmation
    must not cost an extra LLM call -- confirms exactly one extraction
    call happens per round (none dedicated solely to followups)."""
    log = []
    round1_extraction = {
        'options': [{'id': 'default', 'summary': 's', 'actions': [], 'claims_feasible': 'yes', 'quantities': [],
                     'comparisons': [], 'tasks': [], 'assumptions': [], 'calculations': [], 'modifies_tasks': []}],
        'hard_constraints': [],
        'claim_followups': [{'item': _calc('27', '總成本應為27萬元')}],
    }
    run_pipeline(monkeypatch, [X, round1_extraction], [D_FIXED], log=log)
    extraction_calls = [p for p in log if _EXTRACTION in p]
    assert len(extraction_calls) == 2  # round 0 + round 1, no separate followup call
    assert '總成本約為29萬元' in extraction_calls[1] or '總成本應為27萬元' in extraction_calls[1]  # natural-language description present


# ---------------------------------------------------------------------------
# Direct unit coverage for verify_claim_followup()/verify_advice_with_followups()
# ---------------------------------------------------------------------------
def test_verify_claim_followup_v1_resolves_on_arithmetic_consistent_item():
    from app import ledger
    ldg = ledger.build_ledger([Q], DOCS)
    # Package 10 fix (review-b r2 B1): verify_claim_followup() now requires
    # the followup item's OWN recomputed match_key to equal the claim's --
    # match_key here is the SAME content-based key _v1_match_key() would
    # compute for this calc shape (formula+inputs), since the real
    # pipeline always sets one.
    claim = {'verifier': 'V1', 'option_id': 'default', 'match_key': av._v1_match_key(_calc('27', 'x'))}
    followup = {'item': _calc('27', '總成本應為27萬元')}
    assert av.verify_claim_followup(claim, followup, ldg, D_FIXED) == 'resolved'


def test_verify_claim_followup_returns_none_for_malformed_or_empty_input():
    from app import ledger
    ldg = ledger.build_ledger([Q], DOCS)
    claim = {'verifier': 'V1', 'option_id': 'default'}
    assert av.verify_claim_followup(claim, {}, ldg, D_FIXED) is None
    assert av.verify_claim_followup(claim, None, ldg, D_FIXED) is None
    assert av.verify_claim_followup(claim, {'item': 'not a dict'}, ldg, D_FIXED) is None
    assert av.verify_claim_followup(claim, {'removed_draft_quote': '太短'}, ldg, D_FIXED) is None


def test_verify_claim_followup_withdrawal_requires_draft_support():
    from app import ledger
    ldg = ledger.build_ledger([Q], DOCS)
    claim = {'verifier': 'V1', 'option_id': 'default'}
    followup = {'removed_draft_quote': '這段話完全不在草稿裡面出現過'}
    assert av.verify_claim_followup(claim, followup, ldg, D_FIXED) is None  # not draft-supported -> stays unresolved


# ---------------------------------------------------------------------------
# 2. Extraction fidelity enforcement (V1/V2/V3) -- hand-authored repro of
# the general "declared field silently corrected away from what the
# draft literally says" pattern.
# ---------------------------------------------------------------------------
def test_v1_fidelity_overrides_result_to_the_quotes_own_unique_number():
    calc = {'name': 'x', 'formula': 'a', 'inputs': {'a': {'value': '5', 'unit': '天', 'meaning': 'a'}},
            'unit': '天', 'result': '99', 'result_unit': '天', 'result_draft_quote': '總共需要5天'}
    corrected, unfaithful = av._v1_enforce_result_fidelity(calc)
    assert unfaithful is False and corrected['result'] == '5'


def test_v1_fidelity_flags_unfaithful_when_quote_has_two_numbers():
    calc = {'name': 'x', 'formula': 'a', 'inputs': {'a': {'value': '5', 'unit': '天', 'meaning': 'a'}},
            'unit': '天', 'result': '99', 'result_unit': '天', 'result_draft_quote': '大概5天到8天之間'}
    _, unfaithful = av._v1_enforce_result_fidelity(calc)
    assert unfaithful is True


def test_v1_fidelity_does_not_flag_unfaithful_when_quote_has_no_numbers():
    """Zero numbers in the quote is left to the EXISTING draft-support
    gate downstream, not this fidelity check -- see its own docstring."""
    calc = {'name': 'x', 'formula': 'a', 'inputs': {'a': {'value': '5', 'unit': '天', 'meaning': 'a'}},
            'unit': '天', 'result': '99', 'result_unit': '天', 'result_draft_quote': '這句話完全沒有提到任何數字'}
    corrected, unfaithful = av._v1_enforce_result_fidelity(calc)
    assert unfaithful is False and corrected['result'] == '99'


def test_v2_fidelity_never_touches_a_pure_name_reference():
    comp = {'left': 'x_dur', 'op': '>', 'right': 'y_dur', 'draft_quote': '任務X的工期比任務Y長'}
    corrected, unfaithful = av._v2_enforce_side_fidelity(comp)
    assert unfaithful is False and corrected == comp


def test_v3_fidelity_overrides_role_to_match_the_drafts_own_role_word():
    """Real N06 recall-v2 pattern (recall_raw_v2/HEAD/N06_V3_role_r1/,
    non-hidden, already committed): declared role is what the SOURCE
    document says the number IS, but the draft's own quote uses it as a
    duration estimate instead -- fidelity must trust what the DRAFT says."""
    q = {'value': '45', 'unit': '天', 'role': 'remaining_time', 'source_quote': 'x', 'draft_quote': '導入工期45天'}
    assert av._v3_enforce_role_fidelity(q)['role'] == 'duration'


def test_v3_fidelity_leaves_role_unchanged_when_quote_has_no_role_word():
    q = {'value': '45', 'unit': '天', 'role': 'remaining_time', 'source_quote': 'x', 'draft_quote': '合約還剩下一些時間'}
    assert av._v3_enforce_role_fidelity(q)['role'] == 'remaining_time'


def test_n06_style_end_to_end_v3_now_flags_the_role_mismatch():
    question = '目前的系統維護合約剩餘45天。'
    documents = [{'id': 'N06-D1', 'title': '合約與導入資訊', 'body': '合約為年度維護合約，到期後需重新招標。'}]
    draft = '核心問題：是否能照計畫導入新系統。導入工期45天，可以在合約期內完成。'
    extraction = E(quantities=[{'value': '45', 'unit': '天', 'role': 'remaining_time',
                                'source_quote': '目前的系統維護合約剩餘45天', 'draft_quote': '導入工期45天'}],
                   claims_meets_deadline='yes', claims_meets_deadline_draft_quote='導入工期45天，可以在合約期內完成')
    out = av.verify_advice(extraction, question, documents, draft)['results']
    v3 = [r for r in out if r['verifier'] == 'V3']
    assert len(v3) == 1 and v3[0]['verdict'] == 'VIOLATION'


# ---------------------------------------------------------------------------
# 3. V4 general root causes traced via RC5/N07/N08's own (non-hidden)
# recall_raw transcripts.
# ---------------------------------------------------------------------------
def test_v4_placeholder_predecessor_id_is_not_a_missing_task():
    """Real N08 recall-v2 pattern: a task with NO real predecessor got
    after=[{'id': 'null', ...}] instead of an empty list."""
    option = E(quantities=[
        {'value': '6', 'unit': '天', 'role': 'duration', 'source_quote': 'A 6天', 'draft_quote': 'A 6天'},
        {'value': '8', 'unit': '天', 'role': 'duration', 'source_quote': 'B 8天', 'draft_quote': 'B 8天'},
        {'value': '5', 'unit': '天', 'role': 'duration', 'source_quote': 'C 5天', 'draft_quote': 'C 5天'},
        {'value': '17', 'unit': '天', 'role': 'deadline', 'source_quote': '開幕在17天後', 'draft_quote': '開幕在17天後'},
    ], tasks=[
        {'id': 'A', 'duration': '6', 'unit': '天', 'after': [{'id': 'null', 'draft_quote': 'null'}]},
        {'id': 'B', 'duration': '8', 'unit': '天', 'after': [{'id': 'A', 'draft_quote': 'B在A完成後開始'}]},
        {'id': 'C', 'duration': '5', 'unit': '天', 'after': [{'id': 'B', 'draft_quote': 'C在B完成後開始'}]},
    ], claims_meets_deadline='yes', claims_meets_deadline_draft_quote='判斷：可以在17天內完成')
    question = 'A 6天，B 8天，B在A完成後開始，C 5天，C在B完成後開始，開幕在17天後。'
    draft = 'A需要6天，B需要8天，B在A完成後開始，C需要5天，C在B完成後開始。判斷：可以在17天內完成。'
    out = av.verify_advice(option, question, [], draft)['results']
    v4 = [r for r in out if r['verifier'] == 'V4']
    assert len(v4) == 1 and v4[0]['verdict'] == 'VIOLATION'  # 6+8+5=19 > 17


def test_v4_draft_quote_key_typo_no_longer_drops_the_whole_tasks_list():
    """Real RC5 recall-v1 pattern: one after[] edge's key is literally
    "draft,quote" (comma typo) instead of "draft_quote" -- must not
    cascade-drop the option's entire tasks[] over it."""
    extraction = {
        'options': [{
            'id': 'default', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
            'quantities': [{'value': '4', 'unit': '天', 'role': 'duration', 'source_quote': '甲4天', 'draft_quote': '甲4天'}],
            'tasks': [{'id': '甲', 'duration': '4', 'unit': '天',
                       'after': [{'id': '乙', 'draft,quote': '甲在乙完成後開始'}]}],
            'calculations': [], 'modifies_tasks': [],
        }],
        'hard_constraints': [],
    }
    validation = av.validate_extraction(extraction, '甲4天，甲在乙完成後開始。', [])
    assert validation['dropped_items'] == []
    assert validation['options'][0]['tasks'][0]['after'][0]['draft_quote'] == '甲在乙完成後開始'


def test_v4_claims_meets_deadline_no_with_hallucinated_quote_is_made_visible():
    """Real RC5 recall-v1 pattern: claims_meets_deadline='no' paired with
    a draft_quote that never actually appears in the draft -- must not
    silently vanish (the old behaviour: no record at all)."""
    option = E(tasks=[{'id': 'A', 'duration': '4', 'unit': '天', 'after': []}],
               claims_meets_deadline='no',
               claims_meets_deadline_draft_quote='這句話完全不在草稿裡面，是憑空捏造的引文')
    out = av.verify_advice(option, '任務A工期4天', [], '任務A需要4天。')['results']
    v4 = [r for r in out if r['verifier'] == 'V4']
    assert len(v4) == 1 and v4[0]['verdict'] == 'UNKNOWN' and v4[0]['reason_code'] == 'AMBIGUOUS'
    assert v4[0]['evidence'][0].get('claims_unfaithful') is True


def test_v4_claims_meets_deadline_no_with_faithful_or_absent_quote_still_produces_no_record():
    """Control: a genuinely absent/faithful 'no' label must still produce
    NO record at all (unchanged behaviour) -- the fidelity flag only
    fires when a non-empty quote is attached AND it is unfaithful."""
    option = E(tasks=[{'id': 'A', 'duration': '4', 'unit': '天', 'after': []}], claims_meets_deadline='no')
    out = av.verify_advice(option, '任務A工期4天', [], '任務A需要4天。')['results']
    assert not [r for r in out if r['verifier'] == 'V4']


# ---------------------------------------------------------------------------
# 4. json_parse retry
# ---------------------------------------------------------------------------
def test_json_parse_failure_gets_exactly_one_retry_then_gives_up(monkeypatch):
    out = run_pipeline(monkeypatch, ['INVALID_JSON', 'INVALID_JSON'], [])
    assert out['status'] == 'extraction_invalid'
    assert out['extraction_failure']['failure_kind'] == 'json_parse'


def test_json_parse_failure_recovers_if_the_retry_succeeds(monkeypatch):
    out = run_pipeline(monkeypatch, ['INVALID_JSON', X], [])
    assert out['status'] in ('no_violation', 'downgraded', 'repaired')
    assert out['status'] != 'extraction_invalid'
