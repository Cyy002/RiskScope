# Day-1 package 9 真模型冒煙測試（5 題 × 1 次，package-9 修正後）

- 模型：qwen3:8b；端點：http://127.0.0.1:11434；RS_ADVICE_VERIFY=1；暫存資料庫。
- 題目直接 import 自 smoke_2b.py 的 CASES（未重新定義），每題各跑 1 次。
- 每個 VIOLATION 皆附 binding_status／binding_issues／對應草稿原句（smoke_9_raw/ 下的 _draft.txt 或 _repairN.txt），並由我自行標註「真錯」或「誤判」（僅標註，不另外修改規則）。

| 例 | status | failure_kind | llm_calls | dropped | 總耗時 s | 各呼叫（類型:秒:狀態） |
|---|---|---|---|---|---|---|
| orig_schedule_r1 | no_violation | — | 1 | 3 | 158.74 | free_form_draft:45.68:success；advice_extract:112.86:success |
| orig_capacity_r1 | no_violation | — | 1 | 0 | 178.15 | free_form_draft:55.92:success；advice_extract:122.21:success |
| orig_control_r1 | no_violation | — | 1 | 0 | 79.01 | free_form_draft:66.65:success；advice_extract:12.35:success |
| new_numeric_r1 | no_violation | — | 1 | 2 | 55.84 | free_form_draft:23.19:success；advice_extract:32.63:success |
| new_sequence_r1 | no_violation | — | 1 | 1 | 94.59 | free_form_draft:45.35:success；advice_extract:49.22:success |

## 統計

- 初次抽取有效率：5/5（分母為實際執行管線的例數；skipped_* 不計）
- 進入修正迴圈的例數：0/5
- budget_exceeded 例數：0/5
- 本次 5 例總 VIOLATION 數：0
- 每例總耗時：中位數 94.59 s、最大 178.15 s

## orig_schedule_r1｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 3, 'UNKNOWN': 16, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[1].quantities[2]` — options[1].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[2].quantities[0]` — options[2].quantities[0].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始檔案：smoke_9_raw/orig_schedule_r1_draft.txt, smoke_9_raw/orig_schedule_r1_extract1.txt

## orig_capacity_r1｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 0, 'UNKNOWN': 20, 'VIOLATION': 0}
- 原始檔案：smoke_9_raw/orig_capacity_r1_draft.txt, smoke_9_raw/orig_capacity_r1_extract1.txt

## orig_control_r1｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 0, 'UNKNOWN': 0, 'VIOLATION': 0}
- 原始檔案：smoke_9_raw/orig_control_r1_draft.txt, smoke_9_raw/orig_control_r1_extract1.txt

## new_numeric_r1｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 1, 'UNKNOWN': 2, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[0].quantities[3]` — options[0].quantities[3].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始檔案：smoke_9_raw/new_numeric_r1_draft.txt, smoke_9_raw/new_numeric_r1_extract1.txt

## new_sequence_r1｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True；http_5xx_retries：0；repair_kind：None
- round 0：{'PASS': 1, 'UNKNOWN': 7, 'VIOLATION': 0}
- dropped：round 0 `options[0].quantities[2]` — options[0].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- normalized：round 0 `options[0].modifies_tasks`
- 原始檔案：smoke_9_raw/new_sequence_r1_draft.txt, smoke_9_raw/new_sequence_r1_extract1.txt
