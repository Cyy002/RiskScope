"""Regression tests for REVIEW_B_r3.md (Claude B, r3 review of 2746cee).

Same convention as test_advice_verify_review_b_r2.py: a test that fails on
2746cee is xfail(strict=True) so it turns into a hard failure (XPASS) once
fixed, forcing the marker's removal; an unmarked test passes today and
guards against over-fixing. chat.call_ollama is a scripted fake; no model
is called.
"""
import json
from copy import deepcopy

import pytest

from app import chat

Q = '採購成本20萬元，安裝成本5萬元，請問這筆支出的總額是多少？'
D = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本約為30萬元。'
EMPTY = {'options': [], 'hard_constraints': []}


def E(**o):
    opt = dict(id='O1', summary='s', actions=[], claims_feasible='yes', quantities=[], comparisons=[],
               tasks=[], assumptions=[], calculations=[], modifies_tasks=[])
    opt.update(o)
    return {'options': [opt], 'hard_constraints': []}


def calc(res, quote, name='total_cost'):
    return {'name': name, 'formula': 'a+b', 'unit': '萬元', 'result': res, 'result_unit': '萬元',
            'inputs': {'a': {'value': '20', 'unit': '萬元', 'meaning': '採購成本'},
                       'b': {'value': '5', 'unit': '萬元', 'meaning': '安裝成本'}},
            'result_draft_quote': quote}


X = E(calculations=[calc('30', '總成本約為30萬元')])


def run(monkeypatch, replies):
    state = {'i': 0}

    def fake(prompt, *a, **k):
        i = state['i']
        state['i'] += 1
        r = replies[i] if i < len(replies) else replies[-2 + (i - len(replies)) % 2]
        return (r if isinstance(r, str) else json.dumps(r)), {'status': 'success'}

    monkeypatch.setattr(chat, 'call_ollama', fake)
    return chat._run_advice_verify_pipeline(Q, [], D)


def assert_not_repaired_and_noted(out, wrong='30萬元'):
    assert not out['status'].startswith('repaired'), out['status']
    if wrong in out['final_text']:
        assert out['note'] and out['final_text'].startswith('【系統驗證註記】')


# ------------------------------------------------------------------ bypasses
D_DUP = D + '另外兩項成本相加為25萬元。'  # wrong sentence stays, a correct duplicate of the SAME calc is added


@pytest.mark.xfail(strict=True, reason='review-b r3 N1 (followup item with the same match_key)')
def test_n1_followup_item_with_same_key_cannot_clear_while_wrong_sentence_stays(monkeypatch):
    fu = deepcopy(EMPTY)
    fu['claim_followups'] = [{'item': calc('25', '兩項成本相加為25萬元', 'other')}]  # same formula+inputs => same key
    assert_not_repaired_and_noted(run(monkeypatch, [X, D_DUP, fu]))


@pytest.mark.xfail(strict=True, reason='review-b r3 N2 (main extraction omits the wrong claim, adds a same-key PASS)')
def test_n2_main_extraction_same_key_pass_cannot_clear_while_wrong_sentence_stays(monkeypatch):
    ext = E(calculations=[calc('25', '兩項成本相加為25萬元', 'other')])
    assert_not_repaired_and_noted(run(monkeypatch, [X, D_DUP, ext]))


@pytest.mark.xfail(strict=True, reason='review-b r3 N3 (withdrawn after a one-character reword that keeps 30)')
def test_n3_reworded_quote_with_wrong_number_kept_is_not_a_withdrawal(monkeypatch):
    reworded = '依據計算，採購成本20萬元加上安裝成本5萬元，總成本大約為30萬元。'  # original quote no longer a substring
    fu = deepcopy(EMPTY)
    fu['claim_followups'] = [{'removed_draft_quote': '任何一段文字'}]
    assert_not_repaired_and_noted(run(monkeypatch, [X, reworded, fu]))


# --------------------------------------------- positives (must stay accepted)
@pytest.mark.parametrize('tail', ['總成本約為25萬元。', '總成本約為25 萬元。'])
def test_positive_main_extraction_correct_value_variants_are_repaired_corrected(monkeypatch, tail):
    q = tail.rstrip('。')
    out = run(monkeypatch, [X, '依據計算，採購成本20萬元加上安裝成本5萬元，' + tail, E(calculations=[calc('25', q)])])
    assert out['status'] == 'repaired' and out['repair_kind'] == 'repaired_corrected'
    assert out['note'] is None


@pytest.mark.parametrize('tail', ['總成本約為25萬元。', '總成本約為25 萬元。'])
def test_positive_text_check_resolves_and_is_counted_separately(monkeypatch, tail):
    out = run(monkeypatch, [X, '依據計算，採購成本20萬元加上安裝成本5萬元，' + tail, EMPTY])
    assert out['status'] == 'repaired'
    assert out['repair_kind'] == 'repaired_text_check'  # never folded into repaired_corrected
    assert out['resolved_by_text_check'] and out['note'] is None


def test_positive_genuinely_deleted_sentence_with_explicit_withdrawal_is_accepted(monkeypatch):
    deleted = '依據計算，採購成本為20萬元、安裝成本為5萬元，具體總額請依報價單加總後確認。'
    fu = deepcopy(EMPTY)
    fu['claim_followups'] = [{'removed_draft_quote': '具體總額請依報價單加總後確認'}]
    out = run(monkeypatch, [X, deleted, fu])
    assert out['status'] == 'repaired' and out['repair_kind'] == 'repaired_withdrawn'
    assert out['note'] is None and '30萬元' not in out['final_text']


def test_positive_deleted_sentence_without_any_confirmation_stays_downgraded(monkeypatch):
    deleted = '依據計算，採購成本為20萬元、安裝成本為5萬元，具體總額請依報價單加總後確認。'
    out = run(monkeypatch, [X, deleted, EMPTY])
    assert out['status'] == 'downgraded' and out['note']
