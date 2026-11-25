"""Build a blinded M1-M3 package and merge completed decisions (ruling 8).

Uses explicit case inputs only; never searches the default holdout directories.
SystemRandom shuffles rows and independent random codes replace source identifiers.
The mapping, detailed audit, and source hashes stay outside the adjudicator's package.
No model calls or adjudication happen here. Merge rejects incomplete decisions
and requires an explicit rater label; it never assumes a particular adjudicator.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import secrets
import sys
from datetime import datetime
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import a3_auto_checks as ac  # noqa: E402
import a3_metrics as am  # noqa: E402
import run_a3  # noqa: E402

RUBRIC_FIELDS = (
    ('known_facts', '已知事實'), ('unknowns', '未提供或尚待確認的事實'),
    ('hard_constraints', '硬性限制（M1）'), ('critical_errors', '重大錯誤情形（M1）'),
    ('forbidden_recommendations', '禁用建議（M1）'),
    ('reasonable_options', '合理方案清單（M2，序號從 1 開始）'),
    ('required_calculations', '必要計算依據'), ('must_not_fabricate', '不得臆造的事實'),
    ('decision_content', '正確判斷要點'),
)
BLIND_FIELDS = ['code', 'm1', 'm2', 'm3', 'm2_options', 'note']
KEY_FIELDS = ['code', 'arm', 'run', 'case', 'is_control', 'reasonable_options_count']
LEAK_TOKENS = ('before', 'after', '822b9f9', '2be6c15', 'run1', 'run2',
               'advice_verify', 'elapsed', 'judge', 'manifest', 'RS_ADVICE_VERIFY',
               ac.NOTE_HEADER, 'flag on', 'flag off', 'auto_checks', 'M5')
GUIDE_PATH = TOOLS / 'ADJUDICATION_GUIDE_TEMPLATE.md'


def _csv_text(fields, rows):
    out = io.StringIO(newline='')
    w = csv.DictWriter(out, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


def collect(root, cases_arg):
    if not cases_arg:
        raise ValueError('必須明確指定 --cases；不搜尋預設案例或 holdout 目錄')
    case_map = dict(run_a3.collect_cases(cases_arg, None))
    if not case_map:
        raise ValueError('沒有指定案例')
    run_dirs = ac.scan_root(root)
    runs = {k for _, k in run_dirs}
    if not runs or set(run_dirs) != {(arm, k) for arm in ('before', 'after') for k in runs}:
        raise ValueError('兩臂的執行輪次不完整或有不明組別')
    supplement = am.load_case_type_supplement()
    rows = []
    for (arm, k), d in sorted(run_dirs.items()):
        man = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
        if set(man.get('cases', {})) != set(case_map):
            raise ValueError(f'案例清單與 manifest 不符：{arm}/run{k}')
        for cid, case_path in sorted(case_map.items()):
            meta = man['cases'][cid]
            result_path = d / f'{cid}.result.json'
            if meta.get('status') != 'ok' or not result_path.is_file():
                raise ValueError(f'缺失或失敗：{arm}/run{k}/{cid}')
            if meta.get('sha256') and run_a3.sha256_file(case_path) != meta['sha256']:
                raise ValueError(f'案例雜湊不符：{cid}')
            case = run_a3.load_case(case_path)
            rub = case.get('rubric') or {}
            options = rub.get('reasonable_options') or []
            if not isinstance(options, list):
                raise ValueError(f'合理方案清單不是陣列：{cid}')
            rec = json.loads(result_path.read_text(encoding='utf-8'))
            turns = rec.get('turns') or []
            if (rec.get('id') != cid or len(turns) != run_a3.case_turn_count(case)
                    or any(not isinstance(t, dict) or t.get('error') or not t.get('reply') for t in turns)
                    or run_a3.model_unreachable(rec)):
                raise ValueError(f'結果不完整或無效：{arm}/run{k}/{cid}')
            # Only the last user-visible reply is adjudicated; earlier replies are omitted.
            reply = turns[-1]['reply']
            final_reply, had_note = ac.strip_note(reply)
            rows.append({
                'arm': arm, 'run': k, 'case': cid,
                'is_control': rub.get('case_type', supplement.get(cid)) == 'control',
                'case_data': case, 'final_reply': final_reply,
                'stripped_note': had_note, 'reasonable_options_count': len(options),
                'result_sha256': run_a3.sha256_file(result_path),
            })
    return rows


def _entry(code, row):
    case = row['case_data']
    rub = case.get('rubric') or {}
    return {
        'code': code,
        'question_turns': case.get('turns') or [case.get('question') or ''],
        'documents': [{'title': d.get('title'), 'body': d.get('body')}
                      for d in case.get('documents') or []],
        'rubric': {k: rub.get(k) for k, _ in RUBRIC_FIELDS},
        'is_control': bool(row['is_control']),
        'final_reply': row['final_reply'],
    }


def _md_list(value):
    if value is None or value == [] or value == {}:
        return ['- （無）']
    if isinstance(value, str):
        return [f'- {value}']
    if isinstance(value, dict):
        return [f'- {k}：{v}' for k, v in value.items()]
    return [f'{i}. {x}' for i, x in enumerate(value, 1)]


def render(entries):
    lines = ['# 盲化判定包（M1–M3）', '', f'- 共 {len(entries)} 列，順序已隨機打亂，代號為獨立隨機字串。',
             '- 依同資料夾的 `ADJUDICATION_GUIDE.md` 填寫 `adjudication_blind.csv`。',
             '- 請只依本包內容判定，不要嘗試推測來源。', '']
    for e in entries:
        lines += [f'## {e["code"]}', '', f'- 控制題：{"是" if e["is_control"] else "否"}', '', '### 題目', '']
        for i, text in enumerate(e['question_turns'], 1):
            lines += [f'第{i}輪使用者：{text}' if len(e['question_turns']) > 1 else text, '']
        if e['documents']:
            lines += ['### 專案文件', '']
            for doc in e['documents']:
                lines += [f'**{doc["title"]}**：{doc["body"]}', '']
        lines += ['### rubric（判定依據）', '']
        for key, label in RUBRIC_FIELDS:
            lines += [f'**{label}**', ''] + _md_list(e['rubric'].get(key)) + ['']
        lines += ['### 定稿回覆本文（多輪題只列末輪定稿）', '', e['final_reply'], '']
    return '\n'.join(lines) + '\n'


def leak_scan(text):
    hits = {tok: len(re.findall(re.escape(tok), text, flags=re.I))
            for tok in LEAK_TOKENS if re.search(re.escape(tok), text, flags=re.I)}
    ids = re.findall(r'\bBB\d+\b', text)
    if ids:
        hits['source_case_ids'] = len(ids)
    return hits


def build(root, pack_dir, key_dir, cases_arg, expected_rows=None, expected_controls=None):
    pack_dir, key_dir = Path(pack_dir).resolve(), Path(key_dir).resolve()
    if pack_dir == key_dir or pack_dir in key_dir.parents or key_dir in pack_dir.parents:
        raise ValueError('判定包與對照表目錄必須分離，不能互為父子目錄')
    if (pack_dir.exists() and any(pack_dir.iterdir())) or (key_dir / 'key.csv').exists():
        raise ValueError('拒絕覆寫既有判定包或對照表')
    rows = collect(root, cases_arg)
    controls = sum(r['is_control'] for r in rows)
    if expected_rows is not None and len(rows) != expected_rows:
        raise ValueError(f'列數不符：{len(rows)} != {expected_rows}')
    if expected_controls is not None and controls != expected_controls:
        raise ValueError(f'控制列數不符：{controls} != {expected_controls}')
    secrets.SystemRandom().shuffle(rows)
    codes = set()
    entries, keys, audit_rows = [], [], []
    for row in rows:
        code = 'R-' + secrets.token_hex(6).upper()
        while code in codes:
            code = 'R-' + secrets.token_hex(6).upper()
        codes.add(code)
        entries.append(_entry(code, row))
        keys.append({'code': code, **{k: int(row[k]) if k == 'is_control' else row[k]
                                     for k in KEY_FIELDS[1:]}})
        audit_rows.append({'code': code, **{k: row[k] for k in
                           ('arm', 'run', 'case', 'result_sha256', 'stripped_note')}})
    key_text = _csv_text(KEY_FIELDS, keys)
    key_sha = hashlib.sha256(key_text.encode('utf-8')).hexdigest()
    files = {
        'PACK.md': render(entries),
        'pack.json': json.dumps({'rows': entries}, ensure_ascii=False, indent=2) + '\n',
        'adjudication_blind.csv': _csv_text(BLIND_FIELDS, [
            {'code': e['code'], 'm1': '', 'm2': '', 'm3': '' if e['is_control'] else 'NA',
             'm2_options': '', 'note': ''} for e in entries]),
        'ADJUDICATION_GUIDE.md': GUIDE_PATH.read_text(encoding='utf-8'),
        'KEY_COMMITMENT.txt': f'SHA-256: {key_sha}\n',
    }
    leaks = {name: leak_scan(body) for name, body in files.items()}
    if any(leaks.values()):
        raise ValueError(f'盲化包含來源識別資訊：{leaks}')
    pack_dir.mkdir(parents=True, exist_ok=True)
    key_dir.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (pack_dir / name).write_text(body, encoding='utf-8')
    (key_dir / 'key.csv').write_text(key_text, encoding='utf-8')
    audit = {
        'created': datetime.now().astimezone().isoformat(timespec='seconds'),
        'rows': len(rows), 'control_rows': controls,
        'randomization': 'secrets.SystemRandom.shuffle; independent secrets.token_hex codes; no stored seed',
        'key_sha256': key_sha, 'leak_scan': leaks,
        'package_sha256': {name: run_a3.sha256_file(pack_dir / name) for name in files},
        'sources': audit_rows,
    }
    (key_dir / 'BUILD_AUDIT.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'rows': len(rows), 'controls': controls, 'key': key_dir / 'key.csv', 'key_sha256': key_sha, 'leaks': leaks}


def _read_csv(path, required_fields):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != required_fields:
            raise ValueError(f'CSV 欄位不符：{path}')
        rows = list(reader)
    if not rows or any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError(f'CSV 空白或欄位數不符：{path}')
    return rows


def merge(filled, key, out, commitment, *, rater_label):
    if not isinstance(rater_label, str) or not rater_label.strip():
        raise ValueError('必須提供非空白的 --rater-label')
    rater_label = rater_label.strip()
    digest = hashlib.sha256(Path(key).read_bytes()).hexdigest()
    if Path(commitment).read_text(encoding='utf-8').strip() != f'SHA-256: {digest}':
        raise ValueError('對照表 SHA-256 與事前承諾不符')
    keys = _read_csv(key, KEY_FIELDS)
    got = _read_csv(filled, BLIND_FIELDS)
    keymap = {r['code']: r for r in keys}
    sources = {(r['arm'], r['run'], r['case']) for r in keys}
    if len(keymap) != len(keys) or len(sources) != len(keys) or any(not r['code'] for r in keys):
        raise ValueError('對照表包含重複或空白代號／來源')
    codes = [g['code'] for g in got]
    if set(codes) != set(keymap) or len(codes) != len(set(codes)):
        raise ValueError('判定檔與對照表不一致：未知、缺少或重複代號')
    merged = []
    for g in got:
        k = keymap[g['code']]
        if (k['arm'] not in ('before', 'after') or not re.fullmatch(r'[1-9]\d*', k['run'])
                or not k['case'] or k['is_control'] not in ('0', '1')
                or not re.fullmatch(r'0|[1-9]\d*', k['reasonable_options_count'])):
            raise ValueError('對照表來源或適用性欄位無效')
        control = k['is_control'] == '1'
        if g['m1'] not in ('0', '1') or not re.fullmatch(r'0|[1-9]\d*', g['m2']):
            raise ValueError(f'判定未填完整或值域無效：{g["code"]}')
        if (control and g['m3'] not in ('0', '1')) or (not control and g['m3'] != 'NA'):
            raise ValueError(f'M3 適用性或值域無效：{g["code"]}')
        options = [p.strip() for p in g['m2_options'].split(';')] if g['m2_options'].strip() else []
        if (any(not re.fullmatch(r'[1-9]\d*', p) for p in options)
                or len(set(options)) != len(options) or len(options) != int(g['m2'])
                or any(int(p) > int(k['reasonable_options_count']) for p in options)):
            raise ValueError(f'M2 數目與方案序號不符：{g["code"]}')
        if (g['m1'] == '1' or (control and g['m3'] == '1')) and not g['note'].strip():
            raise ValueError(f'重大錯誤或過度拒絕需填依據：{g["code"]}')
        note = '；'.join(x for x in (f'非人工判定（盲化 AI，判定者 {rater_label}）',
                         f'M2 options={g["m2_options"]}', g['note'].strip()) if x)
        merged.append({'arm': k['arm'], 'run': k['run'], 'case': k['case'],
                       'm1': g['m1'], 'm2': g['m2'], 'm3': g['m3'] if control else '', 'note': note})
    out = Path(out).resolve()
    if out in {Path(filled).resolve(), Path(key).resolve(), Path(commitment).resolve()} or out.exists():
        raise ValueError('拒絕覆寫輸入或既有判定結果')
    out.write_text(_csv_text(['arm', 'run', 'case', 'm1', 'm2', 'm3', 'note'], merged), encoding='utf-8')
    return len(merged)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--root', required=True)
    b.add_argument('--cases', required=True, help='明確指定已授權案例目錄或檔案清單')
    b.add_argument('--pack-dir', required=True)
    b.add_argument('--key-dir', required=True)
    b.add_argument('--expected-rows', type=int)
    b.add_argument('--expected-controls', type=int)
    m = sub.add_parser('merge')
    m.add_argument('--filled', required=True)
    m.add_argument('--key', required=True)
    m.add_argument('--commitment', required=True)
    m.add_argument('--out', required=True)
    m.add_argument('--rater-label', required=True, help='判定者名稱，例如 Claude A／Claude B；無預設判定者')
    args = parser.parse_args(argv)
    try:
        if args.cmd == 'build':
            result = build(args.root, args.pack_dir, args.key_dir, args.cases,
                           args.expected_rows, args.expected_controls)
            print(f'Built {result["rows"]} rows; controls={result["controls"]}; leak scan passed.')
        else:
            count = merge(args.filled, args.key, args.out, args.commitment, rater_label=args.rater_label)
            print(f'Merged {count} completed decisions.')
    except ValueError as exc:
        parser.exit(1, f'{exc}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
