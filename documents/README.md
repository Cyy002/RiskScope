# 期末文件導讀（documents/README.md）

> 本檔是期末四份文件的入口。原始版本依顧問期末包 F-A4「整合規劃（只寫方案不搬檔）」
> 撰寫（當時只有 `final/docs` 分支、尚未合併測試案例、根目錄 README 尚未更新）；
> **F-A5／F-A8 已將下方描述更新為 `final/submission` 分支的現況**——合併已完成、
> 根目錄 README 已實際加上第 3 節原本只是草稿的段落、`documents/` 已收齊六份檔案。
> 下文出現的 `final/submission` 是當時的分支名；期末正式繳交版本是 GitHub `main`（= 本機 `final/submission-v4`）。
> 第 4 節的 repo 整理仍是**提案**，本檔本身到 F-A8 為止都沒有搬動或刪除任何既有檔案。

## 0. 內部代號說明

本檔與其他 `documents/` 文件裡出現的下列代號，都是開發過程的內部管理標籤，不是課程規範用語，列在這裡供評分者對照：

- **「F-A」加數字**（如 F-A4、F-A5、F-A8、F-A9、F-A12）：使用者（顧問）指派給本 AI 代理人（Claude A）的期末工作包序號，依指派順序編號，用於追蹤「哪一包做了什麼、哪個 commit 對應哪一包」。這是過程管理紀錄，不代表課程規範的章節或配分。
- **「package」加數字**（如「package 30」，見 `SELF_EVALUATION.md` 第 4 節）：作業三階段使用的同類序號，命名方式較早、沿用下來，意義與「F-A」相同。
- **「deepseek-oc」**：使用者安排的一個外部唯讀稽核角色（跑在 `openagents-gateway/deepseek-v4.1-flash` 模型上），只做靜態檢查（讀檔、重算數字、比對文件與程式碼），不修改任何檔案、不執行程式、不碰模型以外的系統。本檔與其他文件裡提到「deepseek-oc 的 D-5／D-9／D-10 審查」，都是指這個角色產出的唯讀稽核報告（存在主 repo 的 `runtime/` 目錄，不在本分支內）。
- 這些代號只是本專案的開發流程紀錄，與 8.1–8.6 的評分內容本身無關；評分相關的實質內容（結論、數字、系統版本）不依賴讀者理解這些代號。

## 1. 期末四份文件與閱讀順序

四份都已在本分支（`final/submission`）的 `documents/` 內：

| 順序 | 文件 | 位置 | 狀態 |
|---|---|---|---|
| 1 | `PROJECT_PLAN_FINAL.md` | `documents/PROJECT_PLAN_FINAL.md` | 已提交（`final/docs` `b5a2318`，已合併） |
| 2 | `TECHNICAL_REPORT.md` | `documents/TECHNICAL_REPORT.md` | 已提交（`final/docs` `fc4dfb0`，已合併） |
| 3 | `SELF_EVALUATION.md` | `documents/SELF_EVALUATION.md` | 已提交（`final/docs` `246411b`，已合併） |
| 4 | `TEST_CASES.md` | `documents/TEST_CASES.md` | 已提交（`final/submission` `30d05b3`，由 `ai_progress/FINAL/TEST_CASES.md` 複製；見下方說明） |

讀法：先讀 1 知道「要做什麼、為什麼、怎麼規劃」，再讀 2 知道「實際怎麼做到」，
3 是對 1、2 的誠實自評（含已知弱點），4 是具體測試證據（12 個回歸集案例 +
8 個系統功能案例）：第 0 節是期末最終版本 2026-12-26 的真實重跑，Pass 20／Fail 0，
但保留的替代方案明顯變少；A–G 節是作業三凍結版的紀錄（Pass 17／Fail 3，含失敗原因分析）。

`documents/` 也已收錄：

- `documents/INSTALL_AND_RUN.md`（原作者 Claude C，`final/tests-c` `5974369`，已合併）：
  安裝與執行說明。
- `documents/README.md`（本檔）。

`ai_progress/FINAL/README_REPRO_CHECKLIST.md`（Claude C，`5974369`，已合併，但只在
`ai_progress/FINAL/`、未複製進 `documents/`）：8.3 可重現性核對表，只列根目錄 README
現有缺口，未改 README。

