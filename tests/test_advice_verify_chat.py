"""Assignment 3 (a3/advice-verify) package 2: integration tests for the
tool-feedback-driven advice verification/limited-repair flow wired into
app/chat.py's generic free-form path (chat_turn()'s
`elif generic_free_form_text is not None:` branch -- the motor_upgrade/
`check` branch is completely untouched; see CALL_CHAIN.md section 3 for the
approved insertion point).

All LLM calls are mocked via a scripted fake `chat.call_ollama` that
dispatches on a fixed marker substring per prompt kind (extraction/free-
form-reply/repair) -- no real Ollama connection is ever made. Every
scenario here is hand-authored and synthetic; none of it reuses any
BENCHMARK_CASES (BB*) or HUMAN_REVIEW (HA*) question, document, number, or
case id (see test_no_benchmark_case_references_in_this_file below).

Existing tests are never modified by this file.
"""
import json
import re

from app import advice_verify, chat, config
from tests.conftest import ROOT

_EXTRACT_USER_SUPPLIED_MARKER = '只負責從使用者訊息'
_FREE_FORM_REPLY_MARKER = '你是資深的跨領域專案風險分析顧問'
_ADVICE_EXTRACTION_MARKER = '你是一個資訊抽取器'
_ADVICE_REPAIR_MARKER = '你之前針對同一個問題寫過一份回覆'


def _scripted_ollama(free_form_reply, extraction_script=None, repair_script=None, call_log=None):
    """Returns a fake `call_ollama(prompt, timeout=..., keep_alive=...)`.
      free_form_reply: the draft text _generic_free_form_reply()'s own call
        returns (None -> model unavailable for that call).
      extraction_script: list consumed in order, one entry per advice-verify
        extraction call -- each entry is a dict (JSON-encoded and returned),
        the literal string 'INVALID_JSON' (returns unparseable text), or
        None (call fails / times out).
      repair_script: list consumed in order, one entry per repair call --
        each entry is the repaired draft text, or None (call fails).
      call_log: optional list this function appends every prompt to, so a
        test can assert exactly how many calls of each kind happened.
    """
    state = {'extraction': 0, 'repair': 0}

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        if call_log is not None:
            call_log.append(prompt)
        if _EXTRACT_USER_SUPPLIED_MARKER in prompt:
            return '{}', {'status': 'success', 'elapsed_seconds': 0.01}
        if _ADVICE_REPAIR_MARKER in prompt:
            idx = state['repair']
            state['repair'] += 1
            script = repair_script or []
            if idx >= len(script) or script[idx] is None:
                return None, {'status': 'connection_error'}
            return script[idx], {'status': 'success', 'elapsed_seconds': 0.01}
        if _ADVICE_EXTRACTION_MARKER in prompt:
            idx = state['extraction']
            state['extraction'] += 1
            script = extraction_script or []
            if idx >= len(script) or script[idx] is None:
                return None, {'status': 'connection_error'}
            payload = script[idx]
            if payload == 'INVALID_JSON':
                return '這不是合法的 JSON 內容', {'status': 'success', 'elapsed_seconds': 0.01}
            return json.dumps(payload), {'status': 'success', 'elapsed_seconds': 0.01}
        if _FREE_FORM_REPLY_MARKER in prompt:
            if free_form_reply is None:
                return None, {'status': 'connection_error'}
            return free_form_reply, {'status': 'success', 'elapsed_seconds': 0.01}
        return None, {'status': 'connection_error'}
    return fake


def _minimal_extraction(option_overrides=None, hard_constraints=None):
    option = {
        'id': 'O1', 'summary': '方案一', 'actions': [], 'claims_feasible': 'yes',
        'quantities': [], 'comparisons': [], 'tasks': [], 'assumptions': [],
        'calculations': [], 'modifies_tasks': [],
    }
    if option_overrides:
        option.update(option_overrides)
    return {'options': [option], 'hard_constraints': hard_constraints or []}


