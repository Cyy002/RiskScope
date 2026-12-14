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


def _run(monkeypatch, msg, unit=False, single=False):
    calls = []

    def fake(prompt, timeout=None, **kw):
        calls.append(prompt)
        return '最終結論：可行', {'status': 'success'}

    monkeypatch.setattr(config, 'RS_UNIT_REFERENCE', unit)
    monkeypatch.setattr(config, 'RS_SINGLE_VERDICT', single)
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
