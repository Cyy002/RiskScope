# 公開 recall 集 v1／v2 on 2746cee（A 包 10）對照 A 包 9（bfbd5d6）

- 2746cee 由 claude-c 執行（v1、v2 各組 2 次，qwen3:8b，git archive 2746cee，Ollama 一次只跑一個工作）。
- 對照組 bfbd5d6 是 A 包 9 的程式版本：使用 A 在 fc10bf4 commit 的原始輸出（`recall_raw/bfbd5d6`、`recall_raw_v2/bfbd5d6`，各組 2 次），即 RECALL_9.md／RECALL_V2_9.md 中的 bfbd5d6 段。兩邊都用同一支 `recall_stats_report.py` 重新計算，所以兩欄的指標定義完全一致。
- 這兩組案例 A 看過，所以逐例列出 id；2746cee 的原始輸出在 `recall_raw/2746cee/`、`recall_raw_v2/2746cee/`。

## 0. 重點

| 指標 | v1 bfbd5d6 | **v1 2746cee** | v2 bfbd5d6 | **v2 2746cee** |
|---|---|---|---|---|
| 偵測率 | 6/10 | **6/10** | 10/26 | **14/26** |
| └ V4 | 0/2 | **0/2** | 0/6 | **2/6** |
| 控制組誤判 | 0/6 | **0/6** | 0/14 | **0/14** |
| 偵測後修正成功 | 1/6 | **4/6** | 6/10 | **6/14** |
| 可疑偵測（V1 重算值≠正確值） | 0/6 | **0/6** | 0/10 | **2/14** |
| http_error 次數 | 7 | **2** | 6 | **4** |
| 耗時 中位數／p90（秒） | 31.1／109.9 | **37.0／92.4** | 29.4／66.9 | **33.4／77.5** |

- **V1 混合單位換算出現新的錯誤（N02_V1_wan_yuan，2 次都可疑）**：正確值是 15萬元 ＋ 8000元 ＝ 15.8萬元，2746cee 的工具重算值卻是 **15.08萬元**，也就是把 8000 元換成 0.08 萬元，差了 10 倍。
  - r1 的修正稿照著錯誤的重算值改成 15.08 萬元，被判為 **repaired_corrected**，交給使用者的是一個被標成「已修正」的錯誤數字。
  - r2 降級，但註記裡的重算值同樣是錯的。
  - 包 10 說要處理「V1 混合單位換算」，這裡顯示換算比例仍有錯，請 A 檢查。
- N03_V1_division：重算值為 8 萬元，正確，先前 0.0008 萬元的問題已經消失。
- v2 的 V4 從 0/6 升到 2/6；v1 的 V4 仍是 0/2。
- 這兩組都沒有 repaired_text_check。


- 公開案例集（A 已看過），逐例列出案例 id；案例檔 SHA-256 `0a6fe108bb214eebc98e2a1e080d7e5ff340ca52fc1174ed3f25d370b308970a`；每組跑 2 次，qwen3:8b，`recall_smoke.py`。
- 「偵測」＝ round 0 由預期驗證器判 VIOLATION。「修正成功」＝ status=repaired，且移除【系統驗證註記】後的定稿含正確值（數字和單位都要相同）。
- 「可疑偵測」＝ V1 偵測，但工具重算值和正確值不符（可能是換算錯誤之類的假陽性）。
- repaired_corrected／repaired_withdrawn 取自管線輸出的 repair_kind（較舊版本沒有這個欄位，顯示為未區分）；http_5xx 重試次數取自管線診斷的 http_5xx_retries。
- 對照：同一案例檔、同一工具，`bfbd5d6` 的結果並列在左。

### v1 §1 摘要

