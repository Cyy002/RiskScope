# 附錄 C：可重現性

本附錄列出重現作業三正式回歸結果所需的版本、環境與指令。指令只取自各工具的 `--help` 或 README，沒有另外新增參數。

除非特別註明，所有工具都位於 `a3/runner` 分支的 `ai_progress/ASSIGNMENT3/tools/`；路徑均相對於 repo 根目錄；指令中的 `.venv/bin/python` 是 repo 的虛擬環境。

## C.1 版本清單與角色

| commit／tag | 分支 | 角色 |
|---|---|---|
| `822b9f9`（`822b9f96ca0681ec95a2300adc7337f6061f657f`，tag `assignment2-submitted`） | main | **基準**：Before 臂。由 run_a3 強制 `RS_ADVICE_VERIFY` 關閉 |
| `2be6c15`（`2be6c159000f4b1b88042791d6797b4d43f3789d`；本機 tag `a3-freeze-2be6c15`，未推送） | a3/advice-verify | **凍結程式**：After 臂（裁定 1）。凍結後不再修改 `app/` |
| `e4f2c9a` | a3/advice-verify | 凍結對應的文件 commit（包 12 真模型驗證文件與原始輸出），不含 `app/` 變更 |
| `8ecf342` | a3/runner | **正式回歸資料**：12 題 × 2 輪 × 2 臂的原始輸出、manifest、評審雙版本、M5 回放、metrics、`FORMAL_REGRESSION_RESULTS.md` |
| `e336f6d` | a3/runner | **盲化判定包**：48 列，代號重新產生。**舊代號 `aff716b` 已全數作廢**：首版對照因 Git 的空白檢查把對照列入了工具輸出而外露，屬盲化效度缺口，非單純版本更新；以秘密亂數重新產生新碼，新碼與舊碼代號不重疊 |
| `f7dbd62` | a3/adjudication | **判定者 A 的盲化判定**（`formal/regression_filled/adjudication_blind_filled.csv`） |
| `36b63c9` | a3/runner | **解盲合併（A 版）**：SHA-256 承諾驗證後合併，用 `a3_metrics --adjudication` 重算 M1–M3（主分析） |
| `02bdddf` | a3/runner | **M1 診斷**（`formal/regression/DIAGNOSIS_M1.md`）：只做離線重放，不呼叫模型 |
| `91e1736` | a3/runner | **評分者一致性工具**（`a3_agreement.py`），只用合成資料測試 |
| `863408c` | a3/runner | **報告圖表**（`report_figures/`）：PNG、CSV、`make_figures.py`、README |
| `eb4eafb` | a3/adjudication-b | **判定者 B 的盲化判定**（`formal/regression_filled/adjudication_blind_filled_b.csv`），對回歸集 48 列獨立判定，未讀 A 的判定或解盲檔 |
| `d39c7de` | a3/runner | 裁定 9（M4 strip）與裁定 10（盲測集保管／執行／判定角色）追加進 `PREREG_AMENDMENT_1.md` |
| `661ecce` | a3/runner | **第二判定者與一致性（§7，裁定 10）**：`agreement_AB.md`／`agreement_AB_by_arm.md`／`metrics_B.json`，B 版為敏感度分析，主分析仍為 A |

分支用途：

| 分支 | 用途 |
|---|---|
| `a3/advice-verify` | 被評估的系統：`app/` 的建議驗證與修正管線；凍結於 `2be6c15` |
| `a3/runner` | 實驗工具與正式資料：執行器、評分各層、預先登記與修正（`PREREGISTRATION.md`、`PREREG_AMENDMENT_1.md`）、正式回歸結果、判定包與對照表、診斷、圖表 |
| `a3/report-results` | 本報告總稿與附錄 |
| `a3/adjudication` | 盲化判定者 A 的判定檔；判定者 A 只讀判定包，不讀對照表 |
| `a3/adjudication-b` | 盲化判定者 B（回歸集）的判定檔；B 獨立使用盲化包，不讀 A 的判定、解盲檔或相關歷史（本報告未讀此分支其他內容，只引用 `661ecce` 的一致性產物） |

## C.2 環境

