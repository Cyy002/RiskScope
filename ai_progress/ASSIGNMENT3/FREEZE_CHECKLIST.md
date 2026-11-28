# 作業三凍結前檢查清單（草稿）

- 文件狀態：**草稿**，由 Claude A 在包 8 撰寫、包 9/10/11/12 更新，供顧問／使用者在真正執行
  `PREREGISTRATION.md`（分支 `a3/runner`）§1.5 的「凍結 tag」之前核對。本文件本身**不是**凍結
  宣告，只列出要確認的項目；打勾／填值由顧問或使用者在實際執行凍結時完成。第 7 節是包 12 新增
  的逐項完成／未完成總表。
- 範圍：`a3/advice-verify` 分支（`app/advice_verify.py`／`app/chat.py`／`app/reasoning.py`／
  `app/config.py`／`app/llm_client.py` 的 advice-verify 相關改動），main 仍為
  `822b9f96ca0681ec95a2300adc7337f6061f657f`，未推送、未改動。

## 1. 測試數

| 項目 | 本次（包 12，commit 〔待填：凍結時填入，候選 `2be6c15`〕） |
|---|---|
| `pytest -q -k "not opportunistic"` 結果 | 608 passed, 2 deselected, 0 failed, 0 xfailed |
| skip 原因 | 只能是「Ollama 不可連」；若有其他 skip 原因須說明 |
| advice-verify 專用測試檔 | `tests/test_advice_verify.py`、`_2c.py`、`_chat.py`、`_package3.py`、
  `_pipeline_c.py`、`_recall_package5.py`、`_package6.py`、`_package6b.py`、`_package7.py`、
  `_package8.py`、`_package9.py`、`_package10.py`、`_package11.py`、`_package12.py`、
  `_review_b_r2.py`、`_review_b_r3.py`、`_robustness.py`（共 17 個檔） |
| R4（不可回退）測試 | `tests/test_advice_verify_pipeline_c.py` 的 R4 系列、`test_advice_verify_package8.py`
  的 R4 相關測試，須全數通過 |
| 反誤判（anti-false-positive）測試 | `test_advice_verify.py`／`_package3.py`／`_recall_package5.py` 的
  RC1–RC8／控制組系列，須全數通過 |

## 2. flag-off 等價性

- 工具：`ai_progress/ASSIGNMENT3/day1/flag_off_equiv.py`，比對 `822b9f9` 與凍結 commit。包 10
  新增兩個不替換 `llm_client.call_ollama` 的真實情境（模型回 500、逾時），見 B7。
- 歷史記錄（每包各一份，皆為零差異）：`FLAG_OFF_EQUIV_5.md`、`_6.md`、`_6b.md`、`_7.md`、`_8.md`、
  `_8b.md`（包 8 的數字格式小修）、`_9.md`、`_10.md`、`_11.md`、`_12.md`（位於
  `ai_progress/ASSIGNMENT3/day1/`）。**截至包 12（`2be6c15`）皆為零差異。**
- 凍結前最後一次：〔待填：若凍結 commit 不是 `2be6c15`，對最終凍結 commit 重跑一次，結果必須
  是零差異，寫入 `day1/FLAG_OFF_EQUIV_<凍結短hash>.md`〕。

## 3. 已知限制（需在凍結文件中一併揁露）

1. **V4（關鍵路徑）偵測率仍是四個驗證器中最低的，且長期為 0**：隱藏集 v3 從包 9 到包 12 連續
   四包都是 0/4（唯一例外是包 7 的 3/4，package 9 的 `NUM_CTX_STUDY.md`／`V4_REGRESSION_COMPARE.md`
   已確認那次很可能只是取樣變異，不是設定或程式差異）；本 agent 自己可見的 RC5/N07/N08 在包 11
   的真模型驗證（`RECALL_11.md`／`RECALL_V2_11.md`）也是 0/8。包 12 診斷（只記錄，未改規則）：
   逐例原始輸出顯示漏判集中在兩種情形——(a) 抽取完全沒有產生 V4 紀錄（`tasks[]`／
   `claims_meets_deadline` 等欄位被省略或格式不符驗證器期待的 schema，而非抽取模型故意不回答）；
   (b) 驗證器判 `UNKNOWN(MISSING_DATA)`／`UNKNOWN(AMBIGUOUS)`（期限或前置關係的來源沒有被
   grounding confirm，或 `claims_meets_deadline_draft_quote` 沒有通過 `_draft_supports`）。兩種
   情形都是「抽取忠實度／完整度」問題，不是 `verify_v4_critical_path()` 本身的計算錯誤——
   `app/reasoning.py`／`verify_v4_critical_path()` 自包 7 起逐行比對零差異，且 V4 的任務圖抽取
   明顯比 V1 的單一算式更複雜，更容易被模型漏填。修正成功率（status=repaired 且定稿含正確值）
   至今仍尚未在真模型上觀察到非零案例。
