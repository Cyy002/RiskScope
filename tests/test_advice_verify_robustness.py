"""Assignment 3 package 2b: robustness of the advice-verify extraction step.

Covers (a) raw-output parsing (<think> blocks, markdown ```json fences,
first complete top-level object), (b) item-level fail-closed validation
(a malformed item is dropped and never produces a verdict, the rest of the
option is still verified), (c) whole-extraction invalidity is unchanged for
non-objects / non-array options, and (d) the extraction_invalid diagnostics
chat.py records in result_json's 'advice_verify' field.

All content here is generic, hand-written synthetic text (a materials/
processing cost example); it does not reuse any benchmark or holdout case.
All model calls are a scripted fake -- no real Ollama connection is made.
Existing tests are not modified by this file.
"""
import json

from app import advice_verify as av
from app import chat, config, db
from tests.conftest import ROOT

_QUESTION = '材料費19萬元，加工費34萬元，預算上限57萬元，請確認總支出是否在預算內。'
_DRAFT = '總支出為材料費19萬元加加工費34萬元，合計53萬元，低於預算上限57萬元。'


def _option(option_id='O1', **overrides):
    opt = {'id': option_id, 'summary': '依現有報價執行', 'actions': ['確認報價'], 'claims_feasible': 'yes',
           'quantities': [], 'comparisons': [], 'tasks': [], 'assumptions': [],
           'calculations': [], 'modifies_tasks': []}
    opt.update(overrides)
    return opt


def _good_calc():
    return {'name': 'total', 'formula': 'a+b',
            'inputs': {'a': {'value': '19', 'unit': '萬元', 'meaning': '材料費'},
                       'b': {'value': '34', 'unit': '萬元', 'meaning': '加工費'}},
            'unit': '萬元'}


def _bad_calc():
    # 'formula' missing and an input without 'meaning' -> malformed item.
    return {'name': 'broken_calc', 'unit': '萬元',
            'inputs': {'a': {'value': '19', 'unit': '萬元'}}}


def _budget_comparison():
    return {'left': 'total', 'op': '<=', 'right': '57萬元'}


def _extraction(options, hard_constraints=None):
    return {'options': options, 'hard_constraints': hard_constraints or []}


# ---------------------------------------------------------------------------
# (a) parse_extraction_output
# ---------------------------------------------------------------------------
def test_json_wrapped_after_think_block_is_parsed():
    payload = _extraction([_option()])
    raw = '<think>先列出欄位，例如 {"draft": true} 這種格式。</think>\n' + json.dumps(payload, ensure_ascii=False)
    out = av.parse_extraction_output(raw)
    assert out['failure_kind'] is None
    assert out['obj'] == payload


def test_json_inside_markdown_fence_is_parsed():
    payload = _extraction([_option()])
    raw = '以下是抽取結果：\n```json\n' + json.dumps(payload, ensure_ascii=False, indent=2) + '\n```\n以上。'
    out = av.parse_extraction_output(raw)
    assert out['failure_kind'] is None
    assert out['obj'] == payload


def test_first_complete_top_level_object_is_taken_and_braces_in_strings_are_ignored():
    payload = _extraction([_option(summary='含有 } 與 { 符號的摘要')])
    raw = '說明 {不是JSON} 之後：' + json.dumps(payload, ensure_ascii=False) + ' 尾註 {"other": 1}'
    out = av.parse_extraction_output(raw)
    assert out['obj'] == payload


def test_truncated_object_is_json_parse_failure():
    raw = json.dumps(_extraction([_option()]), ensure_ascii=False)[:-5]
    out = av.parse_extraction_output(raw)
    assert out['obj'] is None
    assert out['failure_kind'] == 'json_parse'


def test_top_level_array_is_schema_failure():
    out = av.parse_extraction_output('[{"options": []}]')
    assert out['obj'] is None
    assert out['failure_kind'] == 'schema'


# ---------------------------------------------------------------------------
# (b) item-level fail-closed
# ---------------------------------------------------------------------------
def test_bad_calculation_does_not_affect_other_comparison_in_same_option():
    baseline = av.verify_advice(_extraction([_option(calculations=[_good_calc()],
                                                     comparisons=[_budget_comparison()])]),
                                _QUESTION, [], _DRAFT)
    with_bad = av.verify_advice(_extraction([_option(calculations=[_bad_calc(), _good_calc()],
                                                     comparisons=[_budget_comparison()])]),
                                _QUESTION, [], _DRAFT)
    assert baseline['valid_extraction'] is True and with_bad['valid_extraction'] is True
    assert baseline['results'] == with_bad['results']
    v2 = [r for r in with_bad['results'] if r['verifier'] == 'V2']
    assert len(v2) == 1 and v2[0]['verdict'] == 'PASS'
    assert [d['path'] for d in with_bad['dropped_items']] == ['options[0].calculations[0]']
    assert with_bad['validation_errors']