| 項目 | 值 |
|---|---|
| 作業系統 | macOS（單一本機，所有執行都在同一台 Mac） |
| 模型服務 | Ollama 0.40.17（撰寫本附錄時查得本機版本；正式執行當時的 Ollama 版本未記錄於 `RUN_INFO.json` 或任何 `manifest.json`），端點 `http://127.0.0.1:11434` |
| 回答模型 | `qwen3:8b`，digest `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41` |
| 評審模型 | `qwen3.6:27b`，digest `9d5803d493a991af27b9441c098aa56f2ed7bbd260877f075ec09b575c049bc3` |
| 旗標 | `RS_ADVICE_VERIFY`：Before 一律 off（run_a3 強制）；After 為 on（`--flag on`） |
| Python | 3.12.15（repo `.venv`；與正式回歸的 `RUN_INFO.json` 和各 `manifest.json` 一致） |
| 圖表環境 | 另建的 venv：Python 3.9.6、matplotlib 3.9.4、Agg 後端、`PingFang HK` 字型（見 `report_figures/README.md`） |
| 序列化 | 模型呼叫一律經過 `/tmp/rs_ollama.lockdir` 模型鎖，同一時間只跑一個工作 |

模型 digest 與啟動資訊記錄在 `a3/runner` 的 `formal/regression/RUN_INFO.json`。

**pytest 規模（包 30 實測，2026-11-26）**：
- 凍結程式：把 `2be6c15` 用 `git archive` 匯出到暫存目錄 `/tmp/a3_repro_2be6c15`，在該目錄執行下列指令，結果為 **608 passed, 2 deselected, 0 failed**（12 warnings），與 `FREEZE_CHECKLIST.md` 在文件 commit `e4f2c9a`當時版本第 1 節記錄的數字相同（`2be6c15` 當下的 `FREEZE_CHECKLIST.md` 仍寫 599，是包 11 的數字，此後未再更新該檔案本身的測試計數）：

  ```
  AGENT_DB_PATH=/tmp/a3_repro_db.sqlite3 AGENT_CREDENTIALS_PATH=/tmp/a3_repro_cred.json \
    .venv/bin/python -m pytest -q -k "not opportunistic" -p no:cacheprovider
  ```
- 實驗工具：在 `a3/runner`（`863408c`）執行 `.venv/bin/python -m pytest -q ai_progress/ASSIGNMENT3/tools -k "not opportunistic"`，結果為 **167 passed**。
- 這兩組測試都不呼叫模型。

## C.3 重跑步驟

1. **正式回歸執行**：依 PREREGISTRATION §1.5 第 1 步，並照 `formal/regression/launch_regression.sh` 的實際指令執行：

   ```
   OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py \
     --arm before --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 --runs 2 \
     --out ai_progress/ASSIGNMENT3/formal/regression --llm
   OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py \
     --arm after --ref 2be6c15 --flag on --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 --runs 2 \
     --out ai_progress/ASSIGNMENT3/formal/regression --llm
   ```

   run_a3 可以續跑：已完成且有效的結果會跳過。自 `148687a` 起，模型伺服器連不上時不會啟動；任何一題出現 `connection_error` 就記為環境失敗，下次續跑時重跑。

2. **第 1 層自動檢查**：
   ```
   .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_auto_checks.py --root ai_progress/ASSIGNMENT3/formal/regression \
     --out-json ai_progress/ASSIGNMENT3/formal/regression/auto_checks.json --out-md ai_progress/ASSIGNMENT3/formal/regression/auto_checks.md
   ```

3. **第 2 層評審，兩版都評（裁定 3）**：
   ```
   JUDGE_MODEL=qwen3.6:27b OLLAMA_URL=http://127.0.0.1:11434 .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_judge.py \
     --root ai_progress/ASSIGNMENT3/formal/regression --judge-input both
   ```

4. **M5 回放（裁定 4）**：不呼叫模型。以 manifest 中的 ref 匯出程式，回放已記錄的模型回應：
   ```
   .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_m5_reasons.py --root ai_progress/ASSIGNMENT3/formal/regression
   ```

5. **盲化判定包（裁定 8）**：`a3_adjudication_pack.py build`，參數依 `--help`：
   ```
   .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_adjudication_pack.py build --root ai_progress/ASSIGNMENT3/formal/regression \
     --cases <回歸集 12 個案例檔，逗號分隔> --pack-dir ai_progress/ASSIGNMENT3/formal/regression/blind_adjudication \
     --key-dir ai_progress/ASSIGNMENT3/formal/regression_adjudication_key --expected-rows 48 --expected-controls 4
   ```
   - 實際的 build 只傳入 `BENCHMARK_CASES/dev/` 中 BB01、BB02、BB04、BB05、BB06、BB07、BB10、BB11、BB13、BB14、BB16、BB23 這 12 個檔案，見對照表 README。
   - 打亂順序用的是不保存種子的秘密亂數（`secrets.SystemRandom`），**因此重跑 build 不會得到相同的代號與順序**。可重現的是後續的合併與計算：以已 commit 的 `key.csv` 與 `KEY_COMMITMENT.txt` 為準。

