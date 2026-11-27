"""Agreement for two blinded filled CSVs; no models, default data paths, or imports
from the experiment runner. Both inputs must contain the specified number of unique matching codes (default 48).

Usage (only after both independent ratings have been delivered):
  python ai_progress/ASSIGNMENT3/tools/a3_agreement.py --a <filled-a.csv> \
    --b <filled-b.csv> --out-json <agreement.json> --out-md <agreement.md> \
    [--key <explicit-key.csv>]

M1: Cohen kappa = (observed - expected) / (1 - expected), plus raw agreement
and a 2x2 table (rows A, columns B). M3: only common applicable control rows;
no kappa because of the small control sample, by design. M2: exact agreement,
MAD, and linear weighted kappa over the count scale 0..max(observed count).
Disagreement weights are abs(i-j); dividing all weights by the scale maximum
cancels in kappa, so no dense matrix or compression of missing categories is
needed. Pe=1 gives null with a reason, even when raw agreement is 100%.
M2-option Jaccard is the macro mean across all paired rows; empty/empty = 1.
Rationale notes are validated as a column but never copied into reports.

Formula reference (no runtime dependency):
https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from fractions import Fraction
import json
from pathlib import Path
import re

FILLED_FIELDS = {'code', 'm1', 'm2', 'm3', 'm2_options', 'note'}
EXPECTED_ROWS = 48


class AgreementError(ValueError):
    """Invalid input; no report should be written."""


def _read_csv(path, required, allowed=None):
    try:
        with open(path, encoding='utf-8-sig', newline='') as fh:
            reader = csv.DictReader(fh, strict=True)
            header = reader.fieldnames or []
            if (len(header) != len(set(header)) or not required <= set(header)
                    or (allowed is not None and not set(header) <= allowed)):
                raise AgreementError(f'CSV 欄位缺漏、重複或不符：{path}')
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error) as exc:
        raise AgreementError(f'無法讀取 CSV：{path}：{exc}') from exc
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise AgreementError(f'CSV 欄位數不符：{path}')
    return rows


def _valid_code(code):
    return bool(code) and code == code.strip() and not any(ord(c) < 32 or ord(c) == 127 for c in code)


def _nonnegative_integer(value, label):
    if re.fullmatch(r'0|[1-9][0-9]*', value) is None:
        raise AgreementError(f'{label} 必須為非負整數')
    return int(value)


def load_filled(path, expected_rows=EXPECTED_ROWS):
    rows = _read_csv(path, FILLED_FIELDS, FILLED_FIELDS)
    if type(expected_rows) is not int or expected_rows < 1:
        raise AgreementError('expected_rows 必須為正整數')
    if len(rows) != expected_rows:
        raise AgreementError(f'判定檔必須為 {expected_rows} 列，實際 {len(rows)}：{path}')
    out = {}
    for row in rows:
        code = row['code']
        if not _valid_code(code) or code in out:
            raise AgreementError(f'空白、不合法或重複代號：{path}')
        if row['m1'] not in ('0', '1') or row['m3'] not in ('0', '1', 'NA'):
            raise AgreementError(f'm1/m3 值域不合法：{code}')
        count = _nonnegative_integer(row['m2'], f'{code} m2')
        parts = [p.strip() for p in row['m2_options'].split(';')] if row['m2_options'].strip() else []
        if any(re.fullmatch(r'[1-9][0-9]*', p) is None for p in parts):
            raise AgreementError(f'm2_options 必須為正整數序號，以 ; 分隔：{code}')
        options = frozenset(int(p) for p in parts)
        if len(options) != len(parts) or len(options) != count:
            raise AgreementError(f'm2 與 m2_options 數目不一致或序號重複：{code}')
        out[code] = {'m1': int(row['m1']), 'm2': count,
                     'm3': None if row['m3'] == 'NA' else int(row['m3']), 'm2_options': options}
    return out


def load_key(path, a, b):
    # Called only for an explicitly supplied --key. No defaults or discovery.
    rows = _read_csv(path, {'code', 'arm'})
    key = {}
    for row in rows:
        code = row['code']
        if not _valid_code(code) or code in key or row['arm'] not in ('before', 'after'):
            raise AgreementError('對照表代號重複、不合法，或 arm 不是 before/after')
        key[code] = row
    if set(key) != set(a):
        raise AgreementError('對照表代號集合與判定檔不一致')
    for code, row in key.items():
        if 'is_control' in row:
            if row['is_control'] not in ('0', '1'):
                raise AgreementError('對照表 is_control 值域不合法')
            if (a[code]['m3'] is not None) != (row['is_control'] == '1'):
                raise AgreementError(f'控制列適用性與對照表不符：{code}')
        if 'reasonable_options_count' in row:
            limit = _nonnegative_integer(row['reasonable_options_count'], '對照表 reasonable_options_count')
            if any(any(option > limit for option in source[code]['m2_options']) for source in (a, b)):
                raise AgreementError(f'方案序號超過對照表清單長度：{code}')
    return {code: row['arm'] for code, row in key.items()}


def _ratio(k, n):
    return {'matches': k, 'n': n, 'rate': k / n if n else None}


def _kappa(a, b, linear=False):
    """Exact integer/Fraction arithmetic; float conversion only for JSON values."""
    if len(a) != len(b):
        raise AgreementError('統計輸入長度不同')
    n = len(a)
    if not n:
        return {'value': None, 'observed_agreement': None, 'expected_agreement': None,
                'reason': 'no paired observations'}
    ca, cb = Counter(a), Counter(b)
    cost = (lambda i, j: abs(i - j)) if linear else (lambda i, j: int(i != j))
    observed_cost = sum(cost(i, j) for i, j in zip(a, b))
    expected_cost_numerator = sum(count_i * count_j * cost(i, j)
                                  for i, count_i in ca.items() for j, count_j in cb.items())
    scale = max(max(a), max(b)) if linear else 1
    if scale == 0:
        po = pe = Fraction(1)
    else:
        po = 1 - Fraction(observed_cost, n * scale)
        pe = 1 - Fraction(expected_cost_numerator, n * n * scale)
    if not expected_cost_numerator:
        return {'value': None, 'observed_agreement': float(po), 'expected_agreement': float(pe),
                'reason': 'expected agreement = 1; kappa is undefined (zero denominator)'}
    kappa = 1 - Fraction(n * observed_cost, expected_cost_numerator)
    return {'value': float(kappa), 'observed_agreement': float(po), 'expected_agreement': float(pe), 'reason': None}


def binary_stats(a, b, compute_kappa=True):
    if len(a) != len(b) or any(v not in (0, 1) for v in (*a, *b)):
        raise AgreementError('二元統計需要等長的 0/1 序列')
    counts = [[0, 0], [0, 0]]
    for va, vb in zip(a, b):
        counts[va][vb] += 1
    result = {'n': len(a), 'agreement': _ratio(counts[0][0] + counts[1][1], len(a)),
              'crosstab': {'rows': 'A', 'columns': 'B', 'labels': [0, 1], 'counts': counts}}
    if compute_kappa:
        kappa = _kappa(a, b)
        result.update(cohen_kappa=kappa['value'], kappa_reason=kappa['reason'],
                      expected_agreement=kappa['expected_agreement'])
    else:
        result.update(cohen_kappa=None, kappa_reason='控制列樣本少，依設計不計算 kappa；只報一致率及交叉表')
    return result


def count_stats(a, b):
    if len(a) != len(b) or any(type(v) is not int or v < 0 for v in (*a, *b)):
        raise AgreementError('計數統計需要等長的非負整數序列')
    n = len(a)
    kappa = _kappa(a, b, linear=True)
    return {'n': n, 'exact_agreement': _ratio(sum(i == j for i, j in zip(a, b)), n),
            'mean_absolute_difference': sum(abs(i - j) for i, j in zip(a, b)) / n if n else None,
            'linear_weighted_kappa': kappa['value'], 'kappa_reason': kappa['reason'],
            'observed_weighted_agreement': kappa['observed_agreement'],
            'expected_weighted_agreement': kappa['expected_agreement'],
            'linear_weighting': {'category_min': 0, 'category_max': max((*a, *b), default=0),
                                 'disagreement_distance': 'abs(i-j); integer count scale, no rank compression'}}


def jaccard(a, b):
    union = a | b
    return len(a & b) / len(union) if union else 1.0


def _raw_agreements(a, b, codes):
    controls = [code for code in codes if a[code]['m3'] is not None]
    return {'n': len(codes),
            'm1': _ratio(sum(a[c]['m1'] == b[c]['m1'] for c in codes), len(codes)),
            'm2': _ratio(sum(a[c]['m2'] == b[c]['m2'] for c in codes), len(codes)),
            'm3': _ratio(sum(a[c]['m3'] == b[c]['m3'] for c in controls), len(controls)),
            'm2_options_mean_jaccard': (sum(jaccard(a[c]['m2_options'], b[c]['m2_options'])
                                              for c in codes) / len(codes)) if codes else None}


def analyze(a_path, b_path, key_path=None, expected_rows=EXPECTED_ROWS):
    a, b = load_filled(a_path, expected_rows), load_filled(b_path, expected_rows)
    if set(a) != set(b):
        raise AgreementError('兩份判定檔的代號集合不同')
    codes = sorted(a)
    if any((a[c]['m3'] is None) != (b[c]['m3'] is None) for c in codes):
        raise AgreementError('同一代號的控制列適用性（m3 的 NA）不一致')
    controls = [c for c in codes if a[c]['m3'] is not None]
    result = {
        'n': len(codes), 'control_n': len(controls), 'key_used': key_path is not None,
        'm1': binary_stats([a[c]['m1'] for c in codes], [b[c]['m1'] for c in codes]),
        'm3': binary_stats([a[c]['m3'] for c in controls], [b[c]['m3'] for c in controls], compute_kappa=False),
        'm2': count_stats([a[c]['m2'] for c in codes], [b[c]['m2'] for c in codes]),
        'm2_options': {'n': len(codes), 'mean_jaccard': sum(jaccard(a[c]['m2_options'], b[c]['m2_options'])
                                                        for c in codes) / len(codes),
                       'empty_union_jaccard': 1.0, 'averaging': 'macro: arithmetic mean of row-level Jaccard'},
        'disagreements': [],
        'method': {'pairing': 'by code; row order ignored', 'notes': 'not compared or included',
                   'table_orientation': 'rows=A, columns=B', 'undefined_kappa': 'null with reason',
                   'scope': 'non-human blinded AI inter-rater agreement; not correctness or adjudication'},
    }
    fields = ('m1', 'm2', 'm3', 'm2_options')
    for code in codes:
        if any(a[code][field] != b[code][field] for field in fields):
            result['disagreements'].append({'code': code, **{
                label: {f: sorted(source[code][f]) if f == 'm2_options' else source[code][f] for f in fields}
                for label, source in [('a', a), ('b', b)]}})
    if key_path is not None:
        arms = load_key(key_path, a, b)
        # Aggregate counts/rates only: never attach source arms to individual codes.
        result['by_arm'] = {arm: _raw_agreements(a, b, [c for c in codes if arms[c] == arm])
                            for arm in ('before', 'after') if arm in arms.values()}
    return result


def _fmt(value):
    return 'NA' if value is None else f'{value:.6f}'


def _agreement_text(value):
    return f"{value['matches']}/{value['n']}（{_fmt(value['rate'])}）"


def _escape(value):
    return str(value).replace('\\', '\\\\').replace('|', '\\|').replace('`', '\\`')


def _table(title, metric):
    counts = metric['crosstab']['counts']
    return [f'### {title}（列 A、欄 B）', '', '| A \\ B | 0 | 1 |', '|---|---:|---:|',
            f'| 0 | {counts[0][0]} | {counts[0][1]} |', f'| 1 | {counts[1][0]} | {counts[1][1]} |', '']


def to_markdown(result):
    m1, m2, m3 = result['m1'], result['m2'], result['m3']
    lines = ['# 盲化 AI 評分者一致性（非人工判定）', '',
             f"- 配對列數：{result['n']}；控制列：{result['control_n']}。以代號配對，不依列順序。",
             '- 只比較判定值與方案集合；note 不參與比較，也不輸出。這是評分者一致性，不代表判定正確性。',
             '- 一致率範圍 0–1，均列分子／分母；NA 表示無資料或未定義。', '',
             '| 指標 | 數值 |', '|---|---|',
             f"| M1 原始一致率 | {_agreement_text(m1['agreement'])} |",
             f"| M1 Cohen's kappa | {_fmt(m1['cohen_kappa'])} |",
             f"| M3 控制列一致率 | {_agreement_text(m3['agreement'])} |",
             f"| M2 完全一致率 | {_agreement_text(m2['exact_agreement'])} |",
             f"| M2 平均絕對差 | {_fmt(m2['mean_absolute_difference'])} |",
             f"| M2 線性加權 kappa | {_fmt(m2['linear_weighted_kappa'])} |",
             f"| M2 options 逐列 Jaccard 平均 | {_fmt(result['m2_options']['mean_jaccard'])} |", '',
             f"- M3：{m3['kappa_reason']}。",
             '- M2 採計數尺度的線性距離 |i−j|，保留整數間距，不將未出現的類別壓縮。',
             '- Jaccard = 交集項數／聯集項數；空集合與空集合定為 1，取全部配對列的算術平均。']
    for label, metric in [('M1', m1), ('M2', m2)]:
        if metric['kappa_reason']:
            lines.append(f"- {label} kappa 為 NA：{metric['kappa_reason']}。")
    lines += [''] + _table('M1 交叉表', m1) + _table('M3 控制列交叉表', m3)
    if 'by_arm' in result:
        lines += ['## 依 arm 分組（僅彙總一致率）', '',
                  '| arm | 列數 | M1 | M2 | M3 控制列 | options Jaccard 平均 |', '|---|---:|---|---|---|---:|']
        for arm, group in result['by_arm'].items():
            lines.append(f"| {arm} | {group['n']} | {_agreement_text(group['m1'])} | {_agreement_text(group['m2'])} | "
                         f"{_agreement_text(group['m3'])} | {_fmt(group['m2_options_mean_jaccard'])} |")
        lines.append('')
    lines += ['## 不一致代號（不解盲）', '',
              '| code | A m1 | B m1 | A m2 | B m2 | A m3 | B m3 | A options | B options |',
              '|---|---:|---:|---:|---:|---|---|---|---|']
    for row in result['disagreements']:
        a, b = row['a'], row['b']
        show = lambda v: 'NA' if v is None else str(v)
        options = lambda v: ';'.join(str(x) for x in v) or '∅'
        lines.append(f"| {_escape(row['code'])} | {a['m1']} | {b['m1']} | {a['m2']} | {b['m2']} | "
                     f"{show(a['m3'])} | {show(b['m3'])} | {options(a['m2_options'])} | {options(b['m2_options'])} |")
    if not result['disagreements']:
        lines += ['', '無不一致代號。']
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a', required=True, help='評分者 A 的 filled CSV')
    parser.add_argument('--b', required=True, help='評分者 B 的 filled CSV')
    parser.add_argument('--expected-rows', type=int, default=EXPECTED_ROWS, help='預期配對列數，預設 48；盲測集指定 84')
    parser.add_argument('--key', help='可選；只有明確提供才讀取並按 arm 彙總')
    parser.add_argument('--out-json', required=True)
    parser.add_argument('--out-md', required=True)
    args = parser.parse_args(argv)
    try:
        outputs = [Path(args.out_json).resolve(), Path(args.out_md).resolve()]
        inputs = {Path(p).resolve() for p in (args.a, args.b, args.key) if p is not None}
        if outputs[0] == outputs[1] or any(p in inputs for p in outputs):
            raise AgreementError('輸出路徑不可互相重複，也不可覆寫輸入 CSV 或對照表')
        result = analyze(args.a, args.b, args.key, args.expected_rows)
        # Validation and rendering finish before opening any output file.
        serialized = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        markdown = to_markdown(result)
        for path, body in zip(outputs, (serialized, markdown)):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding='utf-8')
    except (AgreementError, OSError) as exc:
        parser.exit(1, f'ERROR: {exc}\n')
    print(f"Validated {result['n']} paired rows; {len(result['disagreements'])} disagreement codes; reports written.")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
