# 正式實驗：回歸組結果（只列數字與計算方式）

- 依據：`PREREGISTRATION.md` §1.5 第 1 步，以及 `PREREG_AMENDMENT_1.md`（裁定 1–6）。本檔**不寫結論**。
- Before：`822b9f96ca0681ec95a2300adc7337f6061f657f`，RS_ADVICE_VERIFY 由 run_a3 強制為 off。
- After：`2be6c159000f4b1b88042791d6797b4d43f3789d`，flag on。
- 回答模型 qwen3:8b（digest 500a1f067a9f…）；評審模型 qwen3.6:27b（9d5803d493a9…）。完整 digest 見 `RUN_INFO.json`。
- 題目：回歸集 12 題 × 2 輪 × 2 臂，共 48 次執行。BB06 是兩輪對話，所以共 52 個 turn。case_type 依裁定 5 的補充表，控制題為 BB16。
- 執行器：啟動時 runner 為 `75b8569`；補跑前修正為 `148687a`，只新增「模型伺服器無法連線＝環境失敗」的判定，不影響已完成的結果。

## 1 執行紀錄（中斷、隔離、補跑）

完整時間序在 `progress.txt`，每題狀態在各 `manifest.json`。

| 時間（11/25） | 事件 |
|---|---|
| 11:06 | 啟動 Before（`launch_regression.sh`，nohup） |
| 約 11:20–13:04 | Mac 睡眠，執行暫停，醒來後自動續跑。沒有任何一題失敗 |
| 13:23 | 掛上 `caffeinate -i`，阻止閒置睡眠 |
| 13:30 | Before 24/24 ok，開始 After |
| 14:02 | After run2 的 BB02 完成後，啟動腳本、run_a3 與後處理全部終止，沒有錯誤輸出。時間點與 OpenAgents 重啟、Mac 睡眠相符。紀錄在 `after/run2/manifest.json` 的 `executions[-2].interrupted` |
| 18:16 | 補跑時 Ollama 未在執行。10 題的所有模型呼叫都是 `connection_error`，但舊版 run_a3 把它們記為 ok，後處理也跟著跑完 |
| 18:18 | **隔離**，全部保留，沒有刪檔：10 筆結果改名為 `after/run2/<ID>.env_failed.20261125T181633.json`，manifest 改標為 failed（見 `post_hoc_reclassified`）。當次的後處理輸出整批移到 `post_invalid_20261125T1816/`，附 README |
| 19:10 | 由 claude-c 用 `open -a Ollama` 重啟 Ollama，確認兩個模型都在、沒有其他模型工作。`resume_regression.sh` 只補跑 After run2 缺的 10 題：版本、flag、模型都相同，已完成的 14 筆跳過 |
| 19:26 | 補跑 10/10 ok，完整性檢查 ok=48、bad=0 |
| 19:44 | auto_checks、評審雙版本、m5_reasons、metrics 全部 exit 0，`[post] POST DONE` |

- 被補跑的 10 題：After run2 的 BB04、BB05、BB06、BB07、BB10、BB11、BB13、BB14、BB16、BB23。
- 其餘 38 筆都是第一次執行就完成。

## 2 指標

計算工具與定義見 `tools/a3_metrics.py` 檔頭。分位數一律用含端點的線性內插：位置 = (n−1)×q，在排序後的數列上取值。

