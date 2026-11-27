# 盲測集雙判定者分析入口（包 44）

只由持有對照表且已獲授權的 Claude C 在兩位獨立判定者交件後執行。本入口只讀指定檔案並做離線計算，不啟動 Ollama、生成回答或呼叫評審。開發與測試只使用合成資料。

## 一鍵執行

從含本工具版本的工作目錄執行，所有資料路徑由呼叫端提供：

```sh
python ai_progress/ASSIGNMENT3/tools/run_blind_adjudication_analysis.py \
  --codex-filled "$CODEX_FILLED" --b-filled "$B_FILLED" \
  --key "$ADJ_KEY" --commitment "$KEY_COMMITMENT" \
  --root "$RESULT_ROOT" --cases "$CASE_FILES" \
  --out-dir "$NEW_SUMMARY_DIR" --primary none
```

- `--cases`：明列以逗號分隔的 14 個 JSON 檔；亦接受明確提供的案例目錄，不搜尋預設題庫。
- `--root`：既有結果根目錄，其下為 `before/run1` 至 `after/run3`。
- `--primary none`（預設）：兩份並列，未指定主分析或敏感度分析。必須依使用者裁定明確改成 `--primary codex` 或 `--primary b` 才指定主分析；另一位自動列為敏感度分析。兩份數字與一致性在所有模式都保留。
- 可選 `--auto "$AUTO_JSON"`、`--m5 "$M5_JSON"`、`--case-types "$TYPE_JSON"`：傳給既有 metrics 工具。未指定 case-types 時使用暫存的空補充表，不讀回歸集補充表。控制題以案例 rubric 為先，並與對照表核對。
- 可選 `--scratch-dir "$PRIVATE_TEMP_PARENT"`：私有暫存區的父目錄；預設系統暫存目錄。內部新建限本人存取的目錄，正常完成或 Python 例外時清除；強制中止可能留下暫存檔，內容不得分享。
- `--out-dir` 必須不存在；拒絕覆蓋既有目錄、判定或統計檔。

## 流程與驗證

1. 核對對照表的實際 SHA-256 與 `KEY_COMMITMENT` 承諾；兩份 merge 各自再次驗證承諾，並明示 `--rater-label Codex`／`--rater-label 'Claude B'`。
2. 驗證 84 列、18 控制列、14 題 × 3 輪 × 兩臂、代號唯一、每題 metadata 一致，以及明列案例的控制適用性與合理方案數。merge 的值域、M2 數量／序號、M3 適用性與依據檢查保持不變。
3. 先核對每輪 manifest 成功狀態、題號、turn 數、非空回覆及可用的案例雜湊；僅將題號與 case_type 暫存為 metrics 所需的最小案例 metadata，避免長逗號清單被既有工具誤認成單一路徑。再各執行一次 `a3_metrics --adjudication`，確認 84 列結果全部成功且與對照表完全配對，M1／M2 每臂 42 列、M3 每臂 9 列均已判定。
4. 執行 `a3_agreement` 整體與 `--key` 分臂報告；新 `--expected-rows 84` 只改列數驗證。該工具單獨執行仍預設 48 列，維持回歸流程。
5. 所有驗證、計算和序列化完成後才建立輸出目錄。

## 可分享的六個輸出

- `summary.json`／`summary.md`：兩位判定者各自 M1–M3 Before／After、M2 每列平均與清單保留率、相對下降及嚴格 `>10%` 門檻。相對下降為 `(Before−After)/Before`；Before=0 時為 null／NA。兩臂分母相同，因此保留數合計與每列平均的相對下降相同。
- `agreement.json`／`agreement.md`：整體 kappa、一致率、交叉表、M2 差異與 Jaccard。
- `agreement_by_arm.json`／`agreement_by_arm.md`：另含依 arm 分組的一致率。兩份一致性報告的 A=Codex、B=Claude B。

分歧只列代號、題號、輪次、兩者 m1／m2／m3／方案序號。輸出不含題目、文件、rubric、回覆、note、來源檔案路徑、M5 claim 或評審解釋。JSON 僅保留白名單欄位與核驗雜湊；完整 merge CSV 與完整 metrics 僅存在暫存區。子工具 stdout／stderr 不對外轉送，避免錯誤訊息帶出來源資料。若判定者導致結論不同，保留兩份分析並說明對判定者的敏感性，不事後挑選有利結果。

## 合成測試

```sh
python -m pytest ai_progress/ASSIGNMENT3/tools/test_run_blind_adjudication_analysis.py \
  ai_progress/ASSIGNMENT3/tools/test_a3_agreement.py \
  ai_progress/ASSIGNMENT3/tools/test_a3_adjudication_pack.py -q
```

測試資料均在 pytest 暫存目錄建立：84 列、18 控制列，包含已知分歧、門檻與隱私哨兵字串；不讀任何正式判定、對照或盲測結果。
