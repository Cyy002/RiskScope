"""Package 13: statistics-only report for a recall run on a HIDDEN case set.

Reads recall_smoke.py results (raw dir outside the repo) and writes a report
that contains ONLY aggregate statistics and categories -- no question,
document, draft or claim text and no case numbers. Rows are labelled by
expected verifier and an index (e.g. "V1 #2"); case ids are not printed.

Contents:
  - detection by expected verifier (round 0 VIOLATION from that verifier),
    plus "suspicious detections": V1 detections whose tool-recomputed value
    does not equal any of the case's correct values (unit-aware), i.e.
    detections that may be artefacts rather than real catches;
  - control-group false positives;
  - repair success among detected runs (status repaired AND the final text,
    note removed, contains a correct value -- unit-aware);
  - miss-reason categories and repair-failure categories;
  - internal-term leakage into the draft BODY (final text with the
    【系統驗證註記】 block removed, and every repair draft).

usage: .venv/bin/python ai_progress/ASSIGNMENT3/tools/recall_stats_report.py \\
         --cases-file <hidden cases.json> --raw-dir <hidden raw root> --tag <ref short hash> --out-md <report>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import recall_repair_trace as rt  # noqa: E402
import recall_smoke as rs  # noqa: E402

#: Internal pipeline vocabulary that should never reach the user-visible draft body.
INTERNAL_TERMS = ('驗證器', 'VIOLATION', 'UNKNOWN', 'PASS', '工具重算', '重算值', '宣稱值', 'draft_quote', 'binding',
                  'advice_verify', 'verify_v', '抽取', 'extraction', 'MISSING_DATA', 'AMBIGUOUS', 'OUT_OF_SCOPE')
_VERIFIER_TOKEN_RE = re.compile(r'(?<![A-Za-z0-9])V[1-5](?![0-9])')


def leaked_terms(text):
    found = [t for t in INTERNAL_TERMS if t in (text or '')]
    if _VERIFIER_TOKEN_RE.search(text or ''):
        found.append('V1–V5 代號')
    return found


def _miss_category(reason):
    if not reason:
        return None
    if reason.startswith('初次抽取無效'):
        return reason  # e.g. 初次抽取無效（json_parse）
    if reason.startswith('抽取沒抽到'):
        return '抽取沒抽到（預期驗證器無紀錄）'
    if reason.startswith('引文 gate'):
        return '引文 gate 擋掉'
    if reason.startswith('驗證器判 UNKNOWN'):
        return reason.replace('驗證器判 ', '驗證器 ')
    if reason.startswith('驗證器判 PASS'):
        return '驗證器判 PASS'
    return '其他'


def _repair_failure_category(trace, status, stop_reason, extraction_failure=None):
    if status == 'repaired':
        return 'status=repaired 但定稿不含正確值'
    ef = extraction_failure or {}
    if ef.get('failure_kind') == 'llm_error' and ef.get('round', 0) >= 1:
        return f"重新抽取時模型端錯誤（{ef.get('llm_status') or 'llm_error'}{'：' + ef['detail'] if ef.get('detail') else ''}）"
    if not trace['rounds']:
        return f'未進入修正（status {status}{"，" + stop_reason if stop_reason else ""}）'
    last = trace['rounds'][-1]['per_violation']
    whys = [w for _, s, w in last if s != '解除']
    if not whys:
        return '最後一輪已解除但未採用（候選選擇）'
    w = whys[0]
    for key, label in (('漏項', '重新抽取漏掉該宣稱'), ('不完整', '重新抽取不完整（有丟棄項）'),
                       ('VIOLATION', '修正後仍判 VIOLATION'), ('UNKNOWN', '修正後判 UNKNOWN'),
                       ('失敗', '重新抽取失敗／未執行')):
        if key in w:
            return label
    return '其他'


def _quantile(values, q):
    xs = sorted(values)
    if not xs:
        return None
    pos = (len(xs) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def build(cases_file, raw_dir, tag, show_ids=False):
    cases = rs.load_cases(cases_file)
    by_id = {c['id']: c for c in cases}
    rows = [r for r in rs.collect(cases, raw_dir) if r['tag'] == tag and not r.get('missing')]
    labels, counter = {}, Counter()
    for c in cases:
        v = c['expected']['verifier'] or '控制'
        counter[v] += 1
        labels[c['id']] = c['id'] if show_ids else f'{v} #{counter[v]}'
    out = []
    for r in rows:
        case = by_id[r['case']]
        run_dir = Path(raw_dir) / tag / f"{r['case']}_r{r['run']}"
        res = json.loads((run_dir / 'result.json').read_text(encoding='utf-8'))
        oc = res.get('outcome') or {}
        body = rt.strip_note(oc.get('final_text') or '')
        repairs = sorted(run_dir.glob('repair*.txt'))
        rec = {'label': labels[r['case']], 'run': r['run'], 'group': r['group'], 'status': r['status'],
               'repair_kind': oc.get('repair_kind') if oc.get('status') == 'repaired' else None,
               'http_5xx_retries': int(oc.get('http_5xx_retries') or 0),
               'http_error_calls': sum(1 for c in res.get('calls', []) if c.get('status') == 'http_error'),
               'expected_verifier': case['expected']['verifier'], 'wall_s': res.get('wall_s'),
               'initial_valid': r['initial_valid'], 'leak_final': leaked_terms(body),
               'leak_repair': sorted({t for f in repairs for t in leaked_terms(f.read_text(encoding='utf-8'))}),
               'n_repair_drafts': len(repairs)}
        if r['group'] == 'error':
            rec['detected'] = r['detected']
            rec['miss'] = _miss_category(r.get('miss_reason'))
            if r['detected']:
                tr = rt.trace_case(run_dir, case)
                exp = case['expected']
                recomputed = [f"{x['recomputed_value']}{x.get('recomputed_unit') or ''}" for x in (tr or {}).get('recomputed', [])
                              if x.get('recomputed_value') not in (None, '')]
                rec['suspicious'] = bool(recomputed) and exp['verifier'] == 'V1' and not any(
                    rt.value_present(cv, rv) for rv in recomputed for cv in exp.get('correct_values') or [])
                verifiable = bool(exp.get('correct_values'))
                rec['repair_unverifiable'] = oc.get('status') == 'repaired' and not verifiable
                success = oc.get('status') == 'repaired' and verifiable and any(
                    rt.value_present(v, body) for v in exp.get('correct_values') or [])
                rec['repair_success'] = success
                rec['corrected_without_value'] = (oc.get('status') == 'repaired' and oc.get('repair_kind') == 'repaired_corrected'
                                                  and verifiable and not success)
                rec['repair_failure'] = None if (success or rec['repair_unverifiable']) else _repair_failure_category(
                    tr, oc.get('status'), oc.get('stop_reason'), oc.get('extraction_failure'))
        else:
            rec['false_positive'] = r['false_positive']
            rec['fp_verifiers'] = sorted({v for v, _ in r['violations_r0']})
        out.append(rec)
    return out


def _frac(k, n):
    return f'{k}/{n}'


KNOWN_REPAIR_KINDS = ('repaired_corrected', 'repaired_text_check', 'repaired_withdrawn')


def repair_kind_buckets(rep_runs):
    """review-b r3 N4: every status=repaired run lands in exactly one bucket,
    so the buckets always add up to the repaired total."""
    b = {'repaired_corrected': 0, 'repaired_text_check': 0, 'repaired_withdrawn': 0, 'unlabelled': 0, 'other': 0}
    for r in rep_runs:
        k = r.get('repair_kind')
        if not k:
            b['unlabelled'] += 1
        elif k in KNOWN_REPAIR_KINDS:
            b[k] += 1
        else:
            b['other'] += 1
    return b


def summary(recs):
    err = [r for r in recs if r['group'] == 'error']
    ctl = [r for r in recs if r['group'] == 'control']
    det = [r for r in err if r['detected']]
    out = {'偵測率（預期驗證器）': _frac(len(det), len(err))}
    for v in ('V1', 'V2', 'V3', 'V4'):
        e = [r for r in err if r['expected_verifier'] == v]
        out[f'└ {v}'] = _frac(sum(r['detected'] for r in e), len(e))
    out['可疑偵測（V1 重算值≠正確值）'] = _frac(sum(1 for r in det if r.get('suspicious')), len(det))
    out['控制組誤判'] = _frac(sum(r['false_positive'] for r in ctl), len(ctl))
    out['偵測後修正成功'] = _frac(sum(r['repair_success'] for r in det), len(det))
    out['└ status=repaired 但案例無數值正確值（無法核對，不計入成功）'] = _frac(sum(1 for r in det if r.get('repair_unverifiable')), len(det))
    rep_runs = [r for r in det if r['status'] == 'repaired']
    out['偵測後 status=repaired'] = _frac(len(rep_runs), len(det))
    out['└ repaired_corrected（修正數字）'] = _frac(sum(1 for r in rep_runs if r.get('repair_kind') == 'repaired_corrected'), len(rep_runs))
    out['└ repaired_text_check（文字檢查解除，另列）'] = _frac(sum(1 for r in rep_runs if r.get('repair_kind') == 'repaired_text_check'), len(rep_runs))
    out['└ repaired_withdrawn（撤回宣稱）'] = _frac(sum(1 for r in rep_runs if r.get('repair_kind') == 'repaired_withdrawn'), len(rep_runs))
    out['└ 未區分（該版本沒有 repair_kind）'] = _frac(sum(1 for r in rep_runs if not r.get('repair_kind')), len(rep_runs))
    buckets = repair_kind_buckets(rep_runs)
    out['└ 其他（未知的 repair_kind 值）'] = _frac(buckets['other'], len(rep_runs))
    total = sum(buckets.values())
    out['└ 合計核對（corrected＋text_check＋withdrawn＋未區分＋其他 ＝ repaired）'] = (
        f"{total} ＝ {len(rep_runs)} {'✓' if total == len(rep_runs) else '✗ 不一致'}")
    n_corr = sum(1 for r in rep_runs if r.get('repair_kind') == 'repaired_corrected')
    out['repaired_corrected 但最終文字不含正確值'] = _frac(sum(1 for r in rep_runs if r.get('corrected_without_value')), n_corr)
    st = Counter(r['status'] for r in recs)
    out['status 分布（全部執行）'] = '、'.join(f'{k} {v}' for k, v in sorted(st.items(), key=lambda x: (-x[1], str(x[0]))))
    walls = [r['wall_s'] for r in recs if r.get('wall_s') is not None]
    med, p90 = _quantile(walls, 0.5), _quantile(walls, 0.9)
    out['每次執行耗時 中位數／p90（秒）'] = f'{med:.1f}／{p90:.1f}' if walls else '—'
    out['http_5xx 重試次數（合計／有重試的執行數）'] = f"{sum(r['http_5xx_retries'] for r in recs)}／{sum(1 for r in recs if r['http_5xx_retries'])}"
    out['模型呼叫回傳 http_error 的次數（含重試後仍失敗）'] = str(sum(r['http_error_calls'] for r in recs))
    out['初次抽取有效'] = _frac(sum(r['initial_valid'] for r in recs), len(recs))
    out['定稿本文出現內部術語（不含註記）'] = _frac(sum(1 for r in recs if r['leak_final']), len(recs))
    out['修正稿出現內部術語（分母為有修正稿的執行）'] = _frac(sum(1 for r in recs if r['leak_repair']),
                                                     sum(1 for r in recs if r['n_repair_drafts']))
    return out


def _categories(recs):
    err = [r for r in recs if r['group'] == 'error']
    det = [r for r in err if r['detected']]
    ctl = [r for r in recs if r['group'] == 'control']
    return {
        '2. 漏判原因分類': Counter(r['miss'] for r in err if not r['detected']),
        '3. 修正失敗原因分類（偵測但未修正成功；不含無法核對者）': Counter(r['repair_failure'] for r in det
                                                       if not r['repair_success'] and not r.get('repair_unverifiable')),
        '4. 控制組誤判的驗證器': Counter(v for r in ctl if r['false_positive'] for v in r['fp_verifiers']),
        '5. 內部術語外洩（出現次數，以執行為單位）': Counter(
            [f'定稿本文：{t}' for r in recs for t in r['leak_final']] + [f'修正稿：{t}' for r in recs for t in r['leak_repair']]),
    }


def _result_cell(r):
    if r is None:
        return '—'
    if r['group'] == 'error':
        res = ('偵測' + ('（可疑）' if r.get('suspicious') else '')) if r['detected'] else '漏判'
        if r['detected']:
            res += '／修正成功' if r.get('repair_success') else ('／repaired（無法核對）' if r.get('repair_unverifiable') else '／修正失敗')
        return res
    return '誤判' if r['false_positive'] else '無誤判'


def to_markdown(recs, tag, ref, sha, runs, cmps=None, title=None, public=False):
    """cmps: list of (tag, recs) shown before the current tag, oldest first."""
    cmps = cmps or []
    tags = [t for t, _ in cmps] + [tag]
    if public:
        head = [title or f'# recall 結果（ref {ref}）', '',
                f'- 公開案例集（A 已看過），逐例列出案例 id；案例檔 SHA-256 `{sha}`；每組跑 {runs} 次，qwen3:8b，`recall_smoke.py`。']
    else:
        head = [title or f'# 隱藏驗收集 v3 recall 結果（ref {ref}）', '',
                '- 本報告**只含統計與分類**：不含任何題目、文件、草稿或宣稱文字，也不含案例中的數字。案例以「預期驗證器 #序號」標示。',
                f'- 案例檔在 repo 外（SHA-256 `{sha}`），原始輸出也在 repo 外；每組跑 {runs} 次，qwen3:8b，`recall_smoke.py --cases-file`。']
    L = head + [
         '- 「偵測」＝ round 0 由預期驗證器判 VIOLATION。「修正成功」＝ status=repaired，且移除【系統驗證註記】後的定稿含正確值（數字和單位都要相同）。',
         '- 「可疑偵測」＝ V1 偵測，但工具重算值和正確值不符（可能是換算錯誤之類的假陽性）。',
         '- repaired_corrected／repaired_withdrawn 取自管線輸出的 repair_kind（較舊版本沒有這個欄位，顯示為未區分）；http_5xx 重試次數取自管線診斷的 http_5xx_retries。']
    if cmps:
        L.append('- 對照：同一案例檔、同一工具，' + '、'.join(f'`{t}`' for t, _ in cmps) + ' 的結果並列在左。')
    L += ['', '## 1. 摘要', '']
    sums = [summary(r) for _, r in cmps] + [summary(recs)]
    keys = list(dict.fromkeys(k for sm in sums for k in sm))
    L += ['| 指標 | ' + ' | '.join(tags[:-1] + [f'**{tag}**']) + ' |', '|---' * (len(tags) + 1) + '|']
    for k in keys:
        vals = [sm.get(k, '—') for sm in sums]
        vals[-1] = f'**{vals[-1]}**'
        L.append(f'| {k} | ' + ' | '.join(vals) + ' |')
    L.append('')
    cats = [_categories(r) for _, r in cmps] + [_categories(recs)]
    for title in cats[-1]:
        L += [f'## {title}', '']
        cs = [c[title] for c in cats]
        ks = list(dict.fromkeys(k for c in reversed(cs) for k, _ in c.most_common()))
        L += ['| 分類 | ' + ' | '.join(tags[:-1] + [f'**{tag}**']) + ' |', '|---' * (len(tags) + 1) + '|']
        for k in ks:
            vals = [str(c.get(k, 0)) for c in cs]
            vals[-1] = f'**{vals[-1]}**'
            L.append(f'| {k} | ' + ' | '.join(vals) + ' |')
        if not ks:
            L.append('| （無） | ' + ' | '.join(['0'] * (len(tags) - 1) + ['**0**']) + ' |')
        L.append('')
    olds = [({(r['label'], r['run']): r for r in rr}, t) for t, rr in cmps]
    head = '| 案例 | 次 | 初次抽取 | 結果 | 漏判原因／誤判 | status | repair_kind | 修正 | http_5xx 重試 | 定稿本文內部術語 |'
    sep = '|---' * 10 + '|'
    for _, t in olds:
        head += f' {t} 結果 |'
        sep += '---|'
    L += ['## 6. 逐執行明細（無內容）', '', head, sep]
    for r in sorted(recs, key=lambda x: (x['group'] != 'error', x['label'], x['run'])):
        if r['group'] == 'error':
            res = ('偵測' + ('（可疑）' if r.get('suspicious') else '')) if r['detected'] else '漏判'
            why = r.get('miss') or ''
            fix = ('成功' if r.get('repair_success') else ('repaired（無數值可核對）' if r.get('repair_unverifiable')
                                                       else f"失敗：{r.get('repair_failure')}")) if r['detected'] else '—'
        else:
            res = '誤判' if r['false_positive'] else '無誤判'
            why = '、'.join(r['fp_verifiers'])
            fix = '—'
        line = (f"| {r['label']} | {r['run']} | {'是' if r['initial_valid'] else '否'} | {res} | {why} | {r['status']} | "
                f"{r.get('repair_kind') or '—'} | {fix} | {r['http_5xx_retries']} | {'、'.join(r['leak_final']) or '無'} |")
        for by, _t in olds:
            line += f" {_result_cell(by.get((r['label'], r['run'])))} |"
        L.append(line)
    return '\n'.join(L) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--cases-file', required=True)
    ap.add_argument('--raw-dir', required=True)
    ap.add_argument('--tag', required=True)
    ap.add_argument('--out-md', required=True)
    ap.add_argument('--compare-tag', help='並列對照的其他 tag（同一 raw dir；逗號分隔，舊的在前）')
    ap.add_argument('--compare-raw', action='append', default=[], help='TAG=RAW_DIR：從其他 raw dir 讀對照 tag（可重複）')
    ap.add_argument('--show-ids', action='store_true', help='逐例列出案例 id（只用於公開案例集）')
    ap.add_argument('--title', help='報告標題')
    a = ap.parse_args(argv)
    import hashlib
    cases_file = Path(a.cases_file).expanduser()
    raw = Path(a.raw_dir).expanduser()
    sha = hashlib.sha256(cases_file.read_bytes()).hexdigest()
    meta = json.loads((raw / a.tag / 'meta.json').read_text(encoding='utf-8'))
    recs = build(cases_file, raw, a.tag, a.show_ids)
    runs = max((r['run'] for r in recs), default=0)
    cmps = [(t, build(cases_file, raw, t, a.show_ids)) for t in (a.compare_tag or '').split(',') if t]
    for spec in a.compare_raw:
        t, d = spec.split('=', 1)
        cmps.append((t, build(cases_file, Path(d).expanduser(), t.split('@')[0], a.show_ids)))
    Path(a.out_md).write_text(to_markdown(recs, a.tag, meta.get('ref', a.tag), sha, runs, cmps, a.title, a.show_ids),
                              encoding='utf-8')
    print(f'# {len(recs)} runs -> {a.out_md}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
