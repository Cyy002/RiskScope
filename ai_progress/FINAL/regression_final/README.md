# 期末最終版本：12 題回歸集重跑與盲化判定（2026-12-26）

- 用途：`documents/TEST_CASES.md` 第 0 節的原始證據。
- 受測版本：`dcc8be7`（期末預設旗標）；模型 `qwen3:8b`；runner 與題目和作業三正式回歸組相同（`run_a3.py --arm after --flag on --llm`，12 題 × 2 輪）。
- 執行：`launch_regression_final.sh`，紀錄 `run.log`；結果在 `after/run1`、`after/run2`（24/24 `ok`）。
- 盲化判定包：`build_pack_after.py` 呼叫作業三的 `a3_adjudication_pack.py`，只把「必須有 before／after 兩臂」放寬為只有 after 臂；指引、rubric 欄位、隨機代號、洩漏掃描都和作業三相同（`key/BUILD_AUDIT.json` 洩漏掃描全部為空）。
- 判定者：Claude A（`blind_adjudication/adjudication_blind_A.csv`）與 Claude C（`adjudication_blind_C.csv`），兩份各自獨立完成，都是**非人工判定**。
- 合併：`a3_adjudication_pack.py merge`，先核對對照表 SHA-256 與 `KEY_COMMITMENT.txt` 一致，輸出 `adjudication_A.csv`、`adjudication_C.csv`。
- 之後的 commit `ce79ac3`、`5b78777` 對本組結果沒有影響：12 題都不是 `motor_upgrade` 焦點，使用者數值抽取直接略過；24 則回覆都沒有出現「條件尚未成功套用」警告；`5b78777` 只改 Windows 啟動檔；之後的 session_id 顯示修正只改 `app/static/app.js`（網頁前端）。
