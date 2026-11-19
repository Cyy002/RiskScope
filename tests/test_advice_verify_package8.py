"""Assignment 3 (a3/advice-verify) package 8: regression tests for the
remaining repair-success gap and user-facing readability, based on
Claude C's hidden v3 recall set statistics for package 7 (aggregate
counts and failure-category labels only, from a3/runner's
RECALL_V3_528838d.md -- no case content read or guessed at).

Hidden v3 (528838d) summary: detection 16/22 (up from 12/22), control FP
0/10, suspicious detections 0/16, internal-term leaks 0/32 -- but repair
success still only 4/16. Failure causes: model-side HTTP 500 on a
repair-round re-extraction x5 (all on V1), "重新抽取漏掉該宣稱" x5,
status=repaired but final text lacks the correct value x1. Miss causes:
MISSING_DATA x3, draft-quote gate x2, AMBIGUOUS x1.

This file covers, one general root cause per item:
  1. HTTP 500: llm_client.call_ollama() now reports `http_status` as its
     own field, accepts an optional `options` dict (num_ctx), and
     app/chat.py's do_call() backs off and retries ONCE on any 5xx,
     counted against both the call and time budget.
  2. "重新抽取漏掉該宣稱" (still the dominant remaining cause): a new,
     deterministic, extraction-independent LAST resort for V1/V2 --
     advice_verify.text_check_resolves_claim() -- looks directly at the
     repaired draft's own text for the wrong value having disappeared
     and the correct value (or, for V2, an opposite-polarity relation)
     appearing in the same context as the original claim's own quote.
     R4 is never weakened: the default is always "stays unresolved".
  3. "status=repaired but final text lacks the correct value": traced to
     repaired_withdrawn (a legitimate explicit withdrawal) being
     indistinguishable from repaired_corrected in diagnostics --
     app/chat.py now reports `repair_kind`.
  4. User-facing readability: 【系統驗證註記】 is now rendered in plain
     Chinese (reusing each record's own human_summary, already free of
     jargon since package 6) -- REJECTED_BINDING/VIOLATION/binding/
     verifier codes/option ids are never shown there anymore; they
     remain available only in result_json's diagnostic fields.

No content from ai_progress/ASSIGNMENT3/day1/RECALL_V3_528838d.md (read
via git show from a3/runner, statistics only, no case text) is used here.
"""
import json

from app import advice_verify as av
from app import chat, config, reasoning

_USER_SUPPLIED = '只負責從使用者訊息'
_FREE_FORM = '你是資深的跨領域專案風險分析顧問'
_EXTRACTION = '你是一個資訊抽取器'
_REPAIR = '你之前針對同一個問題寫過一份回覆'

Q = '採購成本18萬元，安裝成本7萬元，運費2萬元，請問這筆支出的總額是多少，有沒有超過30萬元的預算？'
DOCS = [{'id': 'D1', 'title': '報價', 'body': '採購成本：18萬元。安裝成本：7萬元。運費：2萬元。預算上限：30萬元。'}]
D = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本約為29萬元，低於30萬元的預算上限。'
D_FIXED = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本約為27萬元，低於30萬元的預算上限。'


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
# A "漏項" round: the main re-extraction omits the calc entirely (empty
# calculations[]), AND has no claim_followups either -- simulating the
# model simply not mentioning it at all, so only the new text-only check
# (item 2) can resolve it.
ROUND1_NO_MATCH = {'options': [{'id': 'default', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
                                'quantities': [], 'comparisons': [], 'tasks': [], 'assumptions': [],
                                'calculations': [], 'modifies_tasks': []}], 'hard_constraints': []}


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
            if v == 'HTTP_500':
                return None, {'status': 'http_error', 'detail': 'HTTP 500', 'http_status': 500}
            return (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)), {'status': 'success'}
        if _FREE_FORM in prompt:
            return free_form, {'status': 'success'}
        return None, {'status': 'connection_error'}
    return fake


def run_pipeline(monkeypatch, extractions, repairs, question=Q, docs=DOCS, draft=D, **kw):
    monkeypatch.setattr(chat, 'call_ollama', scripted(extractions, repairs, **kw))
    return chat._run_advice_verify_pipeline(question, docs, draft)


