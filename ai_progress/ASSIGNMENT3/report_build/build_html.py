#!/usr/bin/env python3
"""Build a self-contained report preview from committed, allowlisted Git blobs."""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

try:
    import markdown
    from markdown.extensions import Extension
    from markdown.preprocessors import Preprocessor
    from markdown.treeprocessors import Treeprocessor
except ImportError:
    raise SystemExit('需要 Python-Markdown；請在自己的 venv 執行 pip install Markdown==3.9')


DEFAULT_SOURCE_REF = 'e3afbe944db791baef4697eeefcfa986eadaa16c'
REPO = Path(__file__).resolve().parents[3]
REPORT_DIR = 'ai_progress/ASSIGNMENT3/report'
SOURCES = ('REPORT_DRAFT.md', 'APPENDIX_REPRODUCIBILITY.md')
PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
FENCE = re.compile(r'^( {0,3})(`{3,}|~{3,})([^\n]*)$')
PATH_TOKEN = re.compile(r'''[^\s`"'<>\[\]()|=]*[/\\][^\s`"'<>\[\]()|=]*''')
KEY_NAME = re.compile(r'key\.(?:csv|json)', re.I)
OMITTED = '〔對照表路徑省略〕'
BLIND_OMITTED = '〔盲測保管路徑省略〕'
PRIVATE_OMITTED = '〔私人工作目錄省略〕'


def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args], stderr=subprocess.PIPE)


def is_blind_path(value):
    parts = value.replace('\\', '/').lower().split('/')
    for i, part in enumerate(parts):
        if part.startswith('holdout') or '盲測' in part:
            return True
        if re.fullmatch(r'blind(?:[_-]?(?:test|set|cases|dataset))?', part):
            return True
        if part == 'benchmark_cases' and i + 1 < len(parts) and parts[i + 1].startswith('blind'):
            return True
    return False


def is_private_developer_path(value):
    return bool(re.search(r'(?:~|/Users/[^/]+)/Developer(?:/|$)', value.replace('\\', '/')))


def redact_paths(text):
    counts = {'mapping_paths': 0, 'blind_paths': 0, 'private_developer_paths': 0}

    def replace_path(match):
        value = match.group()
        if KEY_NAME.search(value):
            counts['mapping_paths'] += 1
            return OMITTED
        if is_blind_path(value):
            counts['blind_paths'] += 1
            return BLIND_OMITTED
        if is_private_developer_path(value):
            counts['private_developer_paths'] += 1
            return PRIVATE_OMITTED
        return value

    text = PATH_TOKEN.sub(replace_path, text)
    text, standalone = KEY_NAME.subn(OMITTED, text)
    counts['mapping_paths'] += standalone
    return text, counts


def source_blocks(text):
    """Return fence-free lines plus code bodies, including list-indented fences."""
    lines = text.splitlines()
    plain, blocks = [], []
    i = 0
    while i < len(lines):
        opening = FENCE.fullmatch(lines[i])
        if not opening:
            plain.append(lines[i])
            i += 1
            continue
        indent, fence, info = opening.groups()
        body = []
        i += 1
        closing = re.compile(r' {0,3}' + re.escape(fence[0]) + '{' + str(len(fence)) + r',}\s*')
        while i < len(lines) and not closing.fullmatch(lines[i]):
            line = lines[i]
            body.append(line[len(indent):] if indent and line.startswith(indent) else line)
            i += 1
        if i == len(lines):
            raise ValueError('來源有未關閉的程式碼圍欄')
        blocks.append({'indent': indent, 'language': info.strip(), 'code': '\n'.join(body) + '\n'})
        plain.append('')
        i += 1
    return plain, blocks


def count_tables(plain):
    count = 0
    for i, line in enumerate(plain):
        cells = line.strip().strip('|').split('|')
        if (i and '|' in line and len(cells) > 1
                and all(re.fullmatch(r'\s*:?-+:?\s*', cell) for cell in cells)
                and '|' in plain[i - 1]):
            count += 1
    return count


