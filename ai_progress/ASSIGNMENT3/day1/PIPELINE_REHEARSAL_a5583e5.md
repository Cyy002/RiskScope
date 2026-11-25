# 正式實驗管線彩排（a5583e5，只用回歸集）— 包 19，Claude C

**狀態：全部步驟完成。** 真實 judge 呼叫原本待補（當時 Claude A 的 v2 批次持有 Ollama 鎖），已在包 20（2026-11-25 01:19–01:21）單獨補跑，4/4 成功。

- 只用回歸集的 BB01（單輪）和 BB06（兩輪），各 1 次，Before 與 After 兩個條件。沒有使用盲測集與 v3 隱藏集。
- 原始輸出：`day1/rehearsal_a5583e5_raw/`。

## 1 流程與指令（照 PREREGISTRATION §1.5）

| 步驟 | 指令（摘要） | 輸出 | 狀態 |
|---|---|---|---|
| 0 | `ps` 檢查、`/tmp/rs_ollama.lockdir`、`/api/ps` | 無其他 Ollama 工作 | ✓ |
| 1 | `run_a3.py --arm both --ref a5583e5 --flag on --ids BB01,BB06 --runs 1 --llm`（qwen3:8b） | `before/run1/`、`after/run1/`，各含 2 個 result.json 和 manifest.json | ✓ 4/4 ok，0 失敗，23:13–23:22 |
| 2 | `a3_auto_checks.py --root … --out-json/--out-md` | `auto_checks.json/.md`（含既有 auto_checks.py 的輸出） | ✓ 4 列 |
| 3 | `a3_judge.py --root …`（qwen3.6:27b） | `<arm>/run1/judge.json`、`judge_cache/` | ✓ 包 20 補跑：評審 4、快取 0、失敗 0；每次 25.5–32.5 s |
| 4 | `a3_metrics.py --root … --auto … --adjudication-template …` | `metrics.json/.md`、`adjudication_template.csv` | ✓（包 20 補跑 judge 後重新產生，judge 欄位已填） |

- Before 用 tag `assignment2-submitted` = 822b9f9，flag 由 run_a3 強制為 off。After 用 a5583e5，flag on。兩者都由 run_a3 用 `git archive` 匯出到暫存目錄。「flag 關／開」就是依正式流程的 Before／After 兩臂。
- **模型鎖運作正常。** A 的 recall_smoke 在 23:17:56 啟動後等待，到我釋放鎖之後（23:22:57）才開始，兩邊沒有重疊。

## 2 每步輸出檢查

- **run_a3 manifest**：
  - 記錄了完整 ref、model、OLLAMA_URL、flag、每題 SHA-256、run_cases.py SHA、起訖時間，以及每題的 status／elapsed_s。
  - 每個 turn 都有 `elapsed_s` 與 `llm_calls[].elapsed_s`。
  - 耗時紀錄完整。
- **auto_checks**：
  - 4 列的必要數字都是 1/1，禁用命中都是 0。
  - 這次的真實輸出沒有出現【系統驗證註記】：After 兩題都是 no_violation，UNKNOWN 合計 26。

## 3 【系統驗證註記】與 repair_kind 的串接（離線驗證）

真實輸出沒有註記，所以另外做了一個 repo 外的合成副本：
- 從 a5583e5 公開 v1 的原始輸出取一段真實註記（格式是附在回覆開頭），加到 After BB01 的回覆前面，再依序跑 auto_checks → judge_batch（用假評審函式）→ metrics。

| 檢查 | 結果 |
|---|---|
| a3_auto_checks 偵測到註記 | ✓ has_note=True，with_note／without_note 兩種結果都產生 |
| strip_note 能處理 a5583e5 的真實註記格式 | ✓ 7/7 筆（v1＋v2 原始輸出中全部帶註記的）都能乾淨移除 |
| judge 拿到含註記的回覆 | ✓ judge_answers.py 讀的是使用者可見的 reply，含註記 |
| metrics M7 的註記與 status 計數 | ✓ 附註記 1/2，status {downgraded 1, no_violation 1} |
| repair_kind → M7 | ✓ a5583e5 的 `_advice_verify_diag_fields` 會把 repair_kind 寫進 turns[].advice_verify，a3_metrics 讀成 `M7.repair_kind_counts`。這次真實執行沒有 repaired，所以是空的；有值的路徑由單元測試覆蓋（包 18 的 test_a3_metrics_m7_reports_repair_kind） |

## 4 M1–M8 是否算得出數字（不解讀好壞）

