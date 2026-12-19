# 對 D-5 分支審查的逐條回應（期末包 F-A12）

- 來源：`deepseek-oc`（`openagents-gateway/deepseek-v4.1-flash`）於主 repo
  `runtime/D5_REVIEW.md` 對 `final/improvements-ctx-cache` `5a01cf1`（F-A9）的唯讀審查，
  7 條問題（R1–R7）。
- 處理方式：延續本專案一貫作法，**R1、R2 這兩條高／中高嚴重度問題先獨立查證（不只
  讀官方文件，另外對本機真實 Ollama 做兩次直接驗證），查證結果與 D-5 一致後才動手修**。
  R1 查證結論：**成立**。R2：**成立**。

## R1（高）查證結果：成立 —— `context` 是已棄用的對話延續機制，不是前綴快取開關

**查證方式**：
1. 讀 Ollama 官方 repo `docs/api.md`（透過 `WebFetch` 子代理抓取
   `raw.githubusercontent.com/ollama/ollama/main/docs/api.md`）：
   - 請求端 `context` 參數明確標示 **"(deprecated)"**，說明為「the context parameter
     returned from a previous request to `/generate`, this can be used to keep a
     short conversational memory」。
   - 回應端 `context` 欄位說明為「an encoding of the conversation used in this
     response」——即「這次對話」的編碼，語意上包含上一輪的輸入與模型自己的輸出，
     不是單純的「提示詞前綴雜湊」或「可重用的前綴快取鍵」。
   - 回應中另有一個**沒有被標示為棄用**的獨立欄位 `prompt_eval_cached_count`：
     「number of prompt tokens read from the cache」——這才是現行、非棄用的前綴快取
     指標。
2. 對本機真實 Ollama（`qwen3:8b`）直接驗證兩次（本包唯一的模型呼叫，純粹為查證
   R1/R6，非正式評估，未使用任何案例資料）：
   - 單次呼叫、未帶 `context`：回應本身**就包含** `context` 欄位（陣列長度 36）與
     `prompt_eval_cached_count: 0`——證實「回應包含 `context`」與「請求是否要求它」
     無關，R2 的擔憂因此也成立（見下）。
   - 連續送出「第二個 prompt＝第一個 prompt 的完整文字＋附加尾段」、**完全不帶
     `context` 參數**：第二次呼叫的 `prompt_eval_cached_count` 從 0 變成 **48**
     （總 `prompt_eval_count` 89 之中）——證實 Ollama **本來就會對符合的前綴自動重用
     快取**，完全不需要客戶端傳入 `context`。

**結論**：F-A9 的核心假設（把上一次抽取呼叫回傳的 `context` 連同下一次完整的新
`extraction_prompt` 一起送出，等於「只重用運算、不改變送進模型的文字」）**與
Ollama 官方語意不符，且已被本包的真機測試證實其替代方案（什麼都不用做，讓
Ollama 自動快取）確實有效**。繼續保留 `context` 傳遞，等於每一輪都在模型輸入裡
多塞一段「上一輪的 prompt＋模型自己的輸出」，造成 D-5 所說的「同回合內跨輪污染」。

**處理**：**移除 context 傳遞**（D-5 建議選項之一），不採用「改成只送尾段」這個
替代寫法，因為抽取呼叫每輪都需要完整的 `draft_text`（修正後的新草稿），不是對話的
附加延續，結構上本來就不適合用 `context` 表達。正確作法（R6 也呼應）是**完全不做
任何事**——只要連續呼叫之間的文字前綴維持不變（已經是事實，見第 1 節的既有
prefix 測試），Ollama 自己的 KV 快取就會生效，不需要應用層程式碼。

## R2（中高）查證結果：成立 —— diagnostic 不分情況塞入 `context`