class PreserveFences(Preprocessor):
    """Protect code text before list parsing; standard fenced_code remains enabled."""
    def run(self, lines):
        result = []
        i = 0
        while i < len(lines):
            opening = FENCE.fullmatch(lines[i])
            if not opening:
                result.append(lines[i])
                i += 1
                continue
            indent, fence, info = opening.groups()
            code = []
            i += 1
            closing = re.compile(r' {0,3}' + re.escape(fence[0]) + '{' + str(len(fence)) + r',}\s*')
            while i < len(lines) and not closing.fullmatch(lines[i]):
                line = lines[i]
                code.append(line[len(indent):] if indent and line.startswith(indent) else line)
                i += 1
            if i == len(lines):
                raise ValueError('來源有未關閉的程式碼圍欄')
            language = info.strip()
            klass = (' class="language-' + html.escape(language, quote=True) + '"'
                     if re.fullmatch(r'[\w+-]+', language) else '')
            block = '<pre><code' + klass + '>' + html.escape('\n'.join(code) + '\n') + '</code></pre>'
            if language.lower() == 'mermaid':
                block = '<div class="mermaid-source"><p>此處為流程圖原始碼</p>' + block + '</div>'
            result.append(indent + self.md.htmlStash.store(block))
            i += 1
        return result


class EmbedAssets(Treeprocessor):
    def __init__(self, md, images):
        super().__init__(md)
        self.images = images
        self.references = []

    def run(self, root):
        for node in root.iter('img'):
            url = urlsplit(node.get('src', ''))
            if url.scheme or url.netloc or url.query or url.fragment or url.path.startswith('/'):
                raise ValueError('僅允許報告 figures 內的相對 PNG 圖片')
            path = posixpath.normpath(posixpath.join(REPORT_DIR, unquote(url.path)))
            if path not in self.images:
                raise ValueError('引用了允許清單外的圖片：' + path)
            data = self.images[path]
            node.set('src', 'data:image/png;base64,' + base64.b64encode(data).decode('ascii'))
            node.set('data-source-sha256', hashlib.sha256(data).hexdigest())
            self.references.append(path)
        for node in root.iter('a'):
            if node.get('href') == SOURCES[1]:
                node.set('href', '#appendix-c')


class PreviewExtension(Extension):
    def __init__(self, images):
        self.images = images
        self.assets = None
        super().__init__()

    def extendMarkdown(self, md):
        # Run after whitespace normalization (30), before fenced_code (25).
        md.preprocessors.register(PreserveFences(md), 'preview_fences', 29)
        self.assets = EmbedAssets(md, self.images)
        md.treeprocessors.register(self.assets, 'preview_assets', 1)


class AuditHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.images, self.ids, self.links, self.blocks = [], [], [], []
        self.tables = self.pre_depth = 0
        self._code = None
        self.resources = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'table':
            self.tables += 1
        if tag == 'img':
            self.images.append(a)
        if tag == 'a':
            self.links.append(a.get('href', ''))
        if tag == 'pre':
            self.pre_depth += 1
        if tag == 'code' and self.pre_depth:
            self._code = {'language': a.get('class', ''), 'text': ''}
        if tag in ('script', 'iframe', 'object', 'embed', 'link'):
            self.resources.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == 'code' and self._code is not None:
            self.blocks.append(self._code)
            self._code = None
        if tag == 'pre':
            self.pre_depth -= 1

    def handle_data(self, data):
        if self._code is not None:
            self._code['text'] += data


