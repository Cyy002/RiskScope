# 裁定 15 期末事後改善驗證：描述性指標（不需判定的部分）

- 依 `PREREG_AMENDMENT_1.md` 裁定 15（`421ef1a`，執行前登記）。
- 舊臂為作業三 After（`2be6c15`），新臂為期末（`95a2dea`），兩臂旗標都是 on。資料為回歸 12 題 × 2 輪、盲測 14 題 × 3 輪。
- 執行前比對盲測集雜湊，14/14 相符。新臂回歸 24/24、盲測 42/42 都是 exit 0，見 `progress.txt`。
- 計算方式：兩臂用同一套工具重算，`a3_metrics.py` 與 `a3_m5_reasons.py`（回放，不呼叫模型）。舊臂的數字與作業三已 commit 的彙總一致。
- **M1–M3 待 Claude B 與 Codex 混合盲判，不在本檔。** 本檔只列數字，不寫結論。這是事後改善驗證，不改寫作業三 H1。

| 指標 | 回歸・舊臂 | 回歸・新臂 | 盲測・舊臂 | 盲測・新臂 |
|---|---|---|---|---|
| 完成列數 | 24 | 24 | 42 | 42 |
| M5 初稿 PASS／VIOLATION／UNKNOWN | 17／0／200 | 22／2／154 | 16／0／393 | 34／3／472 |
| M5 定稿 PASS／VIOLATION／UNKNOWN | 17／0／200 | 22／2／154 | 16／0／393 | 34／3／472 |
| UNKNOWN 原因（初稿；回放一致列） | AMBIGUOUS 117、MISSING_DATA 41、OUT_OF_SCOPE 42 | AMBIGUOUS 89、MISSING_DATA 41、OUT_OF_SCOPE 24 | AMBIGUOUS 229、MISSING_DATA 98、OUT_OF_SCOPE 66 | AMBIGUOUS 271、MISSING_DATA 84、OUT_OF_SCOPE 110 |
| M5 回放：一致／無法判定 | 24／0 | 24／0 | 41／0 | 41／1 |
| 沒有 advice_verify 紀錄的列 | 0 | 0 | 1 | 0 |
| M6 待逐筆檢查的 VIOLATION 筆數 | 0 | 2 | 0 | 6 |
| M7 進入修正 | 0/24 = 0.0% | 1/24 = 4.2% | 0/42 = 0.0% | 2/42 = 4.8% |
| M7 VIOLATION 初稿→定稿 | 0→0 | 2→2 | 0→0 | 3→3 |
| M7 附註記 | 0/24 = 0.0% | 1/24 = 4.2% | 0/42 = 0.0% | 3/42 = 7.1% |
| M7 status 分布 | no_violation 24 | no_violation 23、downgraded 1 | no_violation 41、None 1 | no_violation 36、extraction_invalid 3、downgraded 1、budget_exceeded 2 |
| 退回範本 | 0/24 = 0.0% | 0/24 = 0.0% | 5/42 = 11.9% | 3/42 = 7.1% |
| M8 計時 B 中位／p90（s） | 102.66／**193.93** | 119.45／**222.38** | 159.66／**245.86** | 196.83／**347.37** |
| M8 p90 ≤ 180 s | 否 | 否 | 否 | 否 |
| M8 > 180 s 列數／最大值（s） | 3/24／303.47 | 5/24／320.46 | 19/42／456.9 | 23/42／491.2 |
| LLM 呼叫數 中位／p90 | 2／2.0 | 2／3.7 | 2／2.0 | 2／2.0 |
| http_5xx 重試 | 0 | 0 | 0 | 0 |

## 註記
- 「None」是沒有 advice_verify 紀錄的列。盲測舊臂的這一列是作業三已說明過的草稿呼叫逾時（`formal/blind/M4_PACK_STATUS.md` §2）。
- 盲測新臂有 1 列的 M5 回放「無法判定」：回放需要的模型呼叫次數比原紀錄多 1 次。這一列的 UNKNOWN 不列入原因細分，所以原因合計（465）比 UNKNOWN 總數（472）少 7。
- 新臂的 status 出現 `extraction_invalid` 3 列與 `budget_exceeded` 2 列，舊臂沒有。
- 混合盲判包的列數、控制列數與對照表雜湊承諾見同目錄的 `KEY_COMMITMENT.txt`。
- 兩臂的執行時間不同（舊臂 11/25–27，新臂 12/06–07），而且盲測集已不是嚴格的 hold-out，見裁定 15 的限制。
