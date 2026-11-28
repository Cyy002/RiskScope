# SMOKE_4：合併版（a3/merged 6323c81）真模型冒煙（smoke_2b.py 5 題 × 1 次）

- 模型：qwen3:8b；端點：http://127.0.0.1:11434；RS_ADVICE_VERIFY=1；暫存資料庫。
- 前 3 例為 smoke_test.py 原題，後 2 例為本包新增的通用合成題。
- 「呼叫耗時」是包住 call_ollama 量到的牆鐘時間（含各類呼叫）；llm_calls 只計 advice-verify 管線自身的呼叫。

| 例 | status | failure_kind | llm_calls | dropped | 總耗時 s | 各呼叫（類型:秒:狀態） |
|---|---|---|---|---|---|---|
| orig_schedule | no_violation | — | 1 | 0 | 77.5 | free_form_draft:38.15:success；advice_extract:39.19:success |
| orig_capacity | no_violation | — | 1 | 0 | 90.15 | free_form_draft:36.97:success；advice_extract:53.16:success |
| orig_control | no_violation | — | 1 | 2 | 159.24 | free_form_draft:96.02:success；advice_extract:63.2:success |
| new_numeric | no_violation | — | 1 | 0 | 49.97 | free_form_draft:22.47:success；advice_extract:27.49:success |
| new_sequence | no_violation | — | 1 | 0 | 136.93 | free_form_draft:46.39:success；advice_extract:90.52:success |

**初次抽取有效率：5/5**（分母為實際執行管線的例數；skipped_* 不計）

## orig_schedule｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 8, 'VIOLATION': 0}；violations：[]
- 原始抽取輸出：smoke_4_raw/orig_schedule_extract1.txt

## orig_capacity｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 4, 'VIOLATION': 0}；violations：[]
- 原始抽取輸出：smoke_4_raw/orig_capacity_extract1.txt

## orig_control｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 2, 'VIOLATION': 0}；violations：[]
- dropped：round 0 `options[1].quantities[1]` — options[1].quantities[1].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- dropped：round 0 `options[1].quantities[2]` — options[1].quantities[2].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始抽取輸出：smoke_4_raw/orig_control_extract1.txt

## new_numeric｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 1, 'VIOLATION': 0}；violations：[]
- 原始抽取輸出：smoke_4_raw/new_numeric_extract1.txt

## new_sequence｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 17, 'VIOLATION': 0}；violations：[]
- 原始抽取輸出：smoke_4_raw/new_sequence_extract1.txt

## 結論（作者註）
- 程式版本：a3/merged `6323c81`（795aa5b 合併 a3/pipeline-c）。用 `day1/smoke_2b.py` 跑 5 題各 1 次；輸出先寫到 smoke_2b 的固定路徑，再複製成 SMOKE_4.md 與 smoke_4_raw/。原有的 SMOKE_2b 檔案已還原，沒有改動。
- **HTTP 500：0/5**（5 例都是 HTTP 200）。
- **誤判：0/5**（5 例 round 0 的 VIOLATION 都是 0，status 都是 no_violation）。
- 初次抽取有效 5/5；沒有任何一例進入修正；orig_control 有 2 個項目被丟棄（見上方明細）。
- 沒有 VIOLATION 只能證明沒有誤判，不能證明偵測得到真錯。偵測率請看 a3/runner 的 `day1/RECALL_SMOKE.md`：合併版是 0/10。