def _wrong_cost_calc(result, draft_quote):
    return {
        'name': 'total_cost', 'formula': 'a+b',
        'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                   'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
        'unit': '萬元', 'result': result, 'result_unit': '萬元', 'result_draft_quote': draft_quote,
    }


_COST_QUESTION = '採購成本20萬元，安裝成本5萬元，請問這筆支出的總額是多少？'


def _poison_advice_verify(monkeypatch):
    """Monkeypatches every advice_verify entry point (plus the two
    reasoning.py prompt builders chat.py calls) to raise -- used to prove
    none of them are ever reached when the flag is off."""
    def _boom(*a, **k):
        raise AssertionError('app.advice_verify must not be called when RS_ADVICE_VERIFY is off')
    for name in ('validate_extraction', 'verify_advice', 'verify_option', 'verify_v1_calculations',
                 'verify_v2_comparisons', 'verify_v3_time_roles', 'verify_v4_critical_path',
                 'verify_v5_constraint_relaxation', 'summarize'):
        monkeypatch.setattr(chat.advice_verify, name, _boom)
    monkeypatch.setattr(chat.reasoning, 'build_extraction_prompt_v6', _boom)
    monkeypatch.setattr(chat.reasoning, 'build_repair_prompt_v2', _boom)


def _normalize_chat_response(data):
    """Strips fields that legitimately differ between two otherwise-
    identical turns (a fresh analysis_id, and the session id the test
    itself chose, every time)."""
    out = {k: v for k, v in data.items() if k not in ('analysis_id',)}
    if isinstance(out.get('session'), dict):
        out['session'] = {k: v for k, v in out['session'].items() if k != 'id'}
    return out


# ---------------------------------------------------------------------------
# D1: flag off -> chat_turn's external behavior is bit-for-bit unaffected,
# and app.advice_verify/the v3 prompt builders are never even called.
# ---------------------------------------------------------------------------
_FLAG_OFF_QUESTIONS = [
    ('supplier', '供應商交期變更，原本預計6週到貨，現在要討論怎麼辦。'),
    ('requirements', '需求文件更新了驗收標準，要重新評估影響。'),
    ('custom', '這是一個通用的風險評估問題，跟特定焦點都不太一樣。'),
]


def test_flag_off_equivalence_for_three_generic_questions(c, engineer, monkeypatch):
    draft = '核心問題：目前的情況需要進一步確認。已知事實：目前沒有足夠的數字可以計算。建議：請提供更多資料。'
    for i, (focus, message) in enumerate(_FLAG_OFF_QUESTIONS):
        monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', False)
        log_a = []
        monkeypatch.setattr(chat, 'call_ollama', _scripted_ollama(draft, call_log=log_a))
        resp_a = c.post(f'{ROOT}/chat', headers=engineer, json={
            'message': message, 'session_id': f'flagoff-a-{i}', 'use_local_llm': True, 'focus': focus})
        data_a = resp_a.json()
        assert 'advice_verify' not in data_a

        _poison_advice_verify(monkeypatch)
        log_b = []
        monkeypatch.setattr(chat, 'call_ollama', _scripted_ollama(draft, call_log=log_b))
        resp_b = c.post(f'{ROOT}/chat', headers=engineer, json={
            'message': message, 'session_id': f'flagoff-b-{i}', 'use_local_llm': True, 'focus': focus})
        data_b = resp_b.json()

        assert _normalize_chat_response(data_a) == _normalize_chat_response(data_b)
        assert len(log_a) == len(log_b)
        assert 'advice_verify' not in data_b


# ---------------------------------------------------------------------------
# D2: no VIOLATION -> text unchanged, exactly one extra call.
# ---------------------------------------------------------------------------
def test_flag_on_no_violation_keeps_text_unchanged_and_makes_one_extra_call(c, engineer, monkeypatch):
    draft = '核心問題：這筆支出是否合理。已知事實：目前沒有進一步計算項目。建議：持續追蹤。'
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    log = []
    monkeypatch.setattr(chat, 'call_ollama',
                         _scripted_ollama(draft, extraction_script=[_minimal_extraction()], call_log=log))
    resp = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': '供應商提出的這筆支出是否合理？目前沒有進一步計算項目。', 'session_id': 'novio-1', 'use_local_llm': True, 'focus': 'supplier'})
    data = resp.json()
    assert data['reply'] == draft
    assert data['reply_source'] == 'llm_phrased'
    assert data['advice_verify']['status'] == 'no_violation'
    assert data['advice_verify']['llm_calls'] == 1
    assert data['advice_verify']['m7_passed'] is True
    # baseline (flag off) would be exactly 1 call (the free-form draft) --
    # flag on here adds exactly 1 more (the extraction).
    assert len(log) == 2


