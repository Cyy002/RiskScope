# 作業三：繳交清單（最終版）

> 本檔盤點截至本包（commit 前）為止 `ai_progress/ASSIGNMENT3/` 底下已完成的報告產出。使用者已確認：**作業三比照作業二，在課程平台繳交公開 GitHub repo 連結**（<https://github.com/Cyy002/RiskScope>，分支 `main`）；是否／何時推送與合併 `main` 由使用者本人決定，**本檔撰寫時尚未推送**，本包全程未 push、未動 `main`。

## 0. 狀態標記說明

- **已完成**：本分支（`a3/report-results`／`a3/adjudication`／`a3/adjudication-b`）或 `a3/runner` 上已有對應的 commit 與內容，可直接使用。
- **進行中**：已開始但尚未交付的工作項目，須等待其他角色（使用者／顧問／Claude C）完成。
- **待使用者**：需要使用者本人操作、裁定或向課程方確認，AI 不得代為執行或臆測。

> 盲測集已於 2026-11-27 正式執行並完成 M1–M4 判定／解盲，本檔不再使用「待盲測集」狀態；所有先前標「待盲測集」的項目已依下列各節更新為「已完成」，來源皆為 `a3/runner` 上已 commit 的彙總檔（`BLIND_AGGREGATE_NO_ADJ.md`／`.json`（`24763fa`）、`M4_RESULTS.md`（`07b693a`，兩位 AI 並列）、`adjudication_summary/`（`e732e84`）），本檔不重貼數字，只引用。

## 1. 繳交方式

- **方式**：在課程平台貼上公開 GitHub repo 連結 <https://github.com/Cyy002/RiskScope>（`main` 分支），比照作業二的既有做法（`ASSIGNMENT2_SUBMISSION_CHECKLIST.md`）。
- **本分支狀態**：本報告總稿建立於 `a3/report-results`（從 `a3/advice-verify` 分出），目前**未推送、未合併進 `main`**；是否推送、何時合併、合併時機與範圍，一律由使用者本人決定，AI 不代為執行。
- **PDF（若課程要求）**：`a3/runner` 的 `report_build/` 目錄已提供單檔 HTML 預覽產生器（見 `report_build/README.md`，包 45／35）——以唯讀 Git 指令讀取指定 commit 的 `REPORT_DRAFT.md`／`APPENDIX_REPRODUCIBILITY.md`／`figures/`，產出不含外部字型、JavaScript 或 Mermaid 服務的單檔 `REPORT_PREVIEW.html`；可直接在瀏覽器開啟，用 `⌘P`／`Ctrl+P` 另存為 PDF（`@page`／`@media print` 已設定頁邊距與分頁）。**注意：既有 HTML 快照固定指向 `a3/report-results` 的 `e3afbe9`，早於包 26／27 的盲測集 M1–M3 結果與措辭修正；若要反映目前分支頭的最終內容，需以 `--source-ref` 重新執行一次建置器**（指令見該 README，本包未代為重新建置，以免引入未經要求的額外改動）。本機仍未安裝 `pandoc`／TeX／`wkhtmltopdf`（見下方環境檢查），HTML＋瀏覽器列印是目前唯一免安裝的路徑。

### 本機 PDF 轉檔工具環境檢查（僅檢查，未安裝任何套件）

| 工具 | 是否存在 |
|---|---|
| `pandoc` | 否 |
| `typst` | 否 |
| `xelatex`／`lualatex`／`pdflatex`（TeX 發行版） | 否 |
| `wkhtmltopdf` | 否 |
| Python `markdown`／`weasyprint`（repo `.venv`） | 否 |
| `mmdc`（mermaid-cli） | 否 |
| Homebrew（`brew`） | 否 |
| Google Chrome.app | **有**（`report_build` 的 HTML 預覽可用它列印為 PDF，見上） |

若日後要走 `pandoc`＋LaTeX 路徑（非必要，`report_build` 的 HTML 路徑已可用），安裝方式與已知的 Mermaid 流程圖渲染缺口，見本檔舊版歷史內容或 `git log` 中包 19 的記錄，此處不重複。

## 2. 報告本體

