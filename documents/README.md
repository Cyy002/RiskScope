# 期末文件導讀（documents/README.md）

> 本檔是期末四份文件的入口，並附兩份**規劃用草案**（不生效、不執行）：(A) 根目錄
> `README.md` 最上方「期末評分者請先看這裡」段落草稿；(B) repo 呈現整理方案
> （只提案，本包不搬任何檔案）。依顧問期末包 F-A4「整合規劃（只寫方案不搬檔）」
> 撰寫。

## 1. 期末四份文件與閱讀順序

建議依此順序閱讀，前兩份在本分支（`final/docs`）已提交，第三份同分支，第四份在
另一尚未合併的分支 `final/tests-c`（本包不執行合併，只標示位置）：

| 順序 | 文件 | 位置 | 狀態 |
|---|---|---|---|
| 1 | `PROJECT_PLAN_FINAL.md` | `documents/PROJECT_PLAN_FINAL.md`（`final/docs` `b5a2318`） | 已提交 |
| 2 | `TECHNICAL_REPORT.md` | `documents/TECHNICAL_REPORT.md`（`final/docs` `fc4dfb0`） | 已提交 |
| 3 | `SELF_EVALUATION.md` | `documents/SELF_EVALUATION.md`（`final/docs` `246411b`） | 已提交 |
| 4 | `TEST_CASES.md` | `ai_progress/FINAL/TEST_CASES.md`（分支 `final/tests-c` `fd336c8`，尚未合併） | 另一分支，待合併 |

讀法：先讀 1 知道「要做什麼、為什麼、怎麼規劃」，再讀 2 知道「實際怎麼做到」，
3 是對 1、2 的誠實自評（含已知弱點），4 是具體測試證據（12 個回歸集案例 +
8 個系統功能案例，Pass 17／Fail 3，含 3 個失敗案例的原因分析）。

`final/tests-c` 另有兩份相關草稿，閱讀 4 時可一併參考：
- `documents/INSTALL_AND_RUN.md`（`5974369`，安裝與執行說明草稿）
- `ai_progress/FINAL/README_REPRO_CHECKLIST.md`（`5974369`，8.3 可重現性核對表，
  只列根目錄 README 現有缺口，未改 README）

## 2. 與老師 8.6 評分項對照

| 8.6 評分項 | 權重 | 對應文件／章節 |
|---|---|---|
| 專案規劃文件 | 15% | `PROJECT_PLAN_FINAL.md` 全篇（13 章＋8.5 技術選用表） |
| 技術報告 | 8% | `TECHNICAL_REPORT.md` 全篇（15 章） |
| 可執行之 AI Agent 系統 | 12% | 系統本身（`app/`，凍結於 `2be6c15`）＋`TECHNICAL_REPORT.md` 第 10 章部署、`TEST_CASES.md` B 節系統功能案例（F01–F08，8 項皆 Pass） |
| 測試與評估 | 5% | `TEST_CASES.md` 全篇（A 節回歸集、C–G 節統計與分析）；方法論引用作業三 `ai_progress/ASSIGNMENT3/report/EXPERIMENT_REPORT.md` |

8.6B「不以技術數量／程式行數評分，重視需求→設計→實作→評估一致性與工程證據」：
四份文件彼此交叉引用同一組事實（同一批 commit、同一份測試結果），刻意不重複
貼大段內容，請見各文件末的交叉引用表。`SELF_EVALUATION.md` 第 1 節對這一致性
原則有逐項自評（含「可執行之 AI Agent 系統」刻意評為「中」而非「強」的理由）。

## 3.（附錄草稿）根目錄 README 最上方「期末評分者請先看這裡」段落

> **本段僅為草稿，放在本附錄中供審閱；本包未修改根目錄 `README.md`。**
> 根目錄 README 目前最上方已有作業三與作業二的評分者段落（`> **作業三…評分者請
> 先看這裡**`、`> **作業二…評分者請先看這裡**`），下列段落是**比照同樣格式**、
> 建議之後加在最上方（作業三段落之前）的草稿，供使用者或下一包決定是否採用：