# ---------------------------------------------------------------------------
# D3: round 1 repair succeeds.
# ---------------------------------------------------------------------------
def test_flag_on_round1_repair_succeeds(c, engineer, monkeypatch):
    draft0 = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為30萬元。'
    repaired = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為25萬元。'
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    log = []
    monkeypatch.setattr(chat, 'call_ollama', _scripted_ollama(
        draft0,
        extraction_script=[
            _minimal_extraction({'calculations': [_wrong_cost_calc('30', '總成本約為30萬元')]}),
            # repaired draft re-verifies clean: the NOW-correct result (25,
            # within tolerance) is still reported so V1 PASSes and adds 25
            # to extra_trusted_schedule -- without this, M7 would soft-flag
            # "25萬元" as an ungrounded number and append a disclaimer.
            _minimal_extraction({'calculations': [_wrong_cost_calc('25', '總成本約為25萬元')]}),
        ],
        repair_script=[repaired],
        call_log=log))
    resp = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': _COST_QUESTION, 'session_id': 'repair-1', 'use_local_llm': True, 'focus': 'supplier'})
    data = resp.json()
    assert data['reply'] == repaired
    assert data['reply_source'] == 'llm_phrased'
    assert data['advice_verify']['status'] == 'repaired'
    assert data['advice_verify']['final_candidate'] == 'round1'
    assert data['advice_verify']['rounds'] == 1
    assert data['advice_verify']['llm_calls'] == 3  # extract0 + repair1 + extract1
    assert len(log) == 4  # + the original free-form draft call


# ---------------------------------------------------------------------------
# D9: schedule_conflict_flagged -> pipeline never runs.
# ---------------------------------------------------------------------------
def test_flag_on_schedule_conflict_flagged_skips_the_pipeline(c, engineer, monkeypatch):
    draft = (
        '核心問題：能否在10週內完成上線，同時不省略驗收測試。\n'
        '【排程計算】\n'
        '期限=10 週\n'
        'A: 工期=4 週, 前置=[]\n'
        'B: 工期=8 週, 前置=[A]\n'
        '結論：可以如期上線。'
    )
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    log = []
    monkeypatch.setattr(chat, 'call_ollama', _scripted_ollama(draft, call_log=log))
    resp = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': '我們要在10週內上線，任務A需4週、任務B需8週且必須等A完成。這樣可以嗎？',
        'session_id': 'schedule-conflict-1', 'use_local_llm': True, 'focus': 'supplier'})
    data = resp.json()
    assert data['llm_diagnostic']['reasoning']['status'] == 'schedule_conflict_flagged'
    assert data['advice_verify']['status'] == 'skipped_schedule_conflict_flagged'
    assert data['advice_verify']['llm_calls'] == 0
    assert len(log) == 1  # only the original free-form draft call -- no extraction attempted
    assert '⚠️ 系統確定性重算排程發現矛盾' in data['reply']