2. **定向重新抽取（包 7）與文字檢查解除（包 8）目前只支援 V1/V2/V3 的部分場景**；V4 的宣稱是
   整個任務圖，沒有對應的「單一數值替換」或「單一宣稱定向確認」機制。
3. **`_v1_enforce_result_fidelity`／`_v2_enforce_side_fidelity`／文字檢查解除的「關鍵詞」比對是
   逐字比對**，不耐受修正稿改寫措辭（例如「約為」改成「應為」）；只有在修正稿只替換數字、
   不改寫周圍文字時才會生效——這是刻意的保守設計（寧可不解除，不可誤解除），但代表修正成功
   率仍有改善空間。包 11 的 N5 修法已放寬數字正規化（千分位、省略「元」、`.0`），但措辭層級
   的改寫仍不耐受。
4. **HTTP 5xx 重試只處理 Ollama 自身回傳的伺服器錯誤**，若 Ollama 行程本身當掉或埠口不通，仍
   落在既有的 `connection_error`／`timeout` 分類，不會觸發這次新增的退避重試。
5. **真模型驗證皆為單次或少次抽樣**（recall v1/v2 多為每題 1–2 次），模型本身的隨機性意味著
   同一題目在不同次執行可能出現不同結果（詳見各 `RECALL_*.md` 的「備註」）；`PREREGISTRATION.md`
   §1.3 的縮減規則（回歸組每版本 2 輪、盲測組 3 輪）是為了用多輪平均稀釋這個變異，本文件的
   單次 recall smoke 結果不能取代正式實驗。
6. **V2 的文字檢查解除（包 9 新增的換算值要求）目前只認得 `time` 維度**（週/天/月/年等），
   因為 `verify_v2_comparisons()` 的 canonical 單位只有這個維度能無歧義地還原成一個顯示值；
   金額（元/萬元/萬）等跨維度比較仍只檢查「兩個原始文字＋反向關係詞同句」，沒有換算值要求。
7. **V1 的 PASS 現在要求 `_draft_supports`（包 10 B3），但同樣的要求只套用在 V1**：曾嘗試套用到
   V2 的 PASS，但 V2 的 PASS 常在沒有 `draft_text` 的情境下被呼叫（例如純粹對帳本核驗比較），
   加上要求會讓 4 個既有測試失敗且沒有對應的可利用性證明，因此包 10 已還原、未套用；V3 的
   PASS（角色核驗）結構上也沒有等效的「宣稱引文」欄位，從未嘗試套用。
8. **V1 的雙重單位換算防護（包 12）只偵測「公式中有 `*`／`/` 緊接一個數字常數」且「輸入宣告
   的單位不只一種」兩個條件同時成立的情形**；若模型用一個額外的具名變數存放換算係數（例如
   `formula: "a + c"`、另外宣告 `c` 的 `value` 就是已換算好的數字，而非直接寫在公式裡的常數），
   這個偵測抓不到，仍可能雙重換算。目前沒有已知真模型案例觸發這個殘留風險。
9. **跨量級的文字檢查比對仍不支援**（例如草稿寫「250,000元」而正確值的單位是「25萬元」）——
   這是數值本身需要換算才能比對，而非單純的千分位／省略單位／`.0` 正規化，包 11 的 N5 修法
   明確排除在範圍外（見 `day1/RECALL_V2_11.md` 的 N02 案例）。
10. **`a3/runner` 的 `recall_stats_report.py` 工具沒有 `repaired_text_check` 的統計桶**
    （Claude B 的 r3 審查 N4；`app/chat.py` 本身的 `repair_kind` 分類正確，只是該報表工具的第三桶
    只收「沒有 `repair_kind`」，`repaired_text_check` 的案例會在報表裡憑空消失）。這是 `a3/runner`
    分支上的報告工具，不在 `a3/advice-verify` 的檔案範圍內，本 agent 未修改；若要修正需另外在
    `a3/runner` 上處理。

## 4. 設定值（凍結時應與本清單一致，如有變動需說明理由）

| 設定 | 值 | 檔案 |
|---|---|---|
| `RS_ADVICE_VERIFY` | 環境變數控制，預設關閉 | `app/config.py` |
| `ADVICE_MAX_REPAIR_ROUNDS` | 2 | `app/config.py` |
| `ADVICE_MAX_LLM_CALLS` | 6 | `app/config.py` |
| `ADVICE_BUDGET_SECONDS` | 420 | `app/config.py` |
| `ADVICE_MIN_CALL_SECONDS` | 60 | `app/config.py` |
| `ADVICE_OLLAMA_NUM_CTX`（包 8 新增，包 9 改回） | `None`（不傳 `options`，與草稿呼叫同形狀；
  見 `day1/NUM_CTX_STUDY.md`） | `app/config.py` |