| 項目 | 狀態 | 說明 |
|---|---|---|
| `report/REPORT_DRAFT.md`（總稿：中／英摘要／動機／方法／實驗設計／結果／討論／限制／結論／附錄 A–C／與草稿差異） | 已完成 | 回歸集（§4.1）與盲測集（§4.3、§4.3.1）正式結果、兩位判定者並列（回歸集 Claude A／B；盲測集 Codex／Claude B，裁定 12）、M1–M8 全部填入；**主要假設 H1（After 重大錯誤少於 Before）正式結論：未獲支持**（§4.3.1、§7） |
| `report/RESULTS_DISCUSSION_DRAFT.md`、`report/RESULTS_TABLES.md` | 已完成 | 回歸集為正式填入內容；盲測集各節已加註指向 `REPORT_DRAFT.md` §4.3 的指標對應（不重貼數字，避免雙重來源，見本檔 2026-11-28 更新） |
| `report/APPENDIX_REPRODUCIBILITY.md` | 已完成 | 版本清單、環境、重跑步驟、不可重現因素；C.5 盲測集段落已更新為裁定 11 的實際保管做法（見第 5 節） |
| 盲測集執行結果段落（`REPORT_DRAFT.md` §3.3.1、§4.3，M1–M4 正式結論） | 已完成 | M1–M3：裁定 12，Codex 與 Claude B 兩位獨立盲化判定者並列（不指定主分析），一致性 kappa 0.627（M1）／0.421（M2，加權）；M4：裁定 13、14，Codex 與 ChatGPT 兩位 AI 並列、不指定主分析；Codex 11/16→11/16、ChatGPT 11/16→12/16，兩位逐組規則皆未達成（A3B11 2→0）；完全一致 15/16、線性加權 kappa 0.913（唯一來源：`M4_RESULTS.md`） |
| 第二位獨立盲化判定者一致性分析——**回歸集** | 已完成 | 來源：`a3/runner` `661ecce`。M1 一致率 47/48、kappa 0.846；M2 完全一致 43/48、加權 kappa 0.862，但 B 版 M2 相對下降 13.33%（超過 >10% 門檻），A 版 0%——兩位結論不同，報告並列呈現 |
| 第二位獨立盲化判定者一致性分析——**盲測集** | 已完成 | 來源：`a3/runner` `e732e84`。M1 原始一致率 69/84（kappa 0.627）；M2 完全一致 49/84（加權 kappa 0.421）；控制列一致率 14/18；詳見 `REPORT_DRAFT.md` §4.3 |
| 盲測集隔離稽核 `ISOLATION_AUDIT.md`（`PREREGISTRATION.md` §5.3 要求） | **進行中** | 依預登記，須在揭露盲測結果後補做（確認凍結後 `app/` 無修改、題目內容未經 git 歷史外洩、工具只讀取授權目錄等）；目前尚未產生對應檔案，本包未代為撰寫或臆測其內容，待負責角色完成後另行納入 |

## 3. 圖表

| 項目 | 狀態 | 說明 |
|---|---|---|
| `report/figures/a_recall_v3_trend.png`（圖 4：隱藏 v3 三版本趨勢） | 已完成 | 位元組複製自 `a3/runner` `863408c`，SHA-256 已核對相符 |
| `report/figures/b_m5_after_distribution.png`（圖 1：M5 After 定稿驗證分布） | 已完成 | 同上 |
| `report/figures/c_m8_timing_b_latency.png`（圖 2：M8 計時 B 延遲分布，180 秒門檻線） | 已完成 | 同上 |
| `report/figures/d_judge_paired_difference.png`（圖 3：Judge 24 對配對差） | 已完成 | 同上 |
| `report/figures/README.md` | 已完成 | 含來源 commit、生成環境、逐圖計算方式 |
| 盲測集對應圖表 | 未產生 | 4 張既有圖全部取自回歸集與開發期隱藏集統計；盲測集結果（§4.3）目前只有文字與表格，沒有對應圖表；是否需要另外繪圖待使用者／課程要求決定，非本包範圍 |

## 4. 附錄

| 項目 | 狀態 | 說明 |
|---|---|---|
| 附錄 A：計時 A（`REPORT_DRAFT.md`） | 已完成 | 受 Mac 睡眠污染的計時數字與受影響列清單 |
| 附錄 B：開發期時間軸（`REPORT_DRAFT.md`） | 已完成 | 包 3–27 的質性時間軸 |
| 附錄 C：可重現性（`REPORT_DRAFT.md` 引用 `APPENDIX_REPRODUCIBILITY.md`） | 已完成 | 版本清單、環境、重跑步驟、不可重現因素、C.5 盲測集保管方式（裁定 11）；pytest 608 passed 已獨立重跑確認 |
| 盲測集隔離稽核報告 | 進行中 | 見第 2 節說明，依預登記須在揭露結果後補做 |

## 5. 哪些檔不能交