# ---------------------------------------------------------------------------
# D10: motor_upgrade (`check`) path is byte-for-byte unaffected by the flag.
# ---------------------------------------------------------------------------
def test_flag_on_does_not_change_the_motor_upgrade_check_path(c, engineer, monkeypatch):
    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        return '{}', {'status': 'success', 'elapsed_seconds': 0.01}

    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', False)
    log_off = []
    def fake_off(prompt, timeout=30, keep_alive='10m'):
        log_off.append(prompt)
        return fake(prompt, timeout, keep_alive)
    monkeypatch.setattr(chat, 'call_ollama', fake_off)
    resp_off = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': '請評估馬達升級', 'session_id': 'motor-off', 'use_local_llm': True, 'focus': 'motor_upgrade'})
    data_off = resp_off.json()
    assert 'advice_verify' not in data_off

    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    _poison_advice_verify(monkeypatch)
    log_on = []
    def fake_on(prompt, timeout=30, keep_alive='10m'):
        log_on.append(prompt)
        return fake(prompt, timeout, keep_alive)
    monkeypatch.setattr(chat, 'call_ollama', fake_on)
    resp_on = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': '請評估馬達升級', 'session_id': 'motor-on', 'use_local_llm': True, 'focus': 'motor_upgrade'})
    data_on = resp_on.json()
    assert 'advice_verify' not in data_on
    assert _normalize_chat_response(data_off) == _normalize_chat_response(data_on)
    assert len(log_off) == len(log_on)


# ---------------------------------------------------------------------------
# D4/D8: downgrade after 2 rounds (note contains tool recompute values), and
# M7 rejecting the noted candidate preserves the note over deterministic_text.
# ---------------------------------------------------------------------------
def test_flag_on_downgrades_with_note_after_two_repair_rounds(c, engineer, monkeypatch):
    draft0 = '依據計算，總成本約為30萬元。'
    repaired1 = '依據計算，總成本約為28萬元。'
    repaired2 = '依據計算，總成本約為27萬元。'
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    log = []
    monkeypatch.setattr(chat, 'call_ollama', _scripted_ollama(
        draft0,
        extraction_script=[
            _minimal_extraction({'calculations': [_wrong_cost_calc('30', '總成本約為30萬元')]}),
            _minimal_extraction({'calculations': [_wrong_cost_calc('28', '總成本約為28萬元')]}),
            _minimal_extraction({'calculations': [_wrong_cost_calc('27', '總成本約為27萬元')]}),
        ],
        repair_script=[repaired1, repaired2],
        call_log=log))
    resp = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': _COST_QUESTION, 'session_id': 'downgrade-1', 'use_local_llm': True, 'focus': 'supplier'})
    data = resp.json()
    assert data['advice_verify']['status'] == 'downgraded'
    assert data['advice_verify']['rounds'] == 2
    assert data['advice_verify']['llm_calls'] == 5  # extract0 + (repair+extract)*2
    assert len(log) == 6
    assert '【系統驗證註記】' in data['reply']
    # Package 8 fix (consultant item 4): the note is now plain, user-
    # readable Chinese (name: old assertion `重算值=25`; name: new
    # `正確結果應為 25萬元`; reason: _advice_verify_note() no longer
    # shows internal evidence-field labels like "重算值="/"宣稱值=", only
    # a natural-language sentence reusing each record's own human_summary).
    # Package 8 follow-up fix: an integer display value shows "25萬元",
    # not "25.0萬元" (_format_display_number()).
    assert re.search(r'正確結果應為\s*25萬元', data['reply'])  # the tool's own 20+5=25 recomputation
    assert 'REJECTED_BINDING' not in data['reply'] and 'VIOLATION' not in data['reply'] and 'binding' not in data['reply']
    assert data['reply_source'] == 'llm_phrased'  # M7 accepted the noted candidate here
    assert data['advice_verify']['m7_passed'] is True


