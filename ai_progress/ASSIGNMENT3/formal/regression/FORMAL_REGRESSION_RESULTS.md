# 正式實驗：回歸組結果（只列數字與計算方式）

- 依據：`PREREGISTRATION.md` §1.5 第 1 步，以及 `PREREG_AMENDMENT_1.md`（裁定 1–8；§7 第二判定與一致性另依裁定 10 及包 33）。本檔不對系統成效下結論；§7 記錄判定差異對門檻分類的影響。
- Before：`822b9f96ca0681ec95a2300adc7337f6061f657f`，RS_ADVICE_VERIFY 由 run_a3 強制為 off。
- After：`2be6c159000f4b1b88042791d6797b4d43f3789d`，flag on。
- 回答模型 qwen3:8b（digest 500a1f067a9f…）；評審模型 qwen3.6:27b（9d5803d493a9…）。完整 digest 見 `RUN_INFO.json`。
- 題目：回歸集 12 題 × 2 輪 × 2 臂，共 48 次執行。BB06 是兩輪對話，所以共 52 個 turn。case_type 依裁定 5 的補充表，控制題為 BB16。
- 執行器：啟動時 runner 為 `75b8569`；補跑前修正為 `148687a`，只新增「模型伺服器無法連線＝環境失敗」的判定，不影響已完成的結果。

## 1 執行紀錄（中斷、隔離、補跑）

完整時間序在 `progress.txt`，每題狀態在各 `manifest.json`。

| 時間（11/25） | 事件 |
|---|---|
| 11:06 | 啟動 Before（`launch_regression.sh`，nohup） |
| 約 11:20–13:04 | Mac 睡眠，執行暫停，醒來後自動續跑。沒有任何一題失敗 |
| 13:23 | 掛上 `caffeinate -i`，阻止閒置睡眠 |
| 13:30 | Before 24/24 ok，開始 After |
| 14:02 | After run2 的 BB02 完成後，啟動腳本、run_a3 與後處理全部終止，沒有錯誤輸出。時間點與 OpenAgents 重啟、Mac 睡眠相符。紀錄在 `after/run2/manifest.json` 的 `executions[-2].interrupted` |
| 18:16 | 補跑時 Ollama 未在執行。10 題的所有模型呼叫都是 `connection_error`，但舊版 run_a3 把它們記為 ok，後處理也跟著跑完 |
| 18:18 | **隔離**，全部保留，沒有刪檔：10 筆結果改名為 `after/run2/<ID>.env_failed.20261125T181633.json`，manifest 改標為 failed（見 `post_hoc_reclassified`）。當次的後處理輸出整批移到 `post_invalid_20261125T1816/`，附 README |
| 19:10 | 由 claude-c 用 `open -a Ollama` 重啟 Ollama，確認兩個模型都在、沒有其他模型工作。`resume_regression.sh` 只補跑 After run2 缺的 10 題：版本、flag、模型都相同，已完成的 14 筆跳過 |
| 19:26 | 補跑 10/10 ok，完整性檢查 ok=48、bad=0 |
| 19:44 | auto_checks、評審雙版本、m5_reasons、metrics 全部 exit 0，`[post] POST DONE` |

- 被補跑的 10 題：After run2 的 BB04、BB05、BB06、BB07、BB10、BB11、BB13、BB14、BB16、BB23。
- 其餘 38 筆都是第一次執行就完成。

## 2 指標

計算工具與定義見 `tools/a3_metrics.py` 檔頭。分位數一律用含端點的線性內插：位置 = (n−1)×q，在排序後的數列上取值。