- 上述第一次真機測試已直接證實：**即使請求沒有要求，Ollama 的成功回應也一定包含
  `context` 欄位**。`app/llm_client.py` 原本（F-A9）的
  `if isinstance(payload, dict) and 'context' in payload: diag['context'] = payload['context']`
  對**每一次成功呼叫**都成立，不分呼叫端、不分旗標開關，確實會讓
  `chat_turn()` 回傳給前端的 `llm_diagnostic`（`app/chat.py:16` 明文宣告「status/elapsed
  only，never prompt or response text」）夾帶一個數十到數千長度的 token 陣列，違反
  既有契約。
- **處理**：隨 R1 一併修——移除整個 context 機制後，`call_ollama()` 已還原為沒有
  `context` 參數、也不會把它塞進 diagnostic（見下方「改動內容」）。新增迴歸測試
  `test_call_ollama_diagnostic_never_contains_context_even_when_ollama_returns_one`
  鎖住這個行為，即使之後有人想重新引入類似機制，也會先在這裡被攔下來。

## R3（中）測試覆蓋缺口：隨機制移除，8 項缺口中 7 項不再適用，1 項改為正面鎖定

D-5 列的 8 項缺口全部是針對「context 重用機制」本身的邊角案例（跨 pipeline 隔離、
失敗/逾時後是否清空、JSON/5xx retry 用哪個 context、模型不回 context 時管線行為、
全域 diagnostic 洩漏、context 體積膨脹）。**機制整體移除後，前 7 項缺口的提問對象
（這段程式碼）已不存在，缺口本身也隨之消失**，不需要再補測試去覆蓋一段已刪除的
邏輯。

第 8 項「outcome 等價測試用忽略 context 的假模型，抓不到 R1」——這正是本包移除
機制的理由，不是測試寫法問題；移除後不再需要「等價測試」。

**新增測試**（取代舊有 12 個，現有 7 個）：
1. 保留並說明既有 3 個 prefix 不變量測試（抽取提示詞共用前綴、含 pending_claims 時
   仍共用、修正提示詞不共用）——這些事實本身沒有錯，只是先前被接到錯誤的機制上。
2. `test_call_ollama_has_no_context_parameter_anymore`：鎖住 `call_ollama()` 的
   簽名，之後若有人想重新加回 `context` 參數會在這裡先被看見。
3. `test_call_ollama_diagnostic_never_contains_context_even_when_ollama_returns_one`：
   對應 R2，即使模擬 Ollama 回應帶 `context`，診斷欄位也必須不含它（且診斷欄位集合
   被限制在 `{status, elapsed_seconds}` 以內，不只是「沒有 context 這一個 key」）。
4. `test_call_ollama_request_payload_has_no_context_key`：請求本身也確認沒有
   `context` 鍵。
5. `test_advice_reuse_llm_context_flag_removed`：鎖住旗標已被移除，防止之後不小心
   又加回一個同名但語意不同的旗標卻忘了寫說明。

## R4（中低）context 失效/重置與 retry 選用：隨機制移除，不再適用

`state['last_extraction_context']`、JSON-retry 用哪個 context 的語意含糊問題，
都隨著整個機制移除而不存在。不需要另外修正「重置時機」，因為已經沒有東西需要重置。

## R5（低）實作範圍比方案 1 窄：不再適用（機制已移除）

原本「只做抽取→抽取，不含草稿／修正呼叫」的範圍限制，連同整個機制一起移除，不再
是需要標註的限制。若未來真要做方案 1，正確範圍應該是「什麼都不用做」（見 R1 處理）
或僅限於量測 `prompt_eval_cached_count`，不涉及任何 `context` 傳遞，因此「範圍比
原方案窄」這個問題本身也不復存在。

## R6（低）「前綴不吻合會自動退回全量重算」是未證實假設：查證後改為「有證據支持的
正確方向，但原方案的機制選擇錯了」