# ---------------------------------------------------------------------------
# 1. HTTP 500 backoff retry + diagnostics.
# ---------------------------------------------------------------------------
def test_http_5xx_gets_one_backoff_retry_then_succeeds(monkeypatch):
    monkeypatch.setattr(config, 'ADVICE_HTTP_5XX_RETRY_BACKOFF_SECONDS', 0.01)  # don't actually wait in tests
    out = run_pipeline(monkeypatch, [X, 'HTTP_500', X], [D_FIXED])
    assert out['http_5xx_retries'] == 1
    assert out['status'] in ('repaired', 'downgraded')  # the retry succeeded, round completed either way


def test_http_5xx_retry_is_counted_against_the_call_budget(monkeypatch):
    monkeypatch.setattr(config, 'ADVICE_HTTP_5XX_RETRY_BACKOFF_SECONDS', 0.01)
    log = []
    run_pipeline(monkeypatch, [X, 'HTTP_500', X], [D_FIXED], log=log)
    extraction_calls = [p for p in log if _EXTRACTION in p]
    assert len(extraction_calls) == 3  # round0 + round1's original attempt + round1's retry


def test_http_5xx_without_remaining_budget_does_not_retry(monkeypatch):
    monkeypatch.setattr(config, 'ADVICE_MAX_LLM_CALLS', 2)  # round0 extract + round1 repair exhausts it
    out = run_pipeline(monkeypatch, [X, 'HTTP_500'], [D_FIXED])
    assert out['http_5xx_retries'] == 0
    assert out['status'] == 'budget_exceeded'


def test_non_5xx_http_error_is_not_retried(monkeypatch):
    """A 4xx (client error) must never trigger the 5xx backoff path."""
    monkeypatch.setattr(config, 'ADVICE_HTTP_5XX_RETRY_BACKOFF_SECONDS', 0.01)

    def fake_404(prompt, timeout=30, keep_alive='10m', options=None):
        if _EXTRACTION in prompt:
            return None, {'status': 'http_error', 'detail': 'HTTP 404', 'http_status': 404}
        return scripted([X], [D_FIXED])(prompt, timeout, keep_alive, options)

    monkeypatch.setattr(chat, 'call_ollama', fake_404)
    out = chat._run_advice_verify_pipeline(Q, DOCS, D)
    assert out['http_5xx_retries'] == 0
    assert out['status'] == 'extraction_invalid'


def test_num_ctx_is_passed_for_every_advice_verify_call(monkeypatch):
    # Package 9 fix (consultant item 1, day1/NUM_CTX_STUDY.md): the
    # empirical study found no detection benefit from a fixed num_ctx and
    # a real latency cost (forcing Ollama to reload the model on every
    # draft<->pipeline boundary) -- config.ADVICE_OLLAMA_NUM_CTX is now
    # None by default, meaning every advice-verify call sends no
    # `options` at all (same request shape as the draft call). This test
    # still confirms the mechanism itself: whatever the config value is
    # (falsy or truthy), every advice-verify call -- never just some --
    # gets the SAME options shape, and a truthy override is honored (see
    # tests/test_advice_verify_package9.py for the None-specific checks).
    monkeypatch.setattr(config, 'ADVICE_OLLAMA_NUM_CTX', 8192)
    seen = []

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        seen.append(options)
        return scripted([X], [D_FIXED])(prompt, timeout, keep_alive, options)

    monkeypatch.setattr(chat, 'call_ollama', fake)
    chat._run_advice_verify_pipeline(Q, DOCS, D)
    assert seen and all(o == {'num_ctx': 8192} for o in seen)


# ---------------------------------------------------------------------------
# 2. Text-only check resolves a claim the main re-extraction completely omits.
# ---------------------------------------------------------------------------
def test_text_check_resolves_a_v1_claim_the_main_reextraction_fully_omits(monkeypatch):
    """ROUND1_NO_MATCH has no claim_followups either -- only the new
    text-only check (never a model call, never re-extraction) can
    resolve this; the repaired draft keeps the SAME sentence structure
    ("總成本約為X萬元"), just with the number corrected."""
    out = run_pipeline(monkeypatch, [X, ROUND1_NO_MATCH], [D_FIXED])
    assert out['status'] == 'repaired'
    assert out['resolved_by_text_check'] and out['resolved_by_text_check'][0]['verifier'] == 'V1'
    assert '27萬元' in out['final_text']