def test_dropped_items_never_produce_a_verdict():
    bad_quantity = {'value': '19', 'unit': '萬元', 'role': 'not_a_role', 'source_quote': '材料費19萬元'}
    bad_comparison = {'left': '19萬元', 'right': '57萬元'}  # 'op' missing
    extraction = _extraction([
        _option('O1', calculations=[_bad_calc(), _good_calc()],
                quantities=[bad_quantity], comparisons=[bad_comparison, _budget_comparison()]),
        _option('O2', summary=None),  # option-level field malformed -> whole option dropped
    ])
    out = av.verify_advice(extraction, _QUESTION, [], _DRAFT)
    assert out['valid_extraction'] is True
    paths = {d['path'] for d in out['dropped_items']}
    assert paths == {'options[0].calculations[0]', 'options[0].quantities[0]',
                     'options[0].comparisons[0]', 'options[1]'}
    assert all(r['option_id'] != 'O2' for r in out['results'])
    assert not any('broken_calc' in r['claim'] for r in out['results'])
    assert not any(r['verifier'] == 'V3' for r in out['results'])
    v2_claims = [r['claim'] for r in out['results'] if r['verifier'] == 'V2']
    assert v2_claims == ['方案 O1 的比較聲稱：total <= 57萬元']


def test_one_bad_task_drops_the_whole_task_set_of_that_option():
    good_task = {'id': 'T1', 'duration': '3', 'unit': '天', 'after': []}
    bad_task = {'id': 'T2', 'duration': '4', 'unit': '天', 'after': ['T1']}  # plain-string edge not accepted
    v = av.validate_extraction(_extraction([_option(tasks=[good_task, bad_task],
                                                    modifies_tasks=[{'task_id': 'T1', 'new_duration': '2', 'unit': '天'}])]))
    assert v['structurally_valid'] is True
    assert v['options'][0]['tasks'] == [] and v['options'][0]['modifies_tasks'] == []
    assert {d['path'] for d in v['dropped_items']} == {
        'options[0].tasks[0]', 'options[0].tasks[1]', 'options[0].modifies_tasks[0]'}


def test_validate_extraction_does_not_mutate_input():
    extraction = _extraction([_option(calculations=[_bad_calc(), _good_calc()])])
    snapshot = json.dumps(extraction, sort_keys=True, ensure_ascii=False)
    av.validate_extraction(extraction, _QUESTION, [])
    assert json.dumps(extraction, sort_keys=True, ensure_ascii=False) == snapshot


# ---------------------------------------------------------------------------
# (c) whole-extraction invalidity
# ---------------------------------------------------------------------------
def test_non_object_is_still_extraction_invalid():
    for bad in ([1, 2], 'text', None):
        out = av.verify_advice(bad, _QUESTION, [], _DRAFT)
        assert out['valid_extraction'] is False and out['failure_kind'] == 'schema'
        assert out['results'] == []


def test_options_not_array_is_still_extraction_invalid():
    out = av.verify_advice({'options': {'O1': {}}, 'hard_constraints': []}, _QUESTION, [], _DRAFT)
    assert out['valid_extraction'] is False and out['failure_kind'] == 'schema'
    assert out['results'] == []
    assert any('options' in e for e in out['validation_errors'])


# ---------------------------------------------------------------------------
# (d) chat.py diagnostics
# ---------------------------------------------------------------------------
_FREE_FORM_REPLY_MARKER = '你是資深的跨領域專案風險分析顧問'
_ADVICE_EXTRACTION_MARKER = '你是一個資訊抽取器'
_EXTRACT_USER_SUPPLIED_MARKER = '只負責從使用者訊息'


def _fake_ollama(draft, extraction_raw):
    def fake(prompt, timeout=30, keep_alive='10m', options=None):
        if _EXTRACT_USER_SUPPLIED_MARKER in prompt:
            return '{}', {'status': 'success', 'elapsed_seconds': 0.01}
        if _ADVICE_EXTRACTION_MARKER in prompt:
            return extraction_raw, {'status': 'success', 'elapsed_seconds': 0.01}
        if _FREE_FORM_REPLY_MARKER in prompt:
            return draft, {'status': 'success', 'elapsed_seconds': 0.01}
        return None, {'status': 'connection_error'}
    return fake


def _post(c, engineer, session_id):
    return c.post(f'{ROOT}/chat', headers=engineer, json={
        'message': '這筆材料與加工支出是否需要重新評估？目前沒有進一步資料。',
        'session_id': session_id, 'use_local_llm': True, 'focus': 'supplier'}).json()