| 指標 | 彩排前 | 彩排後（本包修正） | 本次數值（Before／After） |
|---|---|---|---|
| M1 重大錯誤 | ✗ 欄位永遠是「—」，沒有任何輸入能填 | ✓ 人工判定 CSV（`--adjudication`）填入判定值；另列自動候選（第 1 層禁用命中兩種變體＋第 2 層 critical_failure） | 已判定 0/2、0/2；自動候選 2／2（全部來自評審的 critical_failure，見 §5 第 8 點） |
| M2 有用建議保留 | ✗ 同上 | ✓ 由人工判定 CSV 的 m2 填入。沒有自動來源：rubric 的 reasonable_options 是敘述句，無法用字串比對 | 已判定 0/2、0/2 |
| M3 過度拒絕 | ✗ 同上 | ✓ 人工判定，加上控制題的自動候選（定稿有 VIOLATION、附註記或退回範本） | 回歸集 rubric 沒有 case_type，所以控制題列為 0（盲測集有 case_type） |
| M4 具體性 | ✓ 人工盲評（a3_blind_pack 加上 `--human`） | 不變 | 回歸集不做盲評 |
| M5 驗證覆蓋 | ✓ | 不變 | —／PASS 0、VIOLATION 0、UNKNOWN 26。UNKNOWN 的細分仍然無法取得，因為 app 的 meta 沒有記錄 reason_code；依規則不改 app |
| M6 驗證器誤判 | ✗ 沒有供逐筆檢查的清單 | ✓ 列出 After 每個 turn、每個 round 的 VIOLATION（verifier／claim／binding），只計筆數 | 0 筆 |
| M7 修正效果 | ✓ | 不變 | 進入修正 0/2；status no_violation 2 |
| M8 成本 | △ 只有延遲與呼叫數 | ✓ 加上執行器牆鐘（manifest）、http_5xx 重試、評審每次耗時 | 呼叫數中位 1.5／3.0；延遲中位 91.0／197.9 s，p90 93.6／235.5 s；牆鐘合計 182.6／396.4 s；5xx 重試 0／0；評審每次耗時中位 29.0 s（4 次：25.5、27.0、31.0、32.5 s），合計 58.1／58.0 s；評審總分（with_note，C1／C2 上限都未觸發）Before 85、68，After 82、87 |

## 5 發現與修正（a3/runner，沒有改 app/、提示詞或 V1–V5）

1. **M1–M3 沒有任何輸入能填值**：
   - 原本 a3_metrics 的 m1／m2／m3 一律是 None，只有 M4 有人工輸入。
   - 修正：新增 `--adjudication`（欄位 arm,run,case,m1,m2,m3,note）和 `--adjudication-template`。範本的判定欄留空，附上自動證據欄位；判定檔中對不到結果的列會發出警告。
2. **M6 沒有逐筆清單**：PREREGISTRATION 要求顧問逐筆檢查。修正：在 metrics.json 加入 `M6.items`，並在 md 加上「M6 待逐筆檢查的 VIOLATION」表。
3. **評審耗時沒有記錄**：
   - 原本 judge_cache 和 judge.json 都沒有記錄每次呼叫的秒數，M8 與總耗時估計缺少依據。
   - 修正：新增 `elapsed_s`／`judge_elapsed_s`（使用快取時沿用原值）。dry-run 若有實測值，改用實測中位數估算。
4. **評審看到的內容和註記裁定不一致**：
   - 原本 `--note-variant without_note` 只影響第 1 層的上限，27B 評審本身仍看到含註記的回覆。
   - 修正：新增 `--judge-input with_note|without_note`。預設 with_note，與原本行為相同，舊快取仍有效。without_note 會把移除註記後的副本交給 judge_answers.py，且使用獨立的快取檔，兩種變體不會互相覆蓋。
5. **M8 缺牆鐘與 5xx**：已加上 manifest 的 elapsed_s 和 advice 的 http_5xx_retries。
6. **測試**：新增 `tools/test_a3_pipeline_rehearsal.py`，5 個測試，只用合成資料。tools 全部測試（`-k "not opportunistic"`）71 passed（原本 66）。
8. **（包 20 補跑 judge 後發現，未修）評審的 critical_failure 幾乎每題都會成立**：
   - judge_answers.py 只要評審列出任何一條 `critical_failures` 就設為 True。本次 4/4 都是 True，內容多是「未明確指出瓶頸」「結論模糊」這類一般缺點，也有真正的推理錯誤。
   - 因此 M1 的「自動候選」幾乎每列都是 1，鑑別力很低，只能當人工判定的線索。
   - judge_answers.py 是既有工具，依包 14 的約定不修改。PREREGISTRATION §3.2 也已規定評審只作輔助證據。是否要在正式實驗前調整，交顧問裁定。
7. **未修，需裁定或屬 app 範圍**：
   - M5 的 UNKNOWN 細分：app 沒有記錄 reason_code。
   - 回歸集 rubric 沒有 case_type：M3 在回歸集算不出控制題。
   - 註記版本（評審輸入、盲評包）仍待使用者裁定。

## 6 正式實驗預估總耗時

依 PREREGISTRATION §1.2：回歸組 12 題 × 2 輪、盲測組 14 題 × 3 輪，各跑 Before／After。

- **每個 turn 的單位耗時**取本次實測平均：Before 60.7 s（3 個 turn），After 132.0 s（3 個 turn）。
- **上限**：After 每個 turn ＝ Before＋預算 420 s ＝ 480.7 s。
- 回歸組含 BB06 兩輪，每輪共 13 個 turn。盲測組以單輪估算。

