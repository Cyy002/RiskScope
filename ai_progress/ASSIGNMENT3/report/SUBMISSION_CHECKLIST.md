# 作業三：12/06 繳交清單

> 本檔盤點截至本包（commit 前）為止 `ai_progress/ASSIGNMENT3/` 底下已完成的報告產出，對照 repo 內可找到的作業三相關規劃文件（`PREREGISTRATION.md`、`PREREG_AMENDMENT_1.md`、`FREEZE_CHECKLIST.md`、`references/PROPOSAL_SPEC.txt`）整理而成。**repo 內找不到「作業三」本身的正式課程繳交格式規定（例如：繳交平台、檔案格式、頁數上限、評分標準細項）**；下方凡屬此類一律標示「待使用者確認課程繳交格式」，不自行假設或編造。唯一找到的確定日期依據是 `references/PROPOSAL_SPEC.txt` 第 189 行團隊自訂的專案時程「功能強化｜12/06」，這是專案自己的里程碑規劃，不等同於課程正式繳交規定。

## 0. 狀態標記說明

- **已完成**：本分支（`a3/report-results`／`a3/adjudication`）或 `a3/runner` 上已有對應的 commit 與內容，可直接使用。
- **待盲測集**：內容框架已就緒，但實質數字需等盲測集正式執行（依 `PREREGISTRATION.md` §1.5、§5）後才能填入；非本專案團隊目前可提前完成的事項。
- **待使用者**：需要使用者本人操作、裁定或向課程方確認，AI 不得代為執行或臆測。

## 1. 報告本體

| 項目 | 狀態 | 說明 |
|---|---|---|
| `report/REPORT_DRAFT.md`（總稿：摘要／動機／方法／實驗設計／結果／討論／限制／結論／附錄 A–C／與草稿差異） | 已完成 | 431 行；回歸集正式結果、開發期驗證、附錄 A（計時 A）、附錄 B（開發期時間軸）、附錄 C（可重現性，引用 `APPENDIX_REPRODUCIBILITY.md`）皆已填入；盲測集相關段落維持「（待正式實驗填入）」 |
| `report/RESULTS_DISCUSSION_DRAFT.md`、`report/RESULTS_TABLES.md` | 已完成 | `REPORT_DRAFT.md` 的結果／討論數字來源，供交叉核對 |
| `report/APPENDIX_REPRODUCIBILITY.md` | 已完成 | 版本清單、環境、重跑步驟、不可重現因素、盲測集段落（只寫「另行加密保管」） |
| 盲測集執行結果段落（`REPORT_DRAFT.md` §3.3.1、§4.3，M1–M4 正式結論） | 待盲測集 | 依 `PREREGISTRATION.md` §1.5 第 2 步，需使用者本人解密、比對雜湊後才能執行；本檔不得提前填入或推測數字 |
第二位獨立盲化判定者（B）一致性分析——**回歸集**（`REPORT_DRAFT.md` §4.1、§6.3） | 已完成 | 來源：`a3/runner` `661ecce`（`agreement_AB.md`／`agreement_AB_by_arm.md`／`metrics_B.json`）。M1 原始一致率 47/48、kappa 0.846（唯一分歧 After BB07／run1）；M2 完全一致 43/48、線性加權 kappa 0.862，但 **B 版 M2 相對下降 13.33%，超過預先登記 >10% 門檻（A 版 0%）——兩位判定結論不同，報告已並列呈現，未只引用對系統有利的版本** |
| 第二位獨立盲化判定者（B）一致性分析——**盲測集** | 待盲測集 | 依裁定 10，盲測集 M1–M3 同樣由 A、B 兩位獨立判定並計算一致性；盲測集尚未執行，無法提前計算 |
| **PDF 轉檔** | 待使用者 | 本機未安裝任何 Markdown→PDF 工具（見下方「報告本體 PDF 轉檔」小節的環境檢查與可行指令）；是否需要 PDF（而非直接繳交 Markdown／repo 連結）本身也待課程格式確認 |

