"""Offline two-rater analysis; publish only whitelisted numeric summaries.

Run only by the mapping holder after both independent ratings are delivered.
All experiment inputs are explicit; no model runner or generation is invoked.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parent
RATERS = {'codex': 'Codex', 'b': 'Claude B'}
ROWS, CONTROLS = 84, 18
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}')


class AnalysisError(ValueError):
    pass


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh, strict=True))


def child(tool, *args):
    # Tool errors may contain source text or paths: do not relay child streams.
    result = subprocess.run([sys.executable, str(TOOLS / tool), *map(str, args)],
                            capture_output=True, text=True)
    if result.returncode:
        raise AnalysisError(f'{tool} failed; no public output was published')


def mapping(args):
    key_sha = digest(args.key)
    if Path(args.commitment).read_text(encoding='utf-8').strip() != f'SHA-256: {key_sha}':
        raise AnalysisError('KEY_COMMITMENT SHA-256 mismatch')
    keys = read_csv(args.key)
    if len(keys) != ROWS or sum(k['is_control'] == '1' for k in keys) != CONTROLS:
        raise AnalysisError('Expected 84 rows and 18 control rows')
    if any(not ID.fullmatch(k['code']) or not ID.fullmatch(k['case']) for k in keys):
        raise AnalysisError('Codes and case IDs must be plain identifiers')
    case_ids = {k['case'] for k in keys}
    expected = {(arm, str(run), cid) for arm in ('before', 'after')
                for run in (1, 2, 3) for cid in case_ids}
    if len(case_ids) != 14 or {(k['arm'], k['run'], k['case']) for k in keys} != expected:
        raise AnalysisError('Expected 14 cases x 3 runs x both arms')
    if len({k['code'] for k in keys}) != ROWS:
        raise AnalysisError('Duplicate codes')
    for cid in case_ids:
        group = [k for k in keys if k['case'] == cid]
        if len({(k['is_control'], k['reasonable_options_count']) for k in group}) != 1:
            raise AnalysisError('Inconsistent case metadata across runs/arms')
    if ',' not in args.cases and Path(args.cases).is_dir():
        files = sorted(Path(args.cases).glob('*.json'))
    else:
        files = [Path(p.strip()) for p in args.cases.split(',') if p.strip()]
    cases = [json.loads(p.read_text(encoding='utf-8')) for p in files]
    if len(cases) != 14 or {c['id'] for c in cases} != case_ids:
        raise AnalysisError('Explicit case inputs do not match committed mapping')
    supplement = (json.loads(Path(args.case_types).read_text(encoding='utf-8')).get('case_types', {})
                  if args.case_types else {})
    by_case = {c['id']: c.get('rubric') or {} for c in cases}
    for k in keys:
        rubric = by_case[k['case']]
        is_control = rubric.get('case_type', supplement.get(k['case'])) == 'control'
        options = rubric.get('reasonable_options')
        if (is_control != (k['is_control'] == '1') or not isinstance(options, list)
                or len(options) != int(k['reasonable_options_count'])):
            raise AnalysisError('Rubric applicability/options do not match mapping')
    # Validate actual source completeness independently of metrics' permissive row loader.
    source_cases = {c['id']: (c, p) for c, p in zip(cases, files)}
    for arm in ('before', 'after'):
        for run in (1, 2, 3):
            directory = Path(args.root) / arm / f'run{run}'
            manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
            if set(manifest.get('cases', {})) != case_ids:
                raise AnalysisError('Manifest case set does not match mapping')
            for cid, (case, path) in source_cases.items():
                entry = manifest['cases'][cid]
                rec = json.loads((directory / (cid + '.result.json')).read_text(encoding='utf-8'))
                turns = rec.get('turns') or []
                if (entry.get('status') != 'ok' or rec.get('id') != cid
                        or len(turns) != len(case.get('turns') or [case.get('question')])
                        or any(not isinstance(t, dict) or t.get('error')
                               or not isinstance(t.get('reply'), str) or not t['reply'].strip() for t in turns)
                        or any((call.get('diag') or {}).get('status') == 'connection_error'
                               for t in turns for call in (t.get('llm_calls') or []))):
                    raise AnalysisError('Incomplete or invalid source result')
                if entry.get('sha256') and digest(path) != entry['sha256']:
                    raise AnalysisError('Manifest case SHA-256 mismatch')
    types = {cid: rubric.get('case_type', supplement.get(cid)) for cid, rubric in by_case.items()}
    return keys, key_sha, types


def clean_metrics(raw, keys):
    expected = {(k['arm'], int(k['run']), k['case']) for k in keys}
    actual = {(r['arm'], r['run'], r['case']) for r in raw['rows']}
    if (len(raw['rows']) != ROWS or actual != expected or raw['adjudication_unknown_rows']
            or any(r['state'] != 'ok' for r in raw['rows'])):
        raise AnalysisError('Results incomplete or not aligned with mapping')
    arms = {}
    for arm in ('before', 'after'):
        source = raw['summary']['arms'][arm]
        values = {}
        for metric in ('M1', 'M2', 'M3'):
            source_metric = source[metric]
            n = 9 if metric == 'M3' else 42
            if source_metric['decided'] != n or source_metric['n'] != n:
                raise AnalysisError('Incomplete M1-M3 decisions or wrong control applicability')
            values[metric] = {f: source_metric[f] for f in ('sum', 'n', 'decided')}
        total = sum(int(k['reasonable_options_count']) for k in keys if k['arm'] == arm)
        values['M2'].update(mean=values['M2']['sum'] / 42,
                            reasonable_options_total=total,
                            retention_rate=values['M2']['sum'] / total if total else None)
        values['M3']['control_rows'] = source['M3']['control_rows']
        arms[arm] = values
    before, after = (arms[a]['M2']['sum'] for a in ('before', 'after'))
    decrease = (before - after) / before if before else None
    # Exact integer comparison for the preregistered strict >10% threshold.
    return {'arms': arms, 'M2_relative_decrease': {
        'value': decrease, 'percent': decrease * 100 if decrease is not None else None,
        'exceeds_10_percent': 10 * (before - after) > before if before else None,
        'reason': None if before else 'Before M2 is zero; relative decrease undefined'}}


def markdown_summary(summary):
    roles = summary['analysis_roles']
    lines = ['# 盲測集雙判定者分析（非人工判定）', '',
             f"- 分析模式：{roles['mode']}；主分析：{roles['primary'] or '未指定，兩份並列'}；敏感度分析：{roles['sensitivity'] or '未指定'}。",
             '- M2 相對下降 = (Before−After)/Before；嚴格 >10% 才超過門檻。Before=0 時不定義。',
             '- 一致性不代表正確性；若結論不同，保留兩份結果並說明判定者敏感性。', '',
             '| 判定者 | arm | M1 錯誤/列數 | M2 保留數/清單總數 | M2 每列平均 | M3 過度拒絕/控制列 |',
             '|---|---|---|---|---|---|']
    for rater, metrics in summary['raters'].items():
        for arm, vals in metrics['arms'].items():
            m1, m2, m3 = (vals[m] for m in ('M1', 'M2', 'M3'))
            lines.append(f"| {RATERS[rater]} | {arm} | {m1['sum']}/{m1['n']} | {m2['sum']}/{m2['reasonable_options_total']} | {m2['mean']:.6f} | {m3['sum']}/{m3['n']} |")
    for rater, metrics in summary['raters'].items():
        v = metrics['M2_relative_decrease']
        pct = 'NA' if v['percent'] is None else f"{v['percent']:.6f}%"
        lines.append(f"\n- {RATERS[rater]} M2 相對下降：{pct}；超過 >10%：{v['exceeds_10_percent']}。")
    lines += ['', '- 整體與分臂一致性見同目錄 agreement／agreement_by_arm 的 JSON 與 Markdown；其中 A=Codex，B=Claude B。',
              '', '## 分歧列（只列識別碼與判定值，不含 note）', '',
              '| code | case | run | Codex m1/m2/m3/options | Claude B m1/m2/m3/options |',
              '|---|---|---|---|---|']
    for row in summary['disagreements']:
        vals = [json.dumps(row[r], ensure_ascii=False, sort_keys=True) for r in RATERS]
        lines.append(f"| {row['code']} | {row['case']} | {row['run']} | {vals[0]} | {vals[1]} |")
    if not summary['disagreements']:
        lines.append('| 無 | — | — | — | — |')
    return '\n'.join(lines) + '\n'


def analyze(args):
    output = Path(args.out_dir).resolve()
    if output.exists():
        raise AnalysisError('Output directory must not already exist')
    if Path(args.codex_filled).resolve() == Path(args.b_filled).resolve():
        raise AnalysisError('Two distinct rater input files are required')
    keys, key_sha, types = mapping(args)
    roles = {'primary': None if args.primary == 'none' else args.primary,
             'sensitivity': None if args.primary == 'none' else ('b' if args.primary == 'codex' else 'codex'),
             'mode': 'side_by_side' if args.primary == 'none' else 'primary_and_sensitivity'}
    summary = {'analysis_roles': roles, 'n': ROWS, 'control_n': CONTROLS,
               'key_sha256': key_sha, 'filled_sha256': {r: digest(getattr(args, r + '_filled')) for r in RATERS},
               'raters': {}, 'agreement_labels': {'a': 'Codex', 'b': 'Claude B'}}
    # No intermediates, full metrics, source paths or tool logs enter public output.
    with tempfile.TemporaryDirectory(prefix='a3-adjudication-', dir=args.scratch_dir) as work:
        temp = Path(work)
        empty_types = temp / 'case_types.json'
        empty_types.write_text('{"case_types": {}}', encoding='utf-8')
        # Metrics only needs case IDs/types. Stage minimal metadata to avoid the
        # legacy runner interpreting a long comma-list as one filesystem path.
        metadata = temp / 'case_metadata'
        metadata.mkdir()
        for cid, case_type in types.items():
            (metadata / (cid + '.json')).write_text(json.dumps(
                {'id': cid, 'rubric': {'case_type': case_type}}), encoding='utf-8')
        for rater, label in RATERS.items():
            merged, metrics = temp / (rater + '.csv'), temp / (rater + '.json')
            child('a3_adjudication_pack.py', 'merge', '--filled', getattr(args, rater + '_filled'),
                  '--key', args.key, '--commitment', args.commitment, '--rater-label', label, '--out', merged)
            command = ['--root', args.root, '--cases', metadata, '--adjudication', merged,
                       '--adjudication-label', '非人工判定（盲化 AI，判定者 ' + label + '）',
                       '--case-types', args.case_types or empty_types, '--out-json', metrics]
            for option in ('auto', 'm5'):
                if getattr(args, option):
                    command += ['--' + option, getattr(args, option)]
            child('a3_metrics.py', *command)
            summary['raters'][rater] = clean_metrics(json.loads(metrics.read_text(encoding='utf-8')), keys)
        files = {}
        for grouped in (False, True):
            stem = 'agreement_by_arm' if grouped else 'agreement'
            cmd = ['--a', args.codex_filled, '--b', args.b_filled, '--expected-rows', str(ROWS),
                   '--out-json', temp / (stem + '.json'), '--out-md', temp / (stem + '.md')]
            if grouped:
                cmd += ['--key', args.key]
            child('a3_agreement.py', *cmd)
            for suffix in ('.json', '.md'):
                files[stem + suffix] = (temp / (stem + suffix)).read_text(encoding='utf-8')
        agreement = json.loads(files['agreement.json'])
        if agreement['control_n'] != CONTROLS:
            raise AnalysisError('Agreement control row count mismatch')
        # Agreement tool already whitelists numeric fields, code and no note.
        keymap = {k['code']: k for k in keys}
        summary['disagreements'] = [{'code': d['code'], 'case': keymap[d['code']]['case'],
                                     'run': int(keymap[d['code']]['run']),
                                     'codex': d['a'], 'b': d['b']} for d in agreement['disagreements']]
        files['summary.json'] = json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
        files['summary.md'] = markdown_summary(summary)
        # Build everything before creating the final directory; refuse overwrites.
        output.mkdir(parents=True, exist_ok=False, mode=0o700)
        for name, body in files.items():
            with (output / name).open('x', encoding='utf-8') as fh:
                fh.write(body)
            os.chmod(output / name, 0o600)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('codex-filled', 'b-filled', 'key', 'commitment', 'root', 'cases', 'out-dir'):
        parser.add_argument('--' + option, required=True)
    parser.add_argument('--primary', choices=('none', 'codex', 'b'), default='none',
                        help='none: side by side; codex/b: explicit primary and other as sensitivity')
    for option in ('auto', 'm5', 'case-types', 'scratch-dir'):
        parser.add_argument('--' + option)
    args = parser.parse_args(argv)
    try:
        analyze(args)
    except AnalysisError as exc:
        parser.exit(1, f'{exc}\n')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, csv.Error):
        # Deliberately suppress untrusted input strings, paths and child tracebacks.
        parser.exit(1, 'Analysis failed validation or a tool failed; no source text is displayed.\n')
    print('Validated 84 rows / 18 controls; six aggregate reports published.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
