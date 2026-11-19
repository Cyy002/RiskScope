# Day-1 package 8 真模型冒煙測試（5 題 × 1 次，package-8 修正後）

- 模型：qwen3:8b；端點：http://127.0.0.1:11434；RS_ADVICE_VERIFY=1；暫存資料庫。
- 題目直接 import 自 smoke_2b.py 的 CASES（未重新定義），每題各跑 1 次。
- 每個 VIOLATION 皆附 binding_status／binding_issues／對應草稿原句（smoke_8_raw/ 下的 _draft.txt 或 _repairN.txt），並由我自行標註「真錯」或「誤判」（僅標註，不另外修改規則）。

| 例 | status | failure_kind | llm_calls | dropped | 總耗時 s | 各呼叫（類型:秒:狀態） |
|---|---|---|---|---|---|---|
| orig_schedule_r1 | no_violation | — | 1 | 3 | 85.01 | free_form_draft:46.73:success；advice_extract:38.02:success |
| orig_capacity_r1 | no_violation | — | 1 | 0 | 97.71 | free_form_draft:50.13:success；advice_extract:47.56:success |
| orig_control_r1 | no_violation | — | 1 | 0 | 77.33 | free_form_draft:57.16:success；advice_extract:20.14:success |
| new_numeric_r1 | no_violation | — | 1 | 1 | 43.23 | free_form_draft:14.59:success；advice_extract:28.62:success |
| new_sequence_r1 | no_violation | — | 1 | 1 | 81.99 | free_form_draft:42.15:success；advice_extract:39.81:success |

## 統計

- 初次抽取有效率：5/5（分母為實際執行管線的例數；skipped_* 不計）
- 進入修正迴圈的例數：0/5
- budget_exceeded 例數：0/5
- 本次 5 例總 VIOLATION 數：0
- 每例總耗時：中位數 81.99 s、最大 97.71 s

## orig_schedule_r1｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 1, 'UNKNOWN': 4, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[0].tasks[1]` — options[0].tasks[1].after: 缺少欄位或型別不是陣列
- dropped：round 0 `options[0].tasks[0]` — 同方案有任務被丟棄，要徑計算需要完整任務集合
- normalized：round 0 `options[0].modifies_tasks`
- 原始檔案：smoke_8_raw/orig_schedule_r1_draft.txt, smoke_8_raw/orig_schedule_r1_extract1.txt

## orig_capacity_r1｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 1, 'UNKNOWN': 4, 'VIOLATION': 0}
- normalized：round 0 `options[0].comparisons`
- normalized：round 0 `options[0].tasks`
- normalized：round 0 `options[0].modifies_tasks`
- normalized：round 0 `options[0].assumptions`
- normalized：round 0 `options[1].tasks`
- normalized：round 0 `options[1].calculations`
- normalized：round 0 `options[1].modifies_tasks`
- normalized：round 0 `options[1].assumptions`
- 原始檔案：smoke_8_raw/orig_capacity_r1_draft.txt, smoke_8_raw/orig_capacity_r1_extract1.txt

## orig_control_r1｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 0, 'UNKNOWN': 0, 'VIOLATION': 0}
- 原始檔案：smoke_8_raw/orig_control_r1_draft.txt, smoke_8_raw/orig_control_r1_extract1.txt

## new_numeric_r1｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 1, 'UNKNOWN': 1, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始檔案：smoke_8_raw/new_numeric_r1_draft.txt, smoke_8_raw/new_numeric_r1_extract1.txt

## new_sequence_r1｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 1, 'UNKNOWN': 4, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].modifies_tasks`
- 原始檔案：smoke_8_raw/new_sequence_r1_draft.txt, smoke_8_raw/new_sequence_r1_extract1.txt
