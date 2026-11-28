"""Package 7 (a3/pipeline-c): regression tests for the Codex review r1
findings R4 (unresolved violations across repair rounds), R5 (type /
non-finite guards and the pipeline exception boundary) and R8 (absolute
wall-clock deadline).

Every scenario is generic synthetic content (the review's own cost example:
20 + 5 万元 with a draft claiming 30). All model calls are scripted fakes,
except the R8 test that uses a local slow HTTPServer through the real
call_ollama/HTTPX path. No benchmark/holdout case is referenced.
Existing tests are not modified by this file.
"""
import json
import threading
import time
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app import advice_verify as av
from app import chat, config, db, reasoning
from tests.conftest import ROOT

Q = '採購成本20萬元，安裝成本5萬元，請問這筆支出的總額是多少？'
D = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為30萬元。'
D_FIXED = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為25萬元。'
NOTE = '【系統驗證註記】'

_USER_SUPPLIED = '只負責從使用者訊息'
_FREE_FORM = '你是資深的跨領域專案風險分析顧問'
_EXTRACTION = '你是一個資訊抽取器'
_REPAIR = '你之前針對同一個問題寫過一份回覆'


def E(**overrides):
    option = dict(id='O1', summary='方案一', actions=[], claims_feasible='yes', quantities=[], comparisons=[],
                  tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    option.update(overrides)
    return {'options': [option], 'hard_constraints': []}


def calc(result='30', quote='總成本約為30萬元'):
    return {'name': 'total_cost', 'formula': 'a+b',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'unit': '萬元', 'result': result, 'result_unit': '萬元', 'result_draft_quote': quote}


X = E(calculations=[calc()])
FIXED = E(calculations=[calc('25', '總成本約為25萬元')])


def _second_empty():
    return {'options': [], 'hard_constraints': []}


def _second_dropped():
    x = deepcopy(X)
    x['options'][0]['calculations'][0]['formula'] = []
    return x


def _second_unknown():
    x = deepcopy(X)
    x['options'][0]['calculations'][0]['result_draft_quote'] = '完全不在草稿中的引文'
    return x


R4_SECONDS = {'empty': _second_empty, 'dropped': _second_dropped, 'unknown': _second_unknown}


def scripted(extractions, repairs, free_form=D, log=None, on_extract=None):
    """Fake call_ollama: extraction / repair replies consumed in order;
    exhausted -> call failure. Entries may be dicts (JSON-encoded), raw
    strings, or None (call failure)."""
    st = {'e': 0, 'r': 0}

    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        if log is not None:
            log.append((prompt[:40], timeout))
        if _USER_SUPPLIED in prompt:
            return '{}', {'status': 'success'}
        if _REPAIR in prompt:
            i = st['r']
            st['r'] += 1
            v = repairs[i] if i < len(repairs) else None
            return (v, {'status': 'success'}) if v is not None else (None, {'status': 'connection_error'})
        if _EXTRACTION in prompt:
            i = st['e']
            st['e'] += 1
            if on_extract:
                on_extract(i)
            v = extractions[i] if i < len(extractions) else None
            if v is None:
                return None, {'status': 'connection_error'}
            return (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)), {'status': 'success'}
        if _FREE_FORM in prompt:
            return free_form, {'status': 'success'}
        return None, {'status': 'connection_error'}
    return fake


def run_pipeline(monkeypatch, extractions, repairs, **kw):
    monkeypatch.setattr(chat, 'call_ollama', scripted(extractions, repairs, **kw))
    return chat._run_advice_verify_pipeline(Q, [], D)


def post_chat(c, engineer, monkeypatch, extractions, repairs, session_id):
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    monkeypatch.setattr(chat, 'call_ollama', scripted(extractions, repairs))
    resp = c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': Q, 'session_id': session_id, 'use_local_llm': True, 'focus': 'supplier'})
    assert resp.status_code == 200
    data = resp.json()
    conn = db.connect(db.DB_PATH)
    try:
        row = conn.execute('SELECT result_json FROM analyses WHERE id=?', (data['analysis_id'],)).fetchone()
    finally:
        conn.close()
    return data, json.loads(row[0])


# ---------------------------------------------------------------------------
# R4 -- a confirmed VIOLATION is only cleared by a complete PASS re-extraction
# ---------------------------------------------------------------------------
@pytest.mark.parametrize('kind', sorted(R4_SECONDS))
def test_r4_incomplete_second_extraction_keeps_violation_and_note(monkeypatch, kind):
    out = run_pipeline(monkeypatch, [X, R4_SECONDS[kind]()], [D])
    assert out['per_round'][0]['verdict_counts']['VIOLATION'] == 1
    assert out['status'] != 'repaired'
    assert out['note'] and out['note'].startswith(NOTE)
    assert out['final_text'].startswith(NOTE)
    assert out['unresolved_violations'] and out['unresolved_violations'][0]['verifier'] == 'V1'