6. **解盲合併，含 SHA-256 承諾驗證**：照 `formal/regression_adjudication_key/README.md` 的指令。雜湊不符時工具會停止：
   ```
   python ai_progress/ASSIGNMENT3/tools/a3_adjudication_pack.py merge \
     --filled <filled.csv> \
     --key ai_progress/ASSIGNMENT3/formal/regression_adjudication_key/key.csv \
     --commitment ai_progress/ASSIGNMENT3/formal/regression/blind_adjudication/KEY_COMMITMENT.txt \
     --out ai_progress/ASSIGNMENT3/formal/regression/adjudication.csv
   ```
   `<filled.csv>` 為判定者 A 的檔案，可用 `git show f7dbd62:ai_progress/ASSIGNMENT3/formal/regression_filled/adjudication_blind_filled.csv` 取出。

7. **指標重算（A 版主分析）**：M1–M3 用盲化判定；M8 依裁定 7 採計時 B。**指令照抄 `FORMAL_REGRESSION_RESULTS.md` §4，`--cases` 必須明列 12 個回歸題檔案（避免預設目錄搜尋，否則不保證得到同一份 `metrics.json`）**：
   ```
   python ai_progress/ASSIGNMENT3/tools/a3_metrics.py \
     --root ai_progress/ASSIGNMENT3/formal/regression \
     --cases ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB01.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB02.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB04.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB05.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB06.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB07.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB10.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB11.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB13.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB14.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB16.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB23.json \
     --auto ai_progress/ASSIGNMENT3/formal/regression/auto_checks.json \
     --adjudication ai_progress/ASSIGNMENT3/formal/regression/adjudication.csv \
     --adjudication-label '非人工判定（盲化 AI 判定，裁定 8；Claude A）' \
     --out-json ai_progress/ASSIGNMENT3/formal/regression/metrics.json \
     --out-md ai_progress/ASSIGNMENT3/formal/regression/metrics.md
   ```

8. **評分者一致性與 B 版敏感度分析（裁定 10，§C.1／§C.4 已有 B 的來源與結果）**：以下為包 33 實際使用的指令（`a3/runner` `d39c7de`；一致性工具來自 `91e1736`）：
   ```sh
   ROOT=ai_progress/ASSIGNMENT3/formal/regression
   TOOLS=ai_progress/ASSIGNMENT3/tools
   KEY=ai_progress/ASSIGNMENT3/formal/regression_adjudication_key/key.csv
   python3 "$TOOLS/a3_agreement.py" \
     --a "$ROOT/blind_adjudication_filled_A.csv" --b "$ROOT/blind_adjudication_filled_B.csv" \
     --out-json "$ROOT/agreement_AB.json" --out-md "$ROOT/agreement_AB.md"
   python3 "$TOOLS/a3_agreement.py" \
     --a "$ROOT/blind_adjudication_filled_A.csv" --b "$ROOT/blind_adjudication_filled_B.csv" \
     --key "$KEY" --out-json "$ROOT/agreement_AB_by_arm.json" --out-md "$ROOT/agreement_AB_by_arm.md"
   python3 "$TOOLS/a3_adjudication_pack.py" merge \
     --filled "$ROOT/blind_adjudication_filled_B.csv" --key "$KEY" \
     --commitment "$ROOT/blind_adjudication/KEY_COMMITMENT.txt" --out "$ROOT/adjudication_B.csv"
   python3 "$TOOLS/a3_metrics.py" --root "$ROOT" --cases "$CASE_FILES" \
     --auto "$ROOT/auto_checks.json" --m5 "$ROOT/m5_reasons.json" \
     --adjudication "$ROOT/adjudication_B.csv" \
     --adjudication-label '非人工判定（盲化 AI 判定，裁定 8、10；Claude B；敏感度分析，主分析仍為 A）' \
     --out-json "$ROOT/metrics_B.json"
   ```
   `$CASE_FILES` 與第 7 步 `--cases` 相同的 12 個檔案清單；merge 拒絕覆寫既有結果，重跑須用新檔名，不得刪除正式檔案後重跑；未輸出工具預設的 `metrics_B.md`（其固定文字「目前僅一位判定者」已與事實不符）。