def test_text_check_does_not_resolve_when_wrong_value_still_present(monkeypatch):
    repaired_still_wrong = '依據計算，總成本約為27萬元（原估29萬元仍待確認），低於30萬元的預算上限。'
    out = run_pipeline(monkeypatch, [X, ROUND1_NO_MATCH], [repaired_still_wrong])
    assert out['status'] == 'downgraded'
    assert out['resolved_by_text_check'] == []


def test_text_check_does_not_resolve_when_correct_value_absent_r4_unweakened(monkeypatch):
    repaired_vague = '依據計算，總成本需要進一步確認，暫不下結論。'
    out = run_pipeline(monkeypatch, [X, ROUND1_NO_MATCH], [repaired_vague])
    assert out['status'] == 'downgraded'
    assert out['resolved_by_text_check'] == []
    assert out['note'] and out['note'].startswith('【系統驗證註記】')


def test_v1_text_check_direct_unit_coverage():
    claim = {'verifier': 'V1', 'evidence': [{'claimed_value': '29', 'claimed_unit': '萬元',
                                              'recomputed_value': '27', 'recomputed_unit': '萬元',
                                              'original_draft_quote': '總成本約為29萬元'}]}
    assert av.text_check_resolves_claim(claim, '總成本約為27萬元，低於預算。') == (True, '總成本約為29萬元')
    assert av.text_check_resolves_claim(claim, '總成本約為27萬元（原估29萬元）。')[0] is False
    assert av.text_check_resolves_claim(claim, '需要進一步確認。')[0] is False
    assert av.text_check_resolves_claim(claim, '')[0] is False


def test_v2_text_check_direct_unit_coverage():
    claim = {'verifier': 'V2', 'evidence': [{'original_draft_quote': '3週少於18天，因此來得及',
                                              'left_text': '3週', 'right_text': '18天', 'op': '少於'}]}
    assert av.text_check_resolves_claim(claim, '3週多於18天，因此來不及。') == (True, '3週少於18天，因此來得及')
    assert av.text_check_resolves_claim(claim, '3週少於18天，因此來得及。')[0] is False  # original sentence still there
    assert av.text_check_resolves_claim(claim, '需要重新確認時程，暫不下結論。')[0] is False


def test_text_check_not_supported_for_v3_v4():
    assert av.text_check_resolves_claim({'verifier': 'V3', 'evidence': []}, '任何文字')[0] is False
    assert av.text_check_resolves_claim({'verifier': 'V4', 'evidence': []}, '任何文字')[0] is False


# ---------------------------------------------------------------------------
# 3. repaired_corrected vs repaired_withdrawn diagnostics.
# ---------------------------------------------------------------------------
def test_repair_kind_is_text_check_for_a_text_heuristic_fix(monkeypatch):
    # Package 10 fix (review-b r2 B2): ROUND1_NO_MATCH omits the claim
    # entirely, so ONLY the text-only heuristic (never a verifier
    # re-confirmation) can resolve it -- repair_kind must say so, not be
    # folded into 'repaired_corrected'.
    out = run_pipeline(monkeypatch, [X, ROUND1_NO_MATCH], [D_FIXED])
    assert out['status'] == 'repaired'
    assert out['repair_kind'] == 'repaired_text_check'


def test_repair_kind_is_corrected_for_a_verifier_reconfirmed_fix(monkeypatch):
    out = run_pipeline(monkeypatch, [X, E(calculations=[_calc('27', '總成本約為27萬元')])], [D_FIXED])
    assert out['status'] == 'repaired'
    assert out['repair_kind'] == 'repaired_corrected'


def test_repair_kind_is_withdrawn_for_an_explicit_removal(monkeypatch):
    round1 = {'options': [{'id': 'default', 'summary': 's', 'actions': [], 'claims_feasible': 'yes',
                           'quantities': [], 'comparisons': [], 'tasks': [], 'assumptions': [],
                           'calculations': [], 'modifies_tasks': []}], 'hard_constraints': [],
              'claim_followups': [{'removed_draft_quote': '總成本範圍仍待確認，暫不下結論'}]}
    withdrawn_draft = '依據計算，總成本範圍仍待確認，暫不下結論。'
    out = run_pipeline(monkeypatch, [X, round1], [withdrawn_draft])
    assert out['status'] == 'repaired'
    assert out['repair_kind'] == 'repaired_withdrawn'