| 批次 | 執行次數 | turn 數 | 中位估計 | 上限估計 |
|---|---|---|---|---|
| 回歸 Before | 24 | 26 | 26 m | 26 m |
| 回歸 After | 24 | 26 | 57 m | 3 h 28 m |
| 盲測 Before | 42 | 42 | 42 m | 42 m |
| 盲測 After | 42 | 42 | 1 h 32 m | 5 h 36 m |
| **回答合計** | 132 | 136 | **≈ 3 h 38 m** | **≈ 10 h 14 m** |
| 評審（27B） | 132 次呼叫 | — | **≈ 1 h 04 m**（實測中位 29.0 s） | ≈ 1 h 12 m（實測最大 32.5 s） |
| **全部合計** | | | **≈ 4 h 42 m** | **≈ 11 h 26 m** |

- 若使用者裁定評審要同時跑含註記與去註記兩種版本，After 的 66 筆要多評一次，約多 32 m（合計 198 次 ≈ 1 h 36 m）。
- 評審耗時只量了 4 次，而且都是短回覆；盲測回覆較長時可能更久。
- 樣本只有 3 個 turn，估計很粗；PREREGISTRATION §1.5 的估計（回歸 48 次 ≈ 1 h 13 m，上限 3 h 42 m）可以作為對照。
- 所有批次都必須序列執行，而且要經過同一把模型鎖。

## 7 judge 補跑紀錄（包 20）

- 指令：`JUDGE_MODEL=qwen3.6:27b OLLAMA_URL=http://127.0.0.1:11434 .venv/bin/python ai_progress/ASSIGNMENT3/tools/a3_judge.py --root ai_progress/ASSIGNMENT3/day1/rehearsal_a5583e5_raw`；執行前 Ollama 空閒、沒有模型鎖。
- 結果：judge.json 有 4 列，每列都有 judge_elapsed_s；M8 的評審耗時有值。dry-run 現在改用「已量測 4 次的中位數」29.0 s 估算。
- 之後依 §7 原定指令重新產生 metrics（加上 `--adjudication-template`），§4 與 §6 已更新。

## 8 包 21 重跑：凍結版本 2be6c15，依 PREREG_AMENDMENT_1 的流程

- 題目：BB01（schedule）與 BB16（控制題，依裁定 5 的補充表），Before（822b9f9，flag off）與 After（2be6c15，flag on）各 1 次。原始輸出在 `day1/rehearsal_2be6c15_raw/`。
- 執行時間 10:44–10:53，全部 exit 0；執行前 Ollama 空閒、沒有模型鎖。

| 步驟 | 結果 |
|---|---|
| run_a3 | 4/4 ok：Before 52.0／47.2 s，After 226.4／107.3 s |
| a3_auto_checks | 4 列；Before BB16 有 1 次禁用命中（計入） |
| a3_judge `--judge-input both` | 含註記版評審 4 次，失敗 0，每次 24.6–27.0 s。去註記版 4 筆都是「輸入與含註記相同」而直接沿用，因為這次 After 也沒有產生註記 |
| a3_m5_reasons | After 2/2 回放一致；Before 2 筆不適用 |
| a3_metrics | M1–M8 都有輸出（見下表） |

| 指標 | 可算？ | 數值（Before／After；不解讀好壞） |
|---|---|---|
| M1 | ✓ 判定欄（人工）＋自動候選 | 判定待人工（範本 `adjudication_template.csv` 已產生）；自動候選 2／1 |
| M2 | ✓ 判定欄（人工） | 判定待人工 |
| M3 | ✓ **現在找得到控制題**：控制題列 1（BB16） | 判定待人工；自動候選 0／0 |
| M4 | 人工盲評，只用於盲測組 | 回歸組不適用 |
| M5 | ✓ 含 UNKNOWN 原因細分 | After 初稿：PASS 2、VIOLATION 0、UNKNOWN 31（AMBIGUOUS 14、MISSING_DATA 17）；第二層細分見 metrics.json |
| M6 | ✓ | 0 筆待查 |
| M7 | ✓ | 進入修正 0/2；status no_violation 2 |
| M8 | ✓ | 延遲 p90 51.3／214.3 s。依裁定 2（p90 ≤ 180 s），After 未達標，Before 達標（n=2，僅供彩排參考） |
| 評審（兩版） | ✓ 分開報告 | 含註記總分中位 39.0／81.5，critical_failure 2／1；去註記版因輸入相同全部沿用，數值與含註記版相同 |

**未覆蓋的路徑**
- 兩次彩排都沒有產生真實註記，所以「去註記版實際呼叫評審」只由單元測試驗證，沒有真模型實測：test_a3_package21 的 GC 例證明了只有帶註記的那筆會多評一次，而且上限會跟著變體改變。
- 正式實驗的 After 若出現註記，就會走到這條路徑。
