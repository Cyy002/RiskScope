# 報告單檔 HTML 預覽（包 35）

`REPORT_PREVIEW.html` 包含報告總稿、可重現性附錄、頁內目錄及全部 PNG。樣式與圖片均在檔內，不載入網路字型、JavaScript、Mermaid 服務或其他外部資源；不需要 pandoc／TeX，也不重新計算報告數字。

## 來源與產生指令

預設固定為 `a3/report-results` 的 commit **`f0bd36d2f26b447469015461812ac0f037436e94`**，不隨分支頭變動。建置器只對指定 commit 執行唯讀 Git 指令：

- `git show` 讀 `ai_progress/ASSIGNMENT3/report/REPORT_DRAFT.md`。
- `git show` 讀同目錄的 `APPENDIX_REPRODUCIBILITY.md`。
- `git ls-tree` 列出同目錄 `figures/` 的 PNG，再以 `git show` 讀圖像 bytes；不讀工作樹中的報告或圖片。

在 repo 根目錄執行，另建自己的 venv，不修改 repo 的 `requirements.txt`：

```sh
python3 -m venv /tmp/a3-report-html
/tmp/a3-report-html/bin/python -m pip install Markdown==3.9
/tmp/a3-report-html/bin/python ai_progress/ASSIGNMENT3/report_build/build_html.py
```

指定其他 ref 或輸出位置：

```sh
/tmp/a3-report-html/bin/python ai_progress/ASSIGNMENT3/report_build/build_html.py \
  --source-ref f0bd36d \
  --output /tmp/REPORT_PREVIEW.html
```

必須使用具有相同來源檔案的 ref。圖片只接受該 ref 的 `report/figures/` PNG；不會沿圖片路徑讀取其他檔案或網路。Git、內容數量、錨點、資源或路徑檢查失敗即停止，不寫入新的 HTML。既有來源檔案、報告分支及正式實驗結果皆不修改。

## 呈現方式與路徑省略

- 使用 Python-Markdown 的 `tables`、`fenced_code`、`toc` 與 `sane_lists`。額外保護根層及列表內縮排的 fenced code，以免附錄的重現指令變成一般文字；清單縮排採 2 空白。
- Mermaid 不執行、不轉成圖。保留完整原始碼與 `<br/>` 等字面文字，並在區塊前加「**此處為流程圖原始碼**」。
- 系統字型堆疊包含 PingFang TC、Hiragino Sans GB、Microsoft JhengHei 與 Noto Sans CJK TC；程式碼使用系統等寬字型。字型不另行下載或內嵌。
- 附錄的相對 Markdown 連結改指向同檔 `#appendix-c`；目錄連結同樣只連向檔內錨點。
- **為符合包 35 的路徑隔離要求，只有 HTML 呈現層省略敏感路徑，來源 Markdown 未改**：`key.csv` 的檔名或含該檔名的完整路徑，顯示為 `〔對照表路徑省略〕`，保留 `KEY=` 等賦值語法。來源快照中共 3 處，均在附錄第 99、105、127 行；報告總稿為 0 處。不只刪去 basename 而留下完整保管路徑。
- 同時檢查、遮蔽帶有 `formal/blind`、`holdout*`、`BENCHMARK_CASES/blind*`、`blind_test`／`blind_set`／`blind_cases`／`blind_dataset` 或「盲測」路徑片段的字串。本快照此類路徑為 **0 處**。此檢查只分析兩份報告文字及生成 HTML，未開啟或搜尋真正的盲測資料夾，未取得其實際路徑。

省略標記使上述重現指令成為閱讀用途；要執行原始命令，應由有權限者查閱指定 Git 快照。此預覽不修正文稿陳述、不補填盲測數字，也不把較新工具參數回填到來源歷史指令。

## 驗證紀錄

實際建置環境：Python 3.9.6、Python-Markdown 3.9；依賴只安裝於 repo 外的 `/tmp/a3-report-html-package35`。

| 項目 | 來源 | HTML |
|---|---:|---:|
| 圖像引用／內嵌圖片 | 總稿 4、附錄 0 | 4 |
| Markdown／HTML 表格 | 總稿 8、附錄 3 | 11 |
| fenced code／程式碼區塊 | 總稿 1、附錄 10 | 11 |
| Mermaid 原始碼及說明 | 1 | 1 |
| 對照表檔名／路徑省略 | 附錄 3 | 禁用檔名字串 0 處 |
| 盲測路徑命中 | 0 | 0 |

建置器每次都核對上述來源數量；所有內嵌圖片解碼後逐 bytes 與 Git PNG 相同，所有程式碼區塊與經上述路徑省略後的來源原碼相同。所有目錄與附錄錨點存在且不重複；沒有外部圖片、腳本、樣式表或相對檔案連結。另用合成字串確認私有路徑遮蔽不影響公開回歸路徑，未使用盲測資料。

共享瀏覽器實際載入後，4 圖均可解碼、沒有網路資源請求，表格與程式碼無水平溢出；已目視核對首頁、目錄及圖表。以 A4 內容寬 178 mm 套用列印樣式量測，11 表中最高約 209.34 mm，小於每頁內容高 260 mm，表格 `break-inside: avoid` 與標題避免孤行樣式均生效；這是列印樣式模擬檢查，未產生 PDF。另從 repo 外工作目錄重新建置，HTML bytes 完全相同。

來源 SHA-256：

- `REPORT_DRAFT.md`：`2798f850ecf980dd4c5d7ddcba86ae4e6f74f85cd732a71da88eb38ffa54ec09`。
- `APPENDIX_REPRODUCIBILITY.md`：`d8c4546aae329de65f4dfcbdfcc314855feb457095c0a6cc0fa2c535a862cce1`。

建置命令會印出來源 commit、Markdown 版本、數量、路徑省略數、HTML 大小及 SHA-256，方便獨立核對。

本次 `REPORT_PREVIEW.html` 為 **1,058,591 bytes**，SHA-256：`0990df9376c1ce3514b47f0e402680b66f0a5e1c80576acf4c30ce6341bc4eff`。

## 瀏覽器閱讀與列印為 PDF

用瀏覽器直接開啟 `REPORT_PREVIEW.html`；可離線閱讀。螢幕版左側為可捲動目錄，小螢幕改為上方目錄。

1. 按 `⌘P`（Windows／Linux 為 `Ctrl+P`）。
2. 紙張選 **A4**、直向、比例 **100%**，使用 CSS 預設頁邊距；關閉瀏覽器額外頁首／頁尾。
3. 列印目的地選「另存為 PDF」；背景圖形可開啟，以保留表頭底色。

`@page` 設定上 18 mm、左右 16 mm、下 19 mm；`@media print` 將目錄與附錄分頁，標題避免孤行，表格及表格列避免跨頁切斷，表頭可在分頁時重複，程式碼換行以免截掉長指令。此包交付 HTML，PDF 由使用者在瀏覽器列印。
