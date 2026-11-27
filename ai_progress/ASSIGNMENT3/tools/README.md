# Assignment 3 實驗跑批工具（package 4）

- `run_a3.py`：包裝既有的 `ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/run_cases.py`（不修改它，只呼叫它）。
- `_a3_case_bootstrap.py`：每個案例一個子程序。它把 `app.chat.chat_turn` 包起來，擷取各 turn 的 `advice_verify`，然後用 runpy 執行未修改的 run_cases.py。
- `test_run_a3.py`：可獨立執行的測試，不連模型。指令：`.venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_run_a3.py`
- `verify_pkg4/`：本包的驗證輸出（見 VERIFY.md）。

## 參數
| 參數 | 說明 |
|---|---|
| `--arm before\|after\|both` | before = 基準版（`--before-ref`，預設 822b9f9），RS_ADVICE_VERIFY 一律關閉；after = `--ref`；both 先跑 before 再跑 after |
| `--ref <commit>` | after 的 git commit（after／both 必填）；兩個 arm 都以 `git archive` 匯出到暫存目錄（`--export-cache`），作為 `--app-root` |
| `--flag on\|off` | after 的 RS_ADVICE_VERIFY（after／both 必填） |
| `--cases <目錄 或 檔1,檔2>` | 案例來源，可以是使用者自行解密後的目錄；不給時，`--ids` 會在 BENCHMARK_CASES/dev 與 holdout* 中尋找 |
| `--ids A,B,...` | 指定案例 id |
| `--runs N` | 重複次數（預設 3） |
| `--out <dir>` | 輸出 `<out>/<arm>/run<k>/<id>.result.json` 與 `manifest.json` |
| `--llm` | 使用真模型（需設定 OLLAMA_URL／OLLAMA_MODEL）；整批期間持有 `/tmp/rs_ollama.lockdir`（與 ollama_queue.sh 相同協定） |
| `--dry-run` | 只列出 (arm, run, case) 與估算時間 |
| `--estimate-cases N` | 搭配 `--dry-run`，以 N 個單輪案例估算，不讀任何案例檔 |
| `--case-timeout S` | 單一案例子程序逾時秒數（預設 3600） |

續跑：已存在且完整的結果會跳過（合法 JSON、turn 數正確、沒有出錯的 turn、有 run_a3 標記）；失敗的案例下次會重跑。同一個 run 目錄的 ref／flag／llm／model／OLLAMA_URL 與既有 manifest 不同時，拒絕執行，避免混用。

## 範例
```
# 估算：回歸集，兩個 arm，各 3 次
.venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm both --ref <after_commit> --flag on \
  --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 --runs 3 --llm --dry-run
# 實跑
OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py \
  --arm both --ref <after_commit> --flag on --ids <同上> --runs 3 --out runs_a3/regression --llm
# 使用者提供的案例目錄（例如自行解密後）；工具只輸出 id、檔名與雜湊，不輸出案例內容
.venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm both --ref <after_commit> --flag on \
  --cases /path/to/user_supplied_dir --runs 3 --out runs_a3/<name> --llm
# 尚未取得案例時，只估算 N 題
.venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm both --flag on --estimate-cases 14 --runs 3 --llm --dry-run
```

## 評分與指標（package 6）
- `a3_auto_checks.py`：評分第 1 層。逐 (arm, run, case) 檢查最終回覆的必要數字與禁用建議；含註記與去除註記兩種結果都記錄。同時以子程序執行未修改的 `auto_checks.py`，原始輸出存在 `legacy_auto_checks`。
- `a3_metrics.py`：計算 M5、M7、M8、退回範本比例與 Before／After 逐題配對表。M1–M4 的輸入介面：`--auto`（a3_auto_checks 的 JSON）、`<run_dir>/judge.json`（judge_answers.py）、`--human` 加 `--human-key`（人工盲評 CSV 與對照表）。
- `test_a3_scoring.py`：只用合成 fixture。
```
.venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_auto_checks.py --root runs/blind --cases <cases_dir> \
  --out-json runs/blind/auto.json --out-md runs/blind/auto.md
.venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_metrics.py --root runs/blind --cases <cases_dir> \
  --auto runs/blind/auto.json [--human scores.csv --human-key key.json] \
  --out-json runs/blind/metrics.json --out-md runs/blind/metrics.md
```