def test_m7_rejecting_the_downgraded_candidate_keeps_the_note_over_deterministic_text(c, engineer, monkeypatch):
    # Same shape as the downgrade test above, but every draft also makes an
    # unverifiable approval claim -- a hard M7 rejection regardless of the
    # advice-verify numbers -- to exercise the "note survives M7 rejection"
    # path (section 6, "不回退原則").
    draft0 = '依據計算，總成本約為30萬元，本方案已核准，可以立即執行。'
    repaired1 = '依據計算，總成本約為28萬元，本方案已核准，可以立即執行。'
    repaired2 = '依據計算，總成本約為27萬元，本方案已核准，可以立即執行。'
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    log = []
    monkeypatch.setattr(chat, 'call_ollama', _scripted_ollama(
        draft0,
        extraction_script=[
            _minimal_extraction({'calculations': [_wrong_cost_calc('30', '總成本約為30萬元')]}),
            _minimal_extraction({'calculations': [_wrong_cost_calc('28', '總成本約為28萬元')]}),
            _minimal_extraction({'calculations': [_wrong_cost_calc('27', '總成本約為27萬元')]}),
        ],
        repair_script=[repaired1, repaired2],
        call_log=log))
    resp = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': _COST_QUESTION, 'session_id': 'downgrade-rejected-1', 'use_local_llm': True, 'focus': 'supplier'})
    data = resp.json()
    assert data['advice_verify']['status'] == 'downgraded'
    assert data['advice_verify']['m7_passed'] is False
    assert data['reply_source'] == 'deterministic_template'
    assert data['reply'].startswith('【系統驗證註記】')
    assert '本方案已核准' not in data['reply']  # the rejected model phrasing itself is gone
    # Package 8 fix (consultant item 4): same rewording as the test above
    # (name: old `重算值=25`; name: new `正確結果應為 25萬元`).
    assert re.search(r'正確結果應為\s*25萬元', data['reply'])  # but the program-built note survives


# ---------------------------------------------------------------------------
# D7: extraction JSON invalid -> draft used as-is, status extraction_invalid.
# ---------------------------------------------------------------------------
def test_flag_on_invalid_extraction_json_falls_through_to_the_draft_as_is(c, engineer, monkeypatch):
    # Package 7 fix (consultant item 4): a json_parse failure now gets ONE
    # retry (same prompt + a "JSON only" reinforcement) before giving up
    # -- extraction_script now has TWO 'INVALID_JSON' entries (was one),
    # and the call-count assertion below changed from 2 to 3 (free-form
    # draft + the original failed attempt + the one retry) to match.
    draft = '核心問題：這筆支出是否合理。已知事實：資料不足，無法進一步計算。'
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    log = []
    monkeypatch.setattr(chat, 'call_ollama',
                         _scripted_ollama(draft, extraction_script=['INVALID_JSON', 'INVALID_JSON'], call_log=log))
    resp = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': '供應商提出的這筆支出是否合理？目前沒有進一步計算項目。', 'session_id': 'invalid-extract-1', 'use_local_llm': True, 'focus': 'supplier'})
    data = resp.json()
    assert data['reply'] == draft
    assert data['advice_verify']['status'] == 'extraction_invalid'
    assert 'note' not in data['advice_verify']  # 'note' is internal, never part of the public meta
    assert len(log) == 3  # free-form draft + the original failed attempt + the one json_parse retry


# ---------------------------------------------------------------------------
# D5/D6: budget exhaustion (call count, then wall-clock).
# ---------------------------------------------------------------------------
def test_call_budget_exhausted_stops_the_pipeline_and_downgrades(monkeypatch):
    monkeypatch.setattr(config, 'ADVICE_MAX_LLM_CALLS', 1)
    log = []
    fake = _scripted_ollama(
        None,
        extraction_script=[_minimal_extraction({'calculations': [_wrong_cost_calc('30', '總成本約為30萬元')]})],
        call_log=log)
    monkeypatch.setattr(chat, 'call_ollama', fake)
    outcome = chat._run_advice_verify_pipeline(_COST_QUESTION, [], '依據計算，總成本約為30萬元。')
    assert outcome['status'] == 'budget_exceeded'
    assert outcome['llm_calls'] == 1
    assert outcome['final_candidate'] == 'original'
    assert '【系統驗證註記】' in outcome['final_text']
    assert len(log) == 1  # the repair call must never have been attempted