@pytest.mark.parametrize('kind', sorted(R4_SECONDS))
def test_r4_incomplete_second_extraction_http_and_db_reply_keep_note(c, engineer, monkeypatch, kind):
    data, stored = post_chat(c, engineer, monkeypatch, [X, R4_SECONDS[kind]()], [D], f'r4-{kind}')
    assert data['advice_verify']['status'] != 'repaired'
    assert NOTE in data['reply'] and NOTE in stored['reply']
    assert data['advice_verify']['unresolved_violations']


def test_r4_complete_pass_re_extraction_resolves(c, engineer, monkeypatch):
    data, stored = post_chat(c, engineer, monkeypatch, [X, FIXED], [D_FIXED], 'r4-fixed')
    assert data['advice_verify']['status'] == 'repaired'
    assert NOTE not in data['reply'] and NOTE not in stored['reply']
    assert '25萬元' in data['reply']
    assert 'unresolved_violations' not in data['advice_verify']


def test_r4_claim_missing_from_otherwise_complete_extraction_is_not_resolved(monkeypatch):
    other = E(id='O2', calculations=[])
    out = run_pipeline(monkeypatch, [X, other], [D])
    assert out['status'] == 'downgraded' and out['note']


def test_r4_pass_with_dropped_items_elsewhere_does_not_resolve(monkeypatch):
    second = deepcopy(FIXED)
    second['options'][0]['quantities'] = [{'value': '20', 'unit': '萬元', 'role': 'not_a_role', 'source_quote': 'x'}]
    monkeypatch.setattr(chat, 'call_ollama', scripted([X, second], [D_FIXED]))
    out = chat._run_advice_verify_pipeline(Q, [], D)
    assert out['status'] != 'repaired' and out['note']


def test_r4_update_unresolved_rules():
    rec = {'verifier': 'V1', 'option_id': 'O1', 'claim': 'c', 'verdict': 'VIOLATION', 'reason_code': None,
           'evidence': []}
    key = chat._advice_verify_violation_key(rec)
    start = {key: rec}
    passed = {'results': [{**rec, 'verdict': 'PASS'}]}
    unknown = {'results': [{**rec, 'verdict': 'UNKNOWN', 'reason_code': 'AMBIGUOUS'}]}
    assert chat._advice_verify_update_unresolved(start, passed, True) == {}
    assert key in chat._advice_verify_update_unresolved(start, passed, False)      # incomplete round
    assert key in chat._advice_verify_update_unresolved(start, unknown, True)      # UNKNOWN
    assert key in chat._advice_verify_update_unresolved(start, {'results': []}, True)  # missing
    assert key in chat._advice_verify_update_unresolved(start, None, False)        # failed round
    mixed = {'results': [{**rec, 'verdict': 'PASS'}, {**rec, 'verdict': 'VIOLATION'}]}
    assert key in chat._advice_verify_update_unresolved(start, mixed, True)


def test_r4_candidate_selection_uses_unresolved_set():
    a, b = ('V1', 'O1', 'a'), ('V1', 'O1', 'b')
    cands = [{'result': {'results': []}, 'unresolved_after': {a: 1, b: 1}},
             {'result': {'results': []}, 'unresolved_after': {a: 1, b: 1}},   # own count 0, nothing fixed
             {'result': None, 'unresolved_after': {}},                          # failed round: never chosen
             {'result': {'results': []}, 'unresolved_after': {a: 1}}]
    assert chat._advice_verify_select_candidate(cands) == 3
    assert chat._advice_verify_select_candidate(cands[:3]) == 0                 # tie -> earliest


# ---------------------------------------------------------------------------
# R5 -- type matrix, non-finite numbers, bounded sizes, exception boundary
# ---------------------------------------------------------------------------
_BAD_ENUMS = [[], {}, 1, None, True, 'maybe']


@pytest.mark.parametrize('value', _BAD_ENUMS, ids=repr)
def test_r5_claims_feasible_type_matrix_drops_option_without_exception(value):
    v = av.validate_extraction(E(claims_feasible=value))
    assert v['structurally_valid'] and v['options'] == [] and v['dropped_items'][0]['path'] == 'options[0]'


@pytest.mark.parametrize('value', [[], {}, 3, None], ids=repr)
def test_r5_quantity_role_type_matrix_drops_item(value):
    q = {'value': '20', 'unit': '萬元', 'role': value, 'source_quote': '採購成本20萬元'}
    v = av.validate_extraction(E(quantities=[q]))
    assert v['options'][0]['quantities'] == []
    assert v['dropped_items'][0]['path'] == 'options[0].quantities[0]'