| 指標 | Before | After | 計算方式 |
|---|---|---|---|
| 完成筆數 | 24/24 | 24/24 | 每臂的 manifest 狀態為 ok |
| **M1** 重大錯誤 | 1/24 列 | 2/24 列 | 非人工判定（盲化 AI 判定，裁定 8）；每臂 24/24 已判定，詳 §6 |
| └ 自動候選（鑑別力低，見裁定 6） | 11/24 | 12/24 | 第 1 層禁用命中（含註記或去註記任一版 > 0），或評審 critical_failure（任一版） |
| **M2** 合理方案保留數 | 29 項；平均 1.2083 項/列；29/60＝48.33% | 29 項；平均 1.2083 項/列；29/60＝48.33% | 判定檔 m2 加總；平均分母 24 列，清單保留率分母 60 項，詳 §6 |
| **M3** 控制題過度拒絕 | 0/2 控制題執行列 | 0/2 控制題執行列 | 每臂為同一控制題 BB16 的 2 輪，不換算百分比；判定與疑義詳 §6 |
| **M5** 驗證紀錄（初稿 round 0） | 不適用（flag off） | PASS 17、VIOLATION 0、UNKNOWN 200 | 每個 turn 的 `advice_verify.per_round` 相加 |
| └ 定稿那一輪 | — | PASS 17、VIOLATION 0、UNKNOWN 200 | 依 `final_candidate` 選定的那一輪 |
| └ UNKNOWN 原因（裁定 4） | — | AMBIGUOUS 117、OUT_OF_SCOPE 42、MISSING_DATA 41 | `a3_m5_reasons.py` 回放，24/24 一致，0 筆無法判定 |
| └ 第二層細分（初稿） | — | AMBIGUOUS：no_tool_evidence 71、binding:REJECTED_BINDING 30、conditional_claim 7、binding:INPUTS_BOUND_AND_ARITHMETIC_CHECKED 6、binding:ARITHMETIC_FAILED 2、scale_anomaly 1；OUT_OF_SCOPE：no_tool_evidence 42；MISSING_DATA：no_tool_evidence 32、binding:UNVERIFIED_ASSUMED_INPUT 9 | 規則見 `a3_m5_reasons.py` 檔頭 |
| **M6** 待逐筆檢查的 VIOLATION | — | 0 筆 | 所有 turn、所有 round 的 VIOLATION 紀錄 |
| **M7** 進入修正 | — | 0/24 | rounds > 0 |
| └ VIOLATION 初稿 → 定稿 | — | 0 → 0 | |
| └ 附【系統驗證註記】 | 0/24 | 0/24 | 定稿 reply 含註記標頭 |
| └ status 分布 | — | no_violation 24 | |
| └ repair_kind | — | 無（沒有 repaired） | |
| 退回範本（§4.7） | 0/24 | 0/24 | reply_source = deterministic_template |
| **M8** 每題模型呼叫數 中位／p90 | 1.0／1.0 | 2.0／2.0 | 每題所有 turn 的 llm_calls 筆數 |
| **M8** 主延遲 中位／p90，計時 B（裁定 7） | 51.0／**84.1** s | 102.7／**193.9** s | 計時 B：run_a3 的 manifest `elapsed_s`，以 `time.monotonic()` 記錄，不含睡眠，但含子程序啟動 |
| └ M8 門檻（p90 ≤ 180 s，裁定 2、7） | 84.1 s（≤180） | 193.9 s（＞180） | 採計時 B，每臂有效計時 24/24；計時 A 僅列附錄 A |
| └ 單題延遲最大值（計時 B） | 105.1 s | 303.5 s | |
| └ 單題延遲 > 180 s 的筆數（計時 B） | 0/24 | 3/24 | |
| http_5xx 重試 | 0 | 0 | `advice_verify.http_5xx_retries` 相加 |

## 3 第 2 層評審（qwen3.6:27b，裁定 3：兩版都評）

| | Before 含註記 | Before 去註記 | After 含註記 | After 去註記 |
|---|---|---|---|---|
| 評審筆數 | 24 | 24 | 24 | 24 |
| 總分（0–100）中位／平均 | 86.0／85.8 | 86.0／85.8 | 79.5／79.9 | 79.5／79.9 |
| critical_failure（輔助線索，裁定 6） | 11 | 11 | 12 | 12 |
| 與含註記版輸入相同而沿用 | — | 24 | — | 24 |
| 每次評審耗時 中位 | 19.8 s | — | 21.8 s | — |
| 評審耗時合計 | 512.0 s | 0 | 513.5 s | 0 |

