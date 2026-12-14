"""Package U-2: deterministic check of comparisons in the final verdict."""
from app import chat, config, verdict_check as v


def test_detects_backwards_comparison_with_same_unit():
    w = v.wrong_relations(v.verdict_paragraph('分析……\n最終結論：超支，總價為2,939,543.75元，超過預算328萬元。'))
    assert w and w[0][3] == '2,939,543.75 < 328萬'
    assert v.wrong_relations('最終結論：不可行，37天超過客戶要求的47天') 


def test_correct_or_unit_mismatched_comparisons_are_left_alone():
    for t in ['最終結論：可行，總費用為 72,000 元，小於主管批准的 80,000 元',
              '最終結論：可行，傳輸時間為 5,000 秒，小於限時的 2 小時（7,200 秒）',
              '最終結論：不合格，因實際測得溫度為 −10.56°C，高於規範要求的 −15°C。',
              '最終結論：合格，−18°C 低於 零下15°C。']:
        assert v.wrong_relations(v.verdict_paragraph(t)) == [], t


def test_only_final_paragraph_is_checked():
    assert v.verdict_paragraph('37天超過47天。沒有結論段') == ''


def _run(monkeypatch, replies, flag=True):
    calls = []

    def fake(prompt, timeout=None, **kw):
        calls.append(prompt)
        return replies[min(len(calls) - 1, len(replies) - 1)], {'status': 'success'}

    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', flag)
    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    text, status, _s, ctx = chat._generic_free_form_reply(None, 'p', {'documents': []}, '面積325m²、單價29,900元/坪、預算328萬元，超不超過？')
    return text, ctx, calls


BAD = '計算：325m² = 98.3125 坪，總價 2,939,543.75 元。\n\n最終結論：超支，總價為2,939,543.75元，超過預算328萬元。\n\n（以上部分數字為系統分析時推算）'


def test_repair_replaces_only_the_final_paragraph(monkeypatch):
    good = '最終結論：未超支，總價2,939,543.75元，小於預算328萬元。'
    text, ctx, calls = _run(monkeypatch, [BAD, good])
    assert len(calls) == 2 and '程式逐一核對' in calls[1]
    assert '未超支' in text and '超過預算328萬元' not in text and text.startswith('計算：')
    assert text.rstrip().endswith('（以上部分數字為系統分析時推算）')
    assert ctx['verdict_check']['repaired'] is True


def test_failed_repair_keeps_original(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BAD, '最終結論：超支，2,939,543.75元超過328萬元'])
    assert text == BAD and ctx['verdict_check']['repaired'] is False


def test_flag_off_single_call(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BAD], flag=False)
    assert len(calls) == 1 and text == BAD and 'verdict_check' not in ctx