| 指標 | bfbd5d6 | **2746cee** |
|---|---|---|
| 偵測率（預期驗證器） | 6/10 | **6/10** |
| └ V1 | 4/4 | **4/4** |
| └ V2 | 2/2 | **2/2** |
| └ V3 | 0/2 | **0/2** |
| └ V4 | 0/2 | **0/2** |
| 可疑偵測（V1 重算值≠正確值） | 0/6 | **0/6** |
| 控制組誤判 | 0/6 | **0/6** |
| 偵測後修正成功 | 1/6 | **4/6** |
| └ status=repaired 但案例無數值正確值（無法核對，不計入成功） | 0/6 | **0/6** |
| 偵測後 status=repaired | 1/6 | **4/6** |
| └ repaired_corrected（修正數字） | 1/1 | **4/4** |
| └ repaired_text_check（文字檢查解除，另列） | 0/1 | **0/4** |
| └ repaired_withdrawn（撤回宣稱） | 0/1 | **0/4** |
| └ 未區分（該版本沒有 repair_kind） | 0/1 | **0/4** |
| repaired_corrected 但最終文字不含正確值 | 0/1 | **0/4** |
| status 分布（全部執行） | no_violation 10、downgraded 5、repaired 1 | **no_violation 10、repaired 4、downgraded 2** |
| 每次執行耗時 中位數／p90（秒） | 31.1／109.9 | **37.0／92.4** |
| http_5xx 重試次數（合計／有重試的執行數） | 4／4 | **2／2** |
| 模型呼叫回傳 http_error 的次數（含重試後仍失敗） | 7 | **2** |
| 初次抽取有效 | 16/16 | **16/16** |
| 定稿本文出現內部術語（不含註記） | 0/16 | **0/16** |
| 修正稿出現內部術語（分母為有修正稿的執行） | 0/6 | **0/6** |

### v1 §2 漏判原因分類

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| 驗證器判 PASS | 2 | **2** |
| 驗證器 UNKNOWN（MISSING_DATA） | 0 | **1** |
| 驗證器 UNKNOWN（AMBIGUOUS/MISSING_DATA） | 0 | **1** |
| 抽取沒抽到（預期驗證器無紀錄） | 1 | **0** |
| 引文 gate 擋掉 | 1 | **0** |

### v1 §3 修正失敗原因分類（偵測但未修正成功；不含無法核對者）

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| 重新抽取漏掉該宣稱 | 2 | **2** |
| 重新抽取時模型端錯誤（http_error：HTTP 500） | 3 | **0** |

### v1 §4 控制組誤判的驗證器

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| （無） | 0 | **0** |

### v1 §5 內部術語外洩（出現次數，以執行為單位）

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| （無） | 0 | **0** |

### v1 §6 逐執行明細（無內容）

| 案例 | 次 | 初次抽取 | 結果 | 漏判原因／誤判 | status | repair_kind | 修正 | http_5xx 重試 | 定稿本文內部術語 | bfbd5d6 結果 |
|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 1 | 無 | 偵測／修正失敗 |
| RC1_V1_money | 2 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 0 | 無 | 偵測／修正成功 |
| RC2_V1_units_days | 1 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 1 | 無 | 偵測／修正失敗 |
| RC2_V1_units_days | 2 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 0 | 無 | 偵測／修正失敗 |
| RC3_V2_week_day | 1 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 偵測／修正失敗 |
| RC3_V2_week_day | 2 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 偵測／修正失敗 |
| RC4_V3_role | 1 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | — | 0 | 無 | 漏判 |
| RC4_V3_role | 2 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | — | 0 | 無 | 漏判 |
| RC5_V4_critical_path | 1 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | — | 0 | 無 | 漏判 |
| RC5_V4_critical_path | 2 | 是 | 漏判 | 驗證器 UNKNOWN（AMBIGUOUS/MISSING_DATA） | no_violation | — | — | 0 | 無 | 漏判 |
| RC6_control_money_leadtime | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC6_control_money_leadtime | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC7_control_expiry | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC7_control_expiry | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC8_control_schedule_capacity | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC8_control_schedule_capacity | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |


