# Day-1 package 3 真模型冒煙測試（5 題 × 2 次，package-3 修正後）

- 模型：qwen3:8b；端點：http://127.0.0.1:11434；RS_ADVICE_VERIFY=1；暫存資料庫。
- 題目直接 import 自 smoke_2b.py 的 CASES（未重新定義），每題各跑 2 次（_r1、_r2，不同 session）。
- 每個 VIOLATION 皆附 binding_status／binding_issues／對應草稿原句（smoke_3_raw/ 下的 _draft.txt 或 _repairN.txt），並由我自行標註「真錯」或「誤判」（僅標註，不另外修改規則）。

| 例 | status | failure_kind | llm_calls | dropped | 總耗時 s | 各呼叫（類型:秒:狀態） |
|---|---|---|---|---|---|---|
| orig_schedule_r1 | no_violation | — | 1 | 2 | 158.32 | free_form_draft:49.01:success；advice_extract:109.15:success |
| orig_capacity_r1 | no_violation | — | 1 | 0 | 93.87 | free_form_draft:56.89:success；advice_extract:36.96:success |
| orig_control_r1 | no_violation | — | 1 | 0 | 60.59 | free_form_draft:55.41:success；advice_extract:5.17:success |
| new_numeric_r1 | no_violation | — | 1 | 2 | 78.55 | free_form_draft:36.81:success；advice_extract:41.72:success |
| new_sequence_r1 | no_violation | — | 1 | 1 | 85.33 | free_form_draft:42.38:success；advice_extract:42.93:success |
| orig_schedule_r2 | no_violation | — | 1 | 8 | 217.73 | free_form_draft:48.47:success；advice_extract:169.24:success |
| orig_capacity_r2 | no_violation | — | 1 | 1 | 100.53 | free_form_draft:51.07:success；advice_extract:49.43:success |
| orig_control_r2 | no_violation | — | 1 | 0 | 89.25 | free_form_draft:48.63:success；advice_extract:40.59:success |
| new_numeric_r2 | no_violation | — | 1 | 2 | 86.89 | free_form_draft:31.78:success；advice_extract:55.08:success |
| new_sequence_r2 | no_violation | — | 1 | 0 | 81.26 | free_form_draft:45.15:success；advice_extract:36.08:success |

## 統計

- 初次抽取有效率：10/10（分母為實際執行管線的例數；skipped_* 不計）
- 進入修正迴圈的例數：0/10
- budget_exceeded 例數：0/10
- 本次 10 例總 VIOLATION 數：0
- 每例總耗時：中位數 88.07 s、最大 217.73 s

## orig_schedule_r1｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 16, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[3].quantities[0]` — options[3].quantities[0].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[0].assumptions`
- normalized：round 0 `options[1].modifies_tasks`
- normalized：round 0 `options[1].assumptions`
- normalized：round 0 `options[2].modifies_tasks`
- normalized：round 0 `options[2].assumptions`
- normalized：round 0 `options[3].modifies_tasks`
- normalized：round 0 `options[3].assumptions`
- 原始檔案：smoke_3_raw/orig_schedule_r1_draft.txt, smoke_3_raw/orig_schedule_r1_extract1.txt

## orig_capacity_r1｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 2, 'VIOLATION': 0}
- normalized：round 0 `options[0].comparisons`
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[0].assumptions`
- 原始檔案：smoke_3_raw/orig_capacity_r1_draft.txt, smoke_3_raw/orig_capacity_r1_extract1.txt

## orig_control_r1｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 0, 'VIOLATION': 0}
- 原始檔案：smoke_3_raw/orig_control_r1_draft.txt, smoke_3_raw/orig_control_r1_extract1.txt

## new_numeric_r1｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 3, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[0].quantities[3]` — options[0].quantities[3].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[0].assumptions`
- 原始檔案：smoke_3_raw/new_numeric_r1_draft.txt, smoke_3_raw/new_numeric_r1_extract1.txt

## new_sequence_r1｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 6, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].modifies_tasks`
- 原始檔案：smoke_3_raw/new_sequence_r1_draft.txt, smoke_3_raw/new_sequence_r1_extract1.txt

## orig_schedule_r2｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 4, 'UNKNOWN': 24, 'VIOLATION': 0}
- dropped：round 0 `options[0].tasks[1]` — options[0].tasks[1].after: 缺少欄位或型別不是陣列
- dropped：round 0 `options[0].tasks[0]` — 同方案有任務被丟棄，要徑計算需要完整任務集合
- dropped：round 0 `options[1].tasks[1]` — options[1].tasks[1].after: 缺少欄位或型別不是陣列
- dropped：round 0 `options[1].tasks[0]` — 同方案有任務被丟棄，要徑計算需要完整任務集合
- dropped：round 0 `options[2].tasks[1]` — options[2].tasks[1].after: 缺少欄位或型別不是陣列
- dropped：round 0 `options[2].tasks[0]` — 同方案有任務被丟棄，要徑計算需要完整任務集合
- dropped：round 0 `options[3].tasks[1]` — options[3].tasks[1].after: 缺少欄位或型別不是陣列
- dropped：round 0 `options[3].tasks[0]` — 同方案有任務被丟棄，要徑計算需要完整任務集合
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[1].modifies_tasks`
- normalized：round 0 `options[2].modifies_tasks`
- normalized：round 0 `options[3].modifies_tasks`
- 原始檔案：smoke_3_raw/orig_schedule_r2_draft.txt, smoke_3_raw/orig_schedule_r2_extract1.txt

## orig_capacity_r2｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 7, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[5]` — options[0].quantities[5].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始檔案：smoke_3_raw/orig_capacity_r2_draft.txt, smoke_3_raw/orig_capacity_r2_extract1.txt

## orig_control_r2｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 2, 'VIOLATION': 0}
- normalized：round 0 `options[0].comparisons`
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].calculations`
- normalized：round 0 `options[1].comparisons`
- normalized：round 0 `options[1].tasks`
- normalized：round 0 `options[1].calculations`
- normalized：round 0 `options[2].comparisons`
- normalized：round 0 `options[2].tasks`
- normalized：round 0 `options[2].calculations`
- 原始檔案：smoke_3_raw/orig_control_r2_draft.txt, smoke_3_raw/orig_control_r2_extract1.txt

## new_numeric_r2｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 2, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[1].quantities[0]` — options[1].quantities[0].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始檔案：smoke_3_raw/new_numeric_r2_draft.txt, smoke_3_raw/new_numeric_r2_extract1.txt

## new_sequence_r2｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 5, 'VIOLATION': 0}
- normalized：round 0 `options[0].modifies_tasks`
- 原始檔案：smoke_3_raw/new_sequence_r2_draft.txt, smoke_3_raw/new_sequence_r2_extract1.txt
