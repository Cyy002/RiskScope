# 隱藏驗收集 v3 recall 結果（ref 471fde07bfce43db3346eed6f4d424b0e654896d）

- 本報告**只含統計與分類**：不含任何題目、文件、草稿或宣稱文字，也不含案例中的數字。案例以「預期驗證器 #序號」標示。
- 案例檔在 repo 外（SHA-256 `6a66a255645a71b1edbc5ee325da411f985dcc04e66347c8048c96941e10168c`），原始輸出也在 repo 外；每組跑 2 次，qwen3:8b，`recall_smoke.py --cases-file`。
- 「偵測」＝ round 0 由預期驗證器判 VIOLATION。「修正成功」＝ status=repaired，且移除【系統驗證註記】後的定稿含正確值（數字和單位都要相同）。
- 「可疑偵測」＝ V1 偵測，但工具重算值和正確值不符（可能是換算錯誤之類的假陽性）。

## 1. 摘要

| 指標 | 結果 |
|---|---|
| 偵測率（預期驗證器） | **12/22** |
| └ V1 | 6/8 |
| └ V2 | 4/6 |
| └ V3 | 2/4 |
| └ V4 | 0/4 |
| 可疑偵測（V1 重算值≠正確值） | 0/12 |
| 控制組誤判 | **0/10** |
| 偵測後修正成功 | **4/12** |
| 初次抽取有效 | 31/32 |
| 定稿本文出現內部術語（不含註記） | 0/32 |
| 修正稿出現內部術語 | 0/12（分母為有修正稿的執行） |

## 2. 漏判原因分類

| 分類 | 次數 |
|---|---|
| 驗證器 UNKNOWN（MISSING_DATA） | 5 |
| 驗證器判 PASS | 4 |
| 初次抽取無效（json_parse） | 1 |

## 3. 修正失敗原因分類（偵測但未修正成功）

| 分類 | 次數 |
|---|---|
| 重新抽取漏掉該宣稱 | 5 |
| 修正後仍判 VIOLATION | 2 |
| 重新抽取不完整（有丟棄項） | 1 |

## 4. 控制組誤判的驗證器

| 分類 | 次數 |
|---|---|
| （無） | 0 |

## 5. 內部術語外洩（出現次數，以執行為單位）

| 分類 | 次數 |
|---|---|
| （無） | 0 |

## 6. 逐執行明細（無內容）

| 案例 | 次 | 初次抽取 | 結果 | 漏判原因／誤判 | status | 修正 | 定稿本文內部術語 |
|---|---|---|---|---|---|---|---|
| V1 #1 | 1 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | 無 |
| V1 #1 | 2 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | 無 |
| V1 #2 | 1 | 是 | 偵測 |  | repaired | 成功 | 無 |
| V1 #2 | 2 | 是 | 偵測 |  | repaired | 成功 | 無 |
| V1 #3 | 1 | 是 | 偵測 |  | downgraded | 失敗：重新抽取不完整（有丟棄項） | 無 |
| V1 #3 | 2 | 是 | 偵測 |  | downgraded | 失敗：重新抽取漏掉該宣稱 | 無 |
| V1 #4 | 1 | 是 | 偵測 |  | repaired | 成功 | 無 |
| V1 #4 | 2 | 是 | 偵測 |  | repaired | 成功 | 無 |
| V2 #1 | 1 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | 無 |
| V2 #1 | 2 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | 無 |
| V2 #2 | 1 | 是 | 偵測 |  | downgraded | 失敗：重新抽取漏掉該宣稱 | 無 |
| V2 #2 | 2 | 是 | 偵測 |  | downgraded | 失敗：重新抽取漏掉該宣稱 | 無 |
| V2 #3 | 1 | 是 | 偵測 |  | downgraded | 失敗：修正後仍判 VIOLATION | 無 |
| V2 #3 | 2 | 是 | 偵測 |  | downgraded | 失敗：修正後仍判 VIOLATION | 無 |
| V3 #1 | 1 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | 無 |
| V3 #1 | 2 | 是 | 漏判 | 驗證器判 PASS | no_violation | — | 無 |
| V3 #2 | 1 | 是 | 偵測 |  | downgraded | 失敗：重新抽取漏掉該宣稱 | 無 |
| V3 #2 | 2 | 是 | 偵測 |  | downgraded | 失敗：重新抽取漏掉該宣稱 | 無 |
| V4 #1 | 1 | 否 | 漏判 | 初次抽取無效（json_parse） | extraction_invalid | — | 無 |
| V4 #1 | 2 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | 無 |
| V4 #2 | 1 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | 無 |
| V4 #2 | 2 | 是 | 漏判 | 驗證器 UNKNOWN（MISSING_DATA） | no_violation | — | 無 |
| 控制 #1 | 1 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #1 | 2 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #2 | 1 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #2 | 2 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #3 | 1 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #3 | 2 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #4 | 1 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #4 | 2 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #5 | 1 | 是 | 無誤判 |  | no_violation | — | 無 |
| 控制 #5 | 2 | 是 | 無誤判 |  | no_violation | — | 無 |
