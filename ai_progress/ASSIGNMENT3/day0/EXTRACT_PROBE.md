# 方案抽取可行性探測（Day-0，5 題，qwen3:8b，單次固定提示詞 + 失敗重試 1 次）

腳本：`ai_progress/ASSIGNMENT3/day0/extract_probe.py`
原始輸出（每次呼叫的完整提示詞與模型原始回覆）：`ai_progress/ASSIGNMENT3/day0/extract_probe.json`
彙總數字：`ai_progress/ASSIGNMENT3/day0/extract_probe_summary.json`
stdout：`ai_progress/ASSIGNMENT3/day0/extract_probe_stdout.txt`

輸入：步驟 3（Before 延遲量測）產生的 5 份 `raw_model_reply`，加上對應題目的 `question`、`documents`（**不含 rubric**）。
呼叫方式：直接呼叫 `POST {OLLAMA_URL}/api/generate`（`think: false`，`keep_alive: 10m`，與 `app/llm_client.py` 的設定一致，但本探測腳本未 import 該模組，只用 httpx 自行呼叫，以遵守「只可 import app.ledger、app.binding」的限制）。只讀 import 了 `app.ledger`、`app.binding`（實際未呼叫其中任何函式，僅作存在性確認）。

## 1. JSON 合法率

| 題目 | 第 1 次嘗試 | 是否需要重試 | 解析方式 | 呼叫耗時 (s) |
|---|---|---|---|---|
| BB03 | 合法 | 否 | direct | 25.009 |
| BB08 | 合法 | 否 | direct | 36.894 |
| BB09 | 合法 | 否 | direct | 14.565 |
| BB12 | 合法 | 否 | direct | 17.770 |
| BB15 | 合法 | 否 | direct | 35.351 |

**JSON 合法數：5/5**（來源：`extract_probe_summary.json.valid_json_count` / `total_cases`）。5 題皆在第 1 次嘗試即產出可直接 `json.loads` 的合法 JSON（`parse_method = "direct"`，無需重試、無需從 code fence 或大括號子字串救回）。

## 2. 必填欄位完整率

**76/76 = 100%**（來源：`extract_probe_summary.json.field_completeness_present` / `field_completeness_required`）。
每個 `options[]` 物件的 8 個欄位（id, summary, actions, claims_feasible, quantities, comparisons, tasks, assumptions）與每個 `hard_constraints[]` 物件的 2 個欄位（text, source_quote）在 5 題、所有抽取出的物件中全部有值（非 None、非空字串；空陣列 `[]` 視為「有值」，因為 schema 允許無內容時輸出空陣列）。

逐題明細（來源：`extract_probe_stdout.txt`，格式 `present/required`）：

| 題目 | 欄位完整度 |
|---|---|
| BB03 | 16/16 |
| BB08 | 24/24 |
| BB09 | 10/10 |
| BB12 | 8/8 |
| BB15 | 18/18 |

## 3. source_quote 逐字命中率

**11/28 = 39.3%**（來源：`extract_probe_summary.json.source_quote_hits` / `source_quote_total`；逐題明細於 `extract_probe_stdout.txt`）：

| 題目 | 命中/總數 |
|---|---|
| BB03 | 5/5 |
| BB08 | 4/8 |
| BB09 | 0/3 |
| BB12 | 1/4 |
| BB15 | 1/8 |

判定方式：對每個 `quantities[].source_quote` 與 `hard_constraints[].source_quote`，檢查該字串是否為該題 `question + 所有 documents.body` 串接文字的子字串（Python `in` 運算子，完全比對，不做空白/標點正規化）。

命中率偏低的來源可分兩類（已人工抽查 `extract_probe.json` 確認，見下節）：
- **數值 quantities 的 source_quote**：模型常把文件中的原始寫法重新格式化後當作「引用」，例如 BB12 文件原文是「抽樣 n=50，允收數 c=1」，模型卻輸出 `"抽樣數 n = 50"`（多了空格與「數」字），因而不算逐字命中；BB15 文件是「電池標稱 3.7V、5000mAh」，模型輸出 `"電池標稱容量：5000mAh"`（換了措辭）。
- **hard_constraints 的 source_quote**：這裡抽取出的多半不是原文引用，而是模型對「缺什麼資料／衝突是什麼」的摘要句（例如 BB09 的 `"無資料量、查詢型態、停機窗口、預算與遷移期限"`），文件裡根本沒有這段逐字文字——模型把 `text` 和 `source_quote` 混用了，等於同一句話填了兩次。
- 另外，BB15 的部分 quantities（如 `"電池總能量 = 3.7V × 5Ah = 18.5Wh"`）本身是模型推導出的計算式，不是文件裡的原文，被放進 `source_quote` 欄位在定義上就不可能逐字命中。

## 4. 每次呼叫時間

5 次呼叫（皆第 1 次嘗試成功，無第 2 次重試呼叫）：25.009, 36.894, 14.565, 17.770, 35.351 秒。
**中位數：25.009 秒**（來源：`extract_probe_summary.json.median_call_time_seconds`）。
最大值：36.894 秒（BB08）。

## 5. 結論（僅限可行性，不含內容正確性判斷）

- JSON 格式可行性高：5/5 一次就合法，顯示目前固定提示詞配合 `think:false` 足以讓 qwen3:8b 穩定輸出合法 JSON，未觸發重試路徑（因此「重試 1 次」的程式碼路徑本次未被實際執行，僅確認程式存在、邏輯正確）。
- 必填欄位完整率 100%，顯示 schema 要求的欄位本身對模型不難滿足。
- source_quote 的「逐字可追溯性」是目前最弱的一環（39.3%），且弱點集中在 `hard_constraints[].source_quote`（偏向摘要而非引用）與被重新格式化的數值引用。若作業三要依賴 source_quote 做自動化的「是否捏造數字」檢查，目前的提示詞不夠可靠。

## 6. 提示詞可能的改進方向（僅記錄想法，本次未實作、未修改提示詞重跑）

- 明確要求「source_quote 必須是字元級逐字複製，若找不到完全對應的原文片段就把該欄位留空字串，不要意譯或重新排版」，並給一個反例（如「不要把『n=50』寫成『抽樣數 n = 50』」）。
- 對 `hard_constraints[].source_quote`，可以考慮拆成兩個欄位：`text`（模型的摘要/判斷）與 `source_quote`（可為空，僅在真的有逐字依據時填寫），避免兩者被填入相同內容。
- 可以在抽取前對 `question`/`documents` 做分詞或提供「原文可引用片段清單」，讓模型從清單中選取而非自由生成，從根本上保證逐字性。
- 以上皆為日後可嘗試的方向，依任務規則本次不展開驗證。
