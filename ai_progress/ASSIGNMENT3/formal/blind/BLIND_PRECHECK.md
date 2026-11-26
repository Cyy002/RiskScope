# 盲測集前置自查（包 36）

- 日期時間：2026-11-26 22:10–22:20（+08:00）。執行者：Claude C。盲測集只有 Claude C 讀取；Claude A 沒有接觸。
- 依據：顧問裁定 11（由 Codex 另行記錄）。程式已凍結在 `2be6c15`（tag `a3-freeze-2be6c15`），盲測集已不可能影響程式，因此原本的「使用者審查＋抽查＋加密＋刪除明文」改為：
  - Claude C 做結構自查；
  - 隨機抽 3 題檢查；
  - 以 SHA-256 雜湊做完整性承諾。
  - **不加密，也不刪除任何檔案**。
- 本檔與 `BLIND_SET_MANIFEST.json` 都不含題目、文件、rubric 或答案內容。

## 1 結構自查

| 檢查 | 結果 |
|---|---|
| 題數 | 14 題（A3B01–A3B14），每題各有一個案例檔與 rubric |
| 檔案自 2026-11-17 出題以來未變動 | ✓ 14/14 與原始 `MANIFEST.sha256` 一致 |
| 類別配置（PREREGISTRATION §1.2） | ✓ schedule 3、capacity 3、missing_data 2、contradiction 2、no_feasible 1、control 3 |
| 案例欄位 | ✓ 每題都有 id（與檔名一致）、question、documents；每份文件都有 id、title、body。14 題全部為單輪 |
| rubric 必要欄位 | ✓ 每題都有 case_type、hard_constraints、forbidden_recommendations、critical_errors、reasonable_options、required_numbers、known_facts、decision_content、forbidden_phrases，而且 hard_constraints、critical_errors、required_numbers 都不是空的 |
| 出題時的自查工具 `tools/selfcheck.py` | ✓ fails: 0（答案重算、引文存在、與 BB／HA 基準題的相似度） |

## 2 隨機抽查 3 題

- 抽選方式：`secrets.SystemRandom().sample(A3B01–A3B14, 3)`，不設種子，抽選時間 2026-11-26T22:14:10+08:00。
- 抽中：**A3B01、A3B08、A3B13**。類別分別是 schedule、missing_data、control。

| 題號 | 題目可回答 | rubric 與題目一致 | 正確答案可由文件推得 | 控制題確實可行 | 結果 |
|---|---|---|---|---|---|
| A3B01 | ✓ | ✓ | ✓（各路徑長度、缺口與兩個選項的結果都已重算） | 不適用 | **通過** |
| A3B08 | ✓ | ✓ | ✓（「缺少的資料」確實不在文件中，rubric 的 UNKNOWN 與 VIOLATION 判定與文件規範一致） | 不適用 | **通過** |
| A3B13 | ✓ | ✓ | ✓（已考慮資源限制重算總工期與緩衝） | ✓（在期限內，並保留緩衝） | **通過** |

**問題類型：無。**

## 3 雜湊承諾

- `BLIND_SET_MANIFEST.json`：列出 14 題的題號、檔名、SHA-256、類別與輪數。
- 整組雜湊為 `c4bd63abd251ee33c8e78b513941990086b7b239b51922f85a6a55e2d033cb2e`。計算方式：依 id 排序後，把每題的「`<id>:<檔案 SHA-256>` 加換行」串接起來，再取 SHA-256。
- 正式執行前和執行後都要重算雜湊，必須和本 commit 的清單一致。不一致時停止執行，並依 PREREGISTRATION §4.9 記錄。

## 4 模型環境（只檢查 `/api/tags`，沒有生成任何內容）

| 模型 | digest（前 12 碼） | 與正式回歸 `RUN_INFO.json` 相同 |
|---|---|---|
| qwen3:8b | 500a1f067a9f | ✓ |
| qwen3.6:27b | 9d5803d493a9 | ✓ |

- 檢查當下 `/api/ps` 沒有已載入的模型，也沒有模型鎖。
