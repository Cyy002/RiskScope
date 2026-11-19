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


def build(cases_file, raw_dir, tag):
    cases = rs.load_cases(cases_file)
    by_id = {c['id']: c for c in cases}
    rows = [r for r in rs.collect(cases, raw_dir) if r['tag'] == tag and not r.get('missing')]
    labels, counter = {}, Counter()
    for c in cases:
        v = c['expected']['verifier'] or '控制'
        counter[v] += 1
        labels[c['id']] = f'{v} #{counter[v]}'
    out = []
    for r in rows:
        case = by_id[r['case']]
        run_dir = Path(raw_dir) / tag / f"{r['case']}_r{r['run']}"
        res = json.loads((run_dir / 'result.json').read_text(encoding='utf-8'))
        oc = res.get('outcome') or {}
        body = rt.strip_note(oc.get('final_text') or '')
        repairs = sorted(run_dir.glob('repair*.txt'))
        rec = {'label': labels[r['case']], 'run': r['run'], 'group': r['group'], 'status': r['status'],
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
                rec['repair_failure'] = None if (success or rec['repair_unverifiable']) else _repair_failure_category(
                    tr, oc.get('status'), oc.get('stop_reason'), oc.get('extraction_failure'))
        else:
            rec['false_positive'] = r['false_positive']
            rec['fp_verifiers'] = sorted({v for v, _ in r['violations_r0']})
        out.append(rec)
    return out


def _frac(k, n):
    return f'{k}/{n}'


def summary(recs):
    err = [r for r in recs if r['group'] == 'error']
    ctl = [r for r in recs if r['group'] == 'control']
    det = [r for r in err if r['detected']]
    out = {'偵測率（預期驗證器）': _frac(len(det), len(err))}
    for v in ('V1', 'V2', 'V3', 'V4'):
        e = [r for r in err if r['label'].startswith(v)]
        out[f'└ {v}'] = _frac(sum(r['detected'] for r in e), len(e))
    out['可疑偵測（V1 重算值≠正確值）'] = _frac(sum(1 for r in det if r.get('suspicious')), len(det))
    out['控制組誤判'] = _frac(sum(r['false_positive'] for r in ctl), len(ctl))
    out['偵測後修正成功'] = _frac(sum(r['repair_success'] for r in det), len(det))
    out['└ status=repaired 但案例無數值正確值（無法核對，不計入成功）'] = _frac(sum(1 for r in det if r.get('repair_unverifiable')), len(det))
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


def to_markdown(recs, tag, ref, sha, runs, cmp=None, cmp_tag=None):
    L = [f'# 隱藏驗收集 v3 recall 結果（ref {ref}）', '',
         '- 本報告**只含統計與分類**：不含任何題目、文件、草稿或宣稱文字，也不含案例中的數字。案例以「預期驗證器 #序號」標示。',
         f'- 案例檔在 repo 外（SHA-256 `{sha}`），原始輸出也在 repo 外；每組跑 {runs} 次，qwen3:8b，`recall_smoke.py --cases-file`。',
         '- 「偵測」＝ round 0 由預期驗證器判 VIOLATION。「修正成功」＝ status=repaired，且移除【系統驗證註記】後的定稿含正確值（數字和單位都要相同）。',
         '- 「可疑偵測」＝ V1 偵測，但工具重算值和正確值不符（可能是換算錯誤之類的假陽性）。']
    if cmp is not None:
        L.append(f'- 對照：同一案例檔、同一工具，對 `{cmp_tag}` 的結果並列在旁。')
    L += ['', '## 1. 摘要', '']
    cur = summary(recs)
    if cmp is None:
        L += ['| 指標 | 結果 |', '|---|---|'] + [f'| {k} | {v} |' for k, v in cur.items()]
    else:
        old = summary(cmp)
        L += [f'| 指標 | {cmp_tag} | **{tag}** |', '|---|---|---|'] + [f'| {k} | {old.get(k, "—")} | **{v}** |' for k, v in cur.items()]
    L.append('')
    cur_c = _categories(recs)
    old_c = _categories(cmp) if cmp is not None else None
    for title, c in cur_c.items():
        L += [f'## {title}', '']
        if old_c is None:
            L += ['| 分類 | 次數 |', '|---|---|'] + [f'| {k} | {v} |' for k, v in c.most_common()] + ([] if c else ['| （無） | 0 |'])
        else:
            o = old_c[title]
            keys = list(dict.fromkeys([k for k, _ in c.most_common()] + [k for k, _ in o.most_common()]))
            L += [f'| 分類 | {cmp_tag} | **{tag}** |', '|---|---|---|'] + [f'| {k} | {o.get(k, 0)} | **{c.get(k, 0)}** |' for k in keys]
            if not keys:
                L.append('| （無） | 0 | **0** |')
        L.append('')
    old_by = {(r['label'], r['run']): r for r in (cmp or [])}
    head = '| 案例 | 次 | 初次抽取 | 結果 | 漏判原因／誤判 | status | 修正 | 定稿本文內部術語 |'
    sep = '|---|---|---|---|---|---|---|---|'
    if cmp is not None:
        head += f' {cmp_tag} 結果 |'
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
        line = (f"| {r['label']} | {r['run']} | {'是' if r['initial_valid'] else '否'} | {res} | {why} | {r['status']} | {fix} | "
                f"{'、'.join(r['leak_final']) or '無'} |")
        if cmp is not None:
            line += f" {_result_cell(old_by.get((r['label'], r['run'])))} |"
        L.append(line)
    return '\n'.join(L) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--cases-file', required=True)
    ap.add_argument('--raw-dir', required=True)
    ap.add_argument('--tag', required=True)
    ap.add_argument('--out-md', required=True)
    ap.add_argument('--compare-tag', help='並列對照的另一個 tag（同一 raw dir）')
    a = ap.parse_args(argv)
    import hashlib
    cases_file = Path(a.cases_file).expanduser()
    raw = Path(a.raw_dir).expanduser()
    sha = hashlib.sha256(cases_file.read_bytes()).hexdigest()
    meta = json.loads((raw / a.tag / 'meta.json').read_text(encoding='utf-8'))
    recs = build(cases_file, raw, a.tag)
    runs = max((r['run'] for r in recs), default=0)
    cmp = build(cases_file, raw, a.compare_tag) if a.compare_tag else None
    Path(a.out_md).write_text(to_markdown(recs, a.tag, meta.get('ref', a.tag), sha, runs, cmp, a.compare_tag),
                              encoding='utf-8')
    print(f'# {len(recs)} runs -> {a.out_md}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