**`TEST_CASES.md` 有兩份內容相同的檔案**：`ai_progress/FINAL/TEST_CASES.md`（Claude C
原始撰寫，`fd336c8`）與 `documents/TEST_CASES.md`（F-A5 複製進來的副本，F-A8 已修正
其中一處數字錯誤）。**`documents/TEST_CASES.md` 是評分者應讀的正本**（因為 `documents/`
是期末交付的集中位置，且已經過 F-A8 核對修正）；`ai_progress/FINAL/TEST_CASES.md` 維持
Claude C 的原始版本不變，屬於過程紀錄，兩份內容會因此逐步分歧，不是程式錯誤。

## 2. 與老師 8.6 評分項對照

| 8.6 評分項 | 權重 | 對應文件／章節 |
|---|---|---|
| 專案規劃文件 | 15% | `PROJECT_PLAN_FINAL.md` 全篇（13 章＋§10.2 技術選用表，對應課程規範 8.5） |
| 技術報告 | 8% | `TECHNICAL_REPORT.md` 全篇（16 章） |
| 可執行之 AI Agent 系統 | 12% | 系統本身（`app/`，期末版本 `final/submission-v4`（= GitHub `main`）；作業三時凍結於 `2be6c15`）＋`TECHNICAL_REPORT.md` 第 10 章部署、`TEST_CASES.md` B 節系統功能案例（F01–F08，8 項皆 Pass） |
| 測試與評估 | 5% | `TEST_CASES.md` 全篇（第 0 節期末最終版本實測、A 節作業三回歸集、C–G 節統計與分析）；方法論引用作業三 `ai_progress/ASSIGNMENT3/report/EXPERIMENT_REPORT.md` |

8.6B「不以技術數量／程式行數評分，重視需求→設計→實作→評估一致性與工程證據」：
四份文件彼此交叉引用同一組事實（同一批 commit、同一份測試結果），刻意不重複
貼大段內容，請見各文件末的交叉引用表。`SELF_EVALUATION.md` 第 1 節對這一致性
原則有逐項自評（含「可執行之 AI Agent 系統」刻意評為「中」而非「強」的理由）。

## 3.（已採用；原為附錄草稿）根目錄 README 最上方「期末評分者請先看這裡」段落

> **F-A4 寫作時這一段只是本檔附錄裡的草稿，未動根目錄 `README.md`；F-A5（`final/
> submission` `30d05b3`）已經把下方段落實際加到根目錄 README 最上方**（在作業三、
> 作業二的評分者段落之前），文字與下方一致（`documents/TEST_CASES.md` 路徑已於
> F-A5 一併更新，不是 `ai_progress/FINAL/TEST_CASES.md`）。保留這段存底是為了記錄
> 草稿與實際採用文字的對應關係，不代表根目錄 README 還沒改。

```
> **期末專題評分者請先看這裡**：專案規劃文件 `documents/PROJECT_PLAN_FINAL.md` →
> 技術報告 `documents/TECHNICAL_REPORT.md` → 自我評估報告 `documents/SELF_EVALUATION.md`
> → 測試案例 `documents/TEST_CASES.md`（12 個回歸集＋8 個系統功能案例，
> Pass 17／Fail 3）。四份文件的導讀與逐項對照課程規範 8.6 評分項，見
> `documents/README.md`。主要發現：作業三的主要假設 H1 未獲支持、M8 延遲 p90
> 超過預先裁定門檻、FR-09/10/12 部分或未做——這些弱點已誠實列於自我評估報告，
> 未在規劃或技術報告中淡化。
```

## 4. Repo 呈現整理方案（提案，本包不搬檔）

對照老師建議的呈現方式（README／requirements／Containerfile／src／tests／
documents），下表列出現況、建議去向與風險。**本包只提案，不執行任何檔案搬移、
不改 `app/`、不改根目錄 README。**