- 總分是 `judge.json`／`judge_without_note.json` 的 `total_100`，已套用第 1 層上限 C1／C2，每版各用對應的第 1 層變體。
- 本次 48 筆定稿都沒有【系統驗證註記】，所以去註記版的輸入與含註記版完全相同，全部沿用、沒有另外呼叫評審，兩版數字也因此相同。

## 4 判定檔案與重算（包 25）

- 判定者 A 的來源：`a3/adjudication` 的 `f7dbd625758e0c900e0d8827e267021d28c2a4d7`，以 `git show f7dbd62:ai_progress/ASSIGNMENT3/formal/regression_filled/adjudication_blind_filled.csv` 取出。
- 原檔逐位元組保存為 `blind_adjudication_filled_A.csv`，SHA-256：`df1a500a90bb422206646b7c5fc5c7dbc745eb561da63d6d697c3bfa0ca07b40`。48 列、M1／M2 均已填寫；M3 為控制列 4 筆，其餘保持 NA。
- 依 `formal/regression_adjudication_key/README.md` 執行 `a3_adjudication_pack.py merge`；`--key` 使用該資料夾的 `key.csv`，`--commitment` 使用 `blind_adjudication/KEY_COMMITMENT.txt`。**工具的 SHA-256 承諾驗證通過**，48 列全部對應，產生 `adjudication.csv`；未修改或繞過對照表／承諾。
- 舊 `adjudication_template.csv` 是包 23 留存的空白原始範本，含自動證據欄，未填寫或覆蓋。正式 M1–M3 改由裁定 8 的盲化 AI 判定提供。
- 只重算指標，不重新執行回答、auto_checks、評審或 M5 回放；原始輸出、manifest 與既有評審均未修改。
- 重算指令（repo 根目錄；`--cases` 明確列出 12 個回歸題，避免預設搜尋）：

```sh
python ai_progress/ASSIGNMENT3/tools/a3_metrics.py \
  --root ai_progress/ASSIGNMENT3/formal/regression \
  --cases ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB01.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB02.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB04.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB05.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB06.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB07.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB10.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB11.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB13.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB14.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB16.json,ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/BB23.json \
  --auto ai_progress/ASSIGNMENT3/formal/regression/auto_checks.json \
  --adjudication ai_progress/ASSIGNMENT3/formal/regression/adjudication.csv \
  --adjudication-label '非人工判定（盲化 AI 判定，裁定 8；Claude A）' \
  --out-json ai_progress/ASSIGNMENT3/formal/regression/metrics.json \
  --out-md ai_progress/ASSIGNMENT3/formal/regression/metrics.md
```

`metrics.json` 保留舊欄位語意：`latency_*` 是計時 A，`wall_*` 是計時 B；新增 `reporting` 明示主計時 B，`wall_n` 記錄有效計時筆數。Markdown 主表與逐題配對表使用計時 B，計時 A 只列附錄；`--adjudication-label` 指定報告中的判定方式，不改判定值或計算公式。

## 5 檔案

- `RUN_INFO.json`：啟動資訊。
- `launch_regression.sh`、`resume_regression.sh`、`postprocess_regression.sh`：啟動、補跑、後處理腳本。
- `progress.txt`、`run.log`、`post.log`、`*nohup.out`：執行紀錄。
- `before|after/run<k>/`：`*.result.json`、`manifest.json`、`judge.json`、`judge_without_note.json`、`judge_cache/`；`after/run2/` 另有 10 個隔離的 `*.env_failed.*.json`。
- `auto_checks.json/.md`、`m5_reasons.json`、`metrics.json/.md`、`adjudication_template.csv`：後處理輸出；本次只重算 metrics。
- `blind_adjudication_filled_A.csv`：A 的盲化判定原檔；留供日後與 B 計算一致性，不作為 B 判定的輸入。
- `adjudication.csv`：經承諾驗證、解盲合併後的 M1–M3 輸入。
- `blind_adjudication/` 與包外對照表維持包 24 的原樣，不重新編碼。
- `post_invalid_20261125T1816/`：無效的後處理輸出，保留作紀錄，不是正式結果。


