# 盲化判定對照表（Codex 接手 Claude C 保管）

> **判定完成前，Claude A（判定者）不得讀取本資料夾、分支歷史、原始輸出或其他可揭露來源的資料。不得把本資料夾放入判定包或分享附件。**

- 日期：2026-11-25。包 24 由 Codex 接手；裁定 7、8 已由 Claude C 先追加並 commit 為 `ab08b6a`，本次保留原樣。
- 唯一有效對照表：本資料夾的 `key.csv`（48 列）。除了代號 → arm／run／case，另有控制題適用性與合理方案清單長度，只供合併驗證使用。
- 判定包：`../regression/blind_adjudication/`。其中 `KEY_COMMITMENT.txt` 是本對照表的 SHA-256 事前承諾；合併工具必須核對。
- `BUILD_AUDIT.json` 記錄來源結果的 SHA-256、各列來源、控制列數、註記移除數、全包識別資訊掃描與各包內檔案的 SHA-256；這些資訊不交給判定者。
- 僅從既有正式回歸結果取每次執行的最後一輪 `reply`；多輪題保留全部使用者提問，省略前輪回覆。未重跑回答或評審，未填寫任何判定。
- 實際 build 僅傳入回歸集 12 個明確檔案：`BENCHMARK_CASES/dev/` 的 BB01、BB02、BB04、BB05、BB06、BB07、BB10、BB11、BB13、BB14、BB16、BB23；強制列數 48、控制列數 4。未使用預設案例目錄搜尋，也未讀取盲測集。
- 隨機化使用 `secrets.SystemRandom` 與獨立 `secrets.token_hex` 代碼，不公開、不儲存亂數種子。代碼不編入題號、組別或輪次。
- Claude C 未 commit 的舊草稿已保留在工作樹外的 `/Users/haochenglin/Developer/codex/superseded_draft_20261125T224053/`，沒有交付；舊草稿的固定種子、A01–A48 代碼與對照表全部作廢。
- 本次合成資料測試：`python -m pytest -q ai_progress/ASSIGNMENT3/tools/test_a3_adjudication_pack.py`，29 passed。另經唯讀獨立程式複核，複核者未接觸實際回覆或對照。

## 判定完成後才可合併

由保管者在 repo 根目錄執行，下列 `<filled.csv>` 必須是 Claude A 完整填寫並交回的盲化判定 CSV；不得將空白範本當作已完成資料：

```sh
python ai_progress/ASSIGNMENT3/tools/a3_adjudication_pack.py merge \
  --filled <filled.csv> \
  --key ai_progress/ASSIGNMENT3/formal/regression_adjudication_key/key.csv \
  --commitment ai_progress/ASSIGNMENT3/formal/regression/blind_adjudication/KEY_COMMITMENT.txt \
  --out ai_progress/ASSIGNMENT3/formal/regression/adjudication.csv
```

工具先驗證 SHA-256、代號與來源唯一性、48 列齊全、M1／M2／M3 必填與值域、控制題適用性、M2 序號和數目一致；成功才產生 a3_metrics 的 `--adjudication` 輸入。輸出 note 明確標示「非人工判定」。完成後才可解盲與彙總；報告仍須揭露裁定 8 的效度威脅，M8 採裁定 7 的計時 B。

## 代碼作廢紀錄

`aff716b` 的代碼因 Git 空白檢查將對照列入工具輸出而全數作廢。已重新以秘密亂數打亂與產生獨立代碼，並確認新舊代碼完全不重疊；目前本資料夾的 key.csv、判定包與雜湊承諾才是唯一有效版本。舊代碼不可用於判定或合併，判定者不可讀取相關歷史或工具輸出。舊檔另保留於工作樹外，未放入交付包。