CSS = """
:root { color-scheme: light; --ink: #202a35; --muted: #586674; --line: #d9e0e6; --accent: #1a526c; }
* { box-sizing: border-box; }
html { scroll-behavior: smooth; scroll-padding-top: 1.2rem; }
body { margin: 0; background: #eef2f4; color: var(--ink); font: 16px/1.85 -apple-system, BlinkMacSystemFont,
  "PingFang TC", "Hiragino Sans GB", "Microsoft JhengHei", "Noto Sans CJK TC", sans-serif; }
.page-header { max-width: 1440px; margin: auto; padding: 2.5rem 2.2rem 1.5rem; }
.eyebrow { color: var(--accent); font-size: .8rem; letter-spacing: .12em; font-weight: 650; }
.page-header h1 { font-size: 1.8rem; margin: .3rem 0; }
.source-meta, .preview-note { color: var(--muted); font-size: .84rem; margin: .4rem 0; }
.layout { display: grid; grid-template-columns: 270px minmax(0, 1fr); gap: 2rem;
  max-width: 1440px; margin: 0 auto; padding: 0 2.2rem 3rem; align-items: start; }
.contents { position: sticky; top: 1rem; max-height: calc(100vh - 2rem); overflow: auto;
  padding: 1rem 1rem 1rem 0; font-size: .82rem; line-height: 1.6; }
.contents h2 { font-size: 1rem; margin: 0 0 .75rem; }
.contents ul { padding-left: 1.1rem; list-style: none; }
.contents > .toc > ul { padding-left: 0; }
.contents li { margin: .45rem 0; }
a { color: var(--accent); text-underline-offset: .15em; overflow-wrap: anywhere; }
.contents a { text-decoration: none; }
.contents a:hover { text-decoration: underline; }
.report-body { background: white; padding: 2.6rem 3rem; min-width: 0; border: 1px solid var(--line); }
.report-body h1 { font-size: 1.8rem; line-height: 1.5; margin: 0 0 1.4rem; }
.report-body h2 { font-size: 1.4rem; margin: 2.8rem 0 1rem; border-bottom: 1px solid var(--line); padding-bottom: .45rem; }
.report-body h3 { font-size: 1.12rem; margin: 2rem 0 .8rem; }
p { margin: .8rem 0; }
li { margin: .4rem 0; }
blockquote { margin: 1rem 0; padding: .3rem 1rem; border-left: 3px solid #b4cbd5; background: #f6f9fa; }
blockquote p { margin: .4rem 0; }
table { border-collapse: collapse; width: 100%; margin: 1.2rem 0; font-size: .85rem; line-height: 1.65; }
th, td { border: 1px solid var(--line); padding: .6rem .7rem; vertical-align: top; overflow-wrap: anywhere; }
th { background: #edf3f6; text-align: left; font-weight: 650; }
tbody tr:nth-child(even) { background: #fafbfc; }
pre, code { font-family: "SFMono-Regular", Menlo, Consolas, "PingFang TC", monospace; }
code { font-size: .86em; background: #f0f3f5; padding: .1em .25em; border-radius: 2px; overflow-wrap: anywhere; }
pre { white-space: pre-wrap; overflow-wrap: anywhere; word-break: break-word; background: #f6f8fa;
  border: 1px solid var(--line); padding: 1rem; line-height: 1.65; font-size: .8rem; }
pre code { font-size: inherit; background: transparent; padding: 0; border-radius: 0; }
.mermaid-source > p { font-size: .85rem; color: var(--muted); margin-bottom: .4rem; }
img { display: block; max-width: 100%; height: auto; margin: 1.2rem auto; }
hr { border: 0; border-top: 1px solid var(--line); margin: 2rem 0; }
#appendix-c { break-before: page; }
.page-footer { max-width: 1440px; margin: auto; padding: 0 2.2rem 2rem; font-size: .8rem; color: var(--muted); }
@media (max-width: 960px) {
  .layout { display: block; padding: 0 1rem 2rem; }
  .page-header { padding: 1.5rem 1rem 1rem; }
  .contents { position: static; max-height: 22rem; padding: 1rem; margin-bottom: 1rem; border: 1px solid var(--line); }
  .report-body { padding: 1.5rem; }
}
@page { size: A4; margin: 18mm 16mm 19mm; }
@media print {
  html { scroll-behavior: auto; }
  body { background: white; color: #111; font-size: 10.5pt; line-height: 1.65; }
  .page-header { padding: 0 0 5mm; }
  .page-header h1 { font-size: 20pt; }
  .source-meta, .preview-note { font-size: 8.5pt; }
  .layout { display: block; max-width: none; padding: 0; }
  .contents { position: static; max-height: none; overflow: visible; padding: 0; font-size: 9pt;
    break-after: page; page-break-after: always; }
  .contents ul { margin-top: 1mm; margin-bottom: 1mm; }
  .contents li { margin: 1mm 0; }
  .report-body { border: 0; padding: 0; }
  .report-body h1 { font-size: 18pt; }
  .report-body h2 { font-size: 14pt; margin-top: 7mm; }
  .report-body h3 { font-size: 11.5pt; margin-top: 5mm; }
  h1, h2, h3, h4 { break-after: avoid-page; page-break-after: avoid; }
  p, li { orphans: 3; widows: 3; }
  table { font-size: 8.5pt; line-height: 1.55; break-inside: avoid; page-break-inside: avoid; }
  th, td { padding: 1.5mm; }
  tr { break-inside: avoid; page-break-inside: avoid; }
  thead { display: table-header-group; }
  tfoot { display: table-footer-group; }
  pre { font-size: 8pt; border-color: #bbb; padding: 3mm; }
  img { max-height: 225mm; object-fit: contain; break-inside: avoid; page-break-inside: avoid; }
  a { color: inherit; text-decoration: none; }
  .page-footer { padding: 5mm 0 0; font-size: 8pt; }
}
"""


