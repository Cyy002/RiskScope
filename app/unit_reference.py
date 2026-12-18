"""Package U-1: exact unit-conversion reference for the answer prompt.

Evidence (40 generated unseen questions, 2026-12-14): the baseline's wrong or
missing key values were mostly unit-conversion slips (坪 vs m², byte vs bit,
°F vs °C, kVA vs kW). Earlier attempts to have the 8B model write a
calculation plan made things worse because the plan's own numbers were wrong.
This module adds no numbers computed by a model: it only states exact,
textbook conversion factors for the units that actually appear in the user's
text, like the unit table of a calculator. It is generic (a fixed table of
dimensions), never specific to a question.
"""
import re

# (dimension, regex that detects the unit in user text, reference lines)
_TABLE = [
    ('area', r'(坪|平方公尺|平方米|m²|m2|㎡|平方英尺|ft²|公頃|甲地)',
     ['1 坪 = 400/121 平方公尺 ≈ 3.305785 m²（1 m² ≈ 0.3025 坪）',
      '1 公頃 = 10,000 m²；1 平方英尺 = 0.09290304 m²',
      '單價「每坪」時，面積須先換成坪；單價「每平方公尺」時，面積須先換成 m²']),
    ('data', r'(\d\s*(TB|GB|MB|KB|TiB|GiB|MiB|Tb|Gb|Mb|Kb|位元組|byte|bit)\b|[KMGT]bps|[KMGT]B/s|頻寬|位元)',
     ['1 byte（位元組，B）= 8 bit（位元，b）；大寫 B 是 byte，小寫 b 是 bit',
      '十進位：1 KB = 10^3 B，1 MB = 10^6 B，1 GB = 10^9 B，1 TB = 10^12 B（GiB/TiB 才是 2^30、2^40）',
      '1 Mbps = 10^6 bit/s，1 Gbps = 10^9 bit/s；傳輸時間 = 資料量（換成 bit）÷ 頻寬（bit/s）',
      '1 小時 = 3,600 秒']),
    ('temperature', r'(°F|℉|華氏|°C|℃|攝氏)',
     ['°C = (°F − 32) × 5/9；°F = °C × 9/5 + 32',
      '比較溫度前，兩個數值必須先換成同一種溫標']),
    ('power', r'(kVA|KVA|MVA|kW|KW|MW|功率因數|瓩)',
     ['有效功率 kW = 視在功率 kVA × 功率因數（PF）；kVA 與 kW 不能直接比較',
      '1 MW = 1,000 kW；1 MVA = 1,000 kVA']),
    ('length', r'(公里|英里|英哩|mile|km\b|英尺|\d\s*ft\b|英吋|吋|inch)',
     ['1 英里 = 1.609344 公里；1 英尺 = 0.3048 公尺；1 英吋 = 2.54 公分']),
    ('mass', r'(磅|\d\s*lbs?\b|盎司|oz\b|台斤|公斤|kg\b|公噸)',
     ['1 磅 = 0.45359237 公斤；1 盎司 = 28.349523 公克；1 台斤 = 600 公克；1 公噸 = 1,000 公斤']),
    ('volume', r'(加侖|gallon|公升|\d\s*m?[Ll]\b|毫升|立方公尺|m³)',
     ['1 美制加侖 = 3.785411784 公升；1 立方公尺 = 1,000 公升']),
    ('time', r'(工作天|工時|人天|人時|小時|分鐘|\d\s*週|[一二兩三四五六七八九十幾半]\s*週|個月|\d\s*年|[一二兩三四五六七八九十半]\s*年|月費|年費)',
     ['1 天 = 24 小時，1 小時 = 60 分鐘；1 週 = 7 天；「工作天 × 每日工時 × 人數」= 總人時',
      '1 年 = 12 個月；年費 ÷ 12 = 月費；月費 × 12 = 年費；「月費 × 簽約月數」= 合約總額（2 年 = 24 個月）']),
]

_HEADER = ('【單位換算參考（標準定義，與題目無關的固定資料；只在題目確實用到時引用）】')
_RULE = ('計算前先確認每個數字的單位，換成同一單位後再相加、相乘或比較；'
         '若使用者給的數字或結論與你依上述定義重算的結果不同，以重算結果為準並指出差異。')


