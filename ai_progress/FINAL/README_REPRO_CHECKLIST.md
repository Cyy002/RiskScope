# 期末規範 8.3 可重現性核對表（Claude C 原作，基準 `e89ffd9`＋`final/tests-c`；
# 下方「2026-12-12 更新」為 Claude A 依 deepseek-oc D-6 審查新增，原文保留未改）

逐項核對 8.3 要求的九項內容，在 `README.md`（根目錄）與 `deploy/README_PODMAN.md` 中的位置與缺口。✓ 為已涵蓋，△ 為部分涵蓋，✗ 為缺漏。缺口只列出、本包不修改 README。

> **2026-12-12 更新（期末包 F-A13，`final/submission`）**：下表第 3、4、7、8 列列出的
> 缺口，已分別由 F-A11a（`1608eb4`，INSTALL_AND_RUN.md §7 相依套件表）、F-A12（確認
> 期末系統版本維持 `95a2dea`，與本表無直接關係）、F-A13（本包：README.md §4 補
> `-k "not opportunistic"` 與 `AGENT_DB_PATH` 說明、README.md／INSTALL_AND_RUN.md
> 互相標明「不同輸入情境」）補上，詳見本檔表格內各列後方的「〔2026-12-12 已補〕」
> 註記，以及 `ai_progress/FINAL/D6_RESPONSE.md`。第 4 列提到的 `RS_HOST_NETWORK=1`
> 建議本身已被移除（D-6 R1：該旗標會被 `deploy/riskscope.sh` 直接拒絕），不是「補上」
> 而是「移除錯誤建議」，一併記錄於此。第 7 列的 (c) 項（根目錄 README 未指向作業三
> 離線測試說明）**尚未處理**，維持原狀待下一包決定。