### 報告本體 PDF 轉檔：環境檢查結果與建議指令（僅檢查，未安裝任何套件）

本機（macOS）檢查結果：

| 工具 | 是否存在 |
|---|---|
| `pandoc` | 否 |
| `typst` | 否 |
| `xelatex`／`lualatex`／`pdflatex`（TeX 發行版） | 否 |
| `wkhtmltopdf` | 否 |
| Python `markdown`／`weasyprint`（repo `.venv`） | 否 |
| `mmdc`（mermaid-cli，渲染 `REPORT_DRAFT.md` §2.2 的 Mermaid 流程圖用） | 否 |
| Homebrew（`brew`） | 否（連安裝上列工具的最常見管道都不在） |
| Google Chrome.app | **有**（可作為 HTML→PDF 的免安裝備援） |

**若要安裝 `pandoc`（建議路徑，需使用者本人執行，本包未代為安裝）**：

- 有網路且願意先裝 Homebrew：`/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`，再 `brew install pandoc`。
- 或直接到 <https://pandoc.org/installing.html> 下載 macOS 的 `.pkg` 安裝檔（不需 Homebrew）。

**裝好 `pandoc` 之後，兩種轉檔路徑（擇一）**：

1. **不需 LaTeX（建議，CJK 字型問題最少）**：先轉 HTML，再用 Chrome 無頭模式印成 PDF。
   ```sh
   cd ai_progress/ASSIGNMENT3/report
   pandoc REPORT_DRAFT.md -o REPORT_DRAFT.html --standalone --metadata title="作業三報告" --toc
   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
     --headless --disable-gpu --print-to-pdf=REPORT_DRAFT.pdf REPORT_DRAFT.html
   ```
2. **需要 LaTeX 排版品質**：另需安裝 TeX 發行版（例如 MacTeX 或較輕量的 BasicTeX，本包未安裝），並指定可顯示中文的 CJK 字型（圖表已使用 `PingFang HK`，建議報告本體也用同一字族以求視覺一致）：
   ```sh
   pandoc REPORT_DRAFT.md -o REPORT_DRAFT.pdf \
     --pdf-engine=xelatex -V CJKmainfont="PingFang TC" --toc
   ```

