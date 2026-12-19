"""Package U-1: unit-conversion reference and single-verdict instruction."""
from app import chat, config, unit_reference as ur


def test_detects_only_units_present():
    assert ur.detect_dimensions('345m² 每坪 8200 元') == ['area']
    assert 'data' in ur.detect_dimensions('1760GB 資料、頻寬 50Mbps、限時 67 小時')
    assert ur.detect_dimensions('127°F，SOP 至少 63℃') == ['temperature']
    assert ur.detect_dimensions('變壓器 1250kVA 功率因數 0.85 負載 1230kW') == ['power']
    assert ur.detect_dimensions('這個方案好不好？') == []


def test_reference_block_contains_exact_factors_and_nothing_when_no_units():
    b = ur.reference_block('345m² 每坪 8200 元')
    assert '400/121' in b and 'byte' not in b
    assert ur.reference_block('這個方案好不好？') == ''


def test_does_not_false_trigger_on_english_loanwords_or_bare_calendar_references():
    # A30 review: 'ft\\b'/'lb\\b'/'L\\b' had no LEADING boundary, so they
    # matched as a bare SUBSTRING at the end of any English word ending in
    # those letters -- common loanwords in Chinese business text ("night
    # shift", "draft", "soft launch", "light bulb", clothing size "XL",
    # brand name "DELL") all falsely triggered length/mass/volume. Likewise
    # bare "週" fired on "本週"/"下週"/"週期", which have no day/hour quantity
    # to convert at all.
    for text in ('請排 night shift 班表', '這是 draft 版本', 'soft launch 先上線',
                 'bulb 燈泡要換', '這件外套要訂 XL 尺寸', 'DELL 的型號要確認',
                 '本週要交報告', '下週一前完成', '這個方案週期要抓'):
        assert ur.detect_dimensions(text) == [], text


def test_still_triggers_on_real_quantities_with_those_units():
    # The fix must not lose the legitimate cases: a digit directly
    # attached to ft/lb/L(/mL), and a counted 週 (數字或中文數詞+週).
    assert ur.detect_dimensions('身高 5.5ft 高嗎') == ['length']
    assert ur.detect_dimensions('重量 150lb 可以嗎') == ['mass']
    assert ur.detect_dimensions('要帶 5L 水') == ['volume']
    assert ur.detect_dimensions('500mL 夠不夠') == ['volume']
    assert ur.detect_dimensions('3週內完成') == ['time']
    assert ur.detect_dimensions('兩週後交付') == ['time']
    assert '1 週 = 7 天' in ur.reference_block('兩週後交付')


def _run(monkeypatch, msg, unit=False, single=False):
    calls = []

    def fake(prompt, timeout=None, **kw):
        calls.append(prompt)
        return '最終結論：可行', {'status': 'success'}

    monkeypatch.setattr(config, 'RS_UNIT_REFERENCE', unit)
    monkeypatch.setattr(config, 'RS_SINGLE_VERDICT', single)
    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', False)  # isolate the prompt flags under test
    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    text, status, _s, ctx = chat._generic_free_form_reply(None, 'p', {'documents': []}, msg)
    return calls, ctx


def test_flags_off_prompt_identical_to_baseline(monkeypatch):
    a, ctx = _run(monkeypatch, '345m² 每坪 8200 元，預算 114 萬可行嗎？')
    assert len(a) == 1 and '單位換算參考' not in a[0] and '最終結論：' not in a[0]
    assert 'unit_reference' not in ctx


def test_unit_flag_appends_reference(monkeypatch):
    a, ctx = _run(monkeypatch, '345m² 每坪 8200 元，預算 114 萬可行嗎？', unit=True)
    assert '單位換算參考' in a[0] and '400/121' in a[0] and ctx['unit_reference'] == ['area']


def test_unit_flag_without_units_leaves_prompt_unchanged(monkeypatch):
    base, _ = _run(monkeypatch, '這個方案好不好？')
    on, ctx = _run(monkeypatch, '這個方案好不好？', unit=True)
    assert base == on and 'unit_reference' not in ctx


def test_single_verdict_instruction(monkeypatch):
    a, _ = _run(monkeypatch, '這個方案好不好？', single=True)
    assert '最終結論：' in a[0]


def test_keep_final_verdict_lines():
    tail = '\n任務id=A 工期=數字\n\n**最終結論：不可行**，總工期 23 天超過 22 天。\n'
    assert ur.keep_final_verdict(tail) == '**最終結論：不可行**，總工期 23 天超過 22 天。'
    assert ur.keep_final_verdict('任務id=A 工期=數字') == ''


def test_keep_final_verdict_recognizes_list_and_numbered_prefixes():
    # A28/A29's real 14B replies routinely prefix a verdict line with a
    # bullet dash or numbering ("- **結論**：...", "1. 最終結論：...") -- the
    # bare lstrip('*#> ') in the original version did not strip '-', digits,
    # or full-width indentation, so this exact, very common LLM formatting
    # style silently defeated the whole point of U-1b (the verdict would be
    # dropped along with the discarded schedule block, same bug it existed
    # to fix).
    assert ur.keep_final_verdict('- 最終結論：可行，總工期 10 天') == '- 最終結論：可行，總工期 10 天'
    assert ur.keep_final_verdict('1. 最終結論：可行') == '1. 最終結論：可行'
    assert ur.keep_final_verdict('　最終結論：可行') == '最終結論：可行'


