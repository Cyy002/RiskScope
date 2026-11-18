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


def _repair_failure_category(trace, status, stop_reason):
    if status == 'repaired':
        return 'status=repaired 但定稿不含正確值'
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
                success = oc.get('status') == 'repaired' and any(rt.value_present(v, body) for v in exp.get('correct_values') or [])
                rec['repair_success'] = success
                rec['repair_failure'] = None if success else _repair_failure_category(tr, oc.get('status'), oc.get('stop_reason'))
        else:
            rec['false_positive'] = r['false_positive']
            rec['fp_verifiers'] = sorted({v for v, _ in r['violations_r0']})
        out.append(rec)
    return out


def _frac(k, n):
    return f'{k}/{n}'


def to_markdown(recs, tag, ref, sha, runs):
    err = [r for r in recs if r['group'] == 'error']
    ctl = [r for r in recs if r['group'] == 'control']
    det = [r for r in err if r['detected']]
    L = [f'# 隱藏驗收集 v3 recall 結果（ref {ref}）', '',
         '- 本報告**只含統計與分類**：不含任何題目、文件、草稿或宣稱文字，也不含案例中的數字。案例以「預期驗證器 #序號」標示。',
         f'- 案例檔在 repo 外（SHA-256 `{sha}`），原始輸出也在 repo 外；每組跑 {runs} 次，qwen3:8b，`recall_smoke.py --cases-file`。',
         '- 「偵測」＝ round 0 由預期驗證器判 VIOLATION。「修正成功」＝ status=repaired，且移除【系統驗證註記】後的定稿含正確值（數字和單位都要相同）。',
         '- 「可疑偵測」＝ V1 偵測，但工具重算值和正確值不符（可能是換算錯誤之類的假陽性）。', '',
         '## 1. 摘要', '', '| 指標 | 結果 |', '|---|---|',
         f'| 偵測率（預期驗證器） | **{_frac(len(det), len(err))}** |']
    for v in ('V1', 'V2', 'V3', 'V4'):
        e = [r for r in err if r['label'].startswith(v)]
        L.append(f"| └ {v} | {_frac(sum(r['detected'] for r in e), len(e))} |")
    L += [f"| 可疑偵測（V1 重算值≠正確值） | {_frac(sum(1 for r in det if r.get('suspicious')), len(det))} |",
          f"| 控制組誤判 | **{_frac(sum(r['false_positive'] for r in ctl), len(ctl))}** |",
          f"| 偵測後修正成功 | **{_frac(sum(r['repair_success'] for r in det), len(det))}** |",
          f"| 初次抽取有效 | {_frac(sum(r['initial_valid'] for r in recs), len(recs))} |",
          f"| 定稿本文出現內部術語（不含註記） | {_frac(sum(1 for r in recs if r['leak_final']), len(recs))} |",
          f"| 修正稿出現內部術語 | {_frac(sum(1 for r in recs if r['leak_repair']), sum(1 for r in recs if r['n_repair_drafts']))}（分母為有修正稿的執行） |",
          '']
    def cat_table(title, items):
        c = Counter(items)
        rows = [f'## {title}', '', '| 分類 | 次數 |', '|---|---|'] + [f'| {k} | {v} |' for k, v in c.most_common()]
        return rows + ([] if c else ['| （無） | 0 |']) + ['']
    L += cat_table('2. 漏判原因分類', [r['miss'] for r in err if not r['detected']])
    L += cat_table('3. 修正失敗原因分類（偵測但未修正成功）', [r['repair_failure'] for r in det if not r['repair_success']])
    L += cat_table('4. 控制組誤判的驗證器', [v for r in ctl if r['false_positive'] for v in r['fp_verifiers']])
    L += cat_table('5. 內部術語外洩（出現次數，以執行為單位）',
                   [f'定稿本文：{t}' for r in recs for t in r['leak_final']] + [f'修正稿：{t}' for r in recs for t in r['leak_repair']])
    L += ['## 6. 逐執行明細（無內容）', '',
          '| 案例 | 次 | 初次抽取 | 結果 | 漏判原因／誤判 | status | 修正 | 定稿本文內部術語 |', '|---|---|---|---|---|---|---|---|']
    for r in sorted(recs, key=lambda x: (x['group'] != 'error', x['label'], x['run'])):
        if r['group'] == 'error':
            res = ('偵測' + ('（可疑）' if r.get('suspicious') else '')) if r['detected'] else '漏判'
            why = r.get('miss') or ''
            fix = ('成功' if r.get('repair_success') else f"失敗：{r.get('repair_failure')}") if r['detected'] else '—'
        else:
            res = '誤判' if r['false_positive'] else '無誤判'
            why = '、'.join(r['fp_verifiers'])
            fix = '—'
        L.append(f"| {r['label']} | {r['run']} | {'是' if r['initial_valid'] else '否'} | {res} | {why} | {r['status']} | {fix} | "
                 f"{'、'.join(r['leak_final']) or '無'} |")
    return '\n'.join(L) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--cases-file', required=True)
    ap.add_argument('--raw-dir', required=True)
    ap.add_argument('--tag', required=True)
    ap.add_argument('--out-md', required=True)
    a = ap.parse_args(argv)
    import hashlib
    cases_file = Path(a.cases_file).expanduser()
    raw = Path(a.raw_dir).expanduser()
    sha = hashlib.sha256(cases_file.read_bytes()).hexdigest()
    meta = json.loads((raw / a.tag / 'meta.json').read_text(encoding='utf-8'))
    recs = build(cases_file, raw, a.tag)
    runs = max((r['run'] for r in recs), default=0)
    Path(a.out_md).write_text(to_markdown(recs, a.tag, meta.get('ref', a.tag), sha, runs), encoding='utf-8')
    print(f'# {len(recs)} runs -> {a.out_md}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