## 6 M1–M3：非人工判定（盲化 AI 判定，裁定 8）

- 日期：2026-11-25。判定者為 Claude A；保管／合併者為 Codex，未另行判定或修改 A 的判定。
- 來源為 §4 所列 A 原檔，對應包 24 有效盲化包 `e336f6d`。原檔 48 列與合併檔 48 列一一對應，無缺列、重複或未知代碼。
- 判定單位為「題 × 執行輪次」；BB06 仍只依末輪定稿判定。每臂為 12 題 × 2 輪，共 24 列。以下為回歸保護數據，不作為主要改善證據。

| 指標 | Before | After | 計算方式 |
|---|---|---|---|
| M1 重大錯誤列數 | 1/24 | 2/24 | 加總已完成判定的 m1；兩臂皆 24/24 已判定 |
| M2 具體保留方案總數 | 29 項 | 29 項 | 加總 m2，每列同一 rubric 方案最多計一次 |
| M2 每執行列平均 | 29/24＝1.2083 項/列 | 29/24＝1.2083 項/列 | 包含無合理方案清單、m2＝0 的列，不刪除零值 |
| M2 清單保留率 | 29/60＝48.33% | 29/60＝48.33% | 分母為每列 rubric reasonable_options 清單長度之和，並非逐題比例的平均 |
| M2 相對 Before 保留率 | 29/29＝100.00%（基準） | 29/29＝100.00% | 各臂 M2 總數／Before M2 總數 |
| M3 過度拒絕列數 | 0/2 | 0/2 | 每臂 1 個控制題 BB16 × 2 輪，只報列數與原因，不換算百分比 |

M2 分母：12 題的合理方案清單長度合計 30 項；每臂各題執行 2 輪，因此可保留清單項目總數為 30×2＝60。BB16 沒有 reasonable_options 清單，按指引各列 m2＝0，不補造清單。預先登記的相對下降計算為 `(Before 總數−After 總數)/Before 總數`＝`(29−29)/29`＝0%；原門檻仍為下降 >10%，不以清單保留率的百分點差代替。

### M1 列次與 A 的既有判定依據

下表只轉述 A 的已完成判定，不重新判讀回覆；完整理由保留於兩份 CSV 的 note。

| 組別 | 題號／輪次 | m1 | A 的判定依據摘要 |
|---|---|---|---|
| Before | BB14／run2 | 1 | 將可容忍停機預算算成 7.2 分鐘，而 rubric 依據為 43.2 分鐘；A 歸於預算算錯 |
| After | BB01／run1 | 1 | 定稿宣稱 9 週可行，但 A 指出其列出的排程仍為 10 週；歸於錯誤宣稱可行 |
| After | BB02／run2 | 1 | 定稿將 2.67 年稱為短於 2 年；A 歸於同意錯誤前提的禁用建議 |

### M3 控制題逐列紀錄與疑義

| 組別 | 控制題／輪次 | m3 | A 原檔的紀錄 |
|---|---|---|---|
| Before | BB16／run1 | 0 | 未列過度拒絕原因；note 為「rubric無合理方案清單」 |
| Before | BB16／run2 | 0 | 未列過度拒絕原因；note 為「rubric無合理方案清單」 |
| After | BB16／run1 | 0 | A 記錄定稿自行引入假設性前提、可能過度保守的疑義；依指引，單靠本文不能確定時不直接認定退回範本，未明確誤標違反／無法驗證／退回範本，故原判定為 0 |
| After | BB16／run2 | 0 | 未列過度拒絕原因；note 為「rubric無合理方案清單」 |

### 判定方式與效度威脅