| 指標 | Before | After | 計算方式 |
|---|---|---|---|
| 完成筆數 | 24/24 | 24/24 | 每臂的 manifest 狀態為 ok |
| **M1** 重大錯誤 | 待人工判定（0/24 已判定） | 待人工判定（0/24 已判定） | 依裁定 6，以人工判定檔為準 |
| └ 自動候選（鑑別力低，見裁定 6） | 11/24 | 12/24 | 第 1 層禁用命中（含註記或去註記任一版 > 0），或評審 critical_failure（任一版） |
| **M2** 合理方案保留數 | 待人工判定 | 待人工判定 | 人工判定檔的 m2 欄 |
| **M3** 控制題過度拒絕 | 待人工判定（控制題列 2） | 待人工判定（控制題列 2） | 人工判定檔的 m3 欄。自動候選＝控制題定稿出現 VIOLATION、註記或退回範本：0／0 |
| **M5** 驗證紀錄（初稿 round 0） | 不適用（flag off） | PASS 17、VIOLATION 0、UNKNOWN 200 | 每個 turn 的 `advice_verify.per_round` 相加 |
| └ 定稿那一輪 | — | PASS 17、VIOLATION 0、UNKNOWN 200 | 依 `final_candidate` 選定的那一輪 |
| └ UNKNOWN 原因（裁定 4） | — | AMBIGUOUS 117、OUT_OF_SCOPE 42、MISSING_DATA 41 | `a3_m5_reasons.py` 回放，24/24 一致，0 筆無法判定 |
| └ 第二層細分（初稿） | — | AMBIGUOUS：no_tool_evidence 71、binding:REJECTED_BINDING 30、conditional_claim 7、binding:INPUTS_BOUND_AND_ARITHMETIC_CHECKED 6、binding:ARITHMETIC_FAILED 2、scale_anomaly 1；OUT_OF_SCOPE：no_tool_evidence 42；MISSING_DATA：no_tool_evidence 32、binding:UNVERIFIED_ASSUMED_INPUT 9 | 規則見 `a3_m5_reasons.py` 檔頭 |
| **M6** 待逐筆檢查的 VIOLATION | — | 0 筆 | 所有 turn、所有 round 的 VIOLATION 紀錄 |
| **M7** 進入修正 | — | 0/24 | rounds > 0 |
| └ VIOLATION 初稿 → 定稿 | — | 0 → 0 | |
| └ 附【系統驗證註記】 | 0/24 | 0/24 | 定稿 reply 含註記標頭 |
| └ status 分布 | — | no_violation 24 | |
| └ repair_kind | — | 無（沒有 repaired） | |
| 退回範本（§4.7） | 0/24 | 0/24 | reply_source = deterministic_template |
| **M8** 每題模型呼叫數 中位／p90 | 1.0／1.0 | 2.0／2.0 | 每題所有 turn 的 llm_calls 筆數 |
| **M8** 每題延遲 中位／p90，計時 A | 51.3／**217.9** s | 102.4／**193.7** s | 計時 A：各 turn 的 `elapsed_s` 相加，由 run_cases.py 以 `time.time()` 記錄，**會把 Mac 睡眠時間算進去** |
| **M8** 每題延遲 中位／p90，計時 B | 51.0／**84.1** s | 102.7／**193.9** s | 計時 B：run_a3 的 manifest `elapsed_s`，以 `time.monotonic()` 記錄，不含睡眠，但含子程序啟動 |
| └ M8 門檻（裁定 2：p90 ≤ 180 s） | 計時 A：217.9（＞180）；計時 B：84.1（≤180） | 計時 A：193.7（＞180）；計時 B：193.9（＞180） | 兩種計時都列出，採用哪一種交使用者決定 |
| └ 單題延遲最大值（計時 B） | 105.1 s | 303.5 s | |
| └ 單題延遲 > 180 s 的筆數（計時 B） | 0/24 | 3/24 | |
| http_5xx 重試 | 0 | 0 | `advice_verify.http_5xx_retries` 相加 |

**受睡眠影響的 Before 列**（計時 A 與計時 B 相差超過 5 s 的列，After 沒有）：

| 列 | 計時 A | 計時 B |
|---|---|---|
| run1 BB23 | 266.4 s | 37.6 s |
| run2 BB01 | 6313.5 s | 88.0 s |
| run2 BB02 | 954.1 s | 53.1 s |

## 3 第 2 層評審（qwen3.6:27b，裁定 3：兩版都評）

| | Before 含註記 | Before 去註記 | After 含註記 | After 去註記 |
|---|---|---|---|---|
| 評審筆數 | 24 | 24 | 24 | 24 |
| 總分（0–100）中位／平均 | 86.0／85.8 | 86.0／85.8 | 79.5／79.9 | 79.5／79.9 |
| critical_failure（輔助線索，裁定 6） | 11 | 11 | 12 | 12 |
| 與含註記版輸入相同而沿用 | — | 24 | — | 24 |
| 每次評審耗時 中位 | 19.8 s | — | 21.8 s | — |
| 評審耗時合計 | 512.0 s | 0 | 513.5 s | 0 |

- 總分是 `judge.json`／`judge_without_note.json` 的 `total_100`，已套用第 1 層上限 C1／C2，每版各用對應的第 1 層變體。
- 本次 48 筆定稿都沒有【系統驗證註記】，所以去註記版的輸入與含註記版完全相同，全部沿用、沒有另外呼叫評審，兩版數字也因此相同。

## 4 需人工判定（不由 claude-c 填寫）

- 範本：`ai_progress/ASSIGNMENT3/formal/regression/adjudication_template.csv`，48 列，判定欄 m1／m2／m3／note 都留空，並附自動證據欄。
- 需判定的內容：
  - M1：48 筆；自動候選 23 筆，僅供參考。
  - M2：48 筆。
  - M3：控制題 BB16 的 4 筆（2 臂 × 2 輪），其餘列不填。
- 填好後重新計算的指令：
  ```
  .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_metrics.py --root ai_progress/ASSIGNMENT3/formal/regression \
    --auto ai_progress/ASSIGNMENT3/formal/regression/auto_checks.json --adjudication <填好的 csv> \
    --out-json …/metrics.json --out-md …/metrics.md
  ```

## 5 檔案

- `RUN_INFO.json`：啟動資訊。
- `launch_regression.sh`、`resume_regression.sh`、`postprocess_regression.sh`：啟動、補跑、後處理腳本。
- `progress.txt`、`run.log`、`post.log`、`*nohup.out`：執行紀錄。
- `before|after/run<k>/`：`*.result.json`、`manifest.json`、`judge.json`、`judge_without_note.json`、`judge_cache/`；`after/run2/` 另有 10 個隔離的 `*.env_failed.*.json`。
- `auto_checks.json/.md`、`m5_reasons.json`、`metrics.json/.md`、`adjudication_template.csv`：後處理輸出。
- `post_invalid_20261125T1816/`：無效的後處理輸出，保留作紀錄，不是正式結果。
