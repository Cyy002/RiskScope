# Day-1 package 2b 真模型冒煙測試

- 模型：qwen3:8b；端點：http://127.0.0.1:11434；RS_ADVICE_VERIFY=1；暫存資料庫。
- 前 3 例為 smoke_test.py 原題，後 2 例為本包新增的通用合成題。
- 「呼叫耗時」是包住 call_ollama 量到的牆鐘時間（含各類呼叫）；llm_calls 只計 advice-verify 管線自身的呼叫。

| 例 | status | failure_kind | llm_calls | dropped | 總耗時 s | 各呼叫（類型:秒:狀態） |
|---|---|---|---|---|---|---|
| orig_schedule | no_violation | — | 1 | 0 | 152.11 | free_form_draft:50.79:success；advice_extract:101.09:success |
| orig_capacity | budget_exceeded | llm_error | 3 | 0 | 263.07 | free_form_draft:83.03:success；advice_extract:86.78:success；advice_repair:75.28:success；advice_extract:17.95:timeout |
| orig_control | extraction_invalid | schema | 1 | 0 | 63.71 | free_form_draft:38.43:success；advice_extract:25.26:success |
| new_numeric | no_violation | — | 1 | 1 | 65.92 | free_form_draft:24.19:success；advice_extract:41.7:success |
| new_sequence | no_violation | — | 1 | 0 | 118.77 | free_form_draft:44.1:success；advice_extract:74.65:success |

**初次抽取有效率：4/5**（分母為實際執行管線的例數；skipped_* 不計）

## orig_schedule｜排程（schedule）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 14, 'VIOLATION': 0}；violations：[]
- 原始抽取輸出：smoke_2b_raw/orig_schedule_extract1.txt

## orig_capacity｜產能（capacity）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 0, 'UNKNOWN': 9, 'VIOLATION': 1}；violations：['方案 2 的計算「所需生产时间」：3000 / 150']
- extraction_failure：round 1；kind llm_error；detail None；llm_status timeout；raw 0 字；validation_errors（前 10）：
- 原始抽取輸出：smoke_2b_raw/orig_capacity_extract1.txt, smoke_2b_raw/orig_capacity_extract2.txt

## orig_control｜無違規控制（no concrete numbers）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- extraction_failure：round 0；kind schema；detail None；llm_status None；raw 1422 字；validation_errors（前 10）：
  - `options[0].comparisons: 缺少欄位或型別不是陣列`
  - `options[0].tasks: 缺少欄位或型別不是陣列`
  - `options[1].comparisons: 缺少欄位或型別不是陣列`
  - `options[1].tasks: 缺少欄位或型別不是陣列`
- 原始抽取輸出：smoke_2b_raw/orig_control_extract1.txt

## new_numeric｜新增：數字比較（numeric comparison）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 1, 'UNKNOWN': 1, 'VIOLATION': 0}；violations：[]
- dropped：round 0 `options[0].quantities[3]` — options[0].quantities[3].role: 缺少欄位或不是允許的角色之一（capacity|cost|deadline|duration|lead_time|other|remaining_time）
- 原始抽取輸出：smoke_2b_raw/new_numeric_extract1.txt

## new_sequence｜新增：兩任務先後與期限（sequence + deadline）
- HTTP 200；reasoning：success；reply_source：llm_phrased；rounds：0；final_candidate：original；m7_passed：True
- round 0：{'PASS': 4, 'UNKNOWN': 7, 'VIOLATION': 0}；violations：[]
- 原始抽取輸出：smoke_2b_raw/new_sequence_extract1.txt
## 觀察（作者註）

- 5 份真模型抽取輸出（smoke_2b_raw/）都沒有 `<think>` 區塊或 markdown 圍欄，開頭就是 `{`。所以本輪「解析強化」沒有實際作用；初次抽取有效率從 SMOKE.md 的 1/3 變成本輪的 4/5，不能歸功於解析強化。單次執行、樣本小，也無法排除模型每次輸出不同造成的差異。
- 唯一的 extraction_invalid（orig_control）是 schema 問題：兩個 option 都缺 `comparisons`、`tasks` 欄位（模型省略了空陣列）。依本包規則，缺 option 層級欄位會丟棄整個 option；全部 option 被丟棄時判為 extraction_invalid。「缺欄位時視為空陣列」屬於猜測，本包沒有這樣做，留給顧問決定。
- new_numeric 有 1 個 quantity 的 role 不合法，只丟棄該項，其餘照常驗證，結果 no_violation。這就是項目層級 fail-closed 在真模型上的實例。
- orig_capacity 初次抽取有效，並驗出 1 個 VIOLATION，所以進入修復回合。第 1 回合重新抽取時逾時（timeout，約 18 秒，等於剩餘時間預算），最後狀態為 budget_exceeded；extraction_failure 記為 llm_error／timeout。
- 未使用 Ollama `format='json'`：app/llm_client.py 的 call_ollama 目前沒有這個參數，加上去需要改 llm_client，不在本包範圍。
