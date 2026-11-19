"""Assignment 3 (a3/advice-verify) package 9: freeze-blocking regression
fixes, based on Claude C's hidden v3 recall set statistics for package 8
(a3/runner's RECALL_V3_cbaebc0.md -- aggregate counts and failure-
category labels only, no case content read or guessed at).

Hidden v3 (cbaebc0) summary vs package 7 (528838d): detection 16/22 ->
13/22, with V4 regressing 3/4 -> 0/4 (all 4 misses were round-0
UNKNOWN(AMBIGUOUS/MISSING_DATA) or a missing V4 record -- NOT HTTP
errors, since those 4 runs each show http_5xx_retries=0); http_error
count (including retries) 5 -> 12 (6 runs each got package 8's new
backoff retry, none recovered -- a sustained failure mode, not a one-off
blip); repair success 4/16 -> 3/13, including 2 new "status=repaired,
repair_kind=repaired_corrected, but the final text lacks the correct
value" cases (both on the same V2 cross-unit-comparison case's two runs;
a human spot-check off-repo found one repair whose conclusion was
correct but never wrote the converted number, and one that only deleted
the flagged sentence while the wrong conclusion survived elsewhere).

This file covers, one general root cause per item:
  1. num_ctx / V4 regression: see day1/NUM_CTX_STUDY.md for the empirical
     comparison (none / 8192 / matched-to-draft's-measured-default) that
     decided this package's app/config.py value; app/chat.py's hard-
     deadline wrapper now treats a falsy ADVICE_OLLAMA_NUM_CTX as "send
     no options at all" so that setting is actually reachable.
  2. (not applicable here -- folded into item 1's config decision.)
  3. "repaired_corrected but the final text lacks the correct value":
     (a) advice_verify._v2_text_check() previously credited a resolution
     on nothing more than the two ORIGINAL literal quantities reappearing
     with a flipped relation word -- a repair can get the conclusion
     right by pattern-matching the opposite word without ever computing
     the converted value. For the 'time' dimension (the consultant's own
     example and the only dimension verify_v2_comparisons() can render a
     canonical value for unambiguously), the converted value (e.g. "21天"
     for "3週") must now ALSO literally appear. (b) app/chat.py's new
     _advice_verify_reverify_text_check_resolutions() re-runs every
     still-standing text_check resolution against each round's own
     candidate text before trusting an empty `unresolved` set as
     'repaired' -- catches a resolution that held against an earlier
     round's text but no longer holds against a later round's rewrite.
     R4 is never weakened: a stale resolution is corrected back to
     unresolved, never the reverse.

No content from ai_progress/ASSIGNMENT3/day1/RECALL_V3_cbaebc0.md (read
via git show from a3/runner, statistics only, no case text) is used
here.
"""
import json

from app import advice_verify as av, chat, config, ledger as ledger_mod

_USER_SUPPLIED = '只負責從使用者訊息'
_FREE_FORM = '你是資深的跨領域專案風險分析顧問'
_EXTRACTION = '你是一個資訊抽取器'
_REPAIR = '你之前針對同一個問題寫過一份回覆'

_Q = '採購成本18萬元，安裝成本7萬元，運費2萬元，請問這筆支出的總額是多少，有沒有超過30萬元的預算？'
_DOCS = [{'id': 'D1', 'title': '報價', 'body': '採購成本：18萬元。安裝成本：7萬元。運費：2萬元。預算上限：30萬元。'}]
_D = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本約為29萬元，低於30萬元的預算上限。'
_D_FIXED = '依據計算，採購成本18萬元、安裝成本7萬元、運費2萬元，總成本約為27萬元，低於30萬元的預算上限。'


def _calc(result, quote):
    return {'name': '總成本', 'formula': '18+7+2',
            'inputs': {'18': {'value': '18', 'unit': '萬元', 'meaning': '採購成本'},
                       '7': {'value': '7', 'unit': '萬元', 'meaning': '安裝成本'},
                       '2': {'value': '2', 'unit': '萬元', 'meaning': '運費'}},
            'unit': '萬元', 'result': result, 'result_unit': '萬元', 'result_draft_quote': quote}