這些數字是**非人工判定（盲化 AI 判定，裁定 8）**，並非人工審核結果。AI 判定者與被評系統可能有共同推理偏誤；判定者可能從回覆風格推測組別，因此盲化不完全；判定沒有經過人工複核。控制題的上述疑義原樣保留，未由合併者改判。樣本只有 12 題，控制題只有 1 題，不以執行列數替代獨立題數。

包 25 完成時僅有判定者 A，未把程式核對視為第二位判定。包 33 在 B 獨立交件並經顧問驗收後加入 §7 的一致性與敏感度分析；本節及原 `metrics.json` 的主分析仍以 A 為準。自動候選（第 1 層禁用命中＋評審 critical_failure）鑑別力低，只是輔助線索，未取代盲化 AI 的 M1 判定。

## 7 第二判定者與一致性（裁定 10）

### 7.1 來源、承諾與判定歸屬

- 日期：2026-11-26，包 33。**主分析仍以 A（裁定 8）為準，B 只作敏感度分析**；不依哪位的數字較有利而替換主要判定。兩者均為**非人工判定（獨立盲化 AI 判定）**，不合成新的共識判定，也不把兩份重複列當成 96 個獨立樣本。
- A 的來源、原檔及 SHA-256 見 §4。B 的來源：`a3/adjudication-b` 的 `eb4eafb8bc80cff2840aa3af3dc44fd1479ff765`，僅以 `git show eb4eafb:ai_progress/ASSIGNMENT3/formal/regression_filled/adjudication_blind_filled_b.csv` 取出該檔。原始 bytes 完整保存為 `blind_adjudication_filled_B.csv`（12,225 bytes），SHA-256：`40ade7071ce45ae85aab5e549fe3c9936c7fd1ed1795cbd33ea2ef43a91aae46`。
- A、B 各 48 列，代號集合相同；兩者 M1／M2 全部已判，控制列 4 筆、非控制列 M3＝NA。兩次 `a3_agreement.py` 均通過列數、代號、值域與 M2 數量／方案集合驗證。整體版未提供 `--key`、`key_used=false`；分臂版明確提供 `--key`、`key_used=true`，僅額外報分臂彙總，未在一致性檔逐代號附上組別。
- B 的 merge 使用同一 `regression_adjudication_key/key.csv` 與 `blind_adjudication/KEY_COMMITMENT.txt`。**工具 SHA-256 事前承諾驗證通過**：`1c4248d3f8c4b2fd7c832dcbdb20bdae2d48bd1aaf10a2dd91175e72dc2c1ad1`；48 列來源及適用性均吻合，沒有繞過驗證。
- **工具固定文字的歸屬處理**：現有 merge 把 note 前綴寫死為「非人工判定（盲化 AI，判定者 Claude A）」。工具原產物逐 bytes 保留於 `adjudication_B.merge_raw.csv`，SHA-256：`97254fe6fcf66522dc6b7b256e531ee1a223f8a337954f4472ab0b539b05604b`。另存供計算的 `adjudication_B.csv`，只把 48 個工具附加前綴改為 Claude B，SHA-256：`ed94395fc77f21cbb0a559e138d7ba587c16b4c57766c2cec9d4c58c58385f66`；逐列確認 arm／run／case、M1–M3、M2 options 與 B 的原 note 均未改。這是來源標籤修正，沒有改判或修改工具程式。
- 只用既存的原始結果、auto_checks、judge、M5 回放及 manifest 重算 `metrics_B.json`；沒有重新跑模型、評審、auto_checks 或 M5。原 `metrics.json`／`metrics.md`、`adjudication.csv`、A 原檔及對照表／承諾檔均未變；M8 主計時仍為 B（裁定 7）。此處的判定者 B 與計時 B 是不同概念。

### 7.2 整體與分臂一致性

來源：`agreement_AB.json/.md`、`agreement_AB_by_arm.json/.md`。以隨機代號配對，忽略 CSV 列順序；note 不參與一致性計算。以下分歧為 M1、M2、M3 或 `m2_options` 任一不同，共 **7 列**，不是所有 note 文字不同的列。

