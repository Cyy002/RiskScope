# 對 D-1 唯讀檢查的逐條處理（期末包 F-A8）

- 來源：`deepseek-oc`（`openagents-gateway/deepseek-v4.1-flash`）於主 repo
  `runtime/D1_DOC_CHECK.md` 的唯讀檢查，13 條問題，針對 `final/submission` 的
  `documents/` 6 份文件。
- 處理方式：依本專案一貫作法，**不直接採信外部審查，逐條對照原始檔案／程式碼
  重新核對**後再決定是否修正。13 條中 12 條核對後確認屬實並已修正；1 條
  （#7，字元數）核對後確認**量測基準不同、數字本身沒有錯**，予以保留並說明理由。

| # | 嚴重度 | deepseek-oc 的問題 | 本包核對結果 | 處理 |
|---|---|---|---|---|
| 1 | 高 | `documents/README.md` 的分支／合併狀態過時：稱 TEST_CASES、INSTALL_AND_RUN 未合併，實際已在 `final/submission`/`documents/` | **屬實**——該檔是 F-A4 時點寫的，F-A5 已合併但從未回頭更新這份文件自己的敘述 | 已修：重寫第 1、3、4 節與第 5 節，改為反映 `final/submission`（F-A5 之後）現況，並加入修訂記錄 |
| 2 | 高 | 裁定數 1–15 vs 1–14 不一致；裁定 15 不在本分支的 `PREREG_AMENDMENT_1.md` 內 | **屬實**——以 `grep` 核對 `ai_progress/ASSIGNMENT3/PREREG_AMENDMENT_1.md`，本分支確實只到裁定 14；`SELF_EVALUATION.md:44` 誤寫「1–15」，`PROJECT_PLAN_FINAL.md:198` 本來就寫「1–14」（沒錯） | 已修：`SELF_EVALUATION.md` 改為「裁定 1–14＋事後驗證裁定 15（僅 `a3/runner` `421ef1a`，不在本分支檔案內）」 |
| 3 | 中 | `SELF_EVALUATION.md:33` 引用 608 passed 時寫「`PROJECT_PLAN_FINAL.md` §7」，但該章無此數字 | **屬實**——`grep 608 documents/PROJECT_PLAN_FINAL.md` 零命中，只有 `TECHNICAL_REPORT.md:261`（§15）有 | 已修：移除錯誤的 `PROJECT_PLAN_FINAL.md` §7 引用，只留 `TECHNICAL_REPORT.md` §15 |
| 4 | 中 | `INSTALL_AND_RUN.md:56` 寫 `OLLAMA_REPLY_TIMEOUT_SECONDS` 預設 120，與程式碼衝突 | **屬實**——核對 `app/config.py`：該變數未設時，結構化呼叫用 `REPLY_TIMEOUT_DEFAULTS_BY_MODEL['qwen3:8b']=45.0`，自由格式用 `FREE_FORM_TIMEOUT_DEFAULTS_BY_MODEL['qwen3:8b']=180.0`；120 是 `qwen3.6:27b` 的結構化預設，不是 `qwen3:8b` 的任何預設 | 已修：改為「未設（`qwen3:8b` 結構化呼叫預設 45s；自由格式回覆另有獨立預設 180s）」，並註明一設定即同時覆蓋兩者（已核對 `reply_timeout_seconds()`／`free_form_reply_timeout_seconds()` 都讀同一個環境變數） |
| 5 | 中 | `TEST_CASES.md:38`「共 11 passed」但表列僅 10 個測試節點 | **屬實**——逐項數表 B 列出的 pytest 節點：F01×2、F02×1、F03×1、F04×1、F05×2、F06×1、F07×1（容器部分非 pytest 節點）、F08×1，合計 10 | 已修（僅 `documents/TEST_CASES.md` 這份正本；`ai_progress/FINAL/TEST_CASES.md` 原檔保留不動，理由見 #13）：改為「共 10 passed」並附算式 |
| 6 | 中 | `SELF_EVALUATION.md:74` 把「13.33%」放在 M1/H1 情境描述中，但來源是 M2 指標 | **屬實**——核對 `EXPERIMENT_REPORT.md`／`REPORT_DRAFT.md`：13.33% 是回歸集判定者 B 版 M2（有用建議保留，30→26）的下降幅度，不是 M1 | 已修：改為「回歸集 M2 只引用 A 版 0% 下降而不提 B 版 13.33% 下降」，明確標示是 M2 |
| 7 | 低 | `SELF_EVALUATION.md:17,25` 字元數「約 14,700／15,500」與 deepseek-oc 實測的 18,047／18,750 不符 | **不屬實（量測基準不同，原數字沒有錯）**——deepseek-oc 用的是整檔原始字元數（含 Markdown 語法符號與全部空白）；本專案這兩個數字從 F-A1／F-A2 撰寫時就一律用「去除 Markdown 語法符號＋去除全部空白後的純內容字元數」這個基準（與當時完成報告的方法一致）。本包重新用相同基準量測：`PROJECT_PLAN_FINAL.md` 為 14,904、`TECHNICAL_REPORT.md` 為 15,716，與原文的「約 14,700」「約 15,500」相符（差異在 1–2% 內，屬「約」字的合理範圍，且本包修訂期間兩檔都有小幅文字變動）。deepseek-oc 的 18,047／18,750 是另一種量測方式（保留全部字元與空白）算出來的數字，不是本檔引用方式錯誤 | 不修改；本表記錄理由 |
| 8 | 低 | `TECHNICAL_REPORT.md:112` 簡體字「组織記憶」 | **屬實** | 已修：改為「組織記憶」 |
| 9 | 低 | `TECHNICAL_REPORT.md:98`「內容是垂的」疑似錯字 | **屬實**——核對上下文，應指「資料不完整／壞掉」之意，原字無法理解 | 已修：改為「內容是壞的／殘缺的」 |
| 10 | 低 | `TECHNICAL_REPORT.md:199`「technically 是可行的」中英夾雜 | **屬實** | 已修：改為「技術上是可行的」 |
| 11 | 低 | `TECHNICAL_REPORT.md:81`「docstring明確」缺空格 | **屬實** | 已修：補空格為「docstring 明確」 |
| 12 | 低 | `README.md:33` 把課程規範章號「8.5」與文件自身章節描述混寫（「13 章＋8.5 技術選用表」） | **屬實**——核對 `PROJECT_PLAN_FINAL.md` 目錄，8.5 規範對應的表格實際是文件自己的 §10.2 | 已修：改為「13 章＋§10.2 技術選用表，對應課程規範 8.5」 |
| 13 | 低 | `documents/TEST_CASES.md` 與 `ai_progress/FINAL/TEST_CASES.md` 內容完全相同（同一 blob，`git hash-object` 核對一致），屬重複檔 | **屬實** | 已處理但不是刪除其中一份：`documents/README.md` 第 1 節已加入說明，明定 `documents/TEST_CASES.md`（已修正 #5 的數字）為評分者應讀的正本，`ai_progress/FINAL/TEST_CASES.md` 維持 Claude C 的原始版本不動、屬過程紀錄；兩份內容自此會分歧，非程式錯誤 |

## 修改範圍小結

- 已修改檔案：`documents/README.md`（第 1、3、4、5 節與不能動項目一段）、
  `documents/SELF_EVALUATION.md`（#2、#3、#6）、`documents/INSTALL_AND_RUN.md`（#4）、
  `documents/TEST_CASES.md`（#5）、`documents/TECHNICAL_REPORT.md`（#8、#9、#10、#11）。
- **未修改**：`ai_progress/FINAL/TEST_CASES.md`（Claude C 原始檔案，依 #13 的處理方式保留原樣）、
  `app/`、`tests/`、根目錄 `README.md`（本次只確認其內容與 `documents/README.md` 第 3
  節的描述一致，F-A8 沒有再對根目錄 README 做任何新修改）。
- 修完後已重跑 `scripts/build_docs_pdf.sh`，`documents/pdf/*.pdf` 已更新為反映以上修正
  的版本（見 commit 訊息中的頁數與驗證結果）。
