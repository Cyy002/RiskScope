# 課程規範對照表（作業三，12/6，15%）

> 本檔把顧問轉達的課程規範逐項對應到 repo 內的檔案／commit，方便評分者查找。**本檔只依顧問實際轉達的規範原文撰寫對照；§7.1、§7.5 的原文未轉達到本包，下方明確標示「待使用者補充原文」，不自行假設或編造規範內容。**

## §7.1

**待使用者補充原文。** 本包只收到 §7.2–§7.4 與評分配分、第十一節一般規範的內容，未取得 §7.1 原文，故不在此臆測其要求或建立對照。

## §7.2：原始 Agent 問題 → 問題 → 功能強化 → 改進後結果 → 實驗（至少 10 個測試案例）

| 規範要求 | 對應內容 | 位置 |
|---|---|---|
| 五段結構 | 完整五段，依序對應 | `report/EXPERIMENT_REPORT.md` §1–§5（精簡版）；`report/REPORT_DRAFT.md` §1（動機與問題）、§2（方法／功能強化）、§4–§7（改進後結果／實驗／結論） |
| 至少 10 個測試案例 | 回歸集 12 題 ＋ 盲測集 14 題 ＝ **26 題**，超過門檐 | 回歸集案例檔：`ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/{BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23}.json`（12 檔，本分支 `a3/report-results` 可直接讀取）；案例類型標註：`ai_progress/ASSIGNMENT3/regression_case_types.json`（**在 `a3/runner` 分支**，尚未合併進本分支，將隨 `a3/submission` 一併提供）；盲測集 14 題依預先登記為期末 hold-out，**題目內容不公開**，見下方「測試資料」一列 |

## §7.3：Metric 表（Accuracy、Success Rate、Completeness、Latency、LLM Calls、Tool 成功率）

| 規範要求 | 對應內容 | 位置 |
|---|---|---|
| Metric 表（Before／After） | 精簡版 Metric 表（回歸集、盲測集各一張，兩位判定者並列） | `report/EXPERIMENT_REPORT.md` §5.2 |
| 完整版數字來源 | 逐項定義、計算方式出處、原始彙總檔 | `report/REPORT_DRAFT.md` §3.4（指標定義）、§4.1（回歸集結果表）、§4.3／§4.3.1（盲測集結果表與總表） |
| Accuracy／正確性 | M1 重大錯誤列數 | 同上 |
| Completeness | M2（保留方案）、M4（具體性與可執行性） | 同上 |
| Success Rate | M3（控制題過度拒絕） | 同上 |
| Tool 成功率 | M5（驗證器 PASS／VIOLATION／UNKNOWN 分布）、M7（修正成功率） | 同上 |
| Latency | M8（計時 B，中位／p90） | 同上 |
| LLM Calls | M8 的模型呼叫數欄位 | 同上 |

## §7.4：繳交項目

| 規範要求 | 對應內容 | 位置／commit |
|---|---|---|
| 更新後程式碼 | 凍結版 `app/`（裁定 1，凍結後不再修改） | `a3/advice-verify` 分支，commit `2be6c159000f4b1b88042791d6797b4d43f3789d`（tag `a3-freeze-2be6c15`）；本分支 `a3/report-results` 已驗證 `app/` 與該 commit 位元組相同（`git diff` 為空） |
| 測試集 | 回歸集 12 題（公開、在 repo 內，見 §7.2 列的路徑）；盲測集 14 題（**目前只公開 SHA-256 雜湊，題目內容暫不公開，留作期末 hold-out**） | 回歸集：見 §7.2；盲測集雜湊清單：`a3/runner` 分支 `a6ff2f5` 的 `ai_progress/ASSIGNMENT3/formal/blind/BLIND_SET_MANIFEST.json`（只含題號、檔名、SHA-256、類別，不含題目內容）；**已於 `ASSIGNMENT3/README.md` 註明此保留政策** |
| 改進前後差異 | flag-off 等價性（`822b9f9` vs `2be6c15` 零差異）；`app/` 實際變更內容 | `report/REPORT_DRAFT.md` §2.1（旗標關閉時零差異的驗證方式）；`report/APPENDIX_REPRODUCIBILITY.md`（版本清單、逐包改動性質）；`FREEZE_CHECKLIST.md`（已知限制與設定值）；逐包改動時間軸見 `report/REPORT_DRAFT.md` 附錄 B |
| 實驗報告（建議 2–3 頁） | 精簡版 | `report/EXPERIMENT_REPORT.md` |
| 結論 | H1 未獲支持，誠實說明理由與限制 | `report/EXPERIMENT_REPORT.md` §6–§7；完整版 `report/REPORT_DRAFT.md` §7 |