def test_keep_final_verdict_keeps_only_the_last_line():
    # If the model states 最終結論 more than once in the discarded tail
    # (restating/revising it), keeping every match would hand back two
    # (possibly conflicting) 最終結論 lines -- defeating RS_SINGLE_VERDICT's
    # entire purpose. Only the last one is kept, consistent with the
    # instruction's own "以最後的計算為準" rule.
    tail = '最終結論：可行\n再檢查一次後\n最終結論：不可行'
    assert ur.keep_final_verdict(tail) == '最終結論：不可行'


def test_trimmed_placeholder_block_keeps_verdict_when_single_verdict_on(monkeypatch):
    reply = '分析……總工期 23 天。\n\n【排程計算】\n任務id=A 工期=數字\n\n最終結論：不可行，23 天超過 22 天。'

    def fake(prompt, timeout=None, **kw):
        return reply, {'status': 'success'}

    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    monkeypatch.setattr(config, 'RS_SINGLE_VERDICT', True)
    on = chat._generic_free_form_reply(None, 'p', {'documents': []}, '設計18天後安裝5天，22天內可行嗎？')[0]
    assert '【排程計算】' not in on and '最終結論：不可行' in on
    monkeypatch.setattr(config, 'RS_SINGLE_VERDICT', False)
    off = chat._generic_free_form_reply(None, 'p', {'documents': []}, '設計18天後安裝5天，22天內可行嗎？')[0]
    assert '最終結論' not in off  # baseline behaviour unchanged


def test_single_verdict_allows_insufficient_info_and_out_of_scope():
    assert '資訊不足，無法判斷' in ur.SINGLE_VERDICT_INSTRUCTION and '超出本系統範圍' in ur.SINGLE_VERDICT_INSTRUCTION


def test_verdict_rules_structure_u4():
    s = ur.SINGLE_VERDICT_INSTRUCTION
    # the supporting-number rule belongs to the ordinary verdict, not to the special cases
    assert s.index('支持判斷的關鍵數字') < s.index('兩種特殊結論')
    # out-of-scope takes precedence over missing information
    assert s.index('超出本系統範圍') < s.index('資訊不足，無法判斷')
    assert '不要再列出待補資料' in s and '若時間允許' in s


def test_keep_final_verdict_label_on_its_own_line_u8b():
    # package U-8b: "**最終結論：**" with the judgement on the next line(s)
    tail = '任務id=A 工期=數字\n\n**最終結論：**\n不可行，總工期 11 天 ＞ 10 天。\n\n其他'
    assert ur.keep_final_verdict(tail) == '**最終結論：**\n不可行，總工期 11 天 ＞ 10 天。'
    assert ur.keep_final_verdict('**最終結論：**\n\n---\n【排程計算】') == '**最終結論：**'


def _trim_run(monkeypatch, replies, check=True):
    calls = []

    def fake(prompt, timeout=None, **kw):
        calls.append(prompt)
        return replies[min(len(calls) - 1, len(replies) - 1)], {'status': 'success'}

    monkeypatch.setattr(chat, 'call_ollama', fake)
    monkeypatch.setattr(chat, '_read_project_signals', lambda conn, project: {})
    monkeypatch.setattr(config, 'RS_SINGLE_VERDICT', True)
    monkeypatch.setattr(config, 'RS_VERDICT_CHECK', check)
    monkeypatch.setattr(config, 'RS_ARITH_CHECK', False)
    text, _st, _s, ctx = chat._generic_free_form_reply(None, 'p', {'documents': []}, 'A4天、B3天，10天內可完成嗎？')
    return text, ctx, calls


def test_trim_moves_verdict_written_after_block_u8b(monkeypatch):
    reply = ('分析：總工期 11 天。\n\n**最終結論：**\n\n【排程計算】\n任務id=A 工期=數字\n\n'
             '**最終結論：**\n不可行，11 天 ＞ 10 天。')
    text, ctx, calls = _trim_run(monkeypatch, [reply])
    assert '【排程計算】' not in text and '不可行，11 天 ＞ 10 天。' in text
    assert text.count('最終結論') == 1 and len(calls) == 1


def test_trim_leaving_empty_verdict_is_repaired_u8b(monkeypatch):
    reply = '分析：總工期 11 天。\n\n**最終結論：**\n\n【排程計算】\n任務id=A 工期=數字'
    text, ctx, calls = _trim_run(monkeypatch, [reply, '最終結論：不可行，11 天 ＞ 10 天。'])
    assert '最終結論：不可行，11 天 ＞ 10 天。' in text and '【排程計算】' not in text
    assert ctx['verdict_check']['empty'] is True and ctx['verdict_check']['repaired'] is True
    assert len(calls) == 2


def test_trim_empty_verdict_untouched_when_check_off_u8b(monkeypatch):
    reply = '分析：總工期 11 天。\n\n**最終結論：**\n\n【排程計算】\n任務id=A 工期=數字'
    text, ctx, calls = _trim_run(monkeypatch, [reply], check=False)
    assert len(calls) == 1 and 'verdict_check' not in ctx