| # | 8.3 項目 | 位置 | 狀態 | 缺口／建議 |
|---|---|---|---|---|
| 1 | **系統需求** | README §1「電腦需求」（記憶體建議 16 GB 以上、可用磁碟約 15 GB、首次執行需網路）；§1「需要 Podman >= 4.4」；§2「需要 Python 3.12 或 3.13」；README_PODMAN 開頭「Needs: Podman >= 4.4 (tested 6.1.4) … qwen3:8b ~5 GB」 | ✓ | 作業系統支援範圍（macOS Apple Silicon、Windows 11 + WSL2、Linux 只驗證到容器部分）散落在各段的「實機驗證」與「Tested status」，建議在需求段集中寫一行 |
| 2 | **安裝** | README §1「最快方式：一鍵啟動」（啟動檔會逐項詢問並自動安裝 Podman、Ollama、模型；也可下載 ZIP）；§2 本機 Python 安裝（venv、pip） | ✓ | 無 |
| 3 | **相依套件** | `requirements.txt`（fastapi 0.128.2、uvicorn 0.48.0、pydantic 2.13.5、httpx 0.28.1）、`requirements-dev.txt`、`requirements-langgraph.txt`（選用，README §2「本地 LangGraph（可選）」）；容器基底 `python:3.12-slim`（Containerfile） | **✓〔2026-12-12 已補〕** | README 只寫 `pip install -r requirements-dev.txt`，沒有列出主要套件與版本，也沒有說明 dev 與一般版的差別。建議加一行摘要 → 已於 `INSTALL_AND_RUN.md` §7「主要相依套件」表補上（F-A11a `1608eb4`） |
| 4 | **環境變數** | README_PODMAN §0「Variables: `OLLAMA_URL`、`OLLAMA_MODEL`、`OLLAMA_REPLY_TIMEOUT_SECONDS`、`RS_ADVICE_VERIFY`」；README §2「可選本機模型 Ollama」的 export 範例；§0 的 `OLLAMA_HOST=0.0.0.0`（Windows／Linux） | **✓〔2026-12-12 已補；原列的 `RS_HOST_NETWORK=1` 已移除，見備註〕** | 部署腳本可用的 `RS_PORT`、`RS_NAME`、`RS_VOLUME`、`RS_IMAGE`，以及測試與本機開發用的 `AGENT_DB_PATH`、`AGENT_CREDENTIALS_PATH`，**README 都沒有寫**（只在 `deploy/riskscope.sh` 程式碼裡）。建議補一張完整的環境變數表：名稱、預設值、用途 → 已於 `INSTALL_AND_RUN.md` §8「環境變數」表補上（F-A5）。另外，原本這一列寫的 `RS_HOST_NETWORK=1` 建議本身是錯的——`deploy/riskscope.sh` 會直接拒絕這個旗標（D-6 R1）——已從 `deploy/README_PODMAN.md`／`.env.example` 移除該建議，不是「補上」而是「撤回錯誤建議」 |
| 5 | **建置** | README §1「最快上手」：`deploy/riskscope.sh build`；README_PODMAN §1 與 §2（Windows：`.\deploy\riskscope.ps1 build`）；一鍵啟動檔第一次執行會自動建置 | ✓ | 無 |
| 6 | **執行** | README §1 一鍵啟動（`Start_RiskScope.command`／`.bat`）、`deploy/riskscope.sh up`（http://127.0.0.1:8100）；README §2 的 uvicorn（:8000）；README_PODMAN §1 指令表（up／creds／down／purge） | ✓ | 無 |
| 7 | **測試** | README §4「可重現自動測試與固定案例」：`python -m pytest -q -k "not opportunistic"`、`python -m scripts.evaluate`；README_PODMAN §1 的 `smoke`、`demo`、`restart-test` | **(a)(b)✓〔2026-12-12 已補〕；(c) 仍待處理** | (a) 已改為 `python -m pytest -q -k "not opportunistic"`，與 INSTALL 對齊（F-A13）。(b) README §4 已加一句 `AGENT_DB_PATH`／`AGENT_CREDENTIALS_PATH` 建議指到 `/tmp` 的說明（F-A13）。(c) 作業三的離線測試寫在 `ai_progress/ASSIGNMENT3/README.md`「如何親自看到作業三的改進」，根目錄 README **仍未**指向該節，留給下一包 |
| 8 | **預期輸出** | README §3「直接操作驗收」（例：8+3＝11A、264W，方案 A 為 blocked）；一鍵啟動檔結尾的操作教學（14A／336W、12A、權限驗證）；README_PODMAN 的「Tested status」 | **✓〔2026-12-12 已補〕** | 兩處的計算範例不同（§3 為 11A／264W，啟動教學為 14A／336W，情境不同但沒有說明），容易混淆。建議註明兩者是不同情境 → README §3 與 `INSTALL_AND_RUN.md` §4 已互相加註「不同輸入情境」（F-A13）。自動測試的預期結果（通過數）仍未寫在根目錄 README（只在 INSTALL §9），留給下一包評估是否需要 |
| 9 | **除錯** | README_PODMAN §4「常見問題 (Troubleshooting)」（podman machine start 卡住、smoke 逾時、/health 失敗、REFUSED、換電腦、Podman Desktop 顯示 No Container Engine）；README §2 本機 Python 路徑定位為「開發／除錯用」 | ✓ | 可補：一鍵啟動檔各步驟（[0/5]–[5/5]）失敗時要查哪裡；容器內 log 指令 `podman logs riskscope-portable` 已在 §4，建議根目錄 README 也連過去 |

## 其他觀察

- 2026-12-03 的老師視角模擬（clone → 一鍵啟動 → 真實模型煙霧測試 → 重啟持久性，全部 PASS）是顧問的回報，**repo 內目前沒有對應的紀錄檔**。建議把當次的指令、輸出摘要與時間存成證據檔，再從 README 連過去。
- `Start_RiskScope.command` 已在 `1b5b83d` 改為可執行（100755）並改成啟動具名虛擬機，`e89ffd9` 包含這次修正。
- 本核對表依據的檔案版本：`README.md`、`deploy/README_PODMAN.md`、`deploy/riskscope.sh`、`Containerfile`、`requirements*.txt`，都是 `e89ffd9` 的版本。
