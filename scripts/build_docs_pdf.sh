#!/usr/bin/env bash
# Render documents/*.md to documents/pdf/*.pdf (A4, 繁中字型, 表格加框).
# Mermaid fenced code blocks are kept as raw source (not rendered) and
# labeled "流程圖原始碼" so a reader knows it is source, not a diagram image.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DOCS_DIR="$ROOT/documents"
OUT_DIR="$DOCS_DIR/pdf"
VENV_DIR="$ROOT/.venv"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
if [ ! -x "$CHROME" ]; then
  echo "error: Chrome not found at $CHROME" >&2
  exit 1
fi

if [ ! -d "$VENV_DIR" ]; then
  python3 -m venv "$VENV_DIR"
fi
PY="$VENV_DIR/bin/python3"
PIP="$VENV_DIR/bin/pip"
"$PY" -c "import markdown" >/dev/null 2>&1 || "$PIP" install --quiet markdown

mkdir -p "$OUT_DIR"

CONVERT_PY="$WORK_DIR/convert.py"
cat > "$CONVERT_PY" <<'PYEOF'
import re
import sys
import markdown

src_path, html_path, title = sys.argv[1], sys.argv[2], sys.argv[3]

with open(src_path, encoding="utf-8") as f:
    text = f.read()

body = markdown.markdown(
    text,
    extensions=["extra", "fenced_code", "tables", "sane_lists"],
)

# Mark mermaid source blocks as source, not a rendered diagram.
def label_mermaid(m):
    return (
        '<p class="mermaid-note">［流程圖原始碼；未轉譯為圖形，可用 Mermaid 工具'
        "另行產生圖片］</p>" + m.group(0)
    )

body = re.sub(
    r'<pre><code class="language-mermaid">.*?</code></pre>',
    label_mermaid,
    body,
    flags=re.DOTALL,
)

css = """
@page { size: A4; margin: 18mm 16mm; }
body {
  font-family: "PingFang TC", "Heiti TC", "Noto Sans TC", "Microsoft JhengHei",
               -apple-system, sans-serif;
  font-size: 11pt;
  line-height: 1.55;
  color: #111;
}
h1, h2, h3, h4 { page-break-after: avoid; }
h1 { font-size: 18pt; border-bottom: 2px solid #333; padding-bottom: 4px; }
h2 { font-size: 15pt; margin-top: 22px; }
h3 { font-size: 13pt; }
table {
  border-collapse: collapse;
  width: 100%;
  margin: 10px 0;
  font-size: 9.5pt;
}
th, td {
  border: 1px solid #666;
  padding: 4px 6px;
  text-align: left;
  vertical-align: top;
}
th { background: #eee; }
pre, code {
  font-family: "SF Mono", Menlo, Consolas, monospace;
  font-size: 9pt;
}
pre {
  background: #f5f5f5;
  border: 1px solid #ccc;
  padding: 8px;
  white-space: pre-wrap;
  word-break: break-word;
}
.mermaid-note {
  font-weight: bold;
  color: #a33;
  margin-bottom: 2px;
}
blockquote {
  border-left: 3px solid #999;
  margin: 8px 0;
  padding-left: 10px;
  color: #333;
}
"""

html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
{body}
</body>
</html>
"""

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)
PYEOF

shopt -s nullglob
md_files=("$DOCS_DIR"/*.md)
if [ ${#md_files[@]} -eq 0 ]; then
  echo "error: no markdown files found in $DOCS_DIR" >&2
  exit 1
fi

echo "Rendering ${#md_files[@]} document(s) from $DOCS_DIR to $OUT_DIR"

for md in "${md_files[@]}"; do
  name="$(basename "$md" .md)"
  html_path="$WORK_DIR/$name.html"
  pdf_path="$OUT_DIR/$name.pdf"

  "$PY" "$CONVERT_PY" "$md" "$html_path" "$name"

  "$CHROME" \
    --headless \
    --disable-gpu \
    --no-sandbox \
    --no-pdf-header-footer \
    --print-to-pdf="$pdf_path" \
    --print-to-pdf-no-header \
    "file://$html_path" >/dev/null 2>&1

  if [ ! -s "$pdf_path" ]; then
    echo "error: failed to produce $pdf_path" >&2
    exit 1
  fi
  echo "  OK: $name.md -> documents/pdf/$name.pdf"
done

echo "Done."
