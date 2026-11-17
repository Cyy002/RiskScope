# package 6 驗證紀錄
輸入：`tools/verify_pkg4/nollm`（BB01、BB05，before／after 各 1 run，未連模型）與 `tools/verify_pkg4/llm`（BB01，after，flag on，qwen3:8b）。輸出：本目錄下的 auto_*.json／md 與 metrics_*.json／md。

- 第一次實跑 llm/BB01 時，禁用建議「省略壓力測試」被計入 1 次。人工檢查後確認是誤判：原文是「#### 不可行方案：」標題下的「- **省略壓力測試**：違背專案要求，不允許」。原本的子句規則在冒號處就停止，看不到後面的「不允許」。因此新增規則 3（同一行可跨冒號）與規則 4（拒絕性標題下的清單項目），並補了 4 個測試（含正向對照）。重跑後為計入 0、否定排除 1。
- nollm：4 列皆 ok，都沒有註記，必要數字 BB01 0/1、BB05 1/1，禁用命中 0；metrics 的退回範本 before 2/2、after 2/2（確定性路徑，題數 < 5 只報次數），M5／M7 為空（沒有 advice_verify）。
- llm：BB01 有註記，必要數字含註記與去註記都是 1/1；M5 round 0 為 PASS 1／VIOLATION 1／UNKNOWN 10，定稿相同；M7 進入修正 1/1，VIOLATION 1 → 1，status budget_exceeded；M8 模型呼叫 5、延遲 487.1 s；退回範本 0/1。