9. **報告圖表**：照 `report_figures/README.md`：
   ```
   python3 -m venv /tmp/a3-report-figures
   /tmp/a3-report-figures/bin/python -m pip install matplotlib==3.9.4
   /tmp/a3-report-figures/bin/python ai_progress/ASSIGNMENT3/report_figures/make_figures.py
   ```
   預設 `--source-ref 02bdddfe2aef40072ae7d4015f135df16c99386f`，從固定的 Git 快照讀取統計值。`--output-dir` 可另外輸出一份；`--english` 會改用英文標籤。

## C.4 不可重現因素

1. **本機 LLM 的隨機性**：
   - 回答模型 qwen3:8b 以非零溫度取樣，在同一台機器上重跑，回覆與驗證結果也可能不同。開發期的 V4 偵測率波動就屬於這類取樣變異（附錄 B，包 9）。
   - 能重現的是「用已記錄的模型回應重算」這一段：M5 回放、第 1 層檢查、合併與指標計算都是確定性的。
   - 重新生成回答則只能在統計上比較。
   - 評審模型 qwen3.6:27b 以 `temperature 0` 呼叫，但不保證跨版本或跨硬體逐字相同。
2. **計時 A 受 Mac 睡眠影響（裁定 7）**：
   - 正式回歸執行期間 Mac 曾經睡眠（約 11:20–13:04）。`run_cases.py` 用 `time.time()` 記錄的計時 A 把睡眠時間算進了 Before 三列（run1 BB23、run2 BB01、run2 BB02；見附錄 A）。
   - M8 因此採用計時 B（`time.monotonic()`，不含睡眠）。計時 B 仍包含子程序啟動的開銷，數值也會受機器負載與模型快取狀態影響。
3. **After run2 的 10 筆中斷、隔離與補跑**：
   - 14:02 時，啟動腳本、run_a3 與後處理被一併終止，與 OpenAgents 重啟、Mac 睡眠的時間相符。
   - 18:16 的第一次補跑發生在 Ollama 未執行時，10 筆結果全是 `connection_error` 的範本回覆。這些已改名為 `after/run2/<ID>.env_failed.*.json` 隔離，當次的後處理輸出也移到 `post_invalid_20261125T1816/`。
   - 19:10 重新啟動 Ollama 後，以同一版本、同一設定只補跑這 10 筆（BB04、BB05、BB06、BB07、BB10、BB11、BB13、BB14、BB16、BB23）。
   - 完整時間序在 `formal/regression/progress.txt` 與 `after/run2/manifest.json`（`interrupted`、`post_hoc_reclassified`），以及 `FORMAL_REGRESSION_RESULTS.md` §1。
   - 這 10 筆與其餘 38 筆的執行時間點不同，模型快取與機器狀態也可能不同。
4. **盲化判定代號不可重現**：見 C.3 第 5 步。判定結果以已 commit 的判定檔與對照表為準。

## C.5 盲測集

**保管方式已依裁定 11（2026-11-26）變更，與原預登記不同：** 原 `PREREGISTRATION.md` §5.1／§5.2 規劃為使用者本人審查、加密並刪除明文，正式執行時再由 Claude C 解密。裁定 11 因程式已凍結（`2be6c15`）、盲測集已不可能影響凍結程式，改為：

- **不加密、不刪除任何檔案**；明文全程只留在保管者（Claude C）的 repo 外私人目錄，未進 git。
- 前置改為 Claude C 結構自查＋`secrets` 隨機抽查 3 題，並以**執行前已 commit** 的 SHA-256 雜湊清單（`a3/runner` `a6ff2f5` 的 `BLIND_SET_MANIFEST.json`，整組雜湊 `c4bd63ab…`）做事前完整性承諾。
- 執行前、執行後各對照同一份清單核對一次雜湊，兩次皆為 **14/14 一致**（記錄於 `a3/runner` 的 `BLIND_PRECHECK.md`）。
- git 歷史中與盲測集相關的內容，一律只有彙總統計、雜湊與狀態說明（例如 `BLIND_AGGREGATE_NO_ADJ.md`／`.json`、`ADJ_PACK_STATUS.md`、`M4_RESULTS.md`、`adjudication_summary/`），**不含題目、文件、rubric 或回覆原文**。
- **效度威脅（裁定 11 要求明列）**：審查與抽查由題目作者 Claude C 自行完成，不是使用者本人；雜湊一致僅證明檔案內容與執行前承諾相符，不等於獨立審查。

盲測集已於 2026-11-27 正式執行（14 題×3 輪×2 臂，84 次執行）並完成 M1–M4 判定／解盲；最終結果見 `REPORT_DRAFT.md` §4.3，本附錄不重貼數字，只記錄保管與重現方式。本附錄本身不列出盲測集的路徑或題目內容。
