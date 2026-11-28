"""Assignment 3 package 2c: missing-list normalization, minimum per-call
budget, and detailed per-round VIOLATION summaries.

Generic hand-written synthetic content only (a materials/processing cost
example); no benchmark or holdout case is reused. All model calls are a
scripted fake. Existing tests are not modified by this file.
"""
import json

from app import advice_verify as av
from app import chat, config
from tests.conftest import ROOT

_QUESTION = '材料費19萬元，加工費34萬元，請問這筆支出的總額是多少？'
_DRAFT_WRONG = '依據報價，總額約為60萬元。'

_EXTRACTION_MARKER = '你是一個資訊抽取器'
_REPAIR_MARKER = '你之前針對同一個問題寫過一份回覆'
_FREE_FORM_MARKER = '你是資深的跨領域專案風險分析顧問'
_USER_SUPPLIED_MARKER = '只負責從使用者訊息'


def _calc(result=None, quote=None):
    c = {'name': 'total', 'formula': 'a+b',
         'inputs': {'a': {'value': '19', 'unit': '萬元', 'meaning': '材料費'},
                    'b': {'value': '34', 'unit': '萬元', 'meaning': '加工費'}},
         'unit': '萬元'}
    if result is not None:
        c.update(result=result, result_unit='萬元', result_draft_quote=quote)
    return c


def _full_option(**overrides):
    opt = {'id': 'O1', 'summary': '依報價執行', 'actions': [], 'claims_feasible': 'yes',
           'quantities': [], 'comparisons': [], 'tasks': [], 'assumptions': [],
           'calculations': [], 'modifies_tasks': []}
    opt.update(overrides)
    return opt


def _sparse_option(**overrides):
    """Only the non-list option fields -- every list field is ABSENT."""
    opt = {'id': 'O1', 'summary': '依報價執行', 'claims_feasible': 'yes'}
    opt.update(overrides)
    return opt


def _wrong_extraction():
    return {'options': [_full_option(calculations=[_calc('60', '總額約為60萬元')])], 'hard_constraints': []}


# ---------------------------------------------------------------------------
# (1) missing list fields -> []
# ---------------------------------------------------------------------------
def test_missing_list_fields_no_longer_make_extraction_invalid():
    out = av.verify_advice({'options': [_sparse_option()], 'hard_constraints': []}, _QUESTION, [], '')
    assert out['valid_extraction'] is True
    assert out['dropped_items'] == []
    assert sorted(out['normalized_fields']) == sorted(
        f'options[0].{f}' for f in ('quantities', 'comparisons', 'tasks', 'calculations',
                                    'modifies_tasks', 'assumptions', 'actions'))


def test_normalized_fields_produce_no_verdicts():
    sparse = av.verify_advice({'options': [_sparse_option(calculations=[_calc()])], 'hard_constraints': []},
                              _QUESTION, [], '')
    explicit = av.verify_advice({'options': [_full_option(calculations=[_calc()])], 'hard_constraints': []},
                                _QUESTION, [], '')
    assert sparse['valid_extraction'] is True
    assert sparse['results'] == explicit['results']
    assert {r['verifier'] for r in sparse['results']} <= {'V1', 'V5'}
    assert 'options[0].calculations' not in sparse['normalized_fields']


def test_present_but_wrong_type_list_is_still_dropped():
    for bad in (None, 'none', {'x': 1}):
        v = av.validate_extraction({'options': [_full_option(), _full_option(id='O2', quantities=bad)],
                                    'hard_constraints': []})
        assert v['structurally_valid'] is True
        assert [o['id'] for o in v['options']] == ['O1']
        assert [d['path'] for d in v['dropped_items']] == ['options[1]']
        assert v['normalized_fields'] == []


def test_strict_valid_flag_stays_false_when_something_was_normalized():
    v = av.validate_extraction({'options': [_sparse_option()], 'hard_constraints': []})
    assert v['valid'] is False and v['structurally_valid'] is True
    assert any('已補為空陣列' in e for e in v['errors'])


def test_normalization_does_not_mutate_input():
    extraction = {'options': [_sparse_option()], 'hard_constraints': []}
    snapshot = json.dumps(extraction, sort_keys=True, ensure_ascii=False)
    av.validate_extraction(extraction)
    assert json.dumps(extraction, sort_keys=True, ensure_ascii=False) == snapshot


# ---------------------------------------------------------------------------
# (2) budget: 420 s total, refuse to start a call with < 60 s left
# ---------------------------------------------------------------------------
def test_budget_constants():
    assert config.ADVICE_BUDGET_SECONDS == 420
    assert config.ADVICE_MIN_CALL_SECONDS == 60


class _Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def _timed_fake(clock, seconds_per_call, extraction_payloads, repair_texts, log):
    state = {'e': 0, 'r': 0}

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        log.append('extract' if _EXTRACTION_MARKER in prompt else 'repair' if _REPAIR_MARKER in prompt else 'other')
        clock.t += seconds_per_call
        if _EXTRACTION_MARKER in prompt:
            i = state['e']
            state['e'] += 1
            if i >= len(extraction_payloads):
                return None, {'status': 'connection_error'}
            return json.dumps(extraction_payloads[i], ensure_ascii=False), {'status': 'success'}
        if _REPAIR_MARKER in prompt:
            i = state['r']
            state['r'] += 1
            if i >= len(repair_texts):
                return None, {'status': 'connection_error'}
            return repair_texts[i], {'status': 'success'}
        return None, {'status': 'connection_error'}
    return fake


