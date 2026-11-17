# 已知限制：app/advice_verify.py 的 V4（關鍵路徑）不混算「小時」與「天」

這是新檔案（不修改 `CALL_CHAIN.md`／`BEFORE_LATENCY.md`／`EXTRACT_PROBE.md` 等既有 day0 文件），
記錄第二包（`app/advice_verify.py`）實作過程中確認的一個刻意保留、不處理的限制。

## 限制內容

`app/ledger.py` 的 `_UNITS` 表把時間單位分成兩個**不互通**的維度：

- `dimension='time'`：週（×7）、天／日（×1）、個月／月（×30）、年（×365）—— 全部換算成「天」為基準的 canonical 數字。
- `dimension='hour'`：小時／h（×1）。
- `dimension='minute'`：分鐘／min（×1）。

`app/advice_verify.py` 的 V4（`verify_v4_critical_path`）在比較「任務工期總和」與「期限」之前，
會先確認所有任務工期與期限的 `Ledger.grounds()` 回傳項目**維度完全一致**（`dims` 集合大小必須是 1），
不一致就整個 option 回 `UNKNOWN(AMBIGUOUS)`，絕不自行換算或猜測。

**具體後果**：如果一個方案的任務工期用「小時」描述（例如「組裝需要 8 小時」），而期限用「天」描述
（例如「交期是 3 天」），V4 永遠無法判定該方案是否超期或可縮短工期 —— 即使 8 小時遠小於 3 天、
人類一看就知道沒問題，V4 也只會回報 `UNKNOWN(AMBIGUOUS)`，不會嘗試用 24 小時=1天之類的規則去換算。

## 為什麈不處理

1. `app/ledger.py`／`app/binding.py` 是「唯讀重用、不得修改」的既有工具，兩者本來就沒有提供
   小時↔天的跨維度換算（`ledger._UNITS` 把兩者列成不同 dimension 是既有設計，不是本包引入的）。
2 . 跨維度換算一旦做錯（例如忽略工作時間制、日曆天與工作日的差異），產生的「重算排程結論」會比
   「老實回報不知道」更危險 —— 這正是本模組「只有來源與條件都充分時才判 VIOLATION，不確定一律
   UNKNOWN」的核心原則（見 `app/advice_verify.py` 模組 docstring）。
3. 若未來要支援這種換算，正確做法是在 `app/ledger.py` 的 `_UNITS` 表或一個新的、專門的換算工具
   裡明確定義規則（例如「每天工作時數」是否為 8 小時或 24 小時，這本身就是一個需要人工核可的業務假設），
   而不是在 `advice_verify.py` 裡悄悄加一個隱含假設。

## 影響範圍

僅影響 V4（`verify_v4_critical_path`）。V1（計算）、V2（數值比較）、V3（時間量角色）、V5
（約束放寬自述）都是逐一比對單一數量或單一子句，不涉及「加總多個任務工期後跟期限比較」，不受此限制影響。