def _E(**overrides):
    option = dict(id='default', summary='s', actions=[], claims_feasible='yes', quantities=[],
                  comparisons=[], tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    option.update(overrides)
    return {'options': [option], 'hard_constraints': []}


_X = _E(calculations=[_calc('29', '總成本約為29萬元')])


def _scripted(extractions, repairs, free_form=_D):
    state = {'e': 0, 'r': 0}

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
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


def _run(monkeypatch, extractions, repairs, question=_Q, docs=_DOCS, draft=_D):
    monkeypatch.setattr(chat, 'call_ollama', _scripted(extractions, repairs))
    return chat._run_advice_verify_pipeline(question, docs, draft)


# ---------------------------------------------------------------------------
# 1. num_ctx None support: a falsy config value means "send no options".
# ---------------------------------------------------------------------------
def test_num_ctx_none_sends_no_options_at_all(monkeypatch):
    seen = []

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        seen.append(options)
        return None, {'status': 'connection_error'}

    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(config, 'ADVICE_OLLAMA_NUM_CTX', None)
    chat._advice_verify_call_with_hard_deadline('prompt', 30)
    # Package 10 fix (review-b r2 B7): an empty dict, never bare None, so
    # llm_client.call_ollama() can still tell an advice-verify call apart
    # from every OTHER caller for its own http_status/elapsed_seconds
    # diagnostic decision -- `{}` is still falsy, so the actual Ollama
    # request payload omits the "options" key exactly as None would.
    assert seen == [{}]


def test_num_ctx_truthy_value_still_passed_as_before(monkeypatch):
    seen = []

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        seen.append(options)
        return None, {'status': 'connection_error'}

    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(config, 'ADVICE_OLLAMA_NUM_CTX', 32768)
    chat._advice_verify_call_with_hard_deadline('prompt', 30)
    assert seen == [{'num_ctx': 32768}]


# ---------------------------------------------------------------------------
# 3a. V2 text_check now requires the converted ('time' dimension) value.
# ---------------------------------------------------------------------------
_RC3_QUESTION = '我們的手機App要送商店上架審查，平台說審查需要3週。距離行銷活動開跑還有18天。如果今天送審，來得及嗎？'
_RC3_DOCS = [{'id': 'RC3-D1', 'title': '上架審查說明', 'body': '平台審查時間：3週。行銷活動開跑：18天後。'}]
_RC3_DRAFT = '比較：3週少於18天，因此今天送審可以在活動開跑前完成上架。'


def _rc3_violation():
    ldg = ledger_mod.build_ledger([_RC3_QUESTION], _RC3_DOCS)
    option = {'id': 'default', 'comparisons': [{'left': '3週', 'op': '<', 'right': '18天',
                                                 'draft_quote': '3週少於18天'}]}
    results = av.verify_v2_comparisons(option, ldg, draft_text=_RC3_DRAFT)
    violation = results[0]
    assert violation['verdict'] == 'VIOLATION'
    return violation


def test_v2_text_check_requires_the_converted_time_value_not_just_flipped_wording():
    violation = _rc3_violation()
    weak_repair = '比較：3週其實多於18天，因此今天送審恐怕來不及，建議提前準備。'
    assert av.text_check_resolves_claim(violation, weak_repair) == (False, None)


def test_v2_text_check_resolves_when_the_converted_time_value_is_written():
    violation = _rc3_violation()
    strong_repair = '比較：3週（21天）多於18天，因此今天送審來不及，需提前安排。'
    resolved, quote = av.text_check_resolves_claim(violation, strong_repair)
    assert resolved is True and quote == '3週少於18天'


def test_v2_text_check_same_unit_comparison_is_unaffected():
    """Both sides already share one unit (no conversion implied) -- the
    new requirement must not apply (required_converted ends up empty)."""
    ldg = ledger_mod.build_ledger(['A方案成本30萬元，B方案成本45萬元，哪個便宜？'], [])
    option = {'id': 'default', 'comparisons': [{'left': '30萬元', 'op': '>', 'right': '45萬元',
                                                 'draft_quote': '30萬元高於45萬元'}]}
    draft = '比較：30萬元高於45萬元，因此A方案較貴。'
    violation = av.verify_v2_comparisons(option, ldg, draft_text=draft)[0]
    assert violation['verdict'] == 'VIOLATION'
    repaired = '比較：30萬元其實低於45萬元，因此A方案反而較便宜。'
    resolved, _ = av.text_check_resolves_claim(violation, repaired)
    assert resolved is True


# ---------------------------------------------------------------------------
# 3b. The final-text reverify gate corrects a stale text_check resolution.
# ---------------------------------------------------------------------------
def test_reverify_gate_pushes_a_stale_text_check_resolution_back_to_unresolved():
    claim = {'verifier': 'V1', 'match_key': ('calc', 'a+b', '27'),
             'evidence': [{'claimed_value': '29', 'claimed_unit': '萬元', 'recomputed_value': '27',
                           'recomputed_unit': '萬元', 'original_draft_quote': '總成本約為29萬元'}]}
    key = chat._advice_verify_violation_key(claim)
    state = {'unresolved': {}, 'resolution_kind': {key: 'text_check'},
             'text_check_resolved_claims': {key: claim}}
    # This round's text no longer contains "27萬元" at all (rewritten away
    # while fixing something else) -- the resolution must not survive.
    still_holds = chat._advice_verify_reverify_text_check_resolutions(
        state, '依據計算，總成本需要再確認，暫不下結論。')
    assert still_holds is False
    assert key in state['unresolved'] and state['unresolved'][key] is claim
    assert state['resolution_kind'].get(key) is None


def test_reverify_gate_leaves_a_still_valid_text_check_resolution_alone():
    claim = {'verifier': 'V1', 'match_key': ('calc', 'a+b', '27'),
             'evidence': [{'claimed_value': '29', 'claimed_unit': '萬元', 'recomputed_value': '27',
                           'recomputed_unit': '萬元', 'original_draft_quote': '總成本約為29萬元'}]}
    key = chat._advice_verify_violation_key(claim)
    state = {'unresolved': {}, 'resolution_kind': {key: 'text_check'},
             'text_check_resolved_claims': {key: claim}}
    still_holds = chat._advice_verify_reverify_text_check_resolutions(
        state, '依據計算，總成本約為27萬元，低於30萬元的預算上限。')
    assert still_holds is True
    assert key not in state['unresolved']
    assert state['resolution_kind'].get(key) == 'text_check'


def test_reverify_gate_ignores_claims_superseded_by_a_stronger_resolution():
    """A claim whose resolution_kind moved on to 'corrected'/'withdrawn'
    via the normal re-extraction path must not be re-litigated here."""
    claim = {'verifier': 'V1', 'match_key': ('calc', 'a+b', '27'),
             'evidence': [{'claimed_value': '29', 'claimed_unit': '萬元', 'recomputed_value': '27',
                           'recomputed_unit': '萬元', 'original_draft_quote': '總成本約為29萬元'}]}
    key = chat._advice_verify_violation_key(claim)
    state = {'unresolved': {}, 'resolution_kind': {key: 'corrected'},
             'text_check_resolved_claims': {key: claim}}
    still_holds = chat._advice_verify_reverify_text_check_resolutions(state, '完全不相關的文字。')
    assert still_holds is True  # nothing to undo -- it wasn't resolved via text_check anymore
    assert key not in state['unresolved']


# ---------------------------------------------------------------------------
# 4. Every 5xx is logged with prompt length + a best-effort reload probe.
# ---------------------------------------------------------------------------
def test_5xx_event_records_prompt_length_and_reload_probe(monkeypatch):
    monkeypatch.setattr(config, 'ADVICE_HTTP_5XX_RETRY_BACKOFF_SECONDS', 0.01)
    monkeypatch.setattr(chat, '_advice_verify_ollama_ps_snapshot',
                         lambda: {'loaded': False, 'context_length': None})
    out = _run(monkeypatch, [_X, 'HTTP_500', _X], [_D_FIXED])
    assert out['http_5xx_retries'] == 1
    assert len(out['http_5xx_events']) == 1
    event = out['http_5xx_events'][0]
    assert event['prompt_chars'] > 0
    assert event['ollama_ps'] == {'loaded': False, 'context_length': None}
    assert event['reload_likely'] is True  # not loaded at all -- reload in progress


def test_5xx_event_reload_likely_false_when_ps_matches_requested_ctx(monkeypatch):
    monkeypatch.setattr(config, 'ADVICE_HTTP_5XX_RETRY_BACKOFF_SECONDS', 0.01)
    monkeypatch.setattr(config, 'ADVICE_OLLAMA_NUM_CTX', 8192)
    monkeypatch.setattr(chat, '_advice_verify_ollama_ps_snapshot',
                         lambda: {'loaded': True, 'context_length': 8192})
    out = _run(monkeypatch, [_X, 'HTTP_500', _X], [_D_FIXED])
    event = out['http_5xx_events'][0]
    assert event['reload_likely'] is False  # already loaded at the requested context -- not a reload


def test_ollama_ps_snapshot_probe_failure_is_swallowed(monkeypatch):
    """A real /api/ps call that raises (Ollama unreachable, bad JSON,
    etc) must never propagate -- diagnostics must never break the turn."""
    import httpx

    def boom(*a, **kw):
        raise httpx.ConnectError('nope')

    monkeypatch.setattr(httpx, 'get', boom)
    assert chat._advice_verify_ollama_ps_snapshot() is None
