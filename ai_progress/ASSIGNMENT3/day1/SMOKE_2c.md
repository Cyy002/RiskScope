# Day-1 package 2c 真模型冒煙測試（5 題 × 2 次）

- 模型：qwen3:8b；端點：http://127.0.0.1:11434；RS_ADVICE_VERIFY=1；暫存資料庫。
- 題目同 SMOKE_2b（前 3 題為 smoke_test.py 原題，後 2 題為 2b 新增的通用合成題），每題各跑 2 次（_r1、_r2，不同 session）。
- 時間預算 ADVICE_BUDGET_SECONDS=420、ADVICE_MIN_CALL_SECONDS=60（包 2c）。
- 「各呼叫」為包住 call_ollama 量到的牆鐘時間；llm_calls 只計 advice-verify 管線自身的呼叫。

| 例 | status | failure_kind | stop_reason | llm_calls | dropped | normalized | 總耗時 s | 各呼叫（類型:秒:狀態） |
|---|---|---|---|---|---|---|---|---|
| orig_schedule_r1 | no_violation | — | — | 1 | 0 | 8 | 79.09 | free_form_draft:41.3:success；advice_extract:37.59:success |
| orig_capacity_r1 | budget_exceeded | — | insufficient_budget_for_next_call | 4 | 3 | 0 | 442.74 | free_form_draft:53.37:success；advice_extract:180.38:success；advice_repair:57.3:success；advice_extract:94.4:success；advice_repair:57.25:success |
| orig_control_r1 | no_violation | — | — | 1 | 0 | 0 | 110.46 | free_form_draft:50.78:success；advice_extract:59.65:success |
| new_numeric_r1 | no_violation | — | — | 1 | 1 | 4 | 83.33 | free_form_draft:42.12:success；advice_extract:41.18:success |
| new_sequence_r1 | no_violation | — | — | 1 | 0 | 10 | 135.83 | free_form_draft:48.28:success；advice_extract:87.53:success |
| orig_schedule_r2 | repaired | — | — | 3 | 2 | 10 | 284.31 | free_form_draft:43.45:success；advice_extract:103.94:success；advice_repair:43.71:success；advice_extract:93.19:success |
| orig_capacity_r2 | downgraded | — | — | 5 | 0 | 2 | 322.24 | free_form_draft:48.39:success；advice_extract:52.68:success；advice_repair:51.54:success；advice_extract:40.02:success；advice_repair:52.84:success；advice_extract:76.75:success |
| orig_control_r2 | no_violation | — | — | 1 | 0 | 6 | 84.89 | free_form_draft:45.87:success；advice_extract:38.99:success |
| new_numeric_r2 | no_violation | — | — | 1 | 3 | 9 | 140.19 | free_form_draft:41.64:success；advice_extract:98.52:success |
| new_sequence_r2 | no_violation | — | — | 1 | 1 | 0 | 110.63 | free_form_draft:50.11:success；advice_extract:60.5:success |

## 統計

- 初次抽取有效率：10/10（有 round 0 驗證結果才算有效；分母為實際執行管線的例數）
- 進入修正迴圈的例數：3/10
- budget_exceeded 例數：1/10
- 每例總耗時：中位數 123.23 s、最大 442.74 s

