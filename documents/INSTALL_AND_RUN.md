# RiskScope 安裝與執行說明（草稿；期末規範 8.3）

> 草稿，由 Claude C 整理。內容依 `README.md`、`deploy/README_PODMAN.md`，以及 2026-12-03 老師視角模擬的步驟順序（顧問回報全部 PASS；**該次模擬的原始紀錄目前不在 repo 內**）。版本基準為 `e89ffd9`。

## 1. 系統需求
- 作業系統：macOS（Apple Silicon 已實機驗證）、Windows 11（Podman Desktop＋WSL2，已實機驗證）、Linux（GitHub Actions 只驗證到容器與確定性部分）。
- 記憶體建議 16 GB 以上；可用磁碟約 15 GB（模型約 5 GB，另有 Podman 虛擬機與映像）；首次執行需要網路。
- Podman 4.4 以上；本機 Ollama，模型 `qwen3:8b`。沒有安裝也可以，一鍵啟動檔會詢問並代為安裝。

## 2. 取得程式
```bash
git clone https://github.com/Cyy002/RiskScope.git
cd RiskScope
```
沒有 Git 時，可以在 GitHub 按 Code → Download ZIP，解壓縮後使用。從瀏覽器下載的 ZIP 解壓後，macOS 會把檔案標成「從網路下載」而擋下雙擊（2026-12-26 實測確認；用 `git clone` 取得則不會被擋）。這時任選一種（兩種都已實測可用）：① 在終端機輸入 `bash ` 再把 `Start_RiskScope.command` 拖進去按 Enter；② 在終端機輸入 `xattr -dr com.apple.quarantine ` 再把解壓出來的資料夾拖進去按 Enter，之後就能直接雙擊。

## 3. 一鍵啟動（建議路徑；12/03 老師視角模擬走的就是這條路）
1. macOS：雙擊 `Start_RiskScope.command`（Linux：`bash Start_RiskScope.command`）；Windows：雙擊 `Start_RiskScope.bat`。
2. 啟動檔會依序執行：
   - [0/5] 檢查記憶體與磁碟；
   - [1/5] 檢查 Podman，需要時初始化並啟動預設虛擬機（**首次**初始化虛擬機本身約需
     1–3 分鐘；啟動後的健康檢查迴圈最多再等 60 秒）；
   - [2/5] 檢查 Ollama 與 `qwen3:8b`，並預先載入模型；
   - [3/5] 第一次執行時建置並啟動容器；
   - [4/5] 健康檢查；
   - [5/5] 顯示三種角色的登入 Token，並開啟瀏覽器 `http://127.0.0.1:8100`（以 manager 身分自動登入）。
3. **預期輸出**：每一步都顯示 ✓；終端機最後顯示操作教學。

## 4. 煙霧測試（真實模型）
- 這是手動輸入的情境，與根目錄 `README.md` §3 第 1 點用的預設種子資料（8A＋3A→11A／264W）是不同輸入，算出的數字自然不同，兩者都對。
- 在「對話式 Agent」輸入：`電源24V，名目額定10A，實際可用8A，馬達11A，輔助3A，電流夠嗎？`
- **預期**：
  - 總電流 14A、總功率 336W；
  - 超出名目額定 40%、超出實際可用 75%；
  - 方案 A 為 blocked；
  - 回覆標示「本機 LLM 轉述」。
- 也可以用指令：`deploy/riskscope.sh smoke`。若實際沒有用到 LLM，這個指令會以非零代碼結束。

## 5. 重啟後資料保留
- 執行 `deploy/riskscope.sh restart-test`：先建立一筆分析，重啟容器後比對資料與憑證，再重跑 smoke。
- 手動方式：`podman restart riskscope-portable`，重新整理瀏覽器，原有對話與 Token 都還在（資料存在 volume `riskscope_portable_data`）。

## 6. 手動建置與執行（不用一鍵啟動檔時）
```bash
deploy/riskscope.sh build
deploy/riskscope.sh up        # http://127.0.0.1:8100
deploy/riskscope.sh creds     # 顯示登入 Token
deploy/riskscope.sh down      # 停止並移除容器（保留資料）
```
Windows 用 `.\deploy\riskscope.ps1 build|up|creds|down`。

## 7. 主要相依套件

以 `requirements.txt`／`requirements-dev.txt`／`requirements-langgraph.txt`
（本分支版本）為準，本表只列版本與用途，不重複套件清單本身——實際安裝仍以
`pip install -r requirements-dev.txt` 等指令為準，本節未更動任何 requirements 檔。

