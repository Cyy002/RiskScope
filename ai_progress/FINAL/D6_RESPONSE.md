# 對 D-6 可重現性審查的逐條處理（期末包 F-A13）

- 來源：`deepseek-oc`（`openagents-gateway/deepseek-v4.1-flash`）於主 repo
  `runtime/D6_REPRO_CHECK.md`，模擬老師從 GitHub 下載後照文件操作的靜態核對，
  針對 `final/submission` `1608eb4`，10 條問題（R1–R10）。
- 處理方式：延續本專案一貫作法，**10 條全部逐一重新核對原始檔案（`deploy/riskscope.sh`、
  `Start_RiskScope.command`、`deploy/README_PODMAN.md`、`.env.example` 等）後才修正**，
  不直接採信審查報告。10 條全部核對屬實並已處理，**0 條被拒絕**。

| # | 嚴重度 | 問題 | 本包核對結果 | 處理 |
|---|---|---|---|---|
| R1 | 高 | `deploy/README_PODMAN.md`／`.env.example` 建議 Linux 用 `RS_HOST_NETWORK=1`，但 `deploy/riskscope.sh` 會直接 `die` | **屬實**——核對 `deploy/riskscope.sh:17`：`[ "${RS_HOST_NETWORK:-0}" = 0 ] || die "RS_HOST_NETWORK is not supported..."`，任何非 0 值一律拒絕 | 已修（只改文件，不改腳本行為，依指示）：`README_PODMAN.md` 移除該建議，改寫為說明「為何不支援」；`.env.example` 同步移除並加註原因 |
| R2 | 中 | clone 後目錄是 `RiskScope`，但 README §2 寫 `cd CrossDomainRiskAgent` | **屬實**——`README.md` §1 的 `git clone https://github.com/Cyy002/RiskScope.git` 會產生 `RiskScope/` 目錄（`INSTALL_AND_RUN.md` 自己也正確寫 `cd RiskScope`），README §2 卻寫舊的內部 repo 名稱 | 已修：改為 `cd RiskScope`；順便修正 README §7 檔案結構樹狀圖的根目錄標籤（同一個過時名稱，雖未被 D-6 單獨列出，但是同一個錯誤） |
| R3 | 中 | README 測試指令缺 `-k "not opportunistic"`，與 INSTALL 不一致 | **屬實**——`README.md` §4 原為裸 `python -m pytest -q`；`INSTALL_AND_RUN.md` 已是 `-k "not opportunistic"` | 已修：README §4 加上 `-k "not opportunistic"`，並補一句不加時會多跑 2 個機會性測試＋`AGENT_DB_PATH`／`AGENT_CREDENTIALS_PATH` 建議指到 `/tmp` 的說明（順便補上既有 `README_REPRO_CHECKLIST.md` 項目 7(b) 的舊缺口） |
| R4 | 中 | INSTALL 寫 `OLLAMA_REPLY_TIMEOUT_SECONDS` 未設時容器路徑是 45/180s，但容器部署腳本一律帶入 120s | **屬實**——`deploy/riskscope.sh:17-18`：`TIMEOUT=${OLLAMA_REPLY_TIMEOUT_SECONDS:-120}`，並透過 `-e OLLAMA_REPLY_TIMEOUT_SECONDS="$TIMEOUT"` 傳入容器，結構化與自由格式呼叫在容器內都變成 120s（`app/config.py` 的 45/180s 預設只在這個環境變數完全未設時才生效，容器路徑一律會設） | 已修：`INSTALL_AND_RUN.md` §8 環境變數表分開寫「容器部署：一律 120s」與「本機 Python 路徑：未設才是 45/180s」 |
| R5 | 低 | README §3 範例（11A／264W，種子資料）與 INSTALL §4 範例（手動輸入 11A→14A／336W）情境不同，未說明 | **屬實**——核對兩處輸入確實不同（README 用預設種子 M-02 8A＋輔助 3A；INSTALL 用對話框手動輸入「馬達11A，輔助3A」） | 已修：兩處互相加註「不同輸入情境」一句話 |
| R6 | 低 | `README_REPRO_CHECKLIST.md` 基準過時（`e89ffd9`），且第 3、4、7、8 列的缺口已被後續包補上，未更新 | **屬實** | 已修：檔案開頭加「2026-12-12 更新」說明框，第 3、4、7、8 列逐列標註〔已補〕並寫明對應的補上位置／commit；Claude C 原文保留不改寫，只在旁邊加註 |
| R7 | 低 | INSTALL §9 的 pytest 預期結果寫「`e89ffd9` 為 608 passed…」，但分支 HEAD 已走到 `1608eb4` | **屬實** | 已修：改為「`app/` 凍結於 `2be6c15`、本分支未改 `app/`，故結果應維持相同」，不再用單一舊 commit 當基準標籤 |
| R8 | 低 | README 推薦 `deploy/demo_run.sh` 卻沒帶 README_PODMAN 已有的「曾有封裝錯誤」提醒 | **屬實**——核對 `deploy/README_PODMAN.md:40-41` 確實有「packaging bug... fixed in commit `b5f30a8`... before relying on it」提醒 | 已修：README 該段加一行指向 `b5f30a8` 修正與 `DEMO_EVIDENCE.md` 實測紀錄 |
| R9 | 低 | 文件寫死埠號 8100，未提 `Start_RiskScope.command` 的自動換埠邏輯 | **屬實**——核對 `Start_RiskScope.command:94-96`：8100 被占用時會依序嘗試 8101–8120 | 已修：README §1 加一句「8100 被占用會自動改用 8101–8120」 |
| R10 | 低 | INSTALL 寫「最多等 60 秒」，但首次 `podman machine init` 另需 1–3 分鐘，腳本自己也這樣寫 | **屬實**——核對 `Start_RiskScope.command:44`：`echo "  首次使用：初始化 Podman 虛擬機（約 1–3 分鐘）…"`；60 秒是後面啟動後的健康檢查迴圈（`:50`，`seq 1 30`×`sleep 2`） | 已修：INSTALL §1〔1/5〕拆成「首次初始化約 1–3 分鐘」＋「啟動後迴圈最多再等 60 秒」兩句 |

