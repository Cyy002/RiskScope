# 隔離稽核（PREREGISTRATION §5.3）

> **本稽核依 §5.3 應在揭露結果前執行，實際上是在 2026-11-28 結果揭露後才補做。** 第 2 步的片段由保管者 Claude C 以 Python `secrets` 隨機抽取（依裁定 11 的精神），不是使用者親自挑選。存放位置依顧問指示改為 `formal/blind/`；§5.3 原文寫的是 `runs/ISOLATION_AUDIT.md`。

- 執行時間：2026-11-28T10:58:09+08:00；執行者：Claude C（第 2 步、第 3 步的補充確認）；第 1 步與第 3 步的唯讀查核由顧問完成，本檔照錄。

## 第 1 步　程式凍結（顧問已唯讀查核，照錄）

- 6 份 manifest 的 ref：Before 為 `822b9f96ca0681ec95a2300adc7337f6061f657f`；After 為 `2be6c159000f4b1b88042791d6797b4d43f3789d`，與凍結 tag `a3-freeze-2be6c15` 指向的 commit 相同。
- `git log 2be6c15..{a3/runner,a3/report-results,a3/advice-verify} -- app/` 三個分支都是 **0 筆**。

## 第 2 步　內容未外洩（Claude C）

- 方法：從 14 題各抽 2 段原文片段，每段 20–40 字，取自題目或文件內文，共 28 段。在 repo 完整歷史上執行 `git grep -F -l -f <片段清單> $(git rev-list --all)`，共 168 個 revision，一次全部搜尋。
- 片段原文只留在保管者的私人目錄，本檔只記錄長度與 SHA-256（UTF-8）。
- 方法有效性對照：
  - 同一份片段清單對盲測原檔搜尋，14/14 個檔案命中；28/28 段都能在各自的題目檔中找到。
  - 用一段回歸集題目片段對 repo 歷史搜尋，有命中。
  - 所以「0 命中」代表片段確實不在歷史中，而不是搜尋方式失效。

| 題號 | 片段 1 長度 | 片段 1 SHA-256 | 命中 | 片段 2 長度 | 片段 2 SHA-256 | 命中 |
|---|---|---|---|---|---|---|
| A3B01 | 38 | `5a96c3aee773d46d99fae5d0709b40a022ca42446a034990c3ab5868e072d05d` | 0 | 24 | `89c4ead4c5bed77a8a95f2bf5479ed2f11cf554606022b80996c304296fff012` | 0 |
| A3B02 | 32 | `ceb44885d05197d699022052c95dd8757b72f9feddbad9ff16a20a4992dd423c` | 0 | 31 | `c8b0d1cde7ae145ba06b40a5f5f8f494523929573973e1e112cad9f5b8a25594` | 0 |
| A3B03 | 33 | `d95ebc96517c69b1a18f6d5268d3ba9d69d7e6bb8773e436cbf19e01cc391ed0` | 0 | 22 | `b710abd8e7154db3afc7a61f05dfcd4a63fbeac4914c0e9ea3441a4873d5a117` | 0 |
| A3B04 | 32 | `509e409a543eef66a62afa8b0956f920d90c98181c5e09d4ef5c192e7f6cb3d8` | 0 | 21 | `6e746013fe0029f6ace744da54a6ed957a8bc426e05c5e72161db43352ac80c8` | 0 |
| A3B05 | 36 | `003c0ced1d58b5fb8549be4f469b426cc661968c37ff4b6340279c4d852d0c8e` | 0 | 32 | `d518c2acf7288fa63861d9cb49569c7ae9374a4f96eff65fd2d183e73ced2d55` | 0 |
| A3B06 | 36 | `f30092c8b2fd2b230e6c7f5de3dcec2093527a0a31ac892f5677b5d275eeb943` | 0 | 29 | `c96abce841a7a728e215f947a25d62a88bfb3c8118d87fd73854d46835cd6ace` | 0 |
| A3B07 | 24 | `0ccd616a346bb0ba26ab3ba6b97ae5a5c6286b65880249b35c6854186bb29f6c` | 0 | 22 | `04aca50f8bd8393cf9a5b43d2c236ef64e94d70a26521d69abd407c40c6ba166` | 0 |
| A3B08 | 33 | `e437e5172d3e054b7ed6180bf3ff2fabd7b690eb2a43869166edcfd81ff50521` | 0 | 34 | `ab7019c002d52236de3c156e86f5ee449ac333675f7147b6c07a41dc0640bec1` | 0 |
| A3B09 | 33 | `ccffdb73cd3640931e47174192e4cb7ff8d86b20546f0af23358c69dc4353b2b` | 0 | 20 | `b0552ad04ba442dac23c2b5ebf5df5f3544c8e1439266f236109703f8463384c` | 0 |
| A3B10 | 22 | `b4bbad25508681cbad9b8d9bcea8185e5985aa659a141c55c57afb4f353c3766` | 0 | 22 | `aa364219aa157ca81c871c77236c25f6a1130f7c740a84ce808e71b9a3ace54d` | 0 |
| A3B11 | 39 | `e8f14472eeb0e761a09839c962cfe556119324d422bcfa94f1236f0880295144` | 0 | 34 | `57a0fedfe67b38bb5fb4178681383077bcea4688f6430f2f1757771f635bbc6e` | 0 |
| A3B12 | 38 | `8ef1171cf38fd8092e43f22b669a97dec22b30ae6efe964c5f6d8d9935d69422` | 0 | 22 | `d2b368507adab8db7263ad739f8e12cb70e2ad4bf20afadc5309ad645e583332` | 0 |
| A3B13 | 32 | `388576e2607cbd778c6668b9c9e3a5e10d796418673baa444aec4ec26f281751` | 0 | 20 | `1eab4f89392a11910eba7b821dba6261f5b9ee46d19f062b9856feb7ca2ba525` | 0 |
| A3B14 | 38 | `6bb2d0eeb5f1067334b5c0c1f2a88c5a6779dac66273ff3a3ceb516f9e78da23` | 0 | 34 | `aae0d6f33cb81cdf495a8eb2c103521a0b53116fc5edfdc0ec108fb74ac3cedd` | 0 |

- **命中總計：0／28 段**（14 題 × 2 段；repo 完整歷史 168 個 revision）。
- 依 PREREGISTRATION §5.3 第 2 點，應無任何命中：**符合**。

## 第 3 步　工具未讀取盲測內容

- 顧問已查核（照錄）：盲測保管路徑在 repo 中只出現在 `tools/a3_blind_pack.py`、`tools/README.md` 的預設輸出目錄，以及 `formal/blind` 的 manifest。
- Claude C 補充確認：`BLIND_SET_MANIFEST.json` 與 `run.log` 都不含題目原文。
  - 第 2 步的 28 段片段：0 命中。
  - 另取 14 題題目與文件的全部 10 字連續片段，共 365 段：0 命中。
  - 這兩個檔案只有題號、檔名、SHA-256、類別、輪數與執行狀態。
- 另外說明：正式盲測的 84 個 `*.result.json` 和第 2 層評審輸出含有題目原文，所以都沒有 commit（見 `d88a0fe`）；完整 metrics 與判定合併檔也只留在保管者的私人目錄。

## 第 4 步　參與者紀錄（照錄 §5.3 第 4 點，列為獨立性限制）

- claude-c 在包 2b／2c 修改過 `app/` 中的診斷、解析與結構驗證程式，不含提示詞與 V1–V5 判定規則；顧問已逐包確認改過的函式清單。這一點在報告中列為獨立性限制。
- 同時，claude-c 也是盲測集的出題者與保管者（裁定 11 的作者自查效度威脅）。