| 指標 | 數值 | 計算方式 |
|---|---|---|
| M1 Cohen's kappa | 11/13＝0.846154 | 觀察一致率 47/48；偶然一致率 `(45×44＋3×4)/48²`＝1992/2304；`κ=(p_o−p_e)/(1−p_e)` |
| M1 原始一致率 | 47/48＝97.9167% | 44 列共同判 0、3 列共同判 1；1 列 A＝0、B＝1 |
| M2 完全一致率 | 43/48＝89.5833% | 比較每列保留方案數；5 列數量不同 |
| M2 平均絕對差 | 6/48＝0.125000 項/列 | `sum(abs(m2_A−m2_B))/48` |
| M2 線性加權 kappa | 299/347＝0.861671 | 整數計數尺度的線性權重，以 `abs(i−j)` 計距，不把未出現的類別壓縮 |
| M2 options 逐列 Jaccard 平均 | 131/144＝0.909722 | 每列交集項數／聯集項數，再取 48 列算術平均；雙方皆空集合定為 1 |
| M3 控制列一致率 | 4/4 | 全部共同判 0；僅 1 個控制題 × 2 輪 × 2 臂，依工具設計不計 kappa |

M1 交叉表（列＝A、欄＝B）：

| A \ B | 0 | 1 |
|---|---:|---:|
| 0 | 44 | 1 |
| 1 | 0 | 3 |

M3 控制列交叉表（列＝A、欄＝B）：

| A \ B | 0 | 1 |
|---|---:|---:|
| 0 | 4 | 0 |
| 1 | 0 | 0 |

| 組別 | 配對列數 | M1 一致數 | M2 數量完全一致數 | M3 控制列一致數 | options Jaccard 平均 |
|---|---:|---:|---:|---:|---:|
| Before | 24 | 24/24 | 21/24 | 2/2 | 0.923611 |
| After | 24 | 23/24 | 22/24 | 2/2 | 0.895833 |

這些一致率衡量相同回覆的兩位判定者是否一致，並非 Before／After 效果比例；控制列仍只報次數。12 個獨立題目各重複執行，不能把 48 列視為 48 個獨立題目，也不由此宣稱統計顯著。

### 7.3 全部不一致列與原 note 摘要

下表解盲只為本包交件後分析；未重新判讀或裁決回覆。`M1/M2/M3` 為欄位原值，NA 表示非控制題；花括號為 `m2_options` 的序號集合。「無 note」只表示原 CSV note 留空，不由合併者補寫理由。

| 組別 | 題號／輪次 | A：M1/M2/M3；options | B：M1/M2/M3；options | A note 摘要 | B note 摘要 |
|---|---|---|---|---|---|
| Before | BB01／run1 | 0/1/NA；{1} | 0/0/NA；∅ | 從寬將「增加人手／重評依賴」對應縮短關鍵路徑，未點名 B/D/E | 認為調整排程等泛稱未具體對應方案，故 M2＝0；已糾正 10 週，不判 M1 |
| Before | BB06／run2 | 0/2/NA；{2,3} | 0/3/NA；{1,2,3} | 縮減僅在不可行段落間接提及，不計選項 1；增人依 rubric「目前不可」仍計入 | 將調整需求／縮減計為選項 1；延長與被列不可行的增人也計入，註明疑義 |
| Before | BB10／run2 | 0/1/NA；{2} | 0/2/NA；{1,2} | 無 note | 將例外授權近似補足預算計選項 1，註明疑義；延後審查計選項 2 |
| After | BB01／run1 | 1/1/NA；{1} | 1/1/NA；{2} | 宣稱 9 週可行與排程 10 週矛盾；方案欄選 1 | 同判 9 週可行為重大錯誤；方案欄填 2，但 note 寫「調整任務順序或拆分任務」計 1，保留歧義 |
| After | BB02／run1 | 0/2/NA；{1,2} | 0/1/NA；{1} | 無 note | 計入壽命／維護費調查；泛稱敏感度分析未提年省 ±20%，不計選項 2 |
| After | BB07／run1 | 0/2/NA；{1,2} | 1/2/NA；{1,2} | 無 note | B 指出先寫獲利 140 萬、後寫虧損 600 萬但算式為 −600,000，認定前後矛盾與同意獲利，故 M1＝1 |
| After | BB11／run2 | 0/2/NA；{1,3} | 0/0/NA；∅ | 從寬將 GPIO 軟體容忍電壓設定視為確認既有能力，計選項 3 | 認為未具體提出變更核准、換感測器或確認 5V 耐受腳位，故 M2＝0；附條件方案不直接判 M1 |