## orig_schedule_r1｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 3, 'UNKNOWN': 2, 'VIOLATION': 0}
- normalized：round 0 `options[0].comparisons`
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[0].assumptions`
- normalized：round 0 `options[1].calculations`
- normalized：round 0 `options[1].modifies_tasks`
- normalized：round 0 `options[2].calculations`
- normalized：round 0 `options[2].modifies_tasks`
- 原始抽取輸出：smoke_2c_raw/orig_schedule_r1_extract1.txt

## orig_capacity_r1｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：1；final_candidate：original；m7_passed：True
- round 0：{'PASS': 3, 'UNKNOWN': 16, 'VIOLATION': 3}
  - VIOLATION [V1] 方案 option1 的計算「計算30天內可生產的總件數」：100 * 30｜binding_status：REJECTED_BINDING
    - binding issue：`30: declared meaning "總生產時間" does not match the source label/context "交期是｜月需要3000件，交期是30天。請評估這樣"`
    - evidence：`[{"inputs": [{"var": "100"}, {"var": "30"}], "status": "REJECTED_BINDING", "tool": "binding.verify_calculation", "value": null}]`
  - VIOLATION [V1] 方案 option2 的計算「計算30天內可生產的總件數」：100 * 30｜binding_status：REJECTED_BINDING
    - binding issue：`30: declared meaning "總生產時間" does not match the source label/context "交期是｜月需要3000件，交期是30天。請評估這樣"`
    - evidence：`[{"inputs": [{"var": "100"}, {"var": "30"}], "status": "REJECTED_BINDING", "tool": "binding.verify_calculation", "value": null}]`
  - VIOLATION [V1] 方案 option3 的計算「計算30天內可生產的總件數」：100 * 30｜binding_status：REJECTED_BINDING
    - binding issue：`30: declared meaning "總生產時間" does not match the source label/context "交期是｜月需要3000件，交期是30天。請評估這樣"`
    - evidence：`[{"inputs": [{"var": "100"}, {"var": "30"}], "status": "REJECTED_BINDING", "tool": "binding.verify_calculation", "value": null}]`
- round 1：{'PASS': 3, 'UNKNOWN': 14, 'VIOLATION': 3}
  - VIOLATION [V3] 方案 option1 聲稱 3000件 的角色是 deadline｜binding_status：None
    - evidence：`[{"label": "我們這個月需要", "source_id": "user_turn_1", "value": "3000件"}]`
  - VIOLATION [V3] 方案 option2 聲稱 3000件 的角色是 deadline｜binding_status：None
    - evidence：`[{"label": "我們這個月需要", "source_id": "user_turn_1", "value": "3000件"}]`
  - VIOLATION [V3] 方案 option3 聲稱 3000件 的角色是 deadline｜binding_status：None
    - evidence：`[{"label": "我們這個月需要", "source_id": "user_turn_1", "value": "3000件"}]`
- dropped：round 0 `options[0].quantities[4]` — options[0].quantities[4].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[1].quantities[4]` — options[1].quantities[4].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[2].quantities[4]` — options[2].quantities[4].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始抽取輸出：smoke_2c_raw/orig_capacity_r1_extract1.txt, smoke_2c_raw/orig_capacity_r1_extract2.txt

## orig_control_r1｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 2, 'UNKNOWN': 3, 'VIOLATION': 0}
- 原始抽取輸出：smoke_2c_raw/orig_control_r1_extract1.txt

## new_numeric_r1｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 2, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[1].tasks`
- normalized：round 0 `options[1].modifies_tasks`
- 原始抽取輸出：smoke_2c_raw/new_numeric_r1_extract1.txt

## new_sequence_r1｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 9, 'UNKNOWN': 7, 'VIOLATION': 0}
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[1].comparisons`
- normalized：round 0 `options[1].tasks`
- normalized：round 0 `options[1].modifies_tasks`
- normalized：round 0 `options[2].comparisons`
- normalized：round 0 `options[2].tasks`
- normalized：round 0 `options[2].modifies_tasks`
- normalized：round 0 `options[3].comparisons`
- normalized：round 0 `options[3].tasks`
- 原始抽取輸出：smoke_2c_raw/new_sequence_r1_extract1.txt

## orig_schedule_r2｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：1；final_candidate：round1；m7_passed：True
- round 0：{'PASS': 7, 'UNKNOWN': 6, 'VIOLATION': 5}
  - VIOLATION [V1] 方案 option1 的計算「與最終交期比較」：總工期 > 最終交期｜binding_status：REJECTED_BINDING
    - binding issue：`總工期: no source quantity (assumed input, not grounded)`
    - binding issue：`最終交期: ambiguous binding, value matches 2 source quantities (user_turn_1:前的排程能不能在, user_turn_1:同意的最終交期是)`
    - binding issue：`arithmetic: disallowed expression`
    - evidence：`[{"inputs": [{"var": "總工期"}, {"var": "最終交期"}], "status": "REJECTED_BINDING", "tool": "binding.verify_calculation", "value": null}]`
  - VIOLATION [V2] 方案 option2 的比較聲稱：5 < 5｜binding_status：None
    - evidence：`[{"label": "商表示任務A需要", "source_id": "user_turn_1", "value": "5天"}, {"label": "商表示任務A需要", "source_id": "user_turn_1", "value": "5天"}]`
  - VIOLATION [V2] 方案 option2 的比較聲稱：9 < 9｜binding_status：None
    - evidence：`[{"label": "5天、任務B需要", "source_id": "user_turn_1", "value": "9天"}, {"label": "5天、任務B需要", "source_id": "user_turn_1", "value": "9天"}]`
  - VIOLATION [V2] 方案 option3 的比較聲稱：5 < 5｜binding_status：None
    - evidence：`[{"label": "商表示任務A需要", "source_id": "user_turn_1", "value": "5天"}, {"label": "商表示任務A需要", "source_id": "user_turn_1", "value": "5天"}]`
  - VIOLATION [V2] 方案 option3 的比較聲稱：9 < 9｜binding_status：None
    - evidence：`[{"label": "5天、任務B需要", "source_id": "user_turn_1", "value": "9天"}, {"label": "5天、任務B需要", "source_id": "user_turn_1", "value": "9天"}]`
- round 1：{'PASS': 7, 'UNKNOWN': 9, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 1 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[1].tasks`
- normalized：round 0 `options[1].calculations`
- normalized：round 0 `options[1].modifies_tasks`
- normalized：round 0 `options[2].tasks`
- normalized：round 0 `options[2].calculations`
- normalized：round 0 `options[2].modifies_tasks`
- normalized：round 0 `options[3].tasks`
- normalized：round 0 `options[3].calculations`
- normalized：round 0 `options[3].modifies_tasks`
- 原始抽取輸出：smoke_2c_raw/orig_schedule_r2_extract1.txt, smoke_2c_raw/orig_schedule_r2_extract2.txt