def test_no_violation_and_downgraded_never_set_repair_kind(monkeypatch):
    out_nv = run_pipeline(monkeypatch, [E()], [])
    assert out_nv['status'] == 'no_violation' and out_nv.get('repair_kind') is None
    out_dg = run_pipeline(monkeypatch, [X, ROUND1_NO_MATCH], [D])  # repaired draft still wrong
    assert out_dg['status'] == 'downgraded' and out_dg.get('repair_kind') is None


# ---------------------------------------------------------------------------
# 4. User-readable 【系統驗證註記】 -- no jargon anywhere.
# ---------------------------------------------------------------------------
_BANNED_TERMS = ('REJECTED_BINDING', 'UNVERIFIED_ASSUMED_INPUT', 'ARITHMETIC_FAILED', 'VIOLATION', 'UNKNOWN(',
                 'binding', '驗證器', '工具狀態', '方案 default', '重算值=', '宣稱值=')


def test_note_is_plain_chinese_with_no_internal_jargon(monkeypatch):
    out = run_pipeline(monkeypatch, [X, ROUND1_NO_MATCH, ROUND1_NO_MATCH], [D, D])
    assert out['status'] == 'downgraded'
    assert out['note'].startswith('【系統驗證註記】')
    for term in _BANNED_TERMS:
        assert term not in out['note'], f'{term!r} leaked into the note'
    assert '27萬元' in out['note'] or '29萬元' in out['note']  # the actual numbers are still shown


def test_advice_verify_user_readable_summary_reuses_human_summary():
    record = {'evidence': [{'human_summary': '有一個計算的正確結果應為 27萬元，回覆寫成了 29萬元，請改成正確的數字。'}]}
    assert chat._advice_verify_user_readable_summary(record) == '有一個計算的正確結果應為 27萬元，回覆寫成了 29萬元，請改成正確的數字。'


def test_advice_verify_user_readable_summary_falls_back_cleanly_without_jargon():
    record = {'evidence': [{'tool': 'binding.verify_calculation', 'status': 'REJECTED_BINDING'}]}
    text = chat._advice_verify_user_readable_summary(record)
    for term in _BANNED_TERMS:
        assert term not in text


# ---------------------------------------------------------------------------
# 5. Consultant follow-up: an integer display value must read "25萬元", not
#    "25.0萬元"; a genuinely fractional value keeps its necessary decimals.
# ---------------------------------------------------------------------------
import decimal  # noqa: E402


def test_format_display_number_strips_trailing_zero_for_integers():
    assert av._format_display_number(decimal.Decimal('25.0')) == '25'
    assert av._format_display_number(decimal.Decimal('100.00')) == '100'
    assert av._format_display_number(decimal.Decimal('0')) == '0'
    assert av._format_display_number('27') == '27'
    assert av._format_display_number(27) == '27'


def test_format_display_number_keeps_necessary_decimals():
    assert av._format_display_number(decimal.Decimal('25.5')) == '25.5'
    assert av._format_display_number(decimal.Decimal('0.0008')) == '0.0008'


def test_format_display_number_passes_through_unparseable_values_unchanged():
    assert av._format_display_number('約三十') == '約三十'
    assert av._format_display_number(None) is None


def test_v1_violation_human_summary_shows_integer_without_trailing_zero():
    # Same 20萬元+5萬元 bound-path fixture as test_advice_verify_package3.py's
    # R1 regression test, whose evidence['recomputed_value'] == '25.0' --
    # the human_summary consumed by the user-facing note must not inherit
    # that trailing ".0".
    question = '採購成本20萬元，安裝成本5萬元，請問這筆支出的總額是多少？'
    draft = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為30萬元。'
    calc = {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元', 'result': '30', 'result_unit': '萬元',
            'result_draft_quote': '總成本約為30萬元'}
    extraction = E(calculations=[calc])
    violation = av.verify_advice(extraction, question, [], draft)['results'][0]
    assert violation['verdict'] == 'VIOLATION'
    evidence = violation['evidence'][-1]
    assert evidence['recomputed_value'] == '25.0'  # raw evidence field: untouched by this fix
    # Package 10 fix (review-b r2 B9): a plain statement carrying the
    # draft's own quote, not an instruction (name: old "...請改成正確的數字。").
    assert evidence['human_summary'] == '系統重新計算後，「總成本約為30萬元」這句的正確結果應為 25萬元，與回覆中寫的 30萬元 不一致。'
