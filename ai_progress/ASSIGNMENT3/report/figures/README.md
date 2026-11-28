# Assignment 3 報告圖表

> 本資料夾（4 張 PNG＋本 README）以 `git show a3/runner:ai_progress/ASSIGNMENT3/report_figures/<檔名>` 逐檔位元組複製自 `a3/runner` 的 commit **`863408c`**；內容與該 commit 完全相同，以下為原始說明文字。CSV 與 `make_figures.py` 未複製到此處，如需重現請直接參考 `a3/runner` 該目錄。

只讀已 commit 的五份統計文件，未跑模型、評審或回答，未讀隱藏題目、盲測集或任何 B 判定分支。`make_figures.py` 從 Git blob 讀取固定快照，不採用來源工作檔的未提交變更，也不重新計算正式 metrics。

## 來源與重現

來源快照：`02bdddfe2aef40072ae7d4015f135df16c99386f`。下表 commit 是各來源在該快照以前最後一次修改的 commit；圖中的程式版本標籤不是統計文件的 commit。

| 來源檔（相對 repo） | 來源檔 commit | blob 內容 SHA-256 |
|---|---|---|
| `ai_progress/ASSIGNMENT3/formal/regression/metrics.json` | `36b63c955608669433498fcfc4efb3e6525d0d8c` | `16ae2b77899e1ab742119c3068ea94ad5a0eef0110adf4ced24ae7cc2097a394` |
| `ai_progress/ASSIGNMENT3/formal/regression/m5_reasons.json` | `8ecf342c550c7654c39fb6a7fe20bd86baaf5990` | `0ca6c574b617a376f2ff597aced66528066176b6ace8369e43a1ce7c751cb8f6` |
| `ai_progress/ASSIGNMENT3/day1/RECALL_V3_2746cee.md` | `42ac8e615746370447f5d859c2549419a8b86542` | `eab7d4217db2961ecec51b01b7d19d9412278c1675ea13b5ba8b3ca11d340bd4` |
| `ai_progress/ASSIGNMENT3/day1/RECALL_V3_a5583e5.md` | `be059fb0faa9d9970601d96a623ac09bc6f3b8b7` | `51aada968503c8c540482bec1bb19850922541c77329954f776419069aca3ea2` |
| `ai_progress/ASSIGNMENT3/day1/RECALL_V3_2be6c15.md` | `c78c3194557f959f9b519af61253a6de96f52104` | `767ff47d6ddf90347693a5e0e6ecd59faae0968649e8e71fc530213a561f16a6` |

生成環境：Python 3.9.6、matplotlib 3.9.4、Agg 後端。使用系統中文字型 `PingFang HK`（`/System/Library/AssetsV2/com_apple_MobileAsset_Font8/86ba2c91f017a3749571a82f2c6d890ac7ffb2fb.asset/AssetData/PingFang.ttc`），已檢查圖中文字的 CJK 字形覆蓋。

從 repo 根目錄執行（依賴可放在 repo 外的虛擬環境）：

```sh
python3 -m venv /tmp/a3-report-figures
/tmp/a3-report-figures/bin/python -m pip install matplotlib==3.9.4
/tmp/a3-report-figures/bin/python ai_progress/ASSIGNMENT3/report_figures/make_figures.py
```

預設 `--source-ref 02bdddfe2aef40072ae7d4015f135df16c99386f`，輸出到腳本所在目錄；可用 `--output-dir /tmp/a3-report-preview` 產生副本。`--english` 可強制英文。字型、作業系統或 matplotlib 版本不同可能改變 PNG 排版；CSV 的統計值由固定 Git 快照決定。PNG 為 200 dpi。所有 CSV 都有來源檔、來源 commit、快照及欄位定位，原始數值不先四捨五入；圖上的比例／摘要為顯示精度。

## 圖清單與計算方式

### (a) 隱藏 v3 三版本趨勢

