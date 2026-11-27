# 報告單檔 HTML 預覽（包 45）

`REPORT_PREVIEW.html` 包含報告總稿、英文摘要、§4.3 盲測集非判定指標、可重現性附錄、目錄及 4 張內嵌 PNG。圖片與 CSS 均在檔內；不載入網路字型、JavaScript 或 Mermaid 服務，不需要 pandoc／TeX，不重算實驗指標。

## 來源與產生指令

預設來源為 `a3/report-results` 的固定 commit **`e3afbe944db791baef4697eeefcfa986eadaa16c`**，不隨分支頭移動。`--source-ref` 可明確指定其他快照。

建置器只以唯讀 Git 指令取得指定 commit 的允許清單：

- `git show`：`ai_progress/ASSIGNMENT3/report/REPORT_DRAFT.md`。
- `git show`：同目錄 `APPENDIX_REPRODUCIBILITY.md`。
- `git ls-tree` 列出同目錄 `figures/` PNG，再以 `git show` 讀圖像 bytes。

不讀工作樹中的報告或圖片，也不讀原始盲測題目、結果、判定或對照表。

在 repo 根目錄執行。若尚無 Python-Markdown，僅於自己的 repo 外 venv 安裝，不改 `requirements.txt`：

```sh
python3 -m venv /tmp/a3-report-html
/tmp/a3-report-html/bin/python -m pip install Markdown==3.9
/tmp/a3-report-html/bin/python ai_progress/ASSIGNMENT3/report_build/build_html.py
```

指定來源與輸出位置：

```sh
/tmp/a3-report-html/bin/python ai_progress/ASSIGNMENT3/report_build/build_html.py \
  --source-ref e3afbe9 \
  --output /tmp/REPORT_PREVIEW.html
```

本次重用包 35 已有的 repo 外環境 `/tmp/a3-report-html-package35`（Python 3.9.6、Python-Markdown 3.9），未新增安裝或啟動其他服務。

## 呈現與路徑省略

- 使用 `tables`、`fenced_code`、`toc`、`sane_lists`；保護根層及列表內的 fenced code，維持原碼與換行。
- Mermaid 保留為程式碼，前加「此處為流程圖原始碼」，不執行或轉圖。
- 系統字型堆疊包含 PingFang TC、Hiragino Sans GB、Microsoft JhengHei、Noto Sans CJK TC；不下載字型。
- 附錄相對 Markdown 連結轉為同檔錨點，目錄同樣只連向檔內。
- 僅在 HTML 呈現層省略敏感字串，來源 Markdown 不改：`key.csv`／`key.json` 檔名及所屬完整路徑改為 `〔對照表路徑省略〕`；盲測保管路徑改為 `〔盲測保管路徑省略〕`；`~/Developer` 或 `/Users/使用者/Developer` 私人工作目錄改為 `〔私人工作目錄省略〕`。
- 公開方法中的 `match_key`、`--key` 參數名、英文 `Keywords` 與雜湊承諾檔名仍保留，它們不含對照表資料。包含省略標記的命令供閱讀；實際重現時應由有權限者查閱來源快照。

## 包 45 的 Python 驗證紀錄

| 項目 | 來源 | HTML |
|---|---:|---:|
| 圖像引用／內嵌 PNG | 總稿 4、附錄 0 | 4 |
| Markdown／HTML 表格 | 總稿 9、附錄 3 | 12 |
| fenced code／程式碼區塊 | 總稿 1、附錄 10 | 11 |
| Mermaid 原始碼與說明 | 1 | 1 |
| 對照表檔名／路徑省略 | 附錄 3 | 禁用檔名字串 0 處 |
| 盲測保管路徑省略 | 總稿 1 | 禁用保管路徑 0 處 |
| 私人 Developer 工作目錄省略 | 總稿 3 | 禁用工作目錄 0 處 |

所有內嵌圖片解碼後逐 bytes 與 Git PNG 相同；所有程式碼區塊與經路徑省略後的來源原碼相同。所有目錄與附錄錨點存在且不重複，沒有外部圖片、腳本、樣式表或相對檔案連結。英文摘要兩段與 §4.3 內容依指定報告快照呈現；§4.3 僅為彙總數字及待判定說明，未載入或嵌入盲測題目／文件／回覆。

本包只做 Python 解析與內容檢查，未啟動瀏覽器、Ollama 或任何模型，也未讀其他代理目錄。包 35 的瀏覽器檢查屬舊版預覽的歷史驗證，本次未重做。

來源 SHA-256：

- `REPORT_DRAFT.md`：`6582963426cd936dc36e8df117f2ddedc9da58aafed8f92dab2fdcee64936a66`。
- `APPENDIX_REPRODUCIBILITY.md`：`d8c4546aae329de65f4dfcbdfcc314855feb457095c0a6cc0fa2c535a862cce1`。

HTML 大小：**1,070,466 bytes**。SHA-256：`06b3bdce478381bfd526c009c441139d8d5311c9e464cec0d989dd9a6508b61e`。

建置命令會印出來源 commit、Markdown 版本、各項數量、路徑省略數、HTML 大小與 SHA-256。重新建置同一快照會得到相同 bytes。

## 瀏覽器閱讀與列印為 PDF

直接開啟 `REPORT_PREVIEW.html`，可離線閱讀。螢幕版左側為目錄，小螢幕改置上方。

1. 按 `⌘P`（Windows／Linux 為 `Ctrl+P`）。
2. 選 A4、直向、100% 比例，使用 CSS 預設頁邊距，關閉瀏覽器額外頁首／頁尾。
3. 選「另存為 PDF」；可開啟背景圖形以保留表頭底色。

`@page` 設上 18 mm、左右 16 mm、下 19 mm；`@media print` 將目錄與附錄分頁，標題避免孤行，表格及列避免跨頁切斷，表頭可重複，長程式碼換行。本包交付 HTML，PDF 由使用者在瀏覽器列印。