D-5 指出 `LATENCY_ANALYSIS.md:96`（在 `final/submission` 分支，不在本分支）的這句
宣稱缺乏官方保證。本包的真機測試（見 R1 查證第 2 點）確認了**更正面**的結果：
Ollama 的自動前綴快取是真實存在且有效的機制（`prompt_eval_cached_count` 從 0 升到
48/89），但**啟用它完全不需要 `context` 參數**，原方案把「自動前綴快取」與「對話
延續 `context`」兩個不同機制混為一談，才是真正的問題所在，不是「保證」本身不存在。
`LATENCY_ANALYSIS.md` 不在本分支（見 R7），本包不修改它；建議下一個以
`final/submission` 為目標的包依本檔第 R1/R6 節的查證結果更新該文件第 96 行附近的
敘述，把「方案 1」改寫為「不傳 context，只量測 `prompt_eval_cached_count`」。

## R7（低，流程）commit message 引用的檔案不在本分支：記錄於此，不跨分支修改

`ai_progress/FINAL/LATENCY_ANALYSIS.md` 確實只在 `final/submission`（`f3ab190`）。
本包維持「在哪個分支做事就只動那個分支」的原則，不把該檔複製進本分支（複製會製造
兩份會各自漂移的副本，如 F-A5/F-A8 已處理過的 `TEST_CASES.md` 重複問題一樣不理想）。
記錄於此供下一個跨分支整合包參考：`final/submission` 的 `LATENCY_ANALYSIS.md` 方案 1
段落需要依本檔更新。

## 改動內容

- `app/llm_client.py`、`app/config.py`、`app/chat.py`：以
  `git checkout 95a2dea -- app/llm_client.py app/config.py app/chat.py` 完整還原
  到 F-A9 之前的版本——`git diff 95a2dea` 對這三個檔案為空，確認沒有殘留任何
  context 相關程式碼，也沒有不小心帶入其他改動。
- `tests/test_advice_verify_context_reuse.py`：保留 3 個仍然為真的 prefix 不變量
  測試，移除 9 個針對已刪除機制的測試，新增 4 個鎖住「機制確實已移除、不會再悄悄
  洩漏 `context`」的測試，合計 7 個。
- 新增本檔。
- **未修改**：`ai_progress/FINAL/CTX_CACHE_VALIDATION.md`／`ctx_cache_validate.py`／
  `ctx_cache_validation_{off,on}.json`（F-A11b 的既有 commit `7065338`）——這些檔案
  記錄的是「機制移除前」針對（當時已知有缺陷的）context 重用機制的小規模驗證，
  結果本身沒有錯（驗證報告已誠實指出旗標從未被真正觸發），但其驗證對象（`context`
  重用）現在已經不存在；**不改寫歷史**，所以保留原檔原樣，在此記錄這個時間先後
  關係，供日後閱讀 F-A11b 時對照。
- **未修改** `app/advice_verify.py`／`app/reasoning.py` 等其他模組（與 D-5 核對一致，
  F-A9／F-A12 都沒有碰）。

## 驗證

- 全套 `pytest -q -k "not opportunistic"`：**821 passed, 2 deselected, 0 failed**
  （F-A9 之前的基準為 814；本包淨增 7 個新測試，814+7=821，與移除/新增測試數吻合）。
- 真機呼叫：本包對本機 Ollama 做了 2 次直接 HTTP 呼叫（純粹為查證 R1/R6 的 Ollama
  行為，不是案例評估），未啟動大型評估、未跑任何 BB 案例、未碰 `~/Developer`、未碰
  Podman。
- 本包定案前，期末系統版本仍以 `95a2dea` 為準；本分支 `final/improvements-ctx-cache`
  未合入 `final/improvements`，維持獨立分支狀態。
- 未 push、未改寫既有歷史（`git checkout 95a2dea -- <files>` 是建立新 commit，不是
  `reset`／`rebase`／`amend`，既有 commit `5a01cf1`／`7065338` 完整保留在分支歷史中）。