def test_time_budget_exhausted_stops_the_pipeline_and_downgrades(monkeypatch):
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 100)
    real_monotonic = chat.time.monotonic
    calls = {'n': 0}

    def fake_monotonic():
        calls['n'] += 1
        # First call establishes `start`; every call after the first
        # extraction attempt reports far enough in the future that
        # budget_left() <= 0, without needing a real sleep.
        return real_monotonic() if calls['n'] <= 2 else real_monotonic() + 1000

    monkeypatch.setattr(chat.time, 'monotonic', fake_monotonic)
    log = []
    fake = _scripted_ollama(
        None,
        extraction_script=[_minimal_extraction({'calculations': [_wrong_cost_calc('30', '總成本約為30萬元')]})],
        call_log=log)
    monkeypatch.setattr(chat, 'call_ollama', fake)
    outcome = chat._run_advice_verify_pipeline(_COST_QUESTION, [], '依據計算，總成本約為30萬元。')
    assert outcome['status'] == 'budget_exceeded'
    assert outcome['llm_calls'] == 1
    assert len(log) == 1


# ---------------------------------------------------------------------------
# D11: selection rule -- fewest VIOLATIONs, earliest on a tie.
# ---------------------------------------------------------------------------
def test_candidate_selection_picks_fewest_violations_earliest_on_tie():
    def result_with_n_violations(n):
        results = [{'verifier': 'V1', 'option_id': 'O1', 'claim': f'c{i}', 'verdict': 'VIOLATION',
                    'reason_code': None, 'evidence': []} for i in range(n)]
        return {'valid_extraction': True, 'validation_errors': [], 'hard_constraints': [],
                'results': results, 'summary': advice_verify.summarize(results)}

    candidates = [
        {'text': 'original', 'result': result_with_n_violations(2)},
        {'text': 'round1', 'result': result_with_n_violations(1)},
        {'text': 'round2', 'result': result_with_n_violations(1)},
    ]
    # Tie between round1 (index 1) and round2 (index 2) at 1 violation each
    # -- the earlier one (round1) must win.
    assert chat._best_advice_verify_candidate_index(candidates) == 1

    candidates_no_result = [
        {'text': 'original', 'result': result_with_n_violations(3)},
        {'text': 'round1', 'result': None},  # this round's own re-extraction failed
    ]
    # A candidate with no verified result must never be selected, even
    # though we have no idea how many violations it has.
    assert chat._best_advice_verify_candidate_index(candidates_no_result) == 0


def test_no_benchmark_case_references_in_this_file():
    source = open(__file__, encoding='utf-8').read()
    assert not re.search(r'\bBB\d+\b', source)
    assert not re.search(r'\bHA\d+\b', source)
    assert not re.search(r'\bA3B\d+\b', source)


def test_note_suppressed_by_default_u8e(c, engineer, monkeypatch):
    # package U-8e: RS_ADVICE_NOTE off (production default) -> the reply
    # carries no 【系統驗證註記】; the note stays in the diagnostics.
    draft0 = '依據計算，總成本約為30萬元。'
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    monkeypatch.setattr(config, 'RS_ADVICE_NOTE', False)
    monkeypatch.setattr(chat, 'call_ollama', _scripted_ollama(
        draft0,
        extraction_script=[
            _minimal_extraction({'calculations': [_wrong_cost_calc('30', '總成本約為30萬元')]}),
            _minimal_extraction({'calculations': [_wrong_cost_calc('28', '總成本約為28萬元')]}),
            _minimal_extraction({'calculations': [_wrong_cost_calc('27', '總成本約為27萬元')]}),
        ],
        repair_script=['依據計算，總成本約為28萬元。', '依據計算，總成本約為27萬元。'],
        call_log=[]))
    data = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': _COST_QUESTION, 'session_id': 'note-off-1', 'use_local_llm': True, 'focus': 'supplier'}).json()
    assert data['advice_verify']['status'] == 'downgraded'
    assert '【系統驗證註記】' not in data['reply']
    assert data['advice_verify']['note_suppressed'].startswith('【系統驗證註記】')


def test_note_default_is_off_u8e():
    import importlib, os
    from app import config as cfg
    old = os.environ.pop('RS_ADVICE_NOTE', None)
    try:
        assert importlib.reload(cfg).RS_ADVICE_NOTE is False
    finally:
        if old is not None:
            os.environ['RS_ADVICE_NOTE'] = old
        importlib.reload(cfg)