@pytest.mark.parametrize('field', ['claims_meets_deadline', 'claims_shortens_total_duration'])
@pytest.mark.parametrize('value', [{}, [], 1], ids=repr)
def test_r5_v4_claim_fields_type_matrix(field, value):
    v = av.validate_extraction(E(**{field: value}))
    assert v['options'] == []


@pytest.mark.parametrize('value', ['NaN', 'nan', 'Infinity', '-Infinity', 'inf', 'sNaN', float('nan'), float('inf'),
                                   '9' * 65], ids=repr)
def test_r5_non_finite_or_overlong_calculation_result_is_dropped(value):
    v = av.validate_extraction(E(calculations=[calc(result=value)]))
    assert v['options'][0]['calculations'] == []
    assert v['dropped_items'][0]['path'] == 'options[0].calculations[0]'


def test_r5_non_finite_values_in_other_numeric_fields():
    bad_input = calc()
    bad_input['inputs']['a']['value'] = 'Infinity'
    task_bad = {'id': 'T1', 'duration': 'NaN', 'unit': '天', 'after': []}
    mod_bad = {'task_id': 'T1', 'new_duration': float('nan'), 'unit': '天'}
    q_bad = {'value': 'NaN', 'unit': '天', 'role': 'duration', 'source_quote': 'x'}
    v = av.validate_extraction(E(calculations=[bad_input], tasks=[task_bad], modifies_tasks=[mod_bad],
                                 quantities=[q_bad]))
    o = v['options'][0]
    assert o['calculations'] == [] and o['tasks'] == [] and o['modifies_tasks'] == [] and o['quantities'] == []


def test_r5_json_nan_literal_from_parser_is_rejected():
    raw = json.dumps(X).replace('"result": "30"', '"result": NaN')
    obj = av.parse_extraction_output(raw)['obj']
    assert obj['options'][0]['calculations'][0]['result'] != obj['options'][0]['calculations'][0]['result']  # NaN
    out = av.verify_advice(obj, Q, [], D)
    assert out['valid_extraction'] and out['dropped_items'][0]['path'] == 'options[0].calculations[0]'


def test_r5_size_limits():
    many_q = [{'value': '1', 'unit': '天', 'role': 'duration', 'source_quote': 'x'}] * (av._MAX_LIST_ITEMS + 1)
    assert av.validate_extraction(E(quantities=many_q))['options'] == []
    too_many = {'options': [E()['options'][0]] * (av._MAX_OPTIONS + 1), 'hard_constraints': []}
    assert av.validate_extraction(too_many)['structurally_valid'] is False
    long_formula = calc()
    long_formula['formula'] = 'a+' * 300 + 'b'
    assert av.validate_extraction(E(calculations=[long_formula]))['options'][0]['calculations'] == []


@pytest.mark.parametrize('second', [E(claims_feasible=[]), E(calculations=[calc(result='NaN')]),
                                    E(quantities=[{'value': '1', 'unit': '天', 'role': [], 'source_quote': 'x'}]),
                                    E(claims_meets_deadline={})],
                         ids=['enum_list', 'nan_result', 'role_list', 'deadline_dict'])
def test_r5_bad_second_extraction_http_200_and_note_kept(c, engineer, monkeypatch, second):
    data, stored = post_chat(c, engineer, monkeypatch, [X, second], [D], f'r5-{id(second)}')
    assert data['advice_verify']['status'] in ('downgraded', 'budget_exceeded')
    assert NOTE in data['reply'] and NOTE in stored['reply']