def _stored_advice_verify(analysis_id):
    conn = db.connect(db.DB_PATH)
    try:
        row = conn.execute('SELECT result_json FROM analyses WHERE id=?', (analysis_id,)).fetchone()
    finally:
        conn.close()
    return json.loads(row[0])['advice_verify']


_SIMPLE_DRAFT = '核心問題：支出是否需要重新評估。已知事實：目前沒有進一步資料。建議：持續追蹤。'


def test_json_parse_failure_diagnostics_are_recorded(c, engineer, monkeypatch):
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    raw = '模型回覆不是 JSON：' + '甲' * 2500
    monkeypatch.setattr(chat, 'call_ollama', _fake_ollama(_SIMPLE_DRAFT, raw))
    data = _post(c, engineer, 'robust-parse-1')
    assert data['advice_verify']['status'] == 'extraction_invalid'
    public = data['advice_verify']['extraction_failure']
    assert public['failure_kind'] == 'json_parse'
    assert 'raw_output_head' not in public  # raw text is persisted only, never returned
    stored = _stored_advice_verify(data['analysis_id'])['extraction_failure']
    assert stored['failure_kind'] == 'json_parse'
    assert stored['raw_output_head'] == raw[:2000]
    assert stored['raw_output_chars'] == len(raw)
    assert stored['validation_errors'] == []


def test_schema_failure_diagnostics_keep_first_ten_validation_errors(c, engineer, monkeypatch):
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    payload = {'options': [{'id': f'O{i}'} for i in range(15)], 'hard_constraints': []}
    raw = json.dumps(payload)
    monkeypatch.setattr(chat, 'call_ollama', _fake_ollama(_SIMPLE_DRAFT, raw))
    data = _post(c, engineer, 'robust-schema-1')
    assert data['advice_verify']['status'] == 'extraction_invalid'
    stored = _stored_advice_verify(data['analysis_id'])['extraction_failure']
    assert stored['failure_kind'] == 'schema'
    assert len(stored['validation_errors']) == 10
    assert stored['validation_error_count'] > 10
    assert stored['validation_errors'][0].startswith('options[0]')
    assert stored['raw_output_head'] == raw[:2000]


def test_non_object_extraction_in_chat_is_extraction_invalid_with_schema_kind(c, engineer, monkeypatch):
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    monkeypatch.setattr(chat, 'call_ollama', _fake_ollama(_SIMPLE_DRAFT, '[]'))
    data = _post(c, engineer, 'robust-array-1')
    assert data['reply'].endswith(_SIMPLE_DRAFT)  # draft unmodified (a focus notice may precede it)
    assert data['advice_verify']['status'] == 'extraction_invalid'
    assert data['advice_verify']['extraction_failure']['failure_kind'] == 'schema'


def test_fenced_extraction_with_think_block_is_accepted_in_chat(c, engineer, monkeypatch):
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    payload = _extraction([_option()])
    raw = '<think>整理中</think>\n```json\n' + json.dumps(payload, ensure_ascii=False) + '\n```'
    monkeypatch.setattr(chat, 'call_ollama', _fake_ollama(_SIMPLE_DRAFT, raw))
    data = _post(c, engineer, 'robust-fence-1')
    assert data['advice_verify']['status'] == 'no_violation'
    assert 'extraction_failure' not in data['advice_verify']


def test_dropped_items_are_reported_in_meta(c, engineer, monkeypatch):
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', True)
    payload = _extraction([_option(calculations=[_bad_calc()])])
    monkeypatch.setattr(chat, 'call_ollama', _fake_ollama(_SIMPLE_DRAFT, json.dumps(payload, ensure_ascii=False)))
    data = _post(c, engineer, 'robust-drop-1')
    assert data['advice_verify']['status'] == 'no_violation'
    assert data['advice_verify']['dropped_items'][0]['path'] == 'options[0].calculations[0]'
    assert data['advice_verify']['dropped_items'][0]['round'] == 0


def test_flag_off_has_no_advice_verify_key(c, engineer, monkeypatch):
    monkeypatch.setattr(config, 'RS_ADVICE_VERIFY', False)
    monkeypatch.setattr(chat, 'call_ollama', _fake_ollama(_SIMPLE_DRAFT, 'not json'))
    data = _post(c, engineer, 'robust-off-1')
    assert 'advice_verify' not in data
    conn = db.connect(db.DB_PATH)
    try:
        row = conn.execute('SELECT result_json FROM analyses WHERE id=?', (data['analysis_id'],)).fetchone()
    finally:
        conn.close()
    assert 'advice_verify' not in json.loads(row[0])
