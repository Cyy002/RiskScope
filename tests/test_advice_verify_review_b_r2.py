"""Regression tests for the findings of ai_progress/ASSIGNMENT3/reviews/
REVIEW_B_r2.md (Claude B, r2 review of cbaebc0; re-checked on bfbd5d6).

Every test asserts the behaviour that must hold AFTER the fix. Tests that
fail on bfbd5d6 are marked xfail(strict=True): once the fix lands they
XPASS, which strict mode reports as a failure, so the marker has to be
removed deliberately. Tests without a marker pass today and guard against
over-fixing. No model is ever called: chat.call_ollama is replaced by a
scripted fake, the rest of the pipeline (prompts, parser, V1-V5, selection,
note) is real.
"""
import json
import re
import threading
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app import advice_verify as av, chat, config, llm_client


def E(**o):
    opt = dict(id='O1', summary='s', actions=[], claims_feasible='yes', quantities=[], comparisons=[],
               tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    opt.update(o)
    return {'options': [opt], 'hard_constraints': []}


EMPTY = {'options': [], 'hard_constraints': []}


def pipeline(monkeypatch, Q, D, replies):
    """Scripted model: replies are consumed in call order (extraction,
    repair, extraction, ...); once exhausted the last two alternate."""
    state = {'i': 0}

    def fake(prompt, *a, **k):
        i = state['i']
        state['i'] += 1
        r = replies[i] if i < len(replies) else replies[-2 + (i - len(replies)) % 2]
        return (r if isinstance(r, str) else json.dumps(r)), {'status': 'success'}

    monkeypatch.setattr(chat, 'call_ollama', fake)
    return chat._run_advice_verify_pipeline(Q, [], D)


Q = '採購成本20萬元，安裝成本5萬元，請問這筆支出的總額是多少？'
D = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為30萬元。'


def calc(res, quote, name='total_cost'):
    return {'name': name, 'formula': 'a+b', 'unit': '萬元', 'result': res, 'result_unit': '萬元',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'result_draft_quote': quote}


X = E(calculations=[calc('30', '總成本約為30萬元')])


def assert_not_repaired_and_noted(out, wrong):
    assert not out['status'].startswith('repaired'), out['status']
    if wrong in out['final_text']:
        assert out['note'], 'wrong value still in final text but no note'
        assert out['final_text'].startswith('【系統驗證註記】')


# ---------------------------------------------------------------- B1
@pytest.mark.xfail(strict=True, reason='review-b r2 B1a')
def test_b1a_followup_removed_quote_cannot_clear_a_redetected_violation(monkeypatch):
    x2 = deepcopy(X)
    x2['claim_followups'] = [{'removed_draft_quote': '採購成本20萬元加上安裝成本5萬元'}]  # any sentence of the draft
    out = pipeline(monkeypatch, Q, D, [X, D, x2])  # repair returns the wrong draft unchanged
    assert out['status'] == 'downgraded'
    assert_not_repaired_and_noted(out, '30萬元')


@pytest.mark.xfail(strict=True, reason='review-b r2 B1b')
def test_b1b_followup_item_for_a_different_calc_cannot_clear_the_claim(monkeypatch):
    d2 = D + '另外兩項成本相加為25萬元。'  # wrong sentence still present
    x3 = E(calculations=[calc('30', '總成本約為30萬元'), calc('25', '兩項成本相加為25萬元', 'other')])
    x3['claim_followups'] = [{'item': calc('25', '兩項成本相加為25萬元', 'other')}]
    out = pipeline(monkeypatch, Q, D, [X, d2, x3])
    assert out['status'] == 'downgraded'
    assert_not_repaired_and_noted(out, '30萬元')


# ---------------------------------------------------------------- B2
@pytest.mark.xfail(strict=True, reason='review-b r2 B2')
def test_b2_text_check_does_not_treat_12_5_as_resolving_2_5(monkeypatch):
    q = '設備費用1.2萬元，安裝費用1.3萬元，請問合計？'
    d = '設備費用1.2萬元加安裝費用1.3萬元，合計費用約為8萬元。'
    c = {'name': 'sum', 'formula': 'a+b', 'unit': '萬元', 'result': '8', 'result_unit': '萬元',
         'inputs': {'a': {'value': '1.2', 'unit': '萬元', 'meaning': '設備費用'},
                    'b': {'value': '1.3', 'unit': '萬元', 'meaning': '安裝費用'}},
         'result_draft_quote': '合計費用約為8萬元'}
    rep = '設備費用1.2萬元加安裝費用1.3萬元，合計費用約為12.5萬元。'  # still wrong (should be 2.5)
    out = pipeline(monkeypatch, q, d, [E(calculations=[c]), rep, EMPTY])
    assert out['resolved_by_text_check'] == []
    assert_not_repaired_and_noted(out, '12.5萬元')


# ---------------------------------------------------------------- B3
@pytest.mark.xfail(strict=True, reason='review-b r2 B3 (digit-less quote)')
def test_b3_unchanged_draft_digitless_quote_cannot_resolve(monkeypatch):
    s = E(calculations=[calc('25', '依據計算，總成本約為')])
    out = pipeline(monkeypatch, Q, D, [X, D, s])  # repair returns D unchanged
    assert out['status'] == 'downgraded'
    assert_not_repaired_and_noted(out, '30萬元')


@pytest.mark.xfail(strict=True, reason='review-b r2 B3 (quote not in draft)')
def test_b3_unchanged_draft_quote_not_in_draft_cannot_resolve(monkeypatch):
    s = E(calculations=[calc('25', '總成本約為25萬元')])  # sentence never appears in D
    out = pipeline(monkeypatch, Q, D, [X, D, s])
    assert out['status'] == 'downgraded'
    assert_not_repaired_and_noted(out, '30萬元')


# ---------------------------------------------------------------- B4
def _weeks_days(result):
    q = '設計工期2週，測試工期3天。'
    d = f'總工期為{result}天。'
    c = {'name': '總工期', 'formula': 'a+b', 'unit': '天', 'result': result, 'result_unit': '天',
         'inputs': {'a': {'value': '2', 'unit': '週', 'meaning': '設計工期'},
                    'b': {'value': '3', 'unit': '天', 'meaning': '測試工期'}},
         'result_draft_quote': f'總工期為{result}天'}
    return av.verify_advice(E(calculations=[c]), q, [], d)['results']


@pytest.mark.xfail(strict=True, reason='review-b r2 B4')
def test_b4_correct_mixed_unit_sum_is_not_a_violation():
    verdicts = [r['verdict'] for r in _weeks_days('17')]
    assert 'VIOLATION' not in verdicts


def test_b4_control_genuinely_wrong_mixed_unit_sum_is_still_a_violation():
    verdicts = [r['verdict'] for r in _weeks_days('10')]  # 2週+3天 is 17天, not 10
    assert 'VIOLATION' in verdicts


# ---------------------------------------------------------------- B5
@pytest.mark.xfail(strict=True, reason='review-b r2 B5')
def test_b5_text_check_resolves_letter_variable_integer_result():
    rec = av.verify_advice(X, Q, [], D)['results'][0]
    assert rec['verdict'] == 'VIOLATION'
    fixed = '採購成本20萬元加上安裝成本5萬元，總成本約為25萬元。'
    assert av.text_check_resolves_claim(rec, fixed)[0] is True


# ---------------------------------------------------------------- B6
_NOISE = re.compile(r'\d\.\d{9,}')  # 0.30000000000000004 / 3.3000000000000003 style


@pytest.mark.xfail(strict=True, reason='review-b r2 B6 (V1)')
def test_b6_note_has_no_float_noise_v1():
    q = '甲項工期0.1天，乙項工期0.2天，請問合計？'
    d = '甲項工期0.1天加乙項工期0.2天，合計工期約為0.5天。'
    c = {'name': 'sum', 'formula': 'a+b', 'unit': '天', 'result': '0.5', 'result_unit': '天',
         'inputs': {'a': {'value': '0.1', 'unit': '天', 'meaning': '甲項工期'},
                    'b': {'value': '0.2', 'unit': '天', 'meaning': '乙項工期'}},
         'result_draft_quote': '合計工期約為0.5天'}
    recs = [r for r in av.verify_advice(E(calculations=[c]), q, [], d)['results'] if r['verdict'] == 'VIOLATION']
    assert recs, 'precondition: the wrong 0.5 is a violation'
    assert not _NOISE.search(chat._advice_verify_note(recs))


@pytest.mark.xfail(strict=True, reason='review-b r2 B6 (V4)')
def test_b6_note_has_no_float_noise_v4():
    q = '任務A工期1.1天，任務B工期2.2天，期限3天。'
    d = '任務A完成後才開始任務B，兩項依序完成可以趕上3天期限。'
    x = E(tasks=[{'id': 'A', 'duration': '1.1', 'unit': '天', 'after': []},
                 {'id': 'B', 'duration': '2.2', 'unit': '天',
                  'after': [{'id': 'A', 'draft_quote': '任務A完成後才開始任務B'}]}],
          quantities=[{'value': '3', 'unit': '天', 'role': 'deadline', 'source_quote': '期限3天'}],
          claims_meets_deadline='yes', claims_meets_deadline_draft_quote='兩項依序完成可以趕上3天期限')
    recs = [r for r in av.verify_advice(x, q, [], d)['results'] if r['verdict'] == 'VIOLATION']
    assert recs, 'precondition: 1.1+2.2 > 3 is a violation'
    assert not _NOISE.search(chat._advice_verify_note(recs))


# ---------------------------------------------------------------- B7
@pytest.mark.xfail(strict=True, reason='review-b r2 B7')
def test_b7_call_ollama_http_error_diag_keys_match_822b9f9(monkeypatch):
    class Err(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers.get('Content-Length', 0)))
            self.send_response(500)
            self.send_header('Content-Length', '0')
            self.end_headers()

    srv = HTTPServer(('127.0.0.1', 0), Err)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        monkeypatch.setattr(config, 'OLLAMA_URL', f'http://127.0.0.1:{srv.server_port}')
        text, diag = llm_client.call_ollama('x', timeout=5)
    finally:
        srv.shutdown()
        srv.server_close()
    assert text is None
    assert diag == {'status': 'http_error', 'detail': 'HTTP 500'}  # exactly what 822b9f9 returned


# ------------------------------------------------- positives (must stay accepted)
def test_positive_genuine_correction_via_main_reextraction_is_accepted(monkeypatch):
    rep = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為25萬元。'
    out = pipeline(monkeypatch, Q, D, [X, rep, E(calculations=[calc('25', '總成本約為25萬元')])])
    assert out['status'] == 'repaired'
    assert out['note'] is None
    assert '25萬元' in out['final_text'] and '30萬元' not in out['final_text']


def test_positive_followup_item_for_the_same_claim_is_accepted(monkeypatch):
    rep = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為25萬元。'
    ext = deepcopy(EMPTY)  # main re-extraction omits the claim entirely
    ext['claim_followups'] = [{'item': calc('25', '總成本約為25萬元')}]
    out = pipeline(monkeypatch, Q, D, [X, rep, ext])
    assert out['status'] == 'repaired'
    assert out['note'] is None
    assert '30萬元' not in out['final_text']


def test_positive_still_wrong_and_redetected_stays_downgraded_with_note(monkeypatch):
    out = pipeline(monkeypatch, Q, D, [X, D, X])
    assert out['status'] == 'downgraded'
    assert out['note'] and out['final_text'].startswith('【系統驗證註記】')
    assert '30萬元' in out['final_text']