## 評分配分對照

| 配分項目 | 對應內容 | 位置 |
|---|---|---|
| 技術改善實作（5%） | 工具回饋驗證管線實作（V1–V5 確定性驗證器、有限修正迴圈、系統驗證註記）；flag-off 零差異證明；三輪獨立程式碼審查（Codex r1、Claude B r2／r3）與回歸測試 | `app/advice_verify.py`、`app/chat.py`（`2be6c15`，凍結版）；`report/REPORT_DRAFT.md` §2；`tests/`（608 項 pytest，含審查對應的回歸測試） |
| 實驗設計（4%） | 預先登記、追加裁定 1–13（已記錄於 `PREREG_AMENDMENT_1.md`）與裁定 14（M4 改為多位 AI 評分，Codex 正於 `a3/submission-r14` 另行記錄中）、Before／After 配對設計、兩個測試集角色區分、盲化判定者安排 | `a3/runner` 分支 `PREREGISTRATION.md`、`PREREG_AMENDMENT_1.md`；`report/REPORT_DRAFT.md` §3 |
| 結果分析（4%） | 完整結果表、兩位判定者並列不擇優、H1 結論與效度威脅討論 | `report/REPORT_DRAFT.md` §4–§6；`report/EXPERIMENT_REPORT.md` §5–§7 |
| 技術文件（2%） | 方法說明、可重現性步驟、本對照表 | `report/REPORT_DRAFT.md` §2、附錄 C；`report/APPENDIX_REPRODUCIBILITY.md`；本檔 |

## §7.5

**待使用者補充原文。** 同 §7.1，本包未取得 §7.5 內容，不自行假設。

## 第十一節：一般規範

| 項目 | 對應內容 | 位置 |
|---|---|---|
| Source Code | 凍結版 `app/`（裁定 1） | `a3/advice-verify` 分支 `2be6c15`；本分支已驗證位元組相同 |
| README | 專案根目錄既有 README（含作業二評分者導覽區塊，尚未加入作業三區塊）；作業三專屬索引 | 根目錄 `README.md`；`ai_progress/ASSIGNMENT3/README.md`（本包已在最上方加入「繳交入口」，見該檔） |
| 執行方式 | 版本清單、環境、重跑指令（正式回歸執行、M5 回放、判定包建置與合併、`a3_metrics`、`a3_agreement`、`make_figures`） | `report/APPENDIX_REPRODUCIBILITY.md` |
| 測試資料 | 回歸集 12 題（公開，見 §7.2）；盲測集 14 題（雜湊公開、內容 hold-out，見 §7.4） | 同上 |
| 測試結果 | 回歸集正式輸出；盲測集彙總與判定結果 | `a3/runner` 分支：`formal/regression/`（原始輸出、`FORMAL_REGRESSION_RESULTS.md`、`metrics.json`）、`formal/blind/`（`BLIND_AGGREGATE_NO_ADJ.md`／`.json`、`adjudication_summary/`、`M4_RESULTS.md`） |
| 技術文件 | 總稿、精簡版實驗報告、期末改進設計書、本對照表 | `report/REPORT_DRAFT.md`、`report/EXPERIMENT_REPORT.md`、`report/POST_FREEZE_IMPROVEMENTS.md`、本檔 |

## 待使用者確認事項

1. **§7.1、§7.5 原文**：本包未取得，無法建立對照，待補充後另行更新本檔。
2. **根目錄 `README.md` 是否需要加入作業三評分者導覽區塊**（目前只有作業二的區塊）：本包未修改根目錄 README，是否新增、怎麼寫，由使用者／顧問決定。
3. **盲測集題目內容是否、何時公開**：目前依預先登記留作期末 hold-out，只公開 SHA-256 雜湊；是否在期末前後公開，由使用者決定。
