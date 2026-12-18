"""Package U-7: deterministic check of the model's own × / ÷ arithmetic."""
from app import arith_check as a, chat, config


def test_detects_wrong_products_and_formats_like_the_model():
    assert a.wrong_equations('年費 = 1,280 × 12 × 9 = 153,600 元') == [('1,280 × 12 × 9 = 153,600', '153,600', '138,240')]
    assert a.wrong_equations('總價 11,850 × 58 = 428,966 元')[0][2] == '687,300'
    assert a.wrong_equations('260 × 121 ÷ 400 = 76.25 坪')[0][2] == '78.65'


def test_correct_or_unparseable_equations_are_left_alone():
    for t in ['1,280 × 12 × 9 = 138,240', '29 × 10 × 4 = 1160', '總工時 = 29 天 × 10 小時/天 × 4 人 = 1,160',
              '(37 − 32) × 5/9 = 2.78', '1 + 10% = 1.1', '0.5 × 10¹² × 8 = 4 × 10¹²', '5 × 0.125 GB × 3600秒 = 6.25',
              '290 ÷ 3.3058 = 87.73 坪 × 21,500 = 1,886,079', '7 × 8 × 23\\n= 7 × 184 = 1,288']:
        assert a.wrong_equations(t) == [], t


def _run(monkeypatch, replies):
    calls = []

    def fake(prompt, timeout=None, **kw):
        calls.append(prompt)
        return replies[len(calls) - 1], {'status': 'success'}

    monkeypatch.setattr(config, 'RS_ARITH_CHECK', True)
    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', False)
    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    text, status, _s, ctx = chat._generic_free_form_reply(None, 'p', {'documents': []}, '月費 1,280 元、9 年，預算 15 萬夠嗎？')
    return text, ctx, calls


BAD = '總額 = 1,280 × 12 × 9 = 153,600 元 ＞ 150,000\n\n最終結論：不可行。'
GOOD = '總額 = 1,280 × 12 × 9 = 138,240 元 ＜ 150,000\n\n最終結論：可行。'


def test_repair_kept_when_it_fixes_the_arithmetic(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BAD, GOOD])
    assert len(calls) == 2 and '正確結果是 138,240（不是 153,600）' in calls[1]
    assert text == GOOD and ctx['arith_check']['repaired'] is True


def test_repair_rejected_when_still_wrong(monkeypatch):
    text, ctx, calls = _run(monkeypatch, [BAD, BAD])
    assert text == BAD and ctx['arith_check']['repaired'] is False


def test_flag_off_no_extra_call(monkeypatch):
    monkeypatch.setattr(config, 'RS_ARITH_CHECK', False)
    calls = []
    monkeypatch.setattr(chat, 'call_ollama', lambda p, timeout=None, **kw: (calls.append(1) or (BAD, {'status': 'success'})))
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', False)
    chat._generic_free_form_reply(None, 'p', {'documents': []}, '可行嗎？')
    assert len(calls) == 1