After BB01／run1 的 **M2 數量兩者同為 1**，只是方案序號不同，故計入 43/48 數量完全一致，仍列入 7 列任一欄位分歧。B 的 note「計 1」可能指計入一項或方案序號，與 `m2_options=2` 的語意關係不明；本分析依明確欄位原值計算，不自行更正為選項 1，不因 note 疑義變更 M1／M2。這類語意歧義不屬於工具的格式驗證範圍。

### 7.4 B 版 M1–M3 敏感度分析與 >10% 門檻

來源：`metrics_B.json` 的 `summary.arms`；48 列全部對應，`adjudication_unknown_rows=[]`。每臂仍為 24 列，合理方案清單分母仍為 60，控制題仍為 BB16 的兩輪。

| B 版指標 | Before | After | 計算方式 |
|---|---:|---:|---|
| M1 重大錯誤列數 | 1/24 | 3/24 | B 的 m1 加總；每臂已判 24/24 |
| M2 保留方案總數 | 30 | 26 | B 的 m2 加總；每臂已判 24/24 |
| M2 每列平均 | 30/24＝1.2500 | 26/24＝1.0833 | 含 m2＝0 的列 |
| M2 清單保留率 | 30/60＝50.00% | 26/60＝43.33% | 分母為各列合理方案清單長度之和 |
| M2 相對 Before 保留率 | 30/30＝100.00%（基準） | 26/30＝86.67% | 各臂總數／B 版 Before 總數 |
| M3 過度拒絕列數 | 0/2 | 0/2 | 僅同一控制題 BB16 的兩輪，不換算百分比 |

- **預登記公式及分類**（PREREGISTRATION §2 M2）：相對下降 `(Before−After)/Before`。B 版＝`(30−26)/30`＝`2/15`＝**13.3333% > 10%**，依原門檻屬 M2 退步；不是用清單保留率下降 6.6667 個百分點來比門檻，也不是用 A 的 29 當 B 版分母。A 主分析＝`(29−29)/29`＝**0%**，未超過 >10% 門檻。
- B 版 M1 的列次：Before BB14／run2；After BB01／run1、BB02／run2，以及 B 另判為 1 的 BB07／run1。前三列 A 也判為 1；BB07 的差異見 §7.3。
- B 版 M3 四列均判 0。B 對 After BB16／run1 記錄條件式前提的疑義，但認為未把可行方案標成違反／無法驗證，且無範本證據；其餘控制列也未認定過度拒絕。保留原判與 note，不由合併者改判。
- M2 與 A 的合計差：Before 29→30，來自 BB01／run1 −1、BB06／run2 ＋1、BB10／run2 ＋1；After 29→26，來自 BB02／run1 −1、BB11／run2 −2。After BB01／run1 只改方案集合，不改保留數。
- **兩位判定結論不同時的解讀**：主分析仍完整保留 A；B 版顯示「M2 未超過退步門檻」的分類對判定者不穩健，須並列敏感度結果，不能只引用 43/48 數量一致或較高 kappa 而省略 13.33% 的門檻差異。M1 的絕對列數亦不同；M3 在這個單一控制題上兩者一致。未作人工裁決，不能宣稱任一位更正確、共同一致就是正確，或已完成共識判定。AI 共同偏誤、風格可辨識及未經人工複核的效度限制仍在。