## 本包範圍外、未處理的項目（D-6「其他觀察」提到但非 R1–R10 編號項目）

D-6 在「步驟順序」一節提到一個未單獨列號的小瑕疵：`INSTALL_AND_RUN.md` §6（手動部署）
沒有在該節重提「macOS 需先 `podman machine start`」，只在 §1/§3 提過，直接跳到 §6 操作
的人可能漏掉。這不是 R1–R10 的編號項目，本包依指示範圍只處理「D-6 找到 10 條」，未對
這個未編號的觀察另外動手；記錄於此，供下一包評估是否要補。

## 修改範圍小結

- 已修改：`README.md`（R2/R3/R5/R8/R9，另修正 R2 同類的 §7 樹狀圖根目錄名）、
  `documents/INSTALL_AND_RUN.md`（R4/R5/R7/R10）、`deploy/README_PODMAN.md`（R1）、
  `.env.example`（R1）、`ai_progress/FINAL/README_REPRO_CHECKLIST.md`（R6）。
- **未修改**：`app/`、`tests/`、`deploy/riskscope.sh`／`.ps1`／`Start_RiskScope.command`
  等腳本本身（R1 明確指示「以文件對齊腳本，不要改腳本行為」；其餘項目本來就只是文件
  敘述落差，不涉及腳本邏輯）。
- 修完後已重跑 `scripts/build_docs_pdf.sh`：`documents/pdf/INSTALL_AND_RUN.pdf` 因
  內容增加由 3 頁變 4 頁，其餘 5 份頁數不變，皆已用 `pypdf` 核對中文無亂碼。
- 全套 `pytest -q -k "not opportunistic"`：**608 passed, 2 deselected, 0 failed**
  （`app/` 未動，數字與既有基準一致）。
- 未 push、未改寫歷史、未讀 `~/Developer`、未跑模型、未執行任何容器。