## orig_capacity_r2｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：2；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 3, 'VIOLATION': 3}
  - VIOLATION [V1] 方案 opt1 的計算「總產能計算」：每天產能 * 運作天數｜binding_status：REJECTED_BINDING
    - binding issue：`運作天數: declared meaning "生產線運作的總天數" does not match the source label/context "交期是｜月需要3000件，交期是30天。請評估這樣"`
    - evidence：`[{"inputs": [{"var": "每天產能"}, {"var": "運作天數"}], "status": "REJECTED_BINDING", "tool": "binding.verify_calculation", "value": null}]`
  - VIOLATION [V3] 方案 opt1 聲稱 3000件 的角色是 remaining_time｜binding_status：None
    - evidence：`[{"label": "我們這個月需要", "source_id": "user_turn_1", "value": "3000件"}]`
  - VIOLATION [V3] 方案 opt1 聲稱 30天 的角色是 deadline｜binding_status：None
    - evidence：`[{"label": "交期是", "source_id": "user_turn_1", "value": "30天"}]`
- round 1：{'PASS': 0, 'UNKNOWN': 1, 'VIOLATION': 3}
  - VIOLATION [V1] 方案 option1 的計算「總產能」：每天產能 * 運作天數｜binding_status：REJECTED_BINDING
    - binding issue：`運作天數: declared meaning "運作天數" does not match the source label/context "交期是｜月需要3000件，交期是30天。請評估這樣"`
    - evidence：`[{"inputs": [{"var": "每天產能"}, {"var": "運作天數"}], "status": "REJECTED_BINDING", "tool": "binding.verify_calculation", "value": null}]`
  - VIOLATION [V3] 方案 option1 聲稱 3000件 的角色是 remaining_time｜binding_status：None
    - evidence：`[{"label": "我們這個月需要", "source_id": "user_turn_1", "value": "3000件"}]`
  - VIOLATION [V3] 方案 option1 聲稱 30天 的角色是 deadline｜binding_status：None
    - evidence：`[{"label": "交期是", "source_id": "user_turn_1", "value": "30天"}]`
- round 2：{'PASS': 0, 'UNKNOWN': 8, 'VIOLATION': 3}
  - VIOLATION [V1] 方案 option1 的計算「總產能計算」：每天產能 * 運作天數｜binding_status：REJECTED_BINDING
    - binding issue：`運作天數: declared meaning "運作天數" does not match the source label/context "交期是｜月需要3000件，交期是30天。請評估這樣"`
    - evidence：`[{"inputs": [{"var": "每天產能"}, {"var": "運作天數"}], "status": "REJECTED_BINDING", "tool": "binding.verify_calculation", "value": null}]`
  - VIOLATION [V3] 方案 option1 聲稱 30天 的角色是 deadline｜binding_status：None
    - evidence：`[{"label": "交期是", "source_id": "user_turn_1", "value": "30天"}]`
  - VIOLATION [V3] 方案 option2 聲稱 30天 的角色是 deadline｜binding_status：None
    - evidence：`[{"label": "交期是", "source_id": "user_turn_1", "value": "30天"}]`