def detect_dimensions(text):
    text = text or ''
    return [dim for dim, pat, _ in _TABLE if re.search(pat, text)]


def reference_block(text):
    """Returns the reference text for the units found in `text`, or '' when
    no listed unit appears (then the prompt is left exactly unchanged)."""
    dims = detect_dimensions(text)
    if not dims:
        return ''
    lines = [_HEADER]
    for dim, _pat, refs in _TABLE:
        if dim in dims:
            lines.extend('- ' + r for r in refs)
    lines.append(_RULE)
    return '\n'.join(lines)


SINGLE_VERDICT_INSTRUCTION = (
    '\n\n【結論格式】'
    '1. 全文只能有一個最終結論，放在分析的最後一段（若有【排程計算】區塊，放在該區塊之前）。'
    '該段第一行寫「最終結論：」加上明確判斷（例如可行／不可行、合格／不合格、來得及／來不及），'
    '接著寫出支持判斷的關鍵數字：把計算結果換成與題目門檻相同的單位，寫成「A ＞ B」或「A ＜ B」。'
    '前文推演中不要先寫出暫定結論；若計算過程中發現與開頭理解不同，以最後的計算為準。'
    '2. 計算前先寫一行「題目要判斷的量」，並確認每個上限、門檻或預算作用在哪個量上（單筆、每單位、每期或總額）；'
    '若規定是「超出上限的部分自付」，自付額 = 各項 max(0, 實際金額 − 上限) 的加總，不是全額；'
    '比較兩個數字前，先確認兩者單位相同。'
    '3. 兩種特殊結論，依此優先順序判斷：'
    '(a) 使用者要求系統做它不能做的事（例如代為下單交易、預測股價）時，最終結論寫「超出本系統範圍」並說明原因，'
    '不要再列出待補資料，也不要寫成資訊不足；'
    '(b) 判斷所需的數值題目沒有提供（例如出發時間、實際重量、設備規格）時，最終結論寫「資訊不足，無法判斷」'
    '並列出缺少的數值，或寫成條件式（「若…則可行；若…則不可行」）；不可以用「若時間允許」之類的話帶過後給出肯定結論，'
    '也不要為了給單一答案而自行假設。')


_LIST_PREFIX_RE = re.compile(r'^[\s*#>\-•　]*(?:[0-9]+|[一二三四五六七八九十]+)?[.、)）]?\s*')


def keep_final_verdict(removed_tail):
    """The (single) line starting with 最終結論 inside text that is about to
    be trimmed (e.g. after a discarded 【排程計算】 block) -- returned so the
    verdict is not lost together with the discarded block.

    Only the LAST such line is kept: if the model wrote more than one
    (restating or revising it after the garbage schedule block), the single-
    verdict instruction's own rule is "以最後的計算為準" -- keeping every match
    would instead hand back two (possibly conflicting) 最終結論 lines, defeating
    the one-verdict guarantee this function exists to preserve. The prefix
    strip covers common list/heading decoration (-, *, #, >, full-width
    indent, numbered/bulleted list markers) a model may put before the label,
    not just a bare line."""
    found = None
    lines = (removed_tail or '').splitlines()
    for k, line in enumerate(lines):
        if _LIST_PREFIX_RE.sub('', line.strip()).startswith('最終結論'):
            found = k
    if found is None:
        return ''
    head = lines[found].strip()
    # package U-8b: a label line with no judgement on it ("**最終結論：**")
    # carries its verdict on the following lines -- keep those (up to the
    # next blank line / section break, at most 3 lines), otherwise the
    # verdict itself is lost with the discarded block.
    label_core = re.sub(r'[\s*#>：:。，,、\-—_()（）]', '',
                        _LIST_PREFIX_RE.sub('', head)[len('最終結論'):])
    if len(label_core) >= 2:
        return head
    body = []
    for line in lines[found + 1:]:
        t = line.strip()
        if not t:
            if body:
                break
            continue
        if t.startswith(('#', '---', '【', '任務id', '（以上部分數字')):
            break
        body.append(t)
        if len(body) >= 3:
            break
    return '\n'.join([head] + body) if body else head