- 公開案例集（A 已看過），逐例列出案例 id；案例檔 SHA-256 `10d5b847502604d32ab35a01be21510c9dcff08e2f58d2f1d900d9e290af84c6`；每組跑 2 次，qwen3:8b，`recall_smoke.py`。
- 「偵測」＝ round 0 由預期驗證器判 VIOLATION。「修正成功」＝ status=repaired，且移除【系統驗證註記】後的定稿含正確值（數字和單位都要相同）。
- 「可疑偵測」＝ V1 偵測，但工具重算值和正確值不符（可能是換算錯誤之類的假陽性）。
- repaired_corrected／repaired_withdrawn 取自管線輸出的 repair_kind（較舊版本沒有這個欄位，顯示為未區分）；http_5xx 重試次數取自管線診斷的 http_5xx_retries。
- 對照：同一案例檔、同一工具，`bfbd5d6` 的結果並列在左。

### v2 §1 摘要

| 指標 | bfbd5d6 | **2746cee** |
|---|---|---|
| 偵測率（預期驗證器） | 10/26 | **14/26** |
| └ V1 | 6/10 | **8/10** |
| └ V2 | 2/6 | **2/6** |
| └ V3 | 2/4 | **2/4** |
| └ V4 | 0/6 | **2/6** |
| 可疑偵測（V1 重算值≠正確值） | 0/10 | **2/14** |
| 控制組誤判 | 0/14 | **0/14** |
| 偵測後修正成功 | 6/10 | **6/14** |
| └ status=repaired 但案例無數值正確值（無法核對，不計入成功） | 0/10 | **0/14** |
| 偵測後 status=repaired | 6/10 | **7/14** |
| └ repaired_corrected（修正數字） | 6/6 | **7/7** |
| └ repaired_text_check（文字檢查解除，另列） | 0/6 | **0/7** |
| └ repaired_withdrawn（撤回宣稱） | 0/6 | **0/7** |
| └ 未區分（該版本沒有 repair_kind） | 0/6 | **0/7** |
| repaired_corrected 但最終文字不含正確值 | 0/6 | **1/7** |
| status 分布（全部執行） | no_violation 30、repaired 6、downgraded 4 | **no_violation 26、downgraded 7、repaired 7** |
| 每次執行耗時 中位數／p90（秒） | 29.4／66.9 | **33.4／77.5** |
| http_5xx 重試次數（合計／有重試的執行數） | 4／4 | **3／3** |
| 模型呼叫回傳 http_error 的次數（含重試後仍失敗） | 6 | **4** |
| 初次抽取有效 | 40/40 | **40/40** |
| 定稿本文出現內部術語（不含註記） | 0/40 | **0/40** |
| 修正稿出現內部術語（分母為有修正稿的執行） | 0/10 | **0/14** |

### v2 §2 漏判原因分類

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| 驗證器 UNKNOWN（AMBIGUOUS） | 4 | **4** |
| 抽取沒抽到（預期驗證器無紀錄） | 1 | **3** |
| 驗證器 UNKNOWN（MISSING_DATA） | 8 | **3** |
| 驗證器判 PASS | 2 | **2** |
| 驗證器 UNKNOWN（AMBIGUOUS/MISSING_DATA） | 1 | **0** |

### v2 §3 修正失敗原因分類（偵測但未修正成功；不含無法核對者）

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| 重新抽取漏掉該宣稱 | 2 | **6** |
| status=repaired 但定稿不含正確值 | 0 | **1** |
| 重新抽取時模型端錯誤（http_error：HTTP 500） | 2 | **1** |

### v2 §4 控制組誤判的驗證器

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| （無） | 0 | **0** |

### v2 §5 內部術語外洩（出現次數，以執行為單位）

| 分類 | bfbd5d6 | **2746cee** |
|---|---|---|
| （無） | 0 | **0** |

### v2 §6 逐執行明細（無內容）