- normalized：round 1 `options[0].tasks`
- normalized：round 1 `options[0].modifies_tasks`
- 原始抽取輸出：smoke_2c_raw/orig_capacity_r2_extract1.txt, smoke_2c_raw/orig_capacity_r2_extract2.txt, smoke_2c_raw/orig_capacity_r2_extract3.txt

## orig_control_r2｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 5, 'VIOLATION': 0}
- normalized：round 0 `options[0].comparisons`
- normalized：round 0 `options[0].calculations`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[1].comparisons`
- normalized：round 0 `options[1].calculations`
- normalized：round 0 `options[1].modifies_tasks`
- 原始抽取輸出：smoke_2c_raw/orig_control_r2_extract1.txt

## new_numeric_r2｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 4, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[3]` — options[0].quantities[3].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[1].quantities[4]` — options[1].quantities[4].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[2].quantities[2]` — options[2].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[0].assumptions`
- normalized：round 0 `options[1].tasks`
- normalized：round 0 `options[1].modifies_tasks`
- normalized：round 0 `options[1].assumptions`
- normalized：round 0 `options[2].tasks`
- normalized：round 0 `options[2].modifies_tasks`
- normalized：round 0 `options[2].assumptions`
- 原始抽取輸出：smoke_2c_raw/new_numeric_r2_extract1.txt

## new_sequence_r2｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 4, 'UNKNOWN': 5, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[3]` — options[0].quantities[3].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始抽取輸出：smoke_2c_raw/new_sequence_r2_extract1.txt
## 觀察（作者註）

- 執行的程式碼版本：a3fd3ce（工作目錄，smoke_2c.py 當時尚未 commit）。之後的 d5e7d50 只修正了 per_round 精簡 evidence：binding 輸入列原本只保留 `var`，現在也保留 grounded/stated/source/used_value。所以上面 V1 evidence 的 `inputs` 只看得到變數名。binding_status 與 binding issues 原文是完整的。這 10 例沒有用 d5e7d50 重跑。
- 初次抽取有效率 10/10。用同一批 round 0 原始輸出反推：若沿用 2b 規則（缺清單欄位就丟棄整個 option），有 6 例的所有 option 都會被丟棄，判為 extraction_invalid（orig_schedule_r1/r2、orig_control_r2、new_numeric_r1/r2、new_sequence_r1），有效率只有 4/10。也就是說，有效率提升主要來自「缺少清單欄位補成 []」。
- normalized 欄位數在 meta 中最多只列 10 筆（_ADVICE_DIAG_MAX_ITEMS）。new_sequence_r1 有 5 個 option 都缺欄位，表格中的 10 是被截斷後的數字。
- orig_capacity_r1 的總耗時 442.7 s，其中草稿 53 s 不在管線預算內；管線本身約 389 s，在 420 s 內。第 2 次修正呼叫結束後，剩餘預算不足 60 s，所以沒有再發起第 3 次抽取：status=budget_exceeded，stop_reason=insufficient_budget_for_next_call。
- 進入修正迴圈的 3 例裡，VIOLATION 有三種型態（只記錄，不判定也不修改規則，依顧問指示交給 Claude A）：
  1. V1 REJECTED_BINDING：declared meaning 與來源 label 不符（例如把「交期 30 天」宣告成「生產天數」），或輸入不在題目中（例如「總工期」）。
  2. V2 自己比自己：抽取把同一個數量放在比較的兩側（`5 < 5`、`9 < 9`），重算後當然不成立，因此判為 VIOLATION。
  3. V3 角色：抽取替數量標了不合理的角色（例如 3000 件標成 deadline／remaining_time）。
  - 這三種看起來都比較像抽取品質或判定規則的問題，而不是草稿本身算錯；是真錯還是誤判，請顧問依上方 binding issues 原文判斷。