- [a_recall_v3_trend.png](a_recall_v3_trend.png)；[對應 CSV](a_recall_v3_trend.csv)，15 列。
- 各版本分別取自己的 `RECALL_V3_<ref>.md` 中 `## 1. 摘要` 的同名欄與五行：偵測率（預期驗證器）、V1、V4、控制組誤判、偵測後修正成功。不解析逐執行明細，也不讀題目檔。
- 百分比 = 原表分子／原表分母；分子、分母與原儲存格文字均保留在 CSV。修正成功是條件於已偵測的成功率，不能改用全部正例或全部執行作分母，也不用 `status=repaired` 代替成功。
- 本次三版本的五格統計均有提供，無缺格。 若將來來源缺格，CSV 留空、圖上標示未提供；分母 0 時比例留空，不當成 0%。
- 版本開發歷程統計僅作描述；不據此估計因果改善或視為獨立正式驗證。

### (b) 正式回歸 M5 After 分布

- [b_m5_after_distribution.png](b_m5_after_distribution.png)；[對應 CSV](b_m5_after_distribution.csv)，5 列總分布＋15 列 V 規則 UNKNOWN 分布。
- 左圖：`metrics.json` 的 `summary.arms.after.M5.final` 提供 PASS 17、VIOLATION 0、UNKNOWN 200；將 UNKNOWN 換成 `m5_reasons.json` After 各列 `final.primary` 合計：AMBIGUOUS 117、OUT_OF_SCOPE 42、MISSING_DATA 41，合計仍為 217 個驗證項目。
- 右圖只畫 UNKNOWN，依 `final.by_verifier` 加總 V1–V5 × 三原因（合計 200）；不推估各 V 的 PASS 數。CSV 的右圖 ratio 分母是所有 UNKNOWN 200，不是各 V 自己的總數。
- 這是 24 列回覆中的驗證項目計數；初稿與定稿一致，只用定稿，不能相加成兩批。Before flag off 不適用，未當作零畫入。

### (c) M8 計時 B 延遲

- [c_m8_timing_b_latency.png](c_m8_timing_b_latency.png)；[對應 CSV](c_m8_timing_b_latency.csv)，48 列。
- 唯一觀測值來源是 `metrics.json` 的 `rows[].wall_s`，依裁定 7 代表 manifest 的 monotonic `elapsed_s`（計時 B），**不使用受睡眠污染的 `latency_s` 計時 A**。
- 每組 24 個點＝12 題各兩輪；BB06 的每列含兩個對話 turn。箱形圖使用中位數、四分位與 1.5 IQR 鬚線；全部觀測點都疊加，沒有刪除離群點。水平線為 180 秒。
- Before 中位 51.025 秒、p90 84.071 秒；After 中位 102.660 秒、p90 193.927 秒。p90 使用排序後 `(n−1)×0.9` 線性內插，並核對已存 summary。超過 180 秒：Before 0/24、After 3/24。

### (d) Judge 24 對配對差

- [d_judge_paired_difference.png](d_judge_paired_difference.png)；[對應 CSV](d_judge_paired_difference.csv)，24 列。
- `metrics.json` 的 `pairs` 依 `(case, run)` 連接 Before／After，且逐列核對 `rows`。取 `judge.total_100` 含註記版，差值 = After − Before，未使用四捨五入後的兩臂平均相減。
- 全部 48 列的 `judge_without_note.total_100` 都與含註記版相同、`identical_input=true` 且無註記；CSV 另保留去註記兩邊分數與差值，圖只畫一次。沿用評審結果不算額外獨立評分。
- BB01 run1 以紅色標示：Before 82、After 21、差值 -61。配對差平均 -5.91666667、中位 -3；14 負、6 正、4 零。
- 24 對來自 12 題各兩輪，不是 24 個獨立題目；未作顯著性檢定或新增結論。評審分數也不代替 M1–M3 的盲化 AI 判定。

## 執行核對

腳本檢查 48 列／24 對唯一性、兩組各 24 列成功、M5 來源逐列與摘要相符、UNKNOWN 原因及 V 規則加總、兩種 judge 變體同分、計時 B 中位與 p90 相符。缺漏／重複／不符時停止；RECALL 缺格依要求留空，不推估。此工具只繪圖，不呼叫任何模型或修改正式統計。