| `ADVICE_HTTP_5XX_RETRY_BACKOFF_SECONDS`（包 8 新增） | 2.0 | `app/config.py` |
| `V1_RESULT_TOLERANCE` | 0.01（1%） | `app/advice_verify.py` |
| `V1_SCALE_ANOMALY_FACTOR`（包 6b 新增） | 1000 | `app/advice_verify.py` |
| `V4_SCHEDULE_TOLERANCE` | `Decimal('1e-9')` | `app/advice_verify.py` |
| `_DRAFT_QUOTE_MIN_LENGTH` | 6 | `app/advice_verify.py` |

- **包 12 確認**：`git show 2be6c15 -- app/advice_verify.py` 未新增任何模組層級設定常數
  （雙重換算防護 `_var_has_embedded_scale_factor()` 是結構性檢查，不含可調門檻值），本節
  表格不需更新。

## 5. 與 `PREREGISTRATION.md`（分支 `a3/runner`）的一致性

- §1.4「After」列的凍結 tag／commit hash 目前仍是〔待填〕——本文件撰寫時（commit
  〔待填：凍結時填入〕）尚未指定正式凍結點；若凍結點就是本包的 HEAD，請在此處填入。
- §1.4 的 `ADVICE_BUDGET_SECONDS`／`ADVICE_MIN_CALL_SECONDS` 與本清單第 4 節一致（420s／60s）。
- §1.3 的縮減規則依據 `SMOKE_2c.md` 的抽取呼叫中位數（68.6s）；包 8 曾新增
  `ADVICE_OLLAMA_NUM_CTX=8192`，包 9 的 `day1/NUM_CTX_STUDY.md` 實測發現它會讓 Ollama 在每次
  草稿→管線呼叫邊界重新載入模型，耗時中位數反而比不設 `num_ctx` 慢約 28%（52.8s vs 41.3s）、
  且沒有偵測率的回報——包 9 已改回 `None`（與草稿呼叫同形狀，等同包 7 之前的行為），耗時分佈
  因此應與 `SMOKE_2c.md`／包 7 當時量測的分佈一致，**§1.3 的縮減規則不需要因為這個設定重新
  驗證**（此項在包 8 提出、包 9 已解決，從第 6 節移除）。5xx 退避重試仍會在真正觸發時額外
  增加約 2 秒（`ADVICE_HTTP_5XX_RETRY_BACKOFF_SECONDS`），但包 9 的研究顯示 5xx 發生率與
  `num_ctx` 設定無關（三種設定都是 12 次裡 3～4 次），屬於既有的、與本次改動無關的基線雜訊。
- §2 M5/M6/M7 的「只報告、不設門檻」與本專案 advice-verify 的 `summarize()`／`per_round`
  診斷欄位已有對應資料來源，凍結後可直接餵給 §4 的評分流程，無需額外轉換。

## 6. 待使用者／顧問裁定事項

1. **是否接受目前的 V4 偵測率／修正成功率作為凍結基準**，或要求再投入一包處理 V4 專屬問題
   （見第 3 節第 1、2 條）後才凍結——包 9–12 連續四包的隱藏集都是 0/4，包 12 的診斷顯示漏判
   集中在「抽取沒抽到 V4 紀錄」與「期限／前置來源未 ground」兩類，屬抽取完整度問題，不是
   `verify_v4_critical_path()` 計算錯誤；**建議增加 V4 案例的真模型重跑次數**（例如每案例
   5～10 次而非 1～2 次）以確認是否單純是任務圖抽取複雜度造成的穩定低偵測，而非再猜測程式
   修法。
2. **凍結 tag 的確切 commit**：是否就是本包（包 12，`2be6c15`，程式）／其文件 commit 完成時的
   HEAD，還是要等顧問另外安排的 v3 複驗（hidden set）通過後才正式凍結。
3. **是否需要為 V2/V3 的修正迴圈增加類似 V1 的「arithmetic_consistent」式跨輪解除規則**，目前
   V2/V3 的修正成功率仍明顯低於 V1（見各包 `RECALL_*.md` 的逐組明細）。
4. **V2 文字檢查的換算值要求是否需要擴及金額（元/萬元/萬）等其他維度**（見第 3 節第 6 條）。
5. **V1 雙重單位換算防護（包 12）的偵測範圍是否足夠**，或需要擴及「換算係數存在具名變數」的
   情形（見第 3 節第 8 條）——目前沒有已知真模型案例觸發這個殘留風險，屬預防性議題。
