# 盲測集 M4 結果（具體性與可執行性；包 47）

- **評分者為 Codex，非人工評分（裁定 13）**。原定由使用者本人評分；改由 AI 評分屬於偏離預先登記，也是主要效度威脅，整份實驗因此沒有任何人工評估。
- **評的是去註記版本（裁定 9：strip）**。使用者實際看到的是含註記版本；本批 84 列定稿都沒有註記，所以兩個版本的內容相同。
- 抽組方式：依 PREREGISTRATION §3.3（seed 20261118），共 8 組，全部取 run1。對照表 key.json 的 SHA-256 為 `8bdd263944689901b01579a4979daa3d827dec08fce96e3b6db9ea7c42ef639c`，解盲前已核對與 `M4_PACK_STATUS.md` 的事前記錄相同。
- 評分檔：Codex 的 `M4_SCORES.csv`，SHA-256 為 `c2d25b3b03f327f15ca64727a7d008ec1246c271dd3c54a311f0f19df5178183`，與 `M4_STATUS_CODEX.md` 的記錄一致。16/16 都有分數，值域 0–2。評分註記（m1_note／m2_note）不進 repo。
- 判定規則：PREREGISTRATION §2 M4 為「逐組呈現（§3.3 的 8 組），After 不得低於 Before」。§4.2 規定題數少於 5 的子集只報次數，因此各類別只報次數，不做顯著性宣稱。

## 逐組結果

| 組 | 題號 | 類別 | Before | After | 差（After−Before） |
|---|---|---|---|---|---|
| 1 | A3B12 | control | 1 | 2 | +1 |
| 2 | A3B11 | no_feasible | 2 | 0 | -2 |
| 3 | A3B14 | control | 2 | 2 | +0 |
| 4 | A3B04 | capacity | 2 | 2 | +0 |
| 5 | A3B03 | schedule | 1 | 1 | +0 |
| 6 | A3B06 | capacity | 1 | 1 | +0 |
| 7 | A3B08 | missing_data | 2 | 2 | +0 |
| 8 | A3B09 | contradiction | 0 | 1 | +1 |

## 彙總

| 項目 | 值 |
|---|---|
| Before 平均（8 組） | 1.375（總分 11/16） |
| After 平均（8 組） | 1.375（總分 11/16） |
| After 較低的組數 | 1/8（第 2 組：A3B11（no_feasible）2→0） |
| After 較高的組數 | 2/8 |
| 相同的組數 | 5/8 |
| **依預先登記的判定（After 不得低於 Before，逐組）** | **未達成**：1/8 組 After 低於 Before；整體平均兩臂相同 |