def test_r5_exception_inside_pipeline_becomes_pipeline_error_with_note(c, engineer, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError('synthetic failure in repair prompt builder')
    monkeypatch.setattr(reasoning, 'build_repair_prompt_v2', boom)  # package 6: pipeline now calls v2
    data, stored = post_chat(c, engineer, monkeypatch, [X], [], 'r5-boundary')
    av_meta = data['advice_verify']
    assert av_meta['status'] == 'pipeline_error'
    assert av_meta['exception'].startswith('RuntimeError')
    assert NOTE in data['reply'] and NOTE in stored['reply']


def test_r5_verifier_exception_is_a_structured_extraction_failure(monkeypatch):
    real = av.verify_advice
    calls = {'n': 0}

    def flaky(*a, **k):
        calls['n'] += 1
        if calls['n'] == 2:
            raise ArithmeticError('synthetic verifier failure')
        return real(*a, **k)
    monkeypatch.setattr(av, 'verify_advice', flaky)
    out = run_pipeline(monkeypatch, [X, X], [D])
    assert out['status'] == 'downgraded' and out['note']
    assert out['extraction_failure']['failure_kind'] == 'verifier_exception'


def test_r5_exception_before_any_verification_returns_draft(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError('synthetic')
    monkeypatch.setattr(reasoning, 'build_extraction_prompt_v6', boom)  # package 7: pipeline now calls v6
    out = run_pipeline(monkeypatch, [X], [])
    assert out['status'] == 'pipeline_error' and out['note'] is None and out['final_text'] == D


# ---------------------------------------------------------------------------
# R8 -- absolute wall-clock deadline
# ---------------------------------------------------------------------------
class _SlowReply(BaseHTTPRequestHandler):
    body = json.dumps({'response': '{"options":[],"hard_constraints":[]}'}).encode()

    def log_message(self, *args):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length', 0)))
        self.send_response(200)
        self.send_header('Content-Length', str(len(self.body)))
        self.end_headers()
        try:
            for i in range(0, len(self.body), 4):
                self.wfile.write(self.body[i:i + 4])
                self.wfile.flush()
                time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError):
            pass


def test_r8_trickling_http_response_cannot_exceed_the_budget(monkeypatch):
    server = HTTPServer(('127.0.0.1', 0), _SlowReply)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        monkeypatch.setattr(config, 'OLLAMA_URL', f'http://127.0.0.1:{server.server_port}')
        monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 0.3)
        monkeypatch.setattr(config, 'ADVICE_MIN_CALL_SECONDS', 0)
        t0 = time.monotonic()
        out = chat._run_advice_verify_pipeline('問題', [], '沒有數字的草稿。')
        wall = time.monotonic() - t0
    finally:
        server.shutdown()
        server.server_close()
    # the trickle alone needs ~0.5 s; the pipeline must stop near 0.3 s
    assert wall < 0.45, wall
    assert out['status'] == 'budget_exceeded'
    assert out['stop_reason'] == 'hard_deadline'
    assert out['final_text'] == '沒有數字的草稿。'


def test_r8_slow_fake_call_is_capped_and_later_violation_note_kept(monkeypatch):
    def slow_second(i):
        if i == 1:
            time.sleep(1.0)
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 0.4)
    monkeypatch.setattr(config, 'ADVICE_MIN_CALL_SECONDS', 0)
    t0 = time.monotonic()
    out = run_pipeline(monkeypatch, [X, FIXED], [D_FIXED], on_extract=slow_second)
    assert time.monotonic() - t0 < 0.8
    assert out['status'] == 'budget_exceeded' and out['stop_reason'] == 'hard_deadline'
    assert out['note'] and out['final_text'].startswith(NOTE)   # round-0 violation still reported


class _Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_r8_result_returned_after_deadline_is_discarded(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(chat.time, 'monotonic', clock)
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 100)
    monkeypatch.setattr(config, 'ADVICE_MIN_CALL_SECONDS', 0)

    def advance(i):
        clock.t += 150
    out = run_pipeline(monkeypatch, [X], [], on_extract=advance)
    assert out['status'] == 'budget_exceeded' and out['stop_reason'] == 'deadline_after_call'
    assert out['per_round'] == [] and out['note'] is None


def test_r8_deadline_rechecked_after_verification(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(chat.time, 'monotonic', clock)
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 100)
    monkeypatch.setattr(config, 'ADVICE_MIN_CALL_SECONDS', 0)
    real = av.verify_advice

    def slow_verify(*a, **k):
        result = real(*a, **k)
        clock.t += 150
        return result
    monkeypatch.setattr(av, 'verify_advice', slow_verify)
    log = []
    out = run_pipeline(monkeypatch, [X, FIXED], [D_FIXED], log=log)
    assert out['status'] == 'budget_exceeded' and out['stop_reason'] == 'deadline_after_verify'
    assert out['note'] and len(log) == 1          # no repair call after the deadline


def test_r8_each_call_timeout_is_bounded_by_remaining_budget(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(chat.time, 'monotonic', clock)
    monkeypatch.setattr(config, 'ADVICE_BUDGET_SECONDS', 100)
    monkeypatch.setattr(config, 'ADVICE_MIN_CALL_SECONDS', 0)
    log = []

    def advance(i):
        clock.t += 30
    run_pipeline(monkeypatch, [X, X, X], [D, D], log=log, on_extract=advance)
    timeouts = [t for _, t in log]
    assert timeouts and all(0 < t <= 100 for t in timeouts)
    assert timeouts == sorted(timeouts, reverse=True)   # shrinks as the deadline approaches