| 項目 | 原因 | 目前保管狀態 |
|---|---|---|
| 盲測集 14 題明文（題目、文件、rubric、任何草稿或回覆原文） | `PREREGISTRATION.md` §5.1、裁定 11：全程只留在保管者（Claude C）的 repo 外私人目錄；裁定 11 後**不加密但也不進 git**，繳交時不得附上題目內容 | Claude C 持有明文，AI（Claude A）全程未讀取、也無法讀取 |
| 盲測集事前雜湊承諾清單以外的原始對照／判定資料（`key.csv`、`KEY_COMMITMENT.txt` 的 key、`a3_adjudication_pack.py` 的 `BUILD_AUDIT.json`、各判定者的 filled CSV 原檔） | 裁定 11、12：這些是盲化流程的內部工具，judges 本人與 Claude C 之外的角色（含 Claude A）不得讀取，且解盲合併後對照表本身仍非報告內容 | 由 Claude C／對應判定者保管於 repo 外，本報告只引用已 commit 的彙總統計（`BLIND_AGGREGATE_NO_ADJ.md`、`M4_RESULTS.md`、`adjudication_summary/`），git 歷史中不含題目、文件、rubric、回覆原文或完整判定值 |
| `regression_adjudication_key`／`key.csv`（回歸集判定對照表：代號 → arm／run／題號） | `PREREG_AMENDMENT_1.md` 裁定 8：即使判定已完成並解盲合併，這份對照表本身仍是盲化流程的內部工具，不是報告內容的一部分 | 由 Claude C 保管於 `a3/runner`，本包未讀取、未複製 |
| M4 盲評對照表（甲／乙對應表；原訂人工，裁定 13、14 改為 AI） | 這是流程內部檔案，不是繳交內容；評分完成後也只公開分數與結論 | 由 Claude C 保管於 repo 外 |
| 任何憑證／Token（`.env`、`runtime/`、資料庫密碼等） | 本來就被 `.gitignore` 排除，不在 git 追蹤範圍內 | 已以 `.gitignore` 排除，`ai_progress/ASSIGNMENT3/` 底下核對過沒有此類檔案 |

**本節與 `PREREGISTRATION.md` §5（隔離聲明）、裁定 8、11、12 的規則一致，未新增或放寬任何隔離要求。**

## 6. 程式與 commit 對照

依 `APPENDIX_REPRODUCIBILITY.md` §C.1 的版本清單，摘要如下（完整角色說明見該檔）：

| Commit | 角色 | 分支 |
|---|---|---|
| `822b9f96ca0681ec95a2300adc7337f6061f657f` | Before 基準（作業二已繳交版本） | `a3/advice-verify`（及 `main`） |
| `2be6c159000f4b1b88042791d6797b4d43f3789d` | After 凍結程式（tag `a3-freeze-2be6c15`） | `a3/advice-verify` |
| `8ecf342` / `36b63c9` / `02bdddf` / `863408c` / `661ecce` | 正式回歸資料／解盲合併／M1 診斷／報告圖表／第二判定者一致性 | `a3/runner` |
| `f7dbd62` | 回歸集判定者 A 的盲化判定 | `a3/adjudication` |
| `eb4eafb` | 回歸集判定者 B 的盲化判定 | `a3/adjudication-b` |
| `a6ff2f5` | 盲測集事前雜湊承諾清單（`BLIND_SET_MANIFEST.json`） | `a3/runner` |
| `24763fa` | 盲測集 M5–M8 等不需判定的彙總指標 | `a3/runner` |
| `07b693a` | 盲測集 M4 兩位 AI 並列結果與一致性（`M4_RESULTS.md`） | `a3/runner` |
| `e732e84` | 盲測集 M1–M3 兩判定者分析與一致性（`adjudication_summary/`） | `a3/runner` |
| `f0bd36d`／`a4819a6`／`4d2d3f9`／`e3afbe9`／`e23252e`／`32ad19e`／`f598a42` | 報告總稿歷次修訂（含英文摘要、改進設計書、簡報講稿、盲測集各階段結果、B 稽核修正） | `a3/report-results` |

**pytest 規模**：`2be6c15` 的獨立重跑確認為 **608 passed, 2 deselected, 0 failed**（見 `APPENDIX_REPRODUCIBILITY.md` §C.2、`FREEZE_CHECKLIST.md` 第 1 節）。

## 7. 待使用者確認事項彙總

1. **是否／何時推送 `a3/report-results` 並合併進 `main`**：目前未推送，AI 不代為執行；課程繳交的是公開 repo 連結，須確認合併時機與範圍。
2. **是否需要 PDF**：若需要，建議路徑是 `report_build` 的 HTML 預覽＋瀏覽器列印（第 1 節），但現有快照落後於目前分支頭，需使用者或顧問另行指示是否要求 Claude C 重新建置。
3. **隔離稽核 `ISOLATION_AUDIT.md`**：依 `PREREGISTRATION.md` §5.3，應在揭露盲測結果後補做；目前進行中，完成時機與負責角色待確認。
4. **人工評估限制已揭露**：依裁定 14，M4 不需真人，由 Codex 與 ChatGPT 兩位 AI 並列、不指定主分析。ChatGPT 由使用者以 ChatGPT 輔助完成並提交，是在看到盲測結果之後事後新增、非預先登記、非人工；整份實驗仍沒有任何人工評估，AI 評分一致不構成人工複核。若未來另做人工複核，須與本次結果分開報告。
5. **`POST_FREEZE_IMPROVEMENTS.md` 的後續投入**：主要假設 H1 未獲支持後，是否針對已排序的改進方向投入期末開發包，待使用者／顧問裁定。