**已知缺口，轉檔前請注意**：`REPORT_DRAFT.md` §2.2 含一個 Mermaid 流程圖（` ```mermaid ` code block）。純 `pandoc` 不會把它渲染成圖，會原樣印出程式碼文字。若要讓它顯示為流程圖，需要下列其中一種（皆未安裝，待使用者決定）：
- 安裝 `mmdc`（`npm install -g @mermaid-js/mermaid-cli`，需先有 Node.js），把該流程圖預先渲染成 PNG／SVG 後手動替換該段落；或
- 安裝 pandoc 的 Mermaid filter（例如 `pandoc-mermaid-filter`，需 Node.js／npm）並在轉檔指令加 `--filter pandoc-mermaid-filter`。

圖片路徑（`figures/*.png`）為相對路徑，pandoc／Chrome 需在 `ai_progress/ASSIGNMENT3/report/` 目錄下執行轉檔指令才能正確找到圖檔；上列指令已假設在該目錄下執行。

## 2. 圖表

| 項目 | 狀態 | 說明 |
|---|---|---|
| `report/figures/a_recall_v3_trend.png`（圖 4：隱藏 v3 三版本趨勢） | 已完成 | 位元組複製自 `a3/runner` `863408c`，SHA-256 已核對相符 |
| `report/figures/b_m5_after_distribution.png`（圖 1：M5 After 定稿驗證分布） | 已完成 | 同上 |
| `report/figures/c_m8_timing_b_latency.png`（圖 2：M8 計時 B 延遲分布，180 秒門檻線） | 已完成 | 同上 |
| `report/figures/d_judge_paired_difference.png`（圖 3：Judge 24 對配對差） | 已完成 | 同上 |
| `report/figures/README.md` | 已完成 | 含來源 commit、生成環境、逐圖計算方式；已補上「複製自 863408c」的提供來源說明 |
| 盲測集執行後的對應圖表（若課程要求） | 待盲測集 | 目前 4 張圖全部取自回歸集與開發期隱藏集統計；盲測集結果出爐後是否需要另外繪圖，待使用者／課程要求決定 |

## 3. 附錄

| 項目 | 狀態 | 說明 |
|---|---|---|
| 附錄 A：計時 A（`REPORT_DRAFT.md`） | 已完成 | 受 Mac 睡眠污染的計時數字與受影響列清單 |
| 附錄 B：開發期時間軸（`REPORT_DRAFT.md`） | 已完成 | 包 3–18 的質性時間軸 |
| 附錄 C：可重現性（`REPORT_DRAFT.md` 引用 `APPENDIX_REPRODUCIBILITY.md`） | 已完成 | 版本清單、環境、重跑步驟、不可重現因素；pytest 608 passed 已由本包獨立重跑確認（見下方「程式與 commit 對照」） |
| 盲測集隔離稽核報告（`PREREGISTRATION.md` §5.3 要求的 `runs/ISOLATION_AUDIT.md` 等） | 待盲測集 | 必須在盲測集執行、揭露結果前完成；屬正式實驗流程的一部分，不是報告撰寫階段能提前產生的文件 |

## 4. 程式與 commit 對照

依 `APPENDIX_REPRODUCIBILITY.md` §C.1 的完整版本清單，摘要如下（完整角色說明與分支用途見該檔，不在此重複）：

| Commit | 角色 | 分支 |
|---|---|---|
| `822b9f96ca0681ec95a2300adc7337f6061f657f` | Before 基準（作業二已繳交版本） | `a3/advice-verify`（及 `main`） |
| `2be6c159000f4b1b88042791d6797b4d43f3789d` | After 凍結程式（tag `a3-freeze-2be6c15`） | `a3/advice-verify` |
| `e4f2c9a3a029747af26ef7b0860e93239ca0d781` | 包 12 文件 commit（RECALL／SMOKE／RESULTS_TABLES） | `a3/advice-verify` |
| `8ecf342` | 正式回歸資料 | `a3/runner` |
| `e336f6d` | 盲化判定包 | `a3/runner` |
| `f7dbd625758e0c900e0d8827e267021d28c2a4d7` | Claude A 的盲化判定（M1–M3） | `a3/adjudication` |
| `36b63c955608669433498fcfc4efb3e6525d0d8c` | 解盲合併後的正式 metrics | `a3/runner` |
| `02bdddfe2aef40072ae7d4015f135df16c99386f` | M1 三案例事後診斷（`DIAGNOSIS_M1.md`） | `a3/runner` |
| `863408c` | 報告圖表（4 張 PNG＋CSV＋README） | `a3/runner` |
| `f9c8681` | 圖號重排、V4 用語修正、附錄 C（包 18，由 Claude C 代 Claude A 完成） | `a3/report-results` |

**pytest 規模（本包，2026-11-26，獨立重跑確認，未改 `app/`）**：把 `2be6c15` 用 `git archive` 匯出到暫存目錄 `/tmp/a3_pkg19_pytest_2be6c15`（不影響工作樹），執行 `AGENT_DB_PATH=/tmp/a3_pkg19_db.sqlite3 AGENT_CREDENTIALS_PATH=/tmp/a3_pkg19_cred.json .venv/bin/python -m pytest -q -k "not opportunistic" -p no:cacheprovider`，結果為 **608 passed, 2 deselected, 0 failed**（12 warnings），與 `APPENDIX_REPRODUCIBILITY.md` §C.2、`FREEZE_CHECKLIST.md` 第 1 節記錄的數字一致。未呼叫任何模型。

**報告總稿所在分支 `a3/report-results` 與程式分支 `a3/advice-verify` 的關係**：`a3/report-results` 從 `a3/advice-verify` 的 `e4f2c9a` 分出，只新增 `ai_progress/ASSIGNMENT3/report/` 底下的文件，未修改任何 `app/`／`tests/` 內容（本包已執行 `git diff e4f2c9a..a3/report-results -- app/ tests/`，輸出為空，確認無改動）。

## 5. 哪些檔不能交

| 項目 | 原因 | 目前保管狀態 |
|---|---|---|
| 盲測集 14 題明文（題目、文件、rubric、任何草稿） | `PREREGISTRATION.md` §5.1：由使用者本人加密保管，正式實驗前不得交給任何參與程式開發的代理或對話；繳交報告時也不得附上題目內容 | 使用者本人持有加密檔，AI 全程未讀取 |
| `regression_adjudication_key`／`key.csv`（判定對照表：代號 → arm／run／題號） | `PREREG_AMENDMENT_1.md` 裁定 8：判定完成前 Claude A 不得讀取；即使判定已完成並解盲合併，這份對照表本身仍是盲化流程的內部工具，不是報告內容的一部分 | 由 Claude C 保管於 `a3/runner`，本包未讀取、未複製 |
| 人工盲評對照表（甲／乙對應表，`PREREGISTRATION.md` §3.3） | 評分完成前不得交給使用者，且本質是流程內部檔案，不是繳交內容 | 由 Claude C 保管於 repo 外（尚未產生，因盲測集未執行） |
| 任何憑證／Token（`.env`、`runtime/`、資料庫密碼等） | 這些本來就被 `.gitignore` 排除（`__pycache__/`、`.venv/`、`runtime/`、`.env` 等），不在 git 追蹤範圍內；`ai_progress/ASSIGNMENT3/report/` 底下本包核對過，沒有任何此類檔案 | 不在本次新增內容中，已以 `.gitignore` 排除 |
| `a3/adjudication-b`（第二位判定者 B 的分支，若日後建立） | 依盲化隔離規則，B 應獨立判定，不讀 A 的判定或解盲後內容；即使 B 完成後，是否公開其原始判定過程待使用者決定 | 本包未讀取（分支可能尚未建立或仍在判定中） |

**本節與 `PREREGISTRATION.md` §5（隔離聲明）、`PREREG_AMENDMENT_1.md` 裁定 8 的規則一致，未新增或放寬任何隔離要求。**

## 6. 待使用者確認事項彙總

1. **課程繳交格式**：repo 內找不到作業三的正式繳交規定（平台、檔案格式、頁數上限等）。`references/PROPOSAL_SPEC.txt` 只記錄專案自訂的 12/06 里程碑（「功能強化」），不是課程繳交規範；`ASSIGNMENT2_SUBMISSION_CHECKLIST.md` 顯示作業二的實際做法是「在課程平台繳交 GitHub repo 連結」，作業三是否比照辦理待確認。
2. **是否需要 PDF**：若課程要求 PDF，需使用者決定走哪條轉檔路徑（見第 1 節），因本機未安裝任何轉檔工具，AI 未代為安裝。
3. **Mermaid 流程圖的呈現方式**：`REPORT_DRAFT.md` §2.2 的流程圖若轉 PDF 需額外處理（見第 1 節「已知缺口」）。
4. **盲測集執行排程**：何時解密、執行、評分，決定本報告何時能補上 M1–M4 的正式結論。
5. **第二位獨立盲化判定者（B）在盲測集的安排**：回歸集已完成（Claude B，`a3/adjudication-b` `eb4eafb`）；盲測集依裁定 10 比照辦理，待盲測集執行排程決定。
6. **是否需要人工覆核 Claude A 的盲化判定**：`PREREG_AMENDMENT_1.md` 裁定 8 列為效度威脅之一（判定未經人工複核），是否在繳交前補做待使用者裁定。