def build(source_ref, output):
    commit = git('rev-parse', '--verify', '--end-of-options', source_ref + '^{commit}').decode().strip()
    original = {name: git('show', commit + ':' + REPORT_DIR + '/' + name) for name in SOURCES}
    paths = git('ls-tree', '-r', '--name-only', commit, '--', REPORT_DIR + '/figures/').decode().splitlines()
    images = {path: git('show', commit + ':' + path) for path in paths if path.endswith('.png')}
    if any(not data.startswith(PNG_SIGNATURE) for data in images.values()):
        raise ValueError('來源 PNG 標頭無效')
    prepared, counts, code_blocks, expected_tables, expected_images = [], {}, [], 0, 0
    for name, raw in original.items():
        text, counts[name] = redact_paths(raw.decode('utf-8'))
        plain, blocks = source_blocks(text)
        expected_tables += count_tables(plain)
        expected_images += len(re.findall(r'!\[[^\]\n]*\]\([^\n)]+\)', '\n'.join(plain)))
        code_blocks.extend(blocks)
        prepared.append(text)
    extension = PreviewExtension(images)
    md = markdown.Markdown(extensions=['tables', 'fenced_code', 'toc', 'sane_lists', extension],
                           extension_configs={'toc': {'toc_depth': '1-3'}}, tab_length=2)
    body = md.convert(prepared[0] + '\n\n<hr />\n<div id="appendix-c"></div>\n\n' + prepared[1])
    document = '''<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="color-scheme" content="light" />
<title>作業三報告總稿與可重現性附錄</title>
<style>''' + CSS + '''</style></head><body>
<header class="page-header"><div class="eyebrow">RISKSCOPE · ASSIGNMENT 3</div>
<h1>報告總稿與可重現性附錄</h1>
<p class="source-meta">來源：a3/report-results 的指定快照 <code>''' + html.escape(commit) + '''</code></p>
<p class="preview-note">單檔自含預覽。部分保管路徑已省略，來源檔案未修改；流程圖以原始碼呈現。</p></header>
<div class="layout"><aside class="contents" aria-label="目錄"><h2>目錄</h2>''' + md.toc + '''</aside>
<main class="report-body">''' + body + '''</main></div>
<footer class="page-footer">圖片與樣式已內嵌；本檔可離線閱讀，並以瀏覽器列印為 A4 PDF。</footer>
</body></html>
'''
    audit = AuditHTML()
    audit.feed(document)
    if len(audit.images) != expected_images or len(extension.assets.references) != expected_images:
        raise ValueError('來源圖像引用數與 HTML 圖像數不符')
    if audit.tables != expected_tables:
        raise ValueError('來源表格數與 HTML 表格數不符')
    if [b['text'] for b in audit.blocks] != [b['code'] for b in code_blocks]:
        raise ValueError('程式碼區塊內容或數量不符')
    mermaid = [b for b in code_blocks if b['language'].lower() == 'mermaid']
    if document.count('此處為流程圖原始碼') != len(mermaid):
        raise ValueError('流程圖原始碼說明數量不符')
    if len(audit.ids) != len(set(audit.ids)):
        raise ValueError('HTML 錨點重複')
    if any(link.startswith('#') and link[1:] not in audit.ids for link in audit.links):
        raise ValueError('目錄或附錄有不存在的錨點')
    if any(not link.startswith('#') for link in audit.links):
        raise ValueError('單檔預覽仍有外部或相對檔案連結')
    if audit.resources or '@import' in CSS or re.search(r'url\s*\(', CSS):
        raise ValueError('HTML 含外部資源或可執行嵌入')
    if (KEY_NAME.search(document) or '~/Developer' in document
            or any(is_blind_path(m.group()) or is_private_developer_path(m.group())
                   for m in PATH_TOKEN.finditer(document))):
        raise ValueError('HTML 仍含禁止的對照表檔名或盲測路徑')
    for img, path in zip(audit.images, extension.assets.references):
        prefix = 'data:image/png;base64,'
        if not img['src'].startswith(prefix) or base64.b64decode(img['src'][len(prefix):], validate=True) != images[path]:
            raise ValueError('內嵌圖片與 Git 原檔不符')
    encoded = document.encode('utf-8')
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(encoded)
    return {'source_commit': commit, 'markdown_version': markdown.__version__,
            'source_sha256': {name: hashlib.sha256(raw).hexdigest() for name, raw in original.items()},
            'image_references': expected_images, 'embedded_images': len(audit.images),
            'tables': audit.tables, 'code_blocks': len(audit.blocks), 'mermaid_blocks': len(mermaid),
            'redactions': counts, 'output': str(output), 'bytes': len(encoded),
            'sha256': hashlib.sha256(encoded).hexdigest()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-ref', default=DEFAULT_SOURCE_REF,
                        help='來源 Git ref；預設為 a3/report-results 的固定 e3afbe9 快照')
    parser.add_argument('--output', type=Path, default=Path(__file__).with_name('REPORT_PREVIEW.html'))
    args = parser.parse_args(argv)
    try:
        print(json.dumps(build(args.source_ref, args.output), ensure_ascii=False, indent=2))
    except (ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
