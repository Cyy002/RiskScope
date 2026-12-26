# 期末文件導讀

本資料夾收錄 RiskScope 期末專案的全部書面資料，每份文件都附 PDF 版（`documents/pdf/`）。

## 1. 文件與閱讀順序

| 順序 | 文件 | 內容 |
|---|---|---|
| 1 | `PROJECT_PLAN_FINAL.md` | 專案規劃：問題定義、需求、架構、技術選用、時程與風險 |
| 2 | `TECHNICAL_REPORT.md` | 技術報告：系統架構、Agent 流程、工具與驗證機制、部署、評估結果 |
| 3 | `SELF_EVALUATION.md` | 自我評估：依評分項逐項自評、弱點、期末改進的驗證結果 |
| 4 | `TEST_CASES.md` | 測試案例：20 個案例的輸入、預期輸出、實際輸出與結果 |
| 5 | `INSTALL_AND_RUN.md` | 安裝與執行：安裝 → 設定 → 建置 → 執行 → 測試 |
| 6 | `FEEDBACK_RESPONSE.md` | 對作業一至三評語的逐項回應與改進證據 |

建議先讀 1 了解要解決的問題與規劃，再讀 2 了解實作，3 是對 1、2 的自評（含已知弱點），4 是具體測試證據：
第 0 節是期末最終版本的實測（Pass 20／Fail 0，但保留的替代方案明顯變少），A–G 節是作業三版本的紀錄（Pass 17／Fail 3，含失敗原因分析）。

## 2. 與課程 8.6 評分項對照

| 評分項 | 權重 | 對應文件／章節 |
|---|---|---|
| 專案規劃文件 | 15% | `PROJECT_PLAN_FINAL.md` 全篇（13 章＋§10.2 技術選用表） |
| 技術報告 | 8% | `TECHNICAL_REPORT.md` 全篇（16 章） |
| 可執行之 AI Agent 系統 | 12% | 系統本身（`app/`）、一鍵啟動檔（`Start_RiskScope.command`／`Start_RiskScope.bat`）、`TECHNICAL_REPORT.md` 第 10 章部署、`TEST_CASES.md` B 節系統功能案例 |
| 測試與評估 | 5% | `TEST_CASES.md` 全篇；評估材料見 `evaluation_materials/`，作業三實驗方法見 `ai_progress/ASSIGNMENT3/report/EXPERIMENT_REPORT.md` |

各文件引用同一組事實（同一版本、同一份測試結果），不重複貼大段內容，請見各文件末的交叉引用表。

## 3. 快速開始

```bash
git clone https://github.com/Cyy002/RiskScope.git
```

macOS 在 Finder 雙擊 `Start_RiskScope.command`；Windows 雙擊 `Start_RiskScope.bat`。啟動檔會自動檢查並安裝 Podman、Ollama 與模型，建置容器後開啟瀏覽器並以管理者身分登入，終端機視窗會顯示操作教學。詳細步驟與疑難排解見 `INSTALL_AND_RUN.md`。

自動測試：`deploy/riskscope.sh test`（在容器內執行，不需要本機 Python）。

## 4. Repo 結構

| 路徑 | 內容 |
|---|---|
| `app/` | 系統原始碼（API、Agent 流程、計算與驗證工具、網頁介面） |
| `tests/` | 自動測試 |
| `data/` | 合成示範資料 |
| `deploy/` | Podman 部署與操作腳本 |
| `scripts/` | 示範、煙霧測試與評估腳本 |
| `tools/` | 評估題目產生器與評分器 |
| `evaluation_materials/` | 公開的評估材料（盲測集、保留題、真實使用者題、生成題） |
| `documents/` | 期末書面資料（本資料夾） |
| `ai_progress/` | 各次作業的開發與實驗紀錄（作業二、作業三、期末的原始證據） |