| 套件 | 版本 | 所屬檔案 | 用途 |
|---|---|---|---|
| `fastapi` | 0.128.2 | `requirements.txt` | REST API 框架，`app/api.py` 的路由與應用物件 |
| `uvicorn` | 0.48.0 | `requirements.txt` | ASGI 伺服器，實際執行 FastAPI 應用（容器 `CMD` 與本機 `uvicorn app.api:app` 皆用它） |
| `pydantic` | 2.13.5 | `requirements.txt` | 請求／回應的資料驗證與型別檢查 |
| `httpx` | 0.28.1 | `requirements.txt` | HTTP client；`app/llm_client.py:call_ollama()` 用它呼叫本機 Ollama `/api/generate` |
| `pytest` | 9.0.2 | `requirements-dev.txt`（另含 `-r requirements.txt`） | 測試框架；執行 `tests/` 下全部測試，僅開發／測試環境需要 |
| `langgraph` | 1.0.0 | `requirements-langgraph.txt`（可選） | 多節點工作流程引擎；`app/analyzer.py` 會嘗試匯入，找不到就自動改用內建的 `sequential_fallback`，不裝也能正常運作 |

## 8. 環境變數

| 名稱 | 預設 | 用途 |
|---|---|---|
| `OLLAMA_URL` | `http://host.containers.internal:11434`（容器內） | 本機模型位址，只接受本機位址 |
| `OLLAMA_MODEL` | `qwen3:8b` | 模型名稱 |
| `OLLAMA_REPLY_TIMEOUT_SECONDS` | **容器部署**（`deploy/riskscope.sh up`／`.ps1`）：一律帶入 **120s**（`TIMEOUT=${OLLAMA_REPLY_TIMEOUT_SECONDS:-120}`，兩種呼叫都變 120s）。**本機 Python 路徑**：未設時才是結構化呼叫 45s／自由格式回覆 180s（見 `app/config.py`） | 模型回覆逾時秒數；一設定即覆蓋兩者 |
| `RS_ADVICE_VERIFY`、`RS_UNIT_REFERENCE`、`RS_SINGLE_VERDICT`、`RS_VERDICT_CHECK`、`RS_VERDICT_VOTE`、`RS_ARITH_CHECK` | 開啟（`1`） | 作業三的建議驗證與期末的最終結論核對（說明見 `documents/FEEDBACK_RESPONSE.md` 第 2 節）；設為 `0` 關閉 |
| `RS_ADVICE_NOTE` | 關閉（`0`） | 是否把未解決的驗證違規以【系統驗證註記】附在回答前；實測約 14 則只有 1 則正確，所以預設關閉 |
| （以上旗標） | | 只在建立容器時傳入。一鍵啟動檔偵測到程式更新會自動重建；手動改旗標時先 `podman rm -f riskscope-portable` 再 `deploy/riskscope.sh up` |
| `RS_PORT`／`RS_NAME`／`RS_VOLUME`／`RS_IMAGE` | 8100／riskscope-portable／riskscope_portable_data／localhost/riskscope-portable:1.0 | 部署腳本的埠號、容器名稱、volume 與映像標籤 |
| `OLLAMA_HOST` | — | Ollama 端的設定。Windows 與 Linux 要設成 `0.0.0.0`，容器才連得到 |
| `AGENT_DB_PATH`／`AGENT_CREDENTIALS_PATH` | `runtime/` 底下 | 本機執行或測試用的資料庫與憑證路徑；跑測試時建議指到 `/tmp` |

## 9. 自動測試（不需要模型）
**最簡單：在容器裡跑（不需要在本機安裝 Python）**，Podman 已就緒即可（例如跑過一鍵啟動檔之後）：
```bash
deploy/riskscope.sh test
```
它會用一個用完即刪的 `python:3.12-slim` 容器安裝測試套件並執行全部測試，不會改動 repo 裡的檔案，也不影響 RiskScope 容器與資料。

**或在本機跑**：需要 **Python 3.10 以上**（`python3 --version` 確認；macOS 內建的 `/usr/bin/python3` 是 3.9，太舊，請用 Homebrew 或 python.org 安裝的 Python）：
```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements-dev.txt
AGENT_DB_PATH=/tmp/rs_test.sqlite3 AGENT_CREDENTIALS_PATH=/tmp/rs_test.json \
  python -m pytest -q -k "not opportunistic"
```
**預期**：741 passed、2 deselected（期末版本 `final/submission-v4`（= GitHub `main`），2026-12-26 於全新 clone 實測；作業三版本為 608 passed）。

## 10. 除錯
- 常見問題見 `deploy/README_PODMAN.md` §4：podman machine 啟動失敗、smoke 逾時、/health 失敗、REFUSED 訊息、Podman Desktop 顯示 No Container Engine。
- 容器 log：`podman logs riskscope-portable`。
- 回覆顯示「固定模板」：表示容器連不到 Ollama。請確認 Ollama 已啟動、模型已下載；Windows 與 Linux 還要確認 `OLLAMA_HOST=0.0.0.0`。