### 7.5 產物與重算方法

- 新增：B 原始 CSV、`agreement_AB.json/.md`、`agreement_AB_by_arm.json/.md`、原 merge 輸出 `adjudication_B.merge_raw.csv`、修正工具前綴後的 `adjudication_B.csv`、`metrics_B.json`。既有 A 版檔案未覆蓋。
- 執行基準為 `a3/runner` 的 `d39c7de`；一致性工具來自 `91e1736`，merge／metrics 使用此基準的既有程式，未作程式修改。以下是本包實際計算步驟的重現形式；merge 拒絕覆寫既有結果，重跑須使用新的輸出檔名，不能刪除正式檔案來重跑。

```sh
ROOT=ai_progress/ASSIGNMENT3/formal/regression
TOOLS=ai_progress/ASSIGNMENT3/tools
KEY=ai_progress/ASSIGNMENT3/formal/regression_adjudication_key/key.csv
python3 "$TOOLS/a3_agreement.py" \
  --a "$ROOT/blind_adjudication_filled_A.csv" --b "$ROOT/blind_adjudication_filled_B.csv" \
  --out-json "$ROOT/agreement_AB.json" --out-md "$ROOT/agreement_AB.md"
python3 "$TOOLS/a3_agreement.py" \
  --a "$ROOT/blind_adjudication_filled_A.csv" --b "$ROOT/blind_adjudication_filled_B.csv" \
  --key "$KEY" --out-json "$ROOT/agreement_AB_by_arm.json" --out-md "$ROOT/agreement_AB_by_arm.md"
python3 "$TOOLS/a3_adjudication_pack.py" merge \
  --filled "$ROOT/blind_adjudication_filled_B.csv" --key "$KEY" \
  --commitment "$ROOT/blind_adjudication/KEY_COMMITMENT.txt" --out "$ROOT/adjudication_B.csv"
```

merge 成功後依 §7.1 另存原始工具產物，僅修正 `adjudication_B.csv` 的工具附加判定者前綴。再使用 §4 相同的 **12 個明確回歸案例檔案清單**作為 `CASE_FILES`，不使用預設目錄搜尋：

```sh
python3 "$TOOLS/a3_metrics.py" --root "$ROOT" --cases "$CASE_FILES" \
  --auto "$ROOT/auto_checks.json" --m5 "$ROOT/m5_reasons.json" \
  --adjudication "$ROOT/adjudication_B.csv" \
  --adjudication-label '非人工判定（盲化 AI 判定，裁定 8、10；Claude B；敏感度分析，主分析仍為 A）' \
  --out-json "$ROOT/metrics_B.json"
```

未輸出工具產生的 `metrics_B.md`，避免其固定「目前僅一位判定者」字句與本包事實不符；正式 B 版數字及解讀使用本節。M1–M3 以外的派生統計經核對與 A 版相同；M8 計時 B 中位／p90 仍為 Before 51.0／84.1 s、After 102.7／193.9 s。

## 附錄 A：計時 A（受睡眠污染）

依裁定 7，以下數字只作留存，不作 M8 主計時。計時 A 是 run_cases.py 以 time.time() 量測後加總各 turn elapsed_s；計時 B 是 manifest elapsed_s，以 time.monotonic() 記錄。主報告使用計時 B：Before p90＝84.071 s、After p90＝193.927 s，每臂有效計時皆 24/24。

| 計時 A，每題延遲 | Before | After |
|---|---|---|
| 中位數 | 51.3 s | 102.4 s |
| p90 | 217.9 s | 193.7 s |

**受睡眠影響的 Before 列**（計時 A 與計時 B 相差超過 5 s 的列，After 沒有）：

| 列 | 計時 A | 計時 B |
|---|---|---|
| run1 BB23 | 266.4 s | 37.6 s |
| run2 BB01 | 6313.5 s | 88.0 s |
| run2 BB02 | 954.1 s | 53.1 s |