6. **`a3/runner` 的 `recall_stats_report.py` 缺 `repaired_text_check` 統計桶**（見第 3 節第 10
   條）是否需要請 Claude C 在 `a3/runner` 上修正，使未來的隱藏集報告不會漏算這個分類。

## 7. 包 12 逐項完成／未完成總表

| 項目 | 狀態 | 證據（commit／報告檔） |
|---|---|---|
| R4 等級：封住 B1–B7 的違規解除漏洞（包 10） | ✅ 完成 | `2746cee`；`tests/test_advice_verify_review_b_r2.py` 10 項全部移除 xfail |
| R4 等級：封住 N1–N3 的違規解除漏洞（包 11） | ✅ 完成 | `a5583e5`；`tests/test_advice_verify_review_b_r3.py` 3 項全部移除 xfail |
| B4：V1 混合單位加總誤判（週＋天等） | ✅ 完成 | `2746cee`；`tests/test_advice_verify_package10.py` |
| N02：萬元/元混用的數字命名變數換算錯誤（優先 0） | ✅ 完成 | `a5583e5`；`tests/test_advice_verify_package11.py` 的 N02 原始抽取回歸測試 |
| 包 12 優先 0：V1 雙重單位換算（公式自帶換算係數＋逐輸入換算） | ✅ 完成 | `2be6c15`；`tests/test_advice_verify_package12.py` |
| B6：註記浮點雜訊 | ✅ 完成 | `2746cee`；`_format_display_number()`／`_declared_scale()` 的 `round(...,10)` |
| B7：flag-off 對 `llm_client` 的非 200 診斷欄位零差異 | ✅ 完成 | `2746cee`；`FLAG_OFF_EQUIV_10.md`（含真實 500／逾時情境） |
| N5/N6：text_check／`_draft_supports` 數字正規化 | ✅ 完成 | `a5583e5`；`tests/test_advice_verify_package11.py` |
| flag-off 等價性（每包） | ✅ 完成 | `FLAG_OFF_EQUIV_10.md`／`_11.md`／`_12.md`，皆零差異 |
| pytest 全綠（`-k "not opportunistic"`） | ✅ 完成 | 包 12：608 passed, 2 deselected, 0 failed |
| 真模型 recall v1/v2（包 10、11） | ✅ 完成 | 包 10：`a3/runner` 的 `RECALL_V12_2746cee.md`（由 claude-c 代跑，A 當時額度已用盡）；包 11：`day1/RECALL_11.md`／`_V2_11.md`（A 自己跑） |
| 真模型 recall v1/v2（本包，包 12） | ✅ 完成 | `2be6c15`；A 自己跑（Ollama 一次一個工作）；`day1/RECALL_12.md`（v1 偵測 6/10，與 a5583e5 持平）／`_V2_12.md`（v2 偵測 10/26；控制組誤判 0/14、0/6，無新增誤判） |
| smoke（generic 5 題，包 10、11） | ✅ 完成 | `SMOKE_11.md`（包 10 的 smoke 由 claude-c 代跑路徑未落地獨立檔名，已併入其包 10 文件 commit `10fbaab`） |
| smoke（本包，包 12） | ✅ 完成 | `day1/SMOKE_12.md`：5/5 no_violation、0 VIOLATION、0 http_error |
| 隱藏集 v3 複驗（Claude C，包 10、11） | ✅ 完成 | `a3/runner`：`RECALL_V3_2746cee.md`（`42ac8e6`）／`RECALL_V3_a5583e5.md`（`be059fb`） |
| 隱藏集 v3 複驗（本包，包 12） | ⬜ 未開始 | 需顧問另外安排 Claude C 對 `2be6c15` 執行；本檔與 `RESULTS_TABLES.md` 皆未填入任何推測數字 |
| V4 偵測率提升 | ⬜ 未處理（刻意） | 見第 3 節第 1 條、第 6 節第 1 條——只診斷、不為提高偵測放寬設計 |
| V2/V3 跨輪解除規則對齊 V1 | ⬜ 未處理 | 見第 6 節第 3 條，待裁定是否投入 |
| V2 文字檢查換算值擴及金額維度 | ⬜ 未處理 | 見第 6 節第 4 條，待裁定是否投入 |
| `a3/runner` 報表工具的 `repaired_text_check` 統計桶 | ⬜ 未處理（分支外） | 見第 6 節第 6 條，不在 `a3/advice-verify` 檔案範圍 |
| `ai_progress/ASSIGNMENT3/report/RESULTS_TABLES.md` | ✅ 完成 | 本包新增，見該檔 |
| 正式凍結 tag／commit 指定 | ⬜ 待使用者／顧問裁定 | 見第 6 節第 2 條 |