| 現況項目 | 老師建議對應 | 建議 | 風險 |
|---|---|---|---|
| `app/` | `src/` | **不搬、不改名（路徑層面）。** 作業三裁定 1 當時凍結 `app/` 於 `2be6c15`；期末 U-1 到 U-8e 之後才修改其內容，路徑未變；改名或移動會改變 `import` 路徑，牽動全部 17 個模組與 600+ 測試的 import。 | 若誤搬：凍結基準失效，無法再用「`git diff 2be6c15 -- app/` 為空」驗證未改動；所有測試 import 失敗。 |
| `tests/` | `tests/` | **不搬。** `pytest.ini` 的 `testpaths = tests` 已對應，命名也已與老師建議一致。 | 若搬動：需同步改 `pytest.ini` 與任何寫死路徑的腳本（如 `scripts/evaluate.py`），且需重新證明 608 passed 數字未變。 |
| `requirements.txt`／`requirements-dev.txt`／`requirements-langgraph.txt` | `requirements` | **不搬。** 已在根目錄，與老師建議一致；三檔分層（執行／開發／可選）本身是合理設計，不需合併。 | 低風險；若誤合併三檔，會讓「可選依賴」與核心依賴混淆，影響容器映像大小與一鍵啟動腳本的假設。 |
| `Containerfile`／`compose.yml`／`deploy/` | `Containerfile` | **不搬 `Containerfile`**（老師工具可能直接找根目錄這個檔名）；`deploy/riskscope.sh`、`README_PODMAN.md` 維持現狀，已是容器操作的單一入口。 | 低風險；若把 `Containerfile` 移進子目錄，需同步改 `.github/` CI 設定與使用者操作腳本（`Start_RiskScope.command`/`.bat`）內的相對路徑假設。 |
| `README.md`（根目錄） | `README` | **不搬；已於 F-A5（`30d05b3`）在最上方加一段**（見第 3 節），其餘章節未動，作業二/三評分者入口段落保留在期末段落之後。 | 已完成，低風險；後續若再加其他段落，同樣只用「新增」而非「改寫既有段落」的方式。 |
| `documents/`（本次新增） | `documents` | 已依老師建議新建於根目錄；`final/submission` 現況已收齊 6 份：本檔、規劃、技術報告、自評、安裝說明（`INSTALL_AND_RUN.md`）、測試案例（`TEST_CASES.md`，複製自 `ai_progress/FINAL/`，見第 1 節說明）。 | 低風險，已完成；唯一殘留的小問題是 `TEST_CASES.md` 與 `ai_progress/FINAL/TEST_CASES.md` 重複（見第 1 節），建議之後決定是否讓 `ai_progress/FINAL/` 那份改為指向 `documents/` 的連結，而非維持兩份獨立內容。 |
| `ARCHITECTURE_AND_HANDOFF.md`（根目錄，初始 commit 即有） | 可併入 `documents/` | **建議搬**：內容是工程交接說明，性質上更接近 `documents/TECHNICAL_REPORT.md` 的前身，可考慮以附錄或歷史文件形式移入 `documents/`，或在 `TECHNICAL_REPORT.md` 加一行指向它而不搬動。 | 中風險：若直接搬動，根目錄 README 或其他文件若有連結會斷；且其內容部分已被 `TECHNICAL_REPORT.md`/`PROJECT_PLAN_FINAL.md` 取代，搬動前需先確認沒有過時矛盾（例如此檔第 70–75 行仍寫「LangGraph 未完成安裝驗證」，與現況已不符）。 |
| `VALIDATION_SUMMARY.md`（根目錄，2026-11-09 作業二時期） | 可併入 `ai_progress/ASSIGNMENT2/` 或 `documents/` 附錄 | **建議搬**：內容與日期明確屬於作業二（「v0.1 實作驗證摘要」），現況已被作業三/期末文件取代，留在根目錄容易被誤認為最新狀態。 | 中風險：數字（如「302 passed」）已過時（現為 608 passed），若保留在根目錄顯著位置，評分者可能誤讀為現況；搬動本身風險低，但要避免搬動時被誤判為「刪除證據」——建議搬而非刪，並在新位置加註「作業二時期歷史快照」。 |
| `EVALUATION_REPORT.json` | 可併入 `ai_progress/` 附錄 | **建議搬**：是 `VALIDATION_SUMMARY.md` 引用的合成圖 recall/precision 原始數據（T01–T12），應與其敘述文件放在一起，不需留在根目錄。 | 低風險，純資料檔，搬動不影響程式讀取（未見程式碼讀取此路徑，但搬動前應先 grep 確認無程式依賴此根目錄路徑）。 |
| `FILE_SHA256SUMS.txt` | 可併入 `ai_progress/` 附錄或刪除 | **建議搬或標註過時**：是初始 commit（`027a458`）當時 35 個根目錄檔案的雜湊清單，現況檔案已增加遠不止 35 個，此清單早已不完整，留在根目錄可能誤導評分者以為是完整性校驗工具。 | 低風險；若直接刪除而非搬動，會失去「初始提交完整性」的歷史證據——建議搬入歷史附錄並加註「初始提交快照，非現況完整性校驗」，不建議刪除。 |
| `ai_progress/`（龐雜的過程紀錄：`00_STATUS.md`…`140_FINAL_USER_ACCEPTANCE_GUIDE.md` 等編號文件、`ASSIGNMENT2/`、`ASSIGNMENT3/`、`FINAL_DELIVERY/`、`RISK_INTELLIGENCE_EVALUATION/`，以及多個 `codex-*`／`claude-*`／`antigravity-*` 子目錄） | 收為附錄 | **建議收斂，不建議刪除任何檔案**：(a) 在 `ai_progress/` 根目錄新增一份 `INDEX.md`（附錄索引），把編號文件（`00_`…`140_`）按時間順序列出一行摘要＋連結；(b) 各 agent 子目錄（`codex-*`/`claude-*`/`antigravity-*`）維持原樣不動，只在索引中標明「某包的工作區，非正式交付物」；(c) 正式交付證據集中引用 `ASSIGNMENT2/`、`ASSIGNMENT3/`、`FINAL/` 三個子目錄，索引中特別標出這三者是「已被規劃/技術/自評文件引用的正式來源」，其餘屬於過程紀錄。 | 中風險：這是「過程紀錄龐雜」(`SELF_EVALUATION.md` 已列為已知弱點)的直接整理對象，但 `ai_progress/` 內有大量文件互相連結（例如 `COURSE_REQUIREMENTS_MAP.md`、各份報告的交叉引用都寫死相對路徑），只建索引、不搬動路徑，才能避免弄斷既有連結；若之後真要搬動內部檔案，必須先全文搜尋所有 `.md` 內的相對路徑引用並逐一更新，工作量大且容易遺漏。 |
| `previews/`（`analysis.png`／`dashboard.png`，初始 commit 即有） | 可併入 `documents/` 或保留 | **維持現狀**：是作業一/二時期的 UI 截圖，體積較大（合計約 650 KB），搬動價值低。若要用於期末文件視覺呈現，建議在文件中以相對路徑連結既有檔案，不複製。 | 低風險。 |