```
> **期末專題評分者請先看這裡**：專案規劃文件 `documents/PROJECT_PLAN_FINAL.md` →
> 技術報告 `documents/TECHNICAL_REPORT.md` → 自我評估報告 `documents/SELF_EVALUATION.md`
> → 測試案例 `ai_progress/FINAL/TEST_CASES.md`（12 個回歸集＋8 個系統功能案例，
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
| `app/` | `src/` | **不搬、不改名。** 作業三裁定 1 已凍結 `app/` 於 `2be6c15`；改名或移動會改變 `import` 路徑，牽動全部 17 個模組與 600+ 測試的 import。 | 若誤搬：凍結基準失效，無法再用「`git diff 2be6c15 -- app/` 為空」驗證未改動；所有測試 import 失敗。 |
| `tests/` | `tests/` | **不搬。** `pytest.ini` 的 `testpaths = tests` 已對應，命名也已與老師建議一致。 | 若搬動：需同步改 `pytest.ini` 與任何寫死路徑的腳本（如 `scripts/evaluate.py`），且需重新證明 608 passed 數字未變。 |
| `requirements.txt`／`requirements-dev.txt`／`requirements-langgraph.txt` | `requirements` | **不搬。** 已在根目錄，與老師建議一致；三檔分層（執行／開發／可選）本身是合理設計，不需合併。 | 低風險；若誤合併三檔，會讓「可選依賴」與核心依賴混淆，影響容器映像大小與一鍵啟動腳本的假設。 |
| `Containerfile`／`compose.yml`／`deploy/` | `Containerfile` | **不搬 `Containerfile`**（老師工具可能直接找根目錄這個檔名）；`deploy/riskscope.sh`、`README_PODMAN.md` 維持現狀，已是容器操作的單一入口。 | 低風險；若把 `Containerfile` 移進子目錄，需同步改 `.github/` CI 設定與使用者操作腳本（`Start_RiskScope.command`/`.bat`）內的相對路徑假設。 |
| `README.md`（根目錄） | `README` | **不搬，只在最上方加一段**（見第 3 節草稿），其餘不動。 | 低風險，前提是確實只加段落、不動既有章節順序（已有的作業二/三評分者入口段落需保留在期末段落之後或之前，需使用者決定順序）。 |
| `documents/`（本次新增） | `documents` | 已依老師建議新建於根目錄，放 4 份期末文件（本檔＋規劃＋技術報告＋自評）＋草稿（`INSTALL_AND_RUN.md`）。 | 低風險；`TEST_CASES.md` 目前在 `ai_progress/FINAL/`、尚未搬進 `documents/`——是否搬入由後續包決定，搬動前需先合併 `final/tests-c`。 |
| `ARCHITECTURE_AND_HANDOFF.md`（根目錄，初始 commit 即有） | 可併入 `documents/` | **建議搬**：內容是工程交接說明，性質上更接近 `documents/TECHNICAL_REPORT.md` 的前身，可考慮以附錄或歷史文件形式移入 `documents/`，或在 `TECHNICAL_REPORT.md` 加一行指向它而不搬動。 | 中風險：若直接搬動，根目錄 README 或其他文件若有連結會斷；且其內容部分已被 `TECHNICAL_REPORT.md`/`PROJECT_PLAN_FINAL.md` 取代，搬動前需先確認沒有過時矛盾（例如此檔第 70–75 行仍寫「LangGraph 未完成安裝驗證」，與現況已不符）。 |
| `VALIDATION_SUMMARY.md`（根目錄，2026-11-09 作業二時期） | 可併入 `ai_progress/ASSIGNMENT2/` 或 `documents/` 附錄 | **建議搬**：內容與日期明確屬於作業二（「v0.1 實作驗證摘要」），現況已被作業三/期末文件取代，留在根目錄容易被誤認為最新狀態。 | 中風險：數字（如「302 passed」）已過時（現為 608 passed），若保留在根目錄顯著位置，評分者可能誤讀為現況；搬動本身風險低，但要避免搬動時被誤判為「刪除證據」——建議搬而非刪，並在新位置加註「作業二時期歷史快照」。 |
| `EVALUATION_REPORT.json` | 可併入 `ai_progress/` 附錄 | **建議搬**：是 `VALIDATION_SUMMARY.md` 引用的合成圖 recall/precision 原始數據（T01–T12），應與其敘述文件放在一起，不需留在根目錄。 | 低風險，純資料檔，搬動不影響程式讀取（未見程式碼讀取此路徑，但搬動前應先 grep 確認無程式依賴此根目錄路徑）。 |
| `FILE_SHA256SUMS.txt` | 可併入 `ai_progress/` 附錄或刪除 | **建議搬或標註過時**：是初始 commit（`027a458`）當時 35 個根目錄檔案的雜湊清單，現況檔案已增加遠不止 35 個，此清單早已不完整，留在根目錄可能誤導評分者以為是完整性校驗工具。 | 低風險；若直接刪除而非搬動，會失去「初始提交完整性」的歷史證據——建議搬入歷史附錄並加註「初始提交快照，非現況完整性校驗」，不建議刪除。 |
| `ai_progress/`（龐雜的過程紀錄：`00_STATUS.md`…`140_FINAL_USER_ACCEPTANCE_GUIDE.md` 等編號文件、`ASSIGNMENT2/`、`ASSIGNMENT3/`、`FINAL_DELIVERY/`、`RISK_INTELLIGENCE_EVALUATION/`，以及多個 `codex-*`／`claude-*`／`antigravity-*` 子目錄） | 收為附錄 | **建議收斂，不建議刪除任何檔案**：(a) 在 `ai_progress/` 根目錄新增一份 `INDEX.md`（附錄索引），把編號文件（`00_`…`140_`）按時間順序列出一行摘要＋連結；(b) 各 agent 子目錄（`codex-*`/`claude-*`/`antigravity-*`）維持原樣不動，只在索引中標明「某包的工作區，非正式交付物」；(c) 正式交付證據集中引用 `ASSIGNMENT2/`、`ASSIGNMENT3/`、`FINAL/` 三個子目錄，索引中特別標出這三者是「已被規劃/技術/自評文件引用的正式來源」，其餘屬於過程紀錄。 | 中風險：這是「過程紀錄龐雜」(`SELF_EVALUATION.md` 已列為已知弱點)的直接整理對象，但 `ai_progress/` 內有大量文件互相連結（例如 `COURSE_REQUIREMENTS_MAP.md`、各份報告的交叉引用都寫死相對路徑），只建索引、不搬動路徑，才能避免弄斷既有連結；若之後真要搬動內部檔案，必須先全文搜尋所有 `.md` 內的相對路徑引用並逐一更新，工作量大且容易遺漏。 |
| `previews/`（`analysis.png`／`dashboard.png`，初始 commit 即有） | 可併入 `documents/` 或保留 | **維持現狀**：是作業一/二時期的 UI 截圖，體積較大（合計約 650 KB），搬動價值低。若要用於期末文件視覺呈現，建議在文件中以相對路徑連結既有檔案，不複製。 | 低風險。 |

### 不能動的項目（再次強調）

- **`app/`**：凍結於 `2be6c15`，依作業三裁定 1，本包與後續任何整理包都不應修改其
  內容或路徑。
- **`tests/` 路徑與 `pytest.ini`**：`testpaths = tests` 是 CI／本機測試唯一依據，
  搬動需同步更新且重新驗證通過數。
- **根目錄 `README.md` 現有內容**：本包只在附錄草擬新增段落的文字，未執行任何
  修改；即便未來真要加上，也應以「新增段落」而非「改寫既有段落」的方式進行，
  以保留既有的作業二/三評分者入口。

## 5. 本包範圍聲明

本檔（`documents/README.md`）為期末包 F-A4 的全部交付內容。本包：
- 未搬移、刪除或重新命名任何既有檔案；
- 未修改根目錄 `README.md`、`app/`、`tests/`；
- 未合併 `final/tests-c`（`TEST_CASES.md`／`INSTALL_AND_RUN.md`／
  `README_REPRO_CHECKLIST.md` 仍留在該分支，本檔只讀取並引用其內容與
  commit hash，供下一包決定是否合併）；
- 未讀取 `~/Developer/claude-c`；
- 未呼叫任何模型。

第 4 節的整理方案全部是**提案**，是否執行、何時執行、由誰執行，待使用者裁決。