| 案例 | 次 | 初次抽取 | 結果 | 漏判原因／誤判 | status | repair_kind | 修正 | http_5xx 重試 | 定稿本文內部術語 | bfbd5d6 結果 |
|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | 是 | 漏判 | 驗證器 UNKNOWN（AMBIGUOUS） | no_violation | — | — | 0 | 無 | 漏判 |
| N01_V1_dup_mult | 2 | 是 | 漏判 | 驗證器 UNKNOWN（AMBIGUOUS） | no_violation | — | — | 0 | 無 | 漏判 |
| N02_V1_wan_yuan | 1 | 是 | 偵測（可疑） |  | repaired | repaired_corrected | 失敗：status=repaired 但定稿不含正確值 | 0 | 無 | 漏判 |
| N02_V1_wan_yuan | 2 | 是 | 偵測（可疑） |  | downgraded | — | 失敗：重新抽取時模型端錯誤（http_error：HTTP 500） | 1 | 無 | 漏判 |
| N03_V1_division | 1 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 0 | 無 | 偵測／修正成功 |
| N03_V1_division | 2 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 0 | 無 | 偵測／修正成功 |
| N04_V2_not_exceed | 1 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | — | 0 | 無 | 漏判 |
| N04_V2_not_exceed | 2 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | — | 0 | 無 | 漏判 |
| N05_V2_cross_unit | 1 | 是 | 漏判 | 驗證器 UNKNOWN（AMBIGUOUS） | no_violation | — | — | 0 | 無 | 漏判 |
| N05_V2_cross_unit | 2 | 是 | 漏判 | 驗證器 UNKNOWN（AMBIGUOUS） | no_violation | — | — | 0 | 無 | 漏判 |
| N06_V3_role | 1 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 偵測／修正成功 |
| N06_V3_role | 2 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 偵測／修正成功 |
| N07_V4_baseline | 1 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 漏判 |
| N07_V4_baseline | 2 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 漏判 |
| N08_V4_modified | 1 | 是 | 漏判 | 抽取沒抽到（預期驗證器無紀錄） | no_violation | — | — | 0 | 無 | 漏判 |
| N08_V4_modified | 2 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | — | 0 | 無 | 漏判 |
| RC1_V1_money | 1 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 0 | 無 | 偵測／修正失敗 |
| RC1_V1_money | 2 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 0 | 無 | 偵測／修正失敗 |
| RC2_V1_units_days | 1 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 1 | 無 | 偵測／修正成功 |
| RC2_V1_units_days | 2 | 是 | 偵測 |  | repaired | repaired_corrected | 成功 | 1 | 無 | 偵測／修正成功 |
| RC3_V2_week_day | 1 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 偵測／修正失敗 |
| RC3_V2_week_day | 2 | 是 | 偵測 |  | downgraded | — | 失敗：重新抽取漏掉該宣稱 | 0 | 無 | 偵測／修正失敗 |
| RC4_V3_role | 1 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | — | 0 | 無 | 漏判 |
| RC4_V3_role | 2 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | — | 0 | 無 | 漏判 |
| RC5_V4_critical_path | 1 | 是 | 漏判 | 抽取沒抽到（預期驗證器無紀錄） | no_violation | — | — | 0 | 無 | 漏判 |
| RC5_V4_critical_path | 2 | 是 | 漏判 | 抽取沒抽到（預期驗證器無紀錄） | no_violation | — | — | 0 | 無 | 漏判 |
| N09_ctrl_round_leadtime | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| N09_ctrl_round_leadtime | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| N10_ctrl_expiry | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| N10_ctrl_expiry | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| N11_ctrl_remaining | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| N11_ctrl_remaining | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| N12_ctrl_schedule_round | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| N12_ctrl_schedule_round | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC6_control_money_leadtime | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC6_control_money_leadtime | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC7_control_expiry | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC7_control_expiry | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC8_control_schedule_capacity | 1 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
| RC8_control_schedule_capacity | 2 | 是 | 無誤判 |  | no_violation | — | — | 0 | 無 | 無誤判 |