def test_insufficient_budget_for_next_call_stops_before_repair(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(chat.time, 'monotonic', clock)
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 100)
    log = []
    # The single extraction call "takes" 50 s -> 50 s left < 60 s minimum.
    monkeypatch.setattr(chat, 'call_ollama', _timed_fake(clock, 50, [_wrong_extraction()], ['修正稿'], log))
    outcome = chat._run_advice_verify_pipeline(_QUESTION, [], _DRAFT_WRONG)
    assert outcome['status'] == 'budget_exceeded'
    assert outcome['stop_reason'] == 'insufficient_budget_for_next_call'
    assert outcome['llm_calls'] == 1
    assert log == ['extract']  # the repair call was never started
    assert '【系統驗證註記】' in outcome['final_text']


def test_enough_budget_lets_the_repair_round_run(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(chat.time, 'monotonic', clock)
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 420)
    log = []
    fixed = {'options': [_full_option(calculations=[_calc('53', '總額約為53萬元')])], 'hard_constraints': []}
    monkeypatch.setattr(chat, 'call_ollama', _timed_fake(
        clock, 80, [_wrong_extraction(), fixed], ['依據報價，總額約為53萬元。'], log))
    outcome = chat._run_advice_verify_pipeline(_QUESTION, [], _DRAFT_WRONG)
    assert log == ['extract', 'repair', 'extract']
    assert outcome['status'] == 'repaired'
    assert outcome['stop_reason'] is None


def test_stop_reason_appears_in_chat_meta_on_budget_exceeded(c, engineer, monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 100)
    log = []
    inner = _timed_fake(clock, 50, [_wrong_extraction()], ['修正稿'], log)

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        if _USER_SUPPLIED_MARKER in prompt:
            return '{}', {'status': 'success'}
        if _FREE_FORM_MARKER in prompt:
            return _DRAFT_WRONG, {'status': 'success'}
        return inner(prompt, timeout, keep_alive)

    monkeypatch.setattr(chat, 'call_ollama', fake)
    # Only the pipeline's own clock is faked (restored immediately after),
    # so the HTTP layer / rest of chat_turn see the real clock.
    real_pipeline = chat._run_advice_verify_pipeline
    real_monotonic = chat.time.monotonic

    def pipeline_with_clock(*a, **k):
        chat.time.monotonic = clock
        try:
            return real_pipeline(*a, **k)
        finally:
            chat.time.monotonic = real_monotonic
    monkeypatch.setattr(chat, '_run_advice_verify_pipeline', pipeline_with_clock)
    data = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': _QUESTION, 'session_id': 'v2c-budget-1', 'use_local_llm': True, 'focus': 'supplier'}).json()
    assert data['advice_verify']['status'] == 'budget_exceeded'
    assert data['advice_verify']['stop_reason'] == 'insufficient_budget_for_next_call'


# ---------------------------------------------------------------------------
# (3) per-round VIOLATION detail
# ---------------------------------------------------------------------------
def test_per_round_violation_summary_has_claim_verifier_binding_and_evidence(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(chat.time, 'monotonic', clock)
    log = []
    monkeypatch.setattr(chat, 'call_ollama', _timed_fake(clock, 1, [_wrong_extraction()], [], log))
    outcome = chat._run_advice_verify_pipeline(_QUESTION, [], _DRAFT_WRONG)
    v = outcome['per_round'][0]['violations']
    assert len(v) == 1
    d = v[0]
    assert set(d) == {'claim', 'verifier', 'option_id', 'binding_status', 'binding_issues', 'evidence'}
    assert d['verifier'] == 'V1' and d['option_id'] == 'O1'
    assert d['claim'] == '方案 O1 的計算「total」：a+b'
    assert d['binding_status'] == 'INPUTS_BOUND_AND_ARITHMETIC_CHECKED'
    assert isinstance(d['binding_issues'], list)
    assert any(e.get('claimed_value') == '60' for e in d['evidence'])
    assert any(e.get('tool') == 'binding.verify_calculation' and 'inputs' in e for e in d['evidence'])
    json.dumps(outcome['per_round'], ensure_ascii=False)  # must stay JSON-serializable


def test_non_v1_violation_detail_has_no_binding_fields():
    rec = {'verifier': 'V2', 'option_id': 'O1', 'claim': 'c', 'verdict': 'VIOLATION', 'reason_code': None,
           'evidence': [{'source_id': 'Q', 'label': 'x', 'value': '1天', 'ref': 'r1'}]}
    d = chat._advice_verify_violation_detail(rec)
    assert d['binding_status'] is None and d['binding_issues'] == []
    assert d['evidence'] == [{'source_id': 'Q', 'label': 'x', 'value': '1天'}]


def test_compact_evidence_keeps_binding_input_rows():
    ev = [{'tool': 'binding.verify_calculation', 'status': 'REJECTED_BINDING', 'issues': ['a: x'], 'value': None,
           'inputs': [{'var': 'a', 'grounded': True, 'stated': '19萬元', 'source': 'user_turn_1', 'used_value': 19.0,
                       'qid': 'Q1', 'how_resolved': 'value'},
                      {'var': 'b', 'grounded': False, 'assumed': True}]}]
    out = chat._advice_verify_compact_evidence(ev)
    assert out[0]['inputs'] == [
        {'var': 'a', 'grounded': True, 'stated': '19萬元', 'source': 'user_turn_1', 'used_value': 19.0,
         'how_resolved': 'value'},
        {'var': 'b', 'grounded': False, 'assumed': True}]
