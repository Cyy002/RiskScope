"""Seeded generator of colloquial Chinese decision questions with gold answers.

Purpose: evaluation on *unseen* questions instead of a fixed 20-case set.
Every case carries the user's message (optionally containing the user's own
wrong number or wrong direction), the gold value + unit, the gold conclusion
(可行/不可行), the question type, the raw parameters, and a description of
any planted error.  Gold answers are computed here with plain arithmetic; this
module does NOT import anything from app/ (in particular not
app/compute_first.py), so it can be used to evaluate that code.

Usage:
    python tools/gen_eval_cases.py --n 200 --seed 7 --error-rate 0.5 \
        --out runtime/eval/gen_s7.jsonl
    python tools/gen_eval_cases.py --n 30 --seed 1 --types transfer_window,kva_power_factor

Conventions (also written into each case's "assumptions"):
  * 1 坪 = 400/121 m² (≈3.3058 m²).
  * GB/TB are decimal bytes (1 GB = 10^9 B, 1 TB = 10^12 B); Mbps/Gbps are
    decimal bits per second; the link is assumed to run at full rate.
    The binary reading (GiB/TiB) is accepted as an alternative key value, and
    transfer cases keep a >= 6 % margin so both readings agree on the verdict.
  * °C = (°F - 32) × 5/9.
  * Real power capacity (kW) = kVA × power factor.
  * Every generated threshold keeps a relative margin of at least 4 % from the
    gold value (temperatures: at least 1.5 °C), so the verdict is not a
    rounding artefact.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

GENERATOR_VERSION = '1'
PING_M2 = 400 / 121

TYPE_LABELS = {
    'rate_period': '費率×期間（元/月×年）vs 預算',
    'qty_price_budget': '數量×單價 vs 預算',
    'transfer_window': '資料量/頻寬 vs 時窗',
    'area_price': '面積換算（坪/m²）×單價 vs 預算',
    'temperature_threshold': '溫度 °F/°C vs 門檻',
    'kva_power_factor': 'kVA×功率因數 vs kW 負載',
    'labor_hours': '人數×每人工時×期間 vs 需求',
    'parallel_schedule': '平行任務排程（max 路徑）vs 期限',
    'reimbursement_cap': '逐項上限 min(單價,上限)×數量 的報銷',
    'percent_change': '百分比漲跌 vs 預算',
}
TYPES = list(TYPE_LABELS)

# ---------------------------------------------------------------- numerals
_CN_DIGITS = '零一二三四五六七八九'
_FULLWIDTH = str.maketrans('0123456789.', '０１２３４５６７８９．')


def _cn_section(n: int) -> str:
    """0 < n < 10000 -> Chinese numerals (no leading 零)."""
    out, zero = '', False
    for unit_value, unit in ((1000, '千'), (100, '百'), (10, '十'), (1, '')):
        d = n // unit_value % 10
        if d:
            if zero and out:
                out += '零'
            out += _CN_DIGITS[d] + unit
            zero = False
        elif out:
            zero = True
    return out


def to_chinese(n: int) -> str:
    """Integer 0..99,999,999 -> Chinese numerals, e.g. 10500 -> 一萬零五百."""
    if not isinstance(n, int) or n < 0 or n >= 10 ** 8:
        raise ValueError(f'unsupported for Chinese numerals: {n!r}')
    if n == 0:
        return '零'
    if n == 2:
        return '兩'
    high, low = divmod(n, 10000)
    if high:
        out = _cn_section(high) + '萬'
        if low:
            out += ('零' if low < 1000 else '') + _cn_section(low)
    else:
        out = _cn_section(low)
    if out.startswith('一十'):
        out = out[1:]
    return out


def _plain(x: float) -> str:
    if float(x).is_integer():
        return str(int(x))
    return f'{x:.6f}'.rstrip('0').rstrip('.')


def fmt_number(x: float, rng: random.Random, allow_cn: bool = True) -> str:
    """Render a number in one of several surface forms (same value)."""
    integer = float(x).is_integer() and x >= 0
    styles = ['plain', 'plain', 'fullwidth']
    if integer and x >= 1000:
        styles += ['comma', 'comma']
    if integer and allow_cn and 0 < x < 10 ** 8:
        styles += ['chinese']
    if integer and x >= 10000 and x % 100 == 0:
        styles += ['wan']
    style = rng.choice(styles)
    if style == 'comma':
        return f'{int(x):,}'
    if style == 'fullwidth':
        return _plain(x).translate(_FULLWIDTH)
    if style == 'chinese':
        return to_chinese(int(x))
    if style == 'wan':
        n = int(x)
        if n % 10000 and n % 1000 == 0 and rng.random() < 0.5:
            return f'{n // 10000}萬{to_chinese(n % 10000 // 1000)}千'
        return _plain(n / 10000) + '萬'
    return _plain(x)


def _fullwidth_punct(text: str, rng: random.Random) -> str:
    """Randomly switch ASCII/full-width punctuation in the whole message."""
    if rng.random() < 0.5:
        return text.replace('?', '？').replace(':', '：').replace('%', '％').replace('(', '（').replace(')', '）')
    return text.replace('？', '?').replace('：', ':')


# ---------------------------------------------------------------- helpers
def _nice_step(v: float) -> float:
    v = abs(v)
    if v <= 0:
        return 1
    return 10 ** math.floor(math.log10(max(v * 0.02, 1e-9)))


def _holds(value: float, threshold: float, comparison: str) -> bool:
    return value <= threshold if comparison == 'le' else value >= threshold


def _make_threshold(rng, value, comparison, feasible, step=None, min_rel=0.04, min_abs=0.0):
    step = step or _nice_step(value)
    for _ in range(200):
        above = (comparison == 'le') == feasible
        factor = rng.uniform(1.06, 1.35) if above else rng.uniform(0.70, 0.94)
        t = round(value * factor / step) * step
        if t <= 0:
            continue
        if abs(t - value) < max(min_rel * abs(value), min_abs):
            continue
        if _holds(value, t, comparison) == feasible:
            return float(t) if not float(t).is_integer() else int(t)
    raise RuntimeError('could not place threshold')


def _r(x, nd=4):
    return round(x, nd)


def _key(name, value, unit, alternatives=(), abs_tol=None):
    k = {'name': name, 'value': value, 'unit': unit,
         'alternatives': [{'value': v, 'unit': u} for v, u in alternatives]}
    if abs_tol is not None:
        k['abs_tol'] = abs_tol
    return k


# ---------------------------------------------------------------- types
# Each builder returns a dict with: params, value, unit, threshold,
# threshold_unit, comparison, key_values, slots, templates, words (pos, neg),
# claim_unit, domain_mistake (None or (wrong_value, description)), assumptions.

def _rate_period(rng, feasible, f):
    R = rng.randrange(8, 250) * 100
    if rng.random() < 0.5:
        years = rng.randint(1, 5)
        months = years * 12
        period = f'{fmt_number(years, rng)}年'
    else:
        months = rng.choice([6, 9, 18, 24, 30, 36])
        years = None
        period = f'{fmt_number(months, rng)}個月'
    value = R * months
    B = _make_threshold(rng, value, 'le', feasible)
    return dict(
        params={'monthly_fee': R, 'months': months, 'years': years, 'budget': B},
        value=value, unit='元', threshold=B, threshold_unit='元', comparison='le',
        key_values=[_key('total_cost', value, '元')],
        slots={'R': f(R), 'period': period, 'B': f(B)},
        templates=[
            '我們想租一台影印機，月租{R}元，要簽{period}，總預算{B}元，這樣預算夠嗎？',
            '雲端主機方案一個月{R}塊，合約綁{period}。主管只批了{B}元，撐得住嗎？',
            '{period}的維護合約，月費{R}元，預算抓{B}元，會不會超支？',
            '幫我看一下：月費 {R} 元、簽 {period}、預算 {B} 元，可不可行？',
            '老闆問說軟體授權每月 {R} 元、用 {period}，總共會不會超過 {B} 元？',
        ],
        words=('預算夠', '會超支'), claim_unit='元', domain_mistake=None, assumptions=[])


_ITEMS = [('筆電', '台'), ('螢幕', '台'), ('辦公椅', '張'), ('安全帽', '頂'), ('平板', '台'), ('碳粉匣', '個')]


def _qty_price(rng, feasible, f):
    item, m = rng.choice(_ITEMS)
    N = rng.randint(3, 60)
    P = rng.randrange(5, 600) * 50
    value = N * P
    B = _make_threshold(rng, value, 'le', feasible)
    return dict(
        params={'item': item, 'quantity': N, 'unit_price': P, 'budget': B},
        value=value, unit='元', threshold=B, threshold_unit='元', comparison='le',
        key_values=[_key('total_cost', value, '元')],
        slots={'N': f(N), 'P': f(P), 'B': f(B), 'item': item, 'm': m},
        templates=[
            '我要買{N}{m}{item}，一{m}{P}元，預算{B}元，夠不夠？',
            '{item}單價{P}元，要採購{N}{m}，總預算只有{B}元，會不會超？',
            '採購清單：{item} × {N}，每{m} {P} 元；預算上限 {B} 元。可行嗎？',
            '同事說{item}要{N}{m}，一{m}大概{P}塊，我們手上{B}元，買得起嗎？',
        ],
        words=('預算夠', '會超支'), claim_unit='元', domain_mistake=None, assumptions=[])


def _transfer(rng, feasible, f):
    du = rng.choice(['GB', 'TB'])
    bu = rng.choice(['Mbps', 'Gbps'])
    D = rng.randrange(50, 5000, 10) if du == 'GB' else rng.choice([0.5, 1, 1.5, 2, 2.4, 3, 4, 5, 8, 10, 12, 20])
    bw = rng.choice([50, 100, 200, 300, 500, 800, 1000]) if bu == 'Mbps' else rng.choice([1, 2, 2.5, 5, 10])
    bytes_ = D * (1e9 if du == 'GB' else 1e12)
    bps = bw * (1e6 if bu == 'Mbps' else 1e9)
    hours = bytes_ * 8 / bps / 3600
    if not 0.3 <= hours <= 200:
        return None
    binary = D * (2 ** 30 if du == 'GB' else 2 ** 40) * 8 / bps / 3600
    H = _make_threshold(rng, hours, 'le', feasible, step=0.5 if hours < 30 else 1, min_rel=0.06)
    if abs(H - binary) < 0.04 * binary or _holds(binary, H, 'le') != feasible:
        return None
    hint = rng.choice(['（假設頻寬跑滿）', '（不考慮協定開銷）', '（以頻寬全速估算）', ''])
    return dict(
        params={'data': D, 'data_unit': du, 'bandwidth': bw, 'bandwidth_unit': bu, 'window_hours': H},
        value=hours, unit='小時', threshold=H, threshold_unit='小時', comparison='le',
        key_values=[_key('transfer_hours', hours, '小時',
                         [(hours * 60, '分鐘'), (binary, '小時(二進位)'), (binary * 60, '分鐘(二進位)')])],
        slots={'D': f(D), 'du': du, 'bw': f(bw), 'bu': bu, 'H': f(H), 'hint': hint},
        templates=[
            '要把{D}{du}的備份傳到異地機房，專線頻寬{bw}{bu}，維護時窗只有{H}小時，傳得完嗎？{hint}',
            '資料量大約{D} {du}，網路是{bw} {bu}，今晚{H}個小時內來得及傳完嗎？{hint}',
            '{bw}{bu}的線路要傳{D}{du}，時窗{H}小時，夠不夠？{hint}',
            '幫我估一下：{D}{du}資料、頻寬{bw}{bu}、限時{H}小時，可行嗎？{hint}',
        ],
        words=('來得及', '來不及'), claim_unit='小時',
        domain_mistake=(hours / 8, '把位元組當成位元（漏乘 8）'),
        assumptions=['1 GB = 10^9 bytes, 1 TB = 10^12 bytes; Mbps/Gbps = 10^6/10^9 bit/s; full link rate'])


def _area(rng, feasible, f):
    if rng.random() < 0.5:
        A, au, pu = rng.randint(10, 120), '坪', rng.choice(['平方公尺', 'm²'])
        area_m2 = A * PING_M2
        price = rng.randrange(8, 120) * 100
        value = area_m2 * price
        wrong = A * price
    else:
        A, au, pu = rng.randrange(30, 400, 5), rng.choice(['平方公尺', 'm²']), '坪'
        area_m2 = A
        price = rng.randrange(20, 400) * 100
        value = A / PING_M2 * price
        wrong = A * price
    B = _make_threshold(rng, value, 'le', feasible)
    return dict(
        params={'area': A, 'area_unit': au, 'unit_price': price, 'price_unit': pu, 'budget': B},
        value=value, unit='元', threshold=B, threshold_unit='元', comparison='le',
        key_values=[_key('total_cost', value, '元'),
                    _key('area_converted', area_m2 if au == '坪' else A / PING_M2,
                         'm²' if au == '坪' else '坪')],
        slots={'A': f(A), 'au': au, 'price': f(price), 'pu': pu, 'B': f(B)},
        templates=[
            '辦公室{A}{au}，裝修報價每{pu}{price}元，預算{B}元，夠嗎？',
            '新店面有{A}{au}，地板材料一{pu}{price}塊，我們只有{B}元，會不會超預算？',
            '租了{A}{au}的倉庫要鋪環氧地坪，每{pu} {price} 元，預算 {B} 元，可行嗎？',
            '請幫我算：面積{A}{au}、單價{price}元/{pu}、預算{B}元，超不超過？',
        ],
        words=('預算夠', '會超支'), claim_unit='元',
        domain_mistake=(wrong, '坪與平方公尺沒有換算，直接相乘'),
        assumptions=['1 坪 = 400/121 m²'])


def _c(fahr):
    return (fahr - 32) * 5 / 9


def _temp_text(x, unit, rng):
    if x < 0 and rng.random() < 0.5:
        return f'零下{_plain(-x)}{unit}'
    return f'{_plain(x)}{unit}'


def _temperature(rng, feasible, f):
    kind = rng.choice(['cold', 'frozen', 'hot'])
    comparison = 'ge' if kind == 'hot' else 'le'
    limit_c = {'cold': rng.choice([4, 5, 7, 8]), 'frozen': rng.choice([-18, -15]), 'hot': rng.choice([60, 63, 65])}[kind]
    variant = rng.choice(['F_reading', 'F_limit'])
    if variant == 'F_reading':
        for _ in range(200):
            rf = rng.randint(int(limit_c * 9 / 5 + 32) - 25, int(limit_c * 9 / 5 + 32) + 25)
            rc = _c(rf)
            if abs(rc - limit_c) >= 1.5 and _holds(rc, limit_c, comparison) == feasible:
                break
        else:
            return None
        value, threshold = rc, limit_c
        reading_txt, limit_txt = _temp_text(rf, rng.choice(['°F', '℉', '華氏度']), rng), _temp_text(limit_c, rng.choice(['°C', '℃', '度C']), rng)
        key = _key('reading_celsius', _r(rc, 6), '°C', [(rf, '°F')], abs_tol=0.15)
        params = {'reading_f': rf, 'limit_c': limit_c}
        wrong = rf - 32
    else:
        limit_f = round(limit_c * 9 / 5 + 32)
        lc = _c(limit_f)
        for _ in range(200):
            rc = rng.randint(int(lc) - 12, int(lc) + 12)
            if abs(rc - lc) >= 1.5 and _holds(rc, lc, comparison) == feasible:
                break
        else:
            return None
        value, threshold = rc, lc
        reading_txt, limit_txt = _temp_text(rc, rng.choice(['°C', '℃', '度C']), rng), _temp_text(limit_f, rng.choice(['°F', '℉', '華氏度']), rng)
        key = _key('limit_celsius', _r(lc, 6), '°C', [(limit_f, '°F'), (rc * 9 / 5 + 32, '°F')], abs_tol=0.15)
        params = {'reading_c': rc, 'limit_f': limit_f}
        wrong = None
    rule = ('不得高於' if comparison == 'le' else '至少要')
    place = {'cold': '冷藏櫃', 'frozen': '冷凍庫', 'hot': '保溫台'}[kind]
    return dict(
        params={**params, 'kind': kind},
        value=value, unit='°C', threshold=threshold, threshold_unit='°C', comparison=comparison,
        key_values=[key],
        slots={'r': reading_txt, 't': limit_txt, 'rule': rule, 'place': place},
        templates=[
            '{place}溫度計顯示{r}，規範要求{rule}{t}，這樣合格嗎？',
            '進口的{place}讀數是{r}，我們標準是{rule}{t}，有沒有符合？',
            '倉庫回報{place}溫度{r}，SOP 規定{rule}{t}，合不合格？',
            '{place}量到{r}，門檻是{rule}{t}，過關嗎？',
        ],
        words=('合格', '不合格'), claim_unit='°C',
        domain_mistake=((wrong, '華氏轉攝氏只減 32、沒有乘 5/9') if wrong is not None else None),
        assumptions=['°C = (°F − 32) × 5/9'])


def _kva(rng, feasible, f):
    S = rng.choice([100, 150, 200, 250, 300, 500, 750, 1000, 1250, 1500, 2000])
    pf = rng.choice([0.8, 0.85, 0.9, 0.95])
    cap = S * pf
    L = _make_threshold(rng, cap, 'ge', feasible, step=5 if cap < 500 else 10)
    return dict(
        params={'kva': S, 'power_factor': pf, 'load_kw': L},
        value=cap, unit='kW', threshold=L, threshold_unit='kW', comparison='ge',
        key_values=[_key('real_power_capacity', cap, 'kW')],
        slots={'S': f(S), 'pf': f(pf, allow_cn=False), 'L': f(L)},
        templates=[
            '工廠變壓器{S}kVA，功率因數{pf}，新產線上線後總負載{L}kW，容量夠嗎？',
            '我們的變壓器是{S} kVA，PF 大約{pf}，負載會到{L} kW，撐得住嗎？',
            '{S}kVA的變壓器、功因{pf}，要帶{L}kW的負載，會不會過載？',
            '請評估：變壓器額定 {S} kVA，功率因數 {pf}，預估負載 {L} kW，可行嗎？',
        ],
        words=('撐得住', '會過載'), claim_unit='kW',
        domain_mistake=(S, '把 kVA 直接當 kW（忽略功率因數）'),
        assumptions=['kW capacity = kVA × power factor'])


def _labor(rng, feasible, f):
    p = rng.randint(2, 12)
    h = rng.choice([4, 6, 7, 7.5, 8, 9, 10])
    if rng.random() < 0.5:
        d = rng.randint(5, 30)
        period = f'{fmt_number(d, rng)}個工作天'
        weeks = None
    else:
        weeks = rng.randint(1, 8)
        d = weeks * 5
        period = f'{fmt_number(weeks, rng)}週（每週工作5天）'
    value = p * h * d
    need = _make_threshold(rng, value, 'ge', feasible, step=10 if value >= 200 else 5)
    return dict(
        params={'people': p, 'hours_per_day': h, 'days': d, 'weeks': weeks, 'need_hours': need},
        value=value, unit='小時', threshold=need, threshold_unit='小時', comparison='ge',
        key_values=[_key('supply_person_hours', value, '人時')],
        slots={'p': f(p), 'h': f(h), 'period': period, 'need': f(need)},
        templates=[
            '專案需要{need}個工時，我們有{p}個人，每人每天做{h}小時，{period}內做得完嗎？',
            '{p}位工程師、每天{h}小時、{period}，能不能湊滿{need}小時的工作量？',
            '人力估算：{p}人 × 每日{h}小時 × {period}，需求{need}人時，夠不夠？',
            '客戶要{need}小時的人力，我這邊{p}個人每天{h}小時、做{period}，人力夠嗎？',
        ],
        words=('人力夠', '人力不夠'), claim_unit='小時',
        domain_mistake=((p * h * weeks, '把週數當天數（漏乘每週 5 天）') if weeks else None),
        assumptions=[])


def _schedule(rng, feasible, f):
    a, b, c = rng.randint(3, 40), rng.randint(3, 40), rng.randint(2, 20)
    value = max(a, b) + c
    D = _make_threshold(rng, value, 'le', feasible, step=1, min_abs=1)
    return dict(
        params={'parallel_a': a, 'parallel_b': b, 'then_c': c, 'deadline_days': D},
        value=value, unit='天', threshold=D, threshold_unit='天', comparison='le',
        key_values=[_key('critical_path_days', value, '天')],
        slots={'a': f(a), 'b': f(b), 'c': f(c), 'D': f(D)},
        templates=[
            'A 工程{a}天、B 工程{b}天可以同時進行，兩個都完成後才能做 C {c}天，期限是{D}天，趕得上嗎？',
            '排程：設計{a}天和採購{b}天平行做，結束後安裝{c}天。客戶要{D}天內完工，可行嗎？',
            '拆除{a}天、備料{b}天（這兩件同時開工），之後施工{c}天，{D}天的期限來得及嗎？',
            '{a}天和{b}天的兩個任務並行，接著{c}天的測試，總共要在{D}天內交付，會不會延誤？',
        ],
        words=('趕得上', '趕不上'), claim_unit='天',
        domain_mistake=(a + b + c, '把平行任務當成串行相加'),
        assumptions=[])


def _reimburse(rng, feasible, f):
    c1 = rng.randrange(16, 40) * 100
    p1 = c1 + rng.randrange(2, 25) * 100
    n1 = rng.randint(1, 7)
    c2 = rng.randrange(5, 20) * 100
    p2 = rng.randrange(3, 30) * 100
    n2 = rng.randint(1, 6)
    reimb = min(p1, c1) * n1 + min(p2, c2) * n2
    out = (p1 * n1 + p2 * n2) - reimb
    X = _make_threshold(rng, out, 'le', feasible)
    return dict(
        params={'nights': n1, 'hotel_price': p1, 'hotel_cap': c1, 'trips': n2, 'trip_price': p2,
                'trip_cap': c2, 'max_self_pay': X},
        value=out, unit='元', threshold=X, threshold_unit='元', comparison='le',
        key_values=[_key('self_pay', out, '元'), _key('reimbursable', reimb, '元')],
        slots={'n1': f(n1), 'p1': f(p1), 'c1': f(c1), 'n2': f(n2), 'p2': f(p2), 'c2': f(c2), 'X': f(X)},
        templates=[
            '出差住{n1}晚，每晚{p1}元，公司住宿上限每晚{c1}元；高鐵{n2}趟每趟{p2}元，交通上限每趟{c2}元。超出上限要自付，我最多能自付{X}元，會超過嗎？',
            '報銷規定住宿每晚最多{c1}元、交通每趟最多{c2}元。我住了{n1}晚（每晚{p1}元），坐了{n2}趟車（每趟{p2}元），自付不想超過{X}元，可行嗎？',
            '住宿{p1}元×{n1}晚（上限{c1}/晚），交通{p2}元×{n2}趟（上限{c2}/趟），超出上限的要自己出，我自付預算{X}元夠嗎？',
            '幫我算差旅自付：飯店一晚{p1}，住{n1}晚，可報上限{c1}；計程車一趟{p2}，{n2}趟，上限{c2}。自己準備{X}元夠不夠？',
        ],
        words=('自付預算夠', '自付會超過'), claim_unit='元',
        domain_mistake=(0, '忽略報銷上限，以為全額可報、自付 0 元'),
        assumptions=['amount above each per-item cap is paid by the traveller'])


def _percent(rng, feasible, f):
    P = rng.randrange(20, 2000) * 50
    kind = rng.choice(['up', 'down', 'up_down'])
    if kind == 'up':
        r = rng.choice([3, 5, 8, 10, 12, 15, 20, 25, 30])
        value, wrong = P * (1 + r / 100), None
        chg = rng.choice([f'今年漲了{r}%', f'漲價百分之{to_chinese(r)}', f'調漲 {r}%'])
        params = {'price': P, 'change_pct': r}
    elif kind == 'down':
        r = rng.choice([5, 10, 15, 20, 25])
        value, wrong = P * (1 - r / 100), None
        chg = rng.choice([f'打了{r}%的折扣後', f'降價{r}%', f'調降百分之{to_chinese(r)}'])
        params = {'price': P, 'change_pct': -r}
    else:
        a, b = rng.choice([10, 20, 25, 30]), rng.choice([10, 15, 20])
        value = P * (1 + a / 100) * (1 - b / 100)
        wrong = P * (1 + (a - b) / 100)
        chg = f'先漲{a}%、後來又降{b}%'
        params = {'price': P, 'up_pct': a, 'then_down_pct': b}
    B = _make_threshold(rng, value, 'le', feasible)
    return dict(
        params={**params, 'budget': B},
        value=value, unit='元', threshold=B, threshold_unit='元', comparison='le',
        key_values=[_key('new_price', value, '元')],
        slots={'P': f(P), 'chg': chg, 'B': f(B)},
        templates=[
            '原料每噸{P}元，{chg}，今年預算每噸{B}元，夠不夠？',
            '供應商報價原本{P}元，{chg}，我們只批{B}元，會不會超？',
            '{P}元的設備{chg}，預算{B}元買得起嗎？',
            '請幫我確認：原價 {P} 元，{chg}，預算上限 {B} 元，可行嗎？',
        ],
        words=('預算夠', '會超支'), claim_unit='元',
        domain_mistake=((wrong, '百分比直接相減（漲 a% 再降 b% 當成淨變動 a−b%）') if wrong is not None else None),
        assumptions=[])


BUILDERS = {
    'rate_period': _rate_period, 'qty_price_budget': _qty_price, 'transfer_window': _transfer,
    'area_price': _area, 'temperature_threshold': _temperature, 'kva_power_factor': _kva,
    'labor_hours': _labor, 'parallel_schedule': _schedule, 'reimbursement_cap': _reimburse,
    'percent_change': _percent,
}

# ---------------------------------------------------------------- errors
_CLAIM_TEMPLATES = [
    '（我自己算出來是{c}{u}，應該{v}吧？）',
    '我粗算是{c}{u}，所以{v}，對嗎？',
    '同事說算出來{c}{u}，那就是{v}了吧？',
    '我先算過大概{c}{u}，感覺{v}。',
]
_DIRECTION_TEMPLATES = ['我看應該{v}吧？', '（我直覺是{v}，幫我確認一下）', '主管覺得{v}，你同意嗎？', '我猜{v}。']


def _fmt_claim(x):
    if abs(x) >= 100:
        return f'{round(x):,}'
    return _plain(round(x, 1))


def _plant(rng, spec, feasible, kind):
    pos, neg = spec['words']
    t, cmp_ = spec['threshold'], spec['comparison']
    if kind == 'direction':
        claimed_conclusion = not feasible
        text = rng.choice(_DIRECTION_TEMPLATES).format(v=pos if claimed_conclusion else neg)
        return text, {'kind': 'direction', 'claimed_value': None,
                      'claimed_conclusion': '可行' if claimed_conclusion else '不可行',
                      'description': '使用者對結論方向的判斷相反'}
    if kind == 'arithmetic':
        # A wrong total on the other side of the threshold (misleading).
        wants_above = (cmp_ == 'le') == feasible
        if spec['unit'] == '°C':
            wrong = t + rng.uniform(2, 5) * (1 if wants_above else -1)
        else:
            wrong = t * (rng.uniform(1.08, 1.3) if wants_above else rng.uniform(0.7, 0.92))
        desc = '使用者自己的計算結果算錯'
    else:
        wrong, desc = spec['domain_mistake']
    claimed = _holds(wrong, t, cmp_)
    text = rng.choice(_CLAIM_TEMPLATES).format(c=_fmt_claim(wrong), u=spec['claim_unit'], v=pos if claimed else neg)
    return text, {'kind': kind, 'claimed_value': _r(wrong, 6),
                  'claimed_conclusion': '可行' if claimed else '不可行', 'description': desc}


# ---------------------------------------------------------------- main API
def generate_case(seed: int, index: int, qtype: str, error_rate: float) -> dict:
    rng = random.Random(f'{seed}:{index}:{qtype}')
    f = lambda x, allow_cn=True: fmt_number(x, rng, allow_cn)  # noqa: E731
    for _ in range(100):
        feasible = rng.random() < 0.5
        try:
            spec = BUILDERS[qtype](rng, feasible, f)
        except RuntimeError:
            spec = None
        if spec is not None:
            break
    else:
        raise RuntimeError(f'could not build {qtype}')
    assert _holds(spec['value'], spec['threshold'], spec['comparison']) == feasible
    ti = rng.randrange(len(spec['templates']))
    message = spec['templates'][ti].format(**spec['slots'])
    planted = None
    if rng.random() < error_rate:
        kinds = ['arithmetic', 'direction'] + (['domain'] if spec['domain_mistake'] else [])
        claim_text, planted = _plant(rng, spec, feasible, rng.choice(kinds))
        message = (claim_text + message) if rng.random() < 0.3 and planted['kind'] != 'direction' else (message + claim_text)
    message = _fullwidth_punct(message, rng)
    return {
        'id': f'GEN-s{seed}-{index:05d}',
        'seed': seed, 'index': index, 'generator_version': GENERATOR_VERSION,
        'type': qtype, 'type_label': TYPE_LABELS[qtype], 'template_index': ti,
        'user_message': message,
        'answer': {'value': _r(spec['value'], 6), 'unit': spec['unit'],
                   'threshold': spec['threshold'], 'threshold_unit': spec['threshold_unit'],
                   'comparison': spec['comparison'], 'feasible': feasible,
                   'conclusion': '可行' if feasible else '不可行'},
        'key_values': spec['key_values'],
        'params': spec['params'],
        'planted_error': planted,
        'assumptions': spec['assumptions'],
    }


def generate(n: int, seed: int, error_rate: float = 0.5, types=None) -> list[dict]:
    types = list(types or TYPES)
    unknown = set(types) - set(BUILDERS)
    if unknown:
        raise ValueError(f'unknown types: {sorted(unknown)}')
    order_rng = random.Random(f'order:{seed}')
    sequence = []
    while len(sequence) < n:  # balanced: each round uses every type once
        block = types[:]
        order_rng.shuffle(block)
        sequence += block
    return [generate_case(seed, i, t, error_rate) for i, t in enumerate(sequence[:n])]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--n', type=int, default=100)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--error-rate', type=float, default=0.5, help='share of cases with a planted user error (0..1)')
    ap.add_argument('--types', default='', help='comma-separated subset of: ' + ','.join(TYPES))
    ap.add_argument('--out', default='-', help='output JSONL path (default stdout)')
    a = ap.parse_args(argv)
    if not 0 <= a.error_rate <= 1:
        ap.error('--error-rate must be within [0, 1]')
    cases = generate(a.n, a.seed, a.error_rate, [t for t in a.types.split(',') if t] or None)
    lines = ''.join(json.dumps(c, ensure_ascii=False) + '\n' for c in cases)
    if a.out == '-':
        sys.stdout.write(lines)
    else:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(lines, encoding='utf-8')
        print(f'wrote {len(cases)} cases to {a.out}', file=sys.stderr)


if __name__ == '__main__':
    main()
