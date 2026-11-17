# package 4 驗證紀錄

## (a) 不加 --llm：BB01、BB05，before／after 各 1 run
指令：`run_a3.py --arm both --ref 64aebc2 --flag on --ids BB01,BB05 --runs 1 --out ai_progress/ASSIGNMENT3/tools/verify_pkg4/nollm`
- before：ref 822b9f96ca0681ec95a2300adc7337f6061f657f，app_hash 941787f8b5298d0c，flag off
- after：ref 64aebc2fe01a3425f08c5389ef8d45c6fa9884c0，app_hash 35abe9f940c48f08，flag on
- 4 例皆 ok（各約 0.3 s），llm_state=NOT-CALLED(no --llm)，reply_source=deterministic_template。兩個 arm 的 app_hash 不同，證明各自使用匯出的版本。
- 再跑一次相同指令：跳過 2、執行 0（續跑正常）。
- 同一個 out 改用 `--flag off` 再跑：拒絕執行，訊息為「manifest 已存在且設定不同，拒絕混用：{'flag': ('on', 'off')}」。

## (b) 加 --llm：BB01，after，flag on，1 run
指令：`OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b run_a3.py --arm after --ref 64aebc2 --flag on --ids BB01 --runs 1 --out ai_progress/ASSIGNMENT3/tools/verify_pkg4/llm --llm`
- 結果：ok，案例總耗時 487.3 s；model=qwen3:8b，llm_state=ACCEPTED，reply_source=llm_phrased。
- `turns[0].llm_calls`：5 筆模型呼叫紀錄（含 prompt、回應與 diag），耗時 66.9／123.6／82.1／136.1／78.2 s，最後一筆為 timeout。
- `turns[0].advice_verify`：存在。status=budget_exceeded，llm_calls=4，elapsed_s=420.0，stop_reason=budget_exhausted，per_round 2 輪（VIOLATION 1、2）。
  - 最後一次呼叫開始時剩餘預算 ≥ 60 s，但呼叫本身逾時，所以 stop_reason 是 budget_exhausted，而不是 insufficient_budget_for_next_call。
- manifest 記錄了 ref 完整雜湊、flag on、llm true、model、OLLAMA_URL、Python 3.12.15，以及開始／結束時間（22:54:18 → 23:02:25）。執行後模型鎖已釋放。
- 本包未判讀這些 VIOLATION（V1–V5 規則由 Claude A 處理）。

## (c) 測試
`test_run_a3.py`：19 passed（不連模型；其中 1 個測試以確定性路徑實際啟動 run_cases.py 子程序）。repo 的 `tests/` 未變動：398 passed。