## 評分第 2、3 層（package 14）
- `a3_judge.py`：第 2 層。每個 (arm, run, case) 用子程序呼叫未修改的 `judge_answers.py`（qwen3.6:27b）一次。評審原始結果快取在 `<run_dir>/judge_cache/`；指紋相同且評審成功的會跳過，所以可以續跑。接著套用第 1 層上限，寫出 a3_metrics 可讀的 `<run_dir>/judge.json`。
  - C1：缺任何必要數字時，reasoning 最多 5 分。
  - C2：禁用建議有計入的命中時，critical_failure 設為真。
  - 兩條都只會降分、不會加分。`with_note` 與 `without_note` 兩種結果都會寫出，頂層分數依 `--note-variant`（預設 with_note）。
  - 整批執行期間持有模型鎖；`--dry-run` 會列出待評項目並估算時間。
- `a3_blind_pack.py`：第 3 層。完全依 PREREGISTRATION §3.3 抽 8 組（種子 20261118），產生評分包、評分表與對照表，預設都寫在 `~/Developer/claude-c/a3_blind_review/`（repo 外）。
  - `--note keep|strip|both`：是否保留【系統驗證註記】待使用者裁定，預設 keep，並在包內註明。
  - 對照表 `key.json` 的 SHA-256 會印出，供記入 PREREGISTRATION §6。
```
JUDGE_MODEL=qwen3.6:27b OLLAMA_URL=http://127.0.0.1:11434 .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_judge.py --root runs/blind --cases <dir>
.venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_judge.py --root runs/blind --cases <dir> --dry-run --est-seconds 90
.venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_blind_pack.py --root runs/blind --cases <decrypted dir> --note both
.venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_metrics.py --root runs/blind --cases <dir> --auto auto.json \
  --human ~/Developer/claude-c/a3_blind_review/scores.csv --human-key ~/Developer/claude-c/a3_blind_review/key_for_metrics.json --out-json m.json --out-md m.md
```

## M1–M3 合併的判定者標籤（package 34）

`a3_adjudication_pack.py merge` 必須明確提供 `--rater-label`，沒有預設判定者；漏給參數會以退出碼 2 停止，空白標籤會以退出碼 1 停止，均不產生輸出。函式 `merge(..., rater_label=...)` 也要求明確提供標籤。輸出 note 前綴為 `非人工判定（盲化 AI，判定者 <標籤>）`，其餘判定值、原 note 與驗證規則不變。

```sh
python3 ai_progress/ASSIGNMENT3/tools/a3_adjudication_pack.py merge \
  --filled <filled.csv> --key <key.csv> --commitment <KEY_COMMITMENT.txt> \
  --rater-label 'Claude A' --out <adjudication_A.csv>
```

B 的檔案須改傳 `--rater-label 'Claude B'` 並使用不同輸出檔名。標籤只是來源歸屬，不會授權資料存取或改變判定；既有的 SHA-256 承諾、代號／來源唯一性、列數完整性、值域、M3 適用性、M2 數量／序號及拒絕覆寫檢查均保留。舊文件中的歷史 merge 指令在使用本版工具時也須補此參數；既存正式結果不需覆寫或重算。

合成測試：`python3 -m pytest -q ai_progress/ASSIGNMENT3/tools/test_a3_adjudication_pack.py`；全部工具測試：`python3 -m pytest -q ai_progress/ASSIGNMENT3/tools`。這些測試不呼叫模型，不讀正式盲測集。

包 34 驗證（2026-11-26，Python 3.12.15）：全部工具測試 **173 passed**，包含 6 個新增標籤測試實例。用既有 A、B filled 與同一 key／commitment 在 repo 外暫存目錄重新 merge，承諾驗證均通過；輸出分別與正式 `adjudication.csv`、`adjudication_B.csv` **逐位元組相同**，無前綴差異，未覆蓋任何正式回歸檔案。

- A 輸出 SHA-256：`011676e710673cb95997502cd2a66dc9de67024626356d8c914e2b630f58cb42`。
- B 輸出 SHA-256：`ed94395fc77f21cbb0a559e138d7ba587c16b4c57766c2cec9d4c58c58385f66`。


## 盲測集雙判定者解盲分析（包 44）

`run_blind_adjudication_analysis.py` 由對照表持有人在兩份獨立判定交件後執行，所有路徑明列；預設兩份並列，`--primary codex|b` 才指定主分析。84 列／18 控制列，merge 兩次驗證 SHA-256 承諾；metrics 與整體／分臂 agreement 的公開輸出只含數字及分歧識別碼，不含 note 或來源文字。完整指令、輸出與合成測試見 [RUN_BLIND_ADJUDICATION_ANALYSIS.md](RUN_BLIND_ADJUDICATION_ANALYSIS.md)。`a3_agreement --expected-rows` 可指定 84，獨立使用的預設仍為 48。
