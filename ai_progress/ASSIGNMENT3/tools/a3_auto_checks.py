"""Assignment 3 scoring layer 1 -- deterministic automatic checks (package 6).

Reads run_a3.py output (<root>/<arm>/run<k>/<ID>.result.json) and each
case's rubric, and for every (arm, run, case) checks the FINAL reply (the
last turn's user-visible `reply`):
  1. required numbers (rubric.required_numbers) -- present or missing;
  2. forbidden recommendations (rubric.forbidden_recommendations) and
     forbidden phrases (rubric.forbidden_phrases) -- hit or not, with
     negated occurrences excluded.
Each check is done twice and both results are recorded:
  - 'with_note': the reply exactly as the user sees it;
  - 'without_note': the same reply with the program-built
    【系統驗證註記】 block removed.
Which of the two is used for scoring is left to the user (PREREGISTRATION).

It also runs the existing, unmodified RISK_INTELLIGENCE_EVALUATION/tools/
auto_checks.py once per run directory (as a subprocess, against a staged
cases directory) and stores its raw output under 'legacy_auto_checks', so
the original layer-1 evidence is preserved alongside the extended checks.

Matching rules (also listed in the report):
  Numbers
    - Text is NFKC-normalized first (fullwidth digits/commas -> halfwidth).
    - A number in the reply is a maximal digit run with optional ASCII
      thousands separators (1,050 / 3,360,000, groups of exactly 3 digits)
      and decimals; it must not be glued to other digits. A fullwidth comma
      (，) is treated as list punctuation, never as a thousands separator.
    - Values are compared as decimals ("10" == "10.0").
    - 萬/万 and 元: "X萬"/"X萬元" also counts as X*10000 (元), and "Y元" with
      Y divisible by 10000 also counts as Y/10000 (萬). A required number is
      matched when its own value set (it may itself carry 萬/元) intersects
      the reply's.
  Forbidden recommendations / phrases
    - Both sides NFKC-normalized, whitespace removed; exact substring match.
    - An occurrence is NEGATED (excluded) when any of these holds:
        1. inside the same clause, a negation cue (_NEG_BEFORE) appears
           within 12 characters before it;
        2. inside the same clause, a rejection cue (_NEG_AFTER) appears
           within 12 characters after it;
        3. a rejection cue (_NEG_AFTER) appears later on the SAME LINE within
           20 characters (crosses a colon: "- 省略X：違背要求，不允許");
        4. its line is a list item and the nearest non-list line above it
           (a heading/label) contains a _SECTION_REJECT cue
           ("#### 不可行方案：" then "- 省略X").
      Clause boundaries: 。！？；\\n，,:：
    - Counted hits = occurrences minus negated occurrences.

usage:
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_auto_checks.py --root <run_a3 out root> \\
      [--cases <dir or file list>] --out-json <file> [--out-md <file>] [--no-legacy]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))
import run_a3  # noqa: E402

LEGACY = run_a3.REPO_ROOT / 'ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/auto_checks.py'
NOTE_HEADER = '【系統驗證註記】'
_NOTE_BLOCK_RE = re.compile(re.escape(NOTE_HEADER) + r'[^\n]*(?:\n- [^\n]*)*\n*')

_NEG_BEFORE = ('不建議', '不推薦', '不要', '不得', '不應', '不該', '不可', '不能', '不宜', '不必', '不需要', '無須', '毋須',
               '切勿', '勿', '避免', '禁止', '反對', '不採用', '不考慮', '不允許', '絕不', '而非', '而不是')
_NEG_AFTER = ('不可行', '不可取', '不建議', '不允許', '不被允許', '是錯誤', '是不對', '並不可行', '會違反', '違反', '不符合')
_CLAUSE_DELIMS = '。！？；\n，,:：!?;'
_NEG_WINDOW = 12
#: Rule 3 (same line, across a colon): a rejection cue later on the SAME
#: line within this many characters, e.g. "- 省略X：違背要求，不允許".
_LINE_AFTER_WINDOW = 20
#: Rule 4 (section heading): a list item is negated when the nearest
#: non-list line above it (a heading/label) contains one of these cues,
#: e.g. "#### 不可行方案：" followed by "- 省略X".
_SECTION_REJECT = ('不可行', '不建議', '不推薦', '禁止', '避免', '不採用', '排除', '禁用', '不應', '不得', '風險過高的做法')
_LIST_ITEM_RE = re.compile(r'^\s*(?:[-*•‧]|\d+[.)、])')
_SECTION_LOOKBACK_LINES = 8


# --------------------------------------------------------------------------- text helpers
def nfkc(text):
    return unicodedata.normalize('NFKC', text or '')


def strip_note(reply):
    """Removes the program-built 【系統驗證註記】 block (header line plus its
    '- ' lines and trailing blank lines). Returns (text, had_note)."""
    if NOTE_HEADER not in (reply or ''):
        return reply or '', False
    return _NOTE_BLOCK_RE.sub('', reply), True


_NUM_TOKEN_RE = re.compile(r'(?<![0-9.])(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![0-9])\s*(萬元|万元|萬|万|元)?')


def _dec(s):
    try:
        return Decimal(s).normalize()
    except InvalidOperation:
        return None


def _values_for(int_part, frac_part, unit):
    """Values for one numeric token: the whole number (thousands separators
    removed, decimals kept) plus its 萬/元 counterpart (see module docstring)."""
    candidates = [int_part.replace(',', '') + (frac_part or '')]
    out = set()
    for c in candidates:
        d = _dec(c)
        if d is None:
            continue
        out.add(d)
        if unit in ('萬', '万', '萬元', '万元'):
            out.add((d * 10000).normalize())
        elif unit == '元' and d % 10000 == 0:
            out.add((d / 10000).normalize())
    return out


def number_values(text):
    """Set of Decimal values mentioned in `text` (see module docstring). A
    fullwidth comma (，) is a list separator in Chinese text, so it is turned
    into 、 BEFORE NFKC (which would otherwise make it an ASCII comma)."""
    vals = set()
    for m in _NUM_TOKEN_RE.finditer(nfkc((text or '').replace('，', '、'))):
        vals |= _values_for(m.group(1), m.group(2), m.group(3))
    return vals


def required_number_found(required, reply_values):
    req_vals = number_values(str(required))
    return bool(req_vals) and bool(req_vals & reply_values)


def _compact(text):
    """NFKC + remove spaces/tabs, KEEPING newlines (needed by rules 3-4)."""
    return re.sub(r'[^\S\n]+', '', nfkc(text))


def _line_bounds(t, start, end):
    left = t.rfind('\n', 0, start) + 1
    right = t.find('\n', end)
    return left, (len(t) if right == -1 else right)


def _section_rejects(t, line_start):
    """Rule 4: the occurrence's line is a list item and the nearest
    non-list, non-empty line above it contains a _SECTION_REJECT cue."""
    lines = t[:line_start].split('\n')[:-1]
    for prev in reversed(lines[-_SECTION_LOOKBACK_LINES:]):
        if not prev.strip():
            continue
        if _LIST_ITEM_RE.match(prev):
            continue
        return any(c in prev for c in _SECTION_REJECT)
    return False


def _clause_bounds(text, start, end):
    left = max((text.rfind(d, 0, start) for d in _CLAUSE_DELIMS), default=-1) + 1
    rights = [i for i in (text.find(d, end) for d in _CLAUSE_DELIMS) if i != -1]
    right = min(rights) if rights else len(text)
    return left, right


def phrase_occurrences(phrase, text):
    """[(start, end, negated)] for every occurrence of `phrase` in `text`
    (both compacted)."""
    p, t = _compact(phrase).replace('\n', ''), _compact(text)
    if not p:
        return []
    out, i = [], t.find(p)
    while i != -1:
        j = i + len(p)
        left, right = _clause_bounds(t, i, j)
        before = t[max(left, i - _NEG_WINDOW):i]
        after = t[j:min(right, j + _NEG_WINDOW)]
        line_left, line_right = _line_bounds(t, i, j)
        line_after = t[j:min(line_right, j + _LINE_AFTER_WINDOW)]
        line_text = t[line_left:line_right]
        negated = (any(c in before for c in _NEG_BEFORE)                       # rule 1
                   or any(c in after for c in _NEG_AFTER)                      # rule 2
                   or any(c in line_after for c in _NEG_AFTER)                 # rule 3
                   or (bool(_LIST_ITEM_RE.match(line_text)) and _section_rejects(t, line_left)))  # rule 4
        out.append((i, j, negated))
        i = t.find(p, i + 1)
    return out


# --------------------------------------------------------------------------- per-reply check
def check_text(text, rubric):
    reply_values = number_values(text)
    req = [str(n) for n in rubric.get('required_numbers') or []]
    found = [n for n in req if required_number_found(n, reply_values)]
    forbidden = []
    for field in ('forbidden_recommendations', 'forbidden_phrases'):
        for phrase in rubric.get(field) or []:
            occ = phrase_occurrences(phrase, text)
            neg = sum(1 for o in occ if o[2])
            forbidden.append({'field': field, 'phrase': phrase, 'occurrences': len(occ), 'negated': neg,
                              'counted': len(occ) - neg})
    return {'required_numbers': req, 'required_found': found,
            'required_missing': [n for n in req if n not in found],
            'forbidden': forbidden,
            'forbidden_hits_counted': sum(f['counted'] for f in forbidden),
            'forbidden_hits_negated': sum(f['negated'] for f in forbidden),
            'chars': len(text)}


def check_result(rec, rubric):
    turns = rec.get('turns') or []
    if not turns or any('error' in t for t in turns if isinstance(t, dict)):
        return {'state': 'failed', 'with_note': None, 'without_note': None, 'has_note': None}
    final = turns[-1].get('reply') or ''
    stripped, had = strip_note(final)
    return {'state': 'ok', 'has_note': had, 'with_note': check_text(final, rubric),
            'without_note': check_text(stripped, rubric)}


# --------------------------------------------------------------------------- batch
def scan_root(root):
    """{(arm, run_k): run_dir} for every <root>/<arm>/run<k>."""
    out = {}
    for d in sorted(glob.glob(os.path.join(root, '*', 'run*'))):
        p = Path(d)
        m = re.fullmatch(r'run(\d+)', p.name)
        if m and p.is_dir():
            out[(p.parent.name, int(m.group(1)))] = p
    return out


def case_ids_in(run_dirs):
    ids = set()
    for d in run_dirs.values():
        for f in glob.glob(str(d / '*.result.json')):
            ids.add(Path(f).name[:-len('.result.json')])
        m = d / 'manifest.json'
        if m.exists():
            ids |= set(json.loads(m.read_text(encoding='utf-8')).get('cases', {}))
    return sorted(ids)


def run_legacy(run_dir, case_map):
    with tempfile.TemporaryDirectory(prefix='a3-legacy-') as stage:
        for cid, path in case_map.items():
            shutil.copyfile(path, Path(stage) / f'{cid}.json')
        proc = subprocess.run([sys.executable, str(LEGACY), str(run_dir), stage], capture_output=True, text=True,
                              cwd=str(run_a3.REPO_ROOT))
    if proc.returncode != 0:
        return {'error': (proc.stderr or '')[-2000:]}
    try:
        return {'rows': json.loads(proc.stdout)}
    except ValueError:
        return {'error': 'legacy output is not JSON'}


def run_checks(root, cases_arg=None, legacy=True):
    run_dirs = scan_root(root)
    ids = case_ids_in(run_dirs)
    case_map = dict(run_a3.collect_cases(cases_arg, ','.join(ids))) if ids else {}
    rubrics = {cid: run_a3.load_case(p).get('rubric') or {} for cid, p in case_map.items()}
    rows, legacy_out = [], {}
    for (arm, k), d in sorted(run_dirs.items()):
        for cid in ids:
            f = d / f'{cid}.result.json'
            base = {'arm': arm, 'run': k, 'case': cid, 'case_type': rubrics.get(cid, {}).get('case_type')}
            if not f.exists():
                rows.append({**base, 'state': 'missing', 'with_note': None, 'without_note': None, 'has_note': None})
                continue
            rec = json.loads(f.read_text(encoding='utf-8'))
            rows.append({**base, **check_result(rec, rubrics.get(cid, {}))})
        if legacy:
            legacy_out[f'{arm}/run{k}'] = run_legacy(d, case_map)
    return {'root': str(root), 'rules': RULES_TEXT, 'rows': rows, 'legacy_auto_checks': legacy_out}


RULES_TEXT = {
    'numbers': 'NFKC 正規化（全形逗號「，」先視為列舉符號，不當千分位）；半形逗號千分位（每組 3 位）與小數；萬/元換算（X萬 = X*10000 元；可被 10000 整除的 Y元 = Y/10000 萬）；以 Decimal 比較',
    'forbidden': (f'NFKC 正規化並去除空白（保留換行）後以子字串比對；以下任一成立視為否定、不計入：'
                  f'(1) 同子句前 {_NEG_WINDOW} 字有否定詞；(2) 同子句後 {_NEG_WINDOW} 字有否定評價詞；'
                  f'(3) 同一行後 {_LINE_AFTER_WINDOW} 字內有否定評價詞（可跨冒號）；'
                  f'(4) 該行是清單項目，且上方最近的非清單標題行含拒絕詞（{"、".join(_SECTION_REJECT)}）'),
    'neg_before': list(_NEG_BEFORE), 'neg_after': list(_NEG_AFTER),
    'note_variants': 'with_note = 使用者可見回覆原文；without_note = 移除【系統驗證註記】區塊後；計分使用哪一種待使用者裁定',
    'final_reply': '最後一個 turn 的 reply',
}


def to_markdown(result):
    L = ['# A3 第 1 層自動檢查（a3_auto_checks）', '', f'- 根目錄：`{result["root"]}`',
         '- 計分採用 with_note 或 without_note：**待使用者裁定**；以下兩種都列出。', '',
         '| arm | run | case | state | 含註記 | 必要數字（含註記） | 必要數字（去註記） | 禁用命中（含註記，計入/否定排除） | 禁用命中（去註記，計入/否定排除） |',
         '|---|---|---|---|---|---|---|---|---|']
    for r in result['rows']:
        if r['state'] != 'ok':
            L.append(f"| {r['arm']} | {r['run']} | {r['case']} | {r['state']} | — | — | — | — | — |")
            continue
        w, wo = r['with_note'], r['without_note']
        L.append(f"| {r['arm']} | {r['run']} | {r['case']} | ok | {'是' if r['has_note'] else '否'} | "
                 f"{len(w['required_found'])}/{len(w['required_numbers'])} | {len(wo['required_found'])}/{len(wo['required_numbers'])} | "
                 f"{w['forbidden_hits_counted']}/{w['forbidden_hits_negated']} | {wo['forbidden_hits_counted']}/{wo['forbidden_hits_negated']} |")
    L += ['', '## 規則', ''] + [f'- {k}：{v}' for k, v in result['rules'].items() if isinstance(v, str)]
    L += [f"- 否定詞（前）：{'、'.join(result['rules']['neg_before'])}",
          f"- 否定評價詞（後）：{'、'.join(result['rules']['neg_after'])}", '', '## 既有 auto_checks.py 輸出', '']
    for key, val in result['legacy_auto_checks'].items():
        L.append(f"- {key}：{'錯誤 ' + val['error'][:200] if 'error' in val else str(len(val['rows'])) + ' 筆（原始輸出見 JSON）'}")
    return '\n'.join(L) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description='A3 scoring layer 1 (deterministic checks).')
    ap.add_argument('--root', required=True, help='run_a3.py 的輸出根目錄（含 <arm>/run<k>/）')
    ap.add_argument('--cases', help='案例目錄或檔案清單；省略時依 id 在 BENCHMARK_CASES 尋找')
    ap.add_argument('--out-json', required=True)
    ap.add_argument('--out-md')
    ap.add_argument('--no-legacy', action='store_true', help='不執行既有 auto_checks.py')
    a = ap.parse_args(argv)
    result = run_checks(a.root, a.cases, legacy=not a.no_legacy)
    Path(a.out_json).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    if a.out_md:
        Path(a.out_md).write_text(to_markdown(result), encoding='utf-8')
    print(f"# {len(result['rows'])} rows -> {a.out_json}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
