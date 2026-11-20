# 作業三凍結前檢查清單（草稿）

- 文件狀態：**草稿**，由 Claude A 在包 8 撰寫、包 9/10/11 更新，供顧問／使用者在真正執行
  `PREREGISTRATION.md`（分支 `a3/runner`）§1.5 的「凍結 tag」之前核對。本文件本身**不是**凍結
  宣告，只列出要確認的項目；打勾／填值由顧問或使用者在實際執行凍結時完成。
- 範圍：`a3/advice-verify` 分支（`app/advice_verify.py`／`app/chat.py`／`app/reasoning.py`／
  `app/config.py`／`app/llm_client.py` 的 advice-verify 相關改動），main 仍為
  `822b9f96ca0681ec95a2300adc7337f6061f657f`，未推送、未改動。

## 1. 測試數

| 項目 | 本次（包 11，commit 〔待填：凍結時填入〕） |
|---|---|
| `pytest -q -k "not opportunistic"` 結果 | 599 passed, 2 deselected, 0 failed, 0 xfailed |
| skip 原因 | 只能是「Ollama 不可連」；若有其他 skip 原因須說明 |
| advice-verify 專用測試檔 | `tests/test_advice_verify.py`、`_2c.py`、`_chat.py`、`_package3.py`、
  `_pipeline_c.py`、`_recall_package5.py`、`_package6.py`、`_package6b.py`、`_package7.py`、
  `_package8.py`、`_package9.py`、`_package10.py`、`_package11.py`、`_review_b_r2.py`、
  `_review_b_r3.py`、`_robustness.py`（共 16 個檔） |
| R4（不可回退）測試 | `tests/test_advice_verify_pipeline_c.py` 的 R4 系列、`test_advice_verify_package8.py`
  的 R4 相關測試，須全數通過 |
| 反誤判（anti-false-positive）測試 | `test_advice_verify.py`／`_package3.py`／`_recall_package5.py` 的
  RC1–RC8／控制組系列，須全數通過 |

## 2. flag-off 等價性

- 工具：`ai_progress/ASSIGNMENT3/day1/flag_off_equiv.py`，比對 `822b9f9` 與凍結 commit。
- 歷史記錄（每包各一份，皆為零差異）：`FLAG_OFF_EQUIV_5.md`、`_6.md`、`_6b.md`、`_7.md`、`_8.md`、
  `_8b.md`（包 8 的數字格式小修）、`_9.md`（位於 `ai_progress/ASSIGNMENT3/day1/`）。
- 凍結前最後一次：〔待填：對凍結 commit 重跑一次，結果必須是零差異，寫入
  `day1/FLAG_OFF_EQUIV_<凍結短hash>.md`〕。

## 3. 已知限制（需在凍結文件中一併揁露）

1. **V4（關鍵路徑）偵測率仍是四個驗證器中最低的，且波動明顯**：包 9 用
   `day1/num_ctx_study.py` 對 RC5/N07/N08 各跑 6 次（3 種 `num_ctx` 設定 × 2 次），偵測率在
   0/6～1/6 之間，三種設定幾乎沒有差異；`app/reasoning.py`／`verify_v4_critical_path()` 在
   包 7、包 8 之間逐行比對零差異——因此 C 的隱藏集 v3 觀察到的「3/4 → 0/4」很可能主要是
   qwen3:8b 本身取樣隨機性（temperature=0.6）在極小樣本（2 案例 × 2 次）上的波動，而非程式
   退步；真正能降低這個波動的做法是**增加樣本數**，不是調整設定值（見第 6 節）。修正成功率
   （status=repaired 且定稿含正確值）至今仍尚未在真模型上觀察到非零案例。
2. **定向重新抽取（包 7）與文字檢查解除（包 8）目前只支援 V1/V2/V3 的部分場景**；V4 的宣稱是
   整個任務圖，沒有對應的「單一數值替換」或「單一宣稱定向確認」機制。
3. **`_v1_enforce_result_fidelity`／`_v2_enforce_side_fidelity`／文字檢查解除的「關鍵詞」比對是
   逐字比對**，不耐受修正稿改寫措辭（例如「約為」改成「應為」）；只有在修正稿只替換數字、
   不改寫周圍文字時才會生效——這是刻意的保守設計（寧可不解除，不可誤解除），但代表修正成功
   率仍有改善空間。
4. **HTTP 5xx 重試只處理 Ollama 自身回傳的伺服器錯誤**，若 Ollama 行程本身當掉或埠口不通，仍
   落在既有的 `connection_error`／`timeout` 分類，不會觸發這次新增的退避重試。
5. **真模型驗證皆為單次或少次抽樣**（recall v1/v2 多為每題 1–2 次），模型本身的隨機性意味著
   同一題目在不同次執行可能出現不同結果（詳見各 `RECALL_*.md` 的「備註」）；`PREREGISTRATION.md`
   §1.3 的縮減規則（回歸組每版本 2 輪、盲測組 3 輪）是為了用多輪平均稀釋這個變異，本文件的
   單次 recall smoke 結果不能取代正式實驗。
6. **V2 的文字檢查解除（包 9 新增的換算值要求）目前只認得 `time` 維度**（週/天/月/年等），
   因為 `verify_v2_comparisons()` 的 canonical 單位只有這個維度能無歧義地還原成一個顯示值；
   金額（元/萬元/萬）等跨維度比較仍只檢查「兩個原始文字＋反向關係詞同句」，沒有換算值要求。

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
   （見第 3 節第 1、2 條）後才凍結——包 9 的資料顯示這很可能主要是取樣變異而非程式缺陷，若
   要進一步確認，**建議增加 V4 案例的真模型重跑次數**（例如每案例 5～10 次而非 1～2 次），
   而非再猜測程式修法。
2. **凍結 tag 的確切 commit**：是否就是本包（包 9）完成時的 HEAD，還是要等顧問另外安排的
   v3 複驗（hidden set）通過後才正式凍結。
3. **是否需要為 V2/V3 的修正迴圈增加類似 V1 的「arithmetic_consistent」式跨輪解除規則**，目前
   V2/V3 的修正成功率仍明顯低於 V1（見各包 `RECALL_*.md` 的逐組明細）。
4. **V2 文字檢查的換算值要求是否需要擴及金額（元/萬元/萬）等其他維度**（見第 3 節第 6 條）。