### 不能動的項目（再次強調）

- **`app/`**：（整理包當時）凍結於 `2be6c15`，依作業三裁定 1，本包與後續任何整理包都不應修改其
  內容或路徑。期末的最終結論核對（U-1 到 U-8e）之後才修改 `app/`，路徑不變，見 `FEEDBACK_RESPONSE.md`。
- **`tests/` 路徑與 `pytest.ini`**：`testpaths = tests` 是 CI／本機測試唯一依據，
  搬動需同步更新且重新驗證通過數。
- **根目錄 `README.md` 既有章節內容**：F-A5 加入第 3 節的段落時，只在最上方新增，
  未改寫既有的作業二/三評分者入口與其他章節；之後若再加其他段落，同樣只能用
  「新增」而非「改寫既有段落」的方式進行。

## 5. 範圍聲明與修訂記錄

**F-A4（`final/docs`，本檔初版）**：只新增本檔，未搬移／刪除／改名任何既有檔案、
未改根目錄 `README.md`／`app/`／`tests/`、未合併 `final/tests-c`、未讀取
`~/Developer/claude-c`、未呼叫任何模型。

**F-A5（`final/submission` `30d05b3`）**：合併 `final/tests-c`；把
`ai_progress/FINAL/TEST_CASES.md` 複製一份到 `documents/TEST_CASES.md`（原檔保留）；
在根目錄 README 最上方實際加上第 3 節草稿的段落。同樣未改 `app/`、未搬動既有檔、
未讀 `~/Developer/claude-c`、未跑模型。

**F-A8（`final/submission`，本次修訂）**：依 deepseek-oc 的唯讀檢查
（`runtime/D1_DOC_CHECK.md`，13 條）逐條核對後，把本檔第 1、3、4 節更新為反映
F-A5 之後的實際狀態（原文停在 F-A4 時點，分支／合併狀態已過時），並修正第 1
節的 `TEST_CASES.md` 重複說明。本次修訂同樣只改文字，未搬動或刪除任何檔案、
未改 `app/`、未跑模型、未讀 `~/Developer/claude-c`；逐條處理結果見
`ai_progress/FINAL/D1_RESPONSE.md`。

第 4 節的 repo 整理仍全部是**提案**（除 `documents/` 本身已依此提案建立外），
是否執行其餘項目、何時執行、由誰執行，待使用者裁決。
