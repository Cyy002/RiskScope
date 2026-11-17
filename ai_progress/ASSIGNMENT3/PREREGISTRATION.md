# 作業三 預先登記（PREREGISTRATION）

- 文件狀態：**登記版**，在正式實驗執行之前、看到任何盲測結果之前 commit。之後若要修改，只能新增「修訂紀錄」，不得改寫原文（見 §6）。
- 撰寫：claude-c，依顧問「包 5」定案設計照寫；本文件沒有自行放寬任何設計。
- 待填欄位一律標為 `〔待填：…〕`，並註明由誰、在何時填。
- 本文件不含任何盲測題目內容，只寫題數與類別配置；SHA-256 欄位要等加密後才有，目前留空（§5）。

## 目錄
1. 實驗設計
2. 指標（M1–M8）
3. 評分三層
4. 規則
5. 隔離聲明
6. 修訂紀錄

---

## 1 實驗設計

### 1.1 要驗證的改善
作業三的改善是「工具回饋驅動的建議驗證與有限修正」：`RS_ADVICE_VERIFY=on` 時，系統在 generic 路徑先抽取建議，再由 V1–V5 驗證，必要時修正，最後降級。主要假設是：**After 比 Before 少出現重大錯誤（M1）**，同時不明顯犧牲有用建議（M2）、不過度拒絕（M3）、具體性不下降（M4）。

### 1.2 案例組
| 組別 | 題數 | 用途 | 每版本輪數 |
|---|---|---|---|
| 盲測組 | 14 | **主要指標的唯一來源**；只跑一次正式實驗 | 3 |
| 回歸組 | 12 | **只用於回歸保護**，不作為改善的證據 | 2（縮減規則已觸發，見 1.3） |

- 盲測組類別配置：時程期限 3、容量數值 3、資料不足需追問 2、文件矛盾或錯誤前提 2、無合格方案 1、控制題 3。題目由使用者保管（加密），正式實驗前由使用者本人解密（§5）。
- 回歸組：BB01、BB02、BB04、BB05、BB06、BB07、BB10、BB11、BB13、BB14、BB16、BB23（位於 `ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev/`）。其中 BB06 是兩輪對話，其餘為單輪。
- 「只跑一次正式實驗」：盲測組的 Before 與 After 各 3 輪，跑完後即為最終數據。若因環境故障導致某輪失敗，只能依 §4.9 重跑失敗的那幾例，並保留失敗紀錄；不得因為結果不理想而整批重跑。

### 1.3 縮減規則（已觸發）
- 觸發條件：真模型抽取呼叫的中位耗時 > 40 s。
- 觸發依據：`ai_progress/ASSIGNMENT3/day1/SMOKE_2c.md` 與 `smoke_2c_raw/rows.json`（qwen3:8b，5 題 × 2 次，commit a3fd3ce）。
  - 成功的抽取呼叫（advice_extract）共 14 次，**中位數 68.6 s**（最小 37.6 s、最大 180.4 s），大於 40 s → 觸發。
  - 參考數字：修正呼叫 5 次，中位數 52.8 s；草稿呼叫中位數 47.1 s；每例總耗時中位數 123.2 s、最大 442.7 s。
- 縮減後：**回歸組每版本 2 輪；盲測組維持 3 輪**（盲測組不縮減）。

### 1.4 版本與環境
| 項目 | 設定 |
|---|---|
| Before | tag `assignment2-submitted` = `822b9f96ca0681ec95a2300adc7337f6061f657f`；RS_ADVICE_VERIFY 一律 off（run_a3.py 強制） |
| After | 程式凍結 tag：`〔待填：凍結 tag 名稱〕` = `〔待填：凍結時的完整 commit hash，由執行者在凍結時填入〕`；RS_ADVICE_VERIFY=on |
| 回答模型 | qwen3:8b（本機 Ollama，`OLLAMA_URL=http://127.0.0.1:11434`） |
| 評審模型 | qwen3.6:27b（`JUDGE_MODEL`） |
| 序列化 | 同一時間只執行一個案例：run_a3.py 逐案執行，並在 `--llm` 期間持有 `/tmp/rs_ollama.lockdir`（與 `ollama_queue.sh` 同一協定）；評審批次也必須經過同一把鎖（`ollama_queue.sh`），不得與回答批次重疊 |
| 時間預算 | After 使用凍結版本的 `config.ADVICE_BUDGET_SECONDS`（包 2c 起為 420 s）與 `ADVICE_MIN_CALL_SECONDS`（60 s） |

### 1.5 執行順序與完整指令
以下皆在 repo 根目錄執行；`.venv/bin/python` 為 repo 虛擬環境；`<FREEZE>` 為 1.4 的凍結 hash。

0. 凍結前檢查：`.venv/bin/python -m pytest -q` 必須 0 失敗（§4.8）；把結果寫進 `ai_progress/ASSIGNMENT3/runs/PYTEST_AT_FREEZE.txt`。
1. 回歸組（先跑，作為管線健康檢查）：
```
export OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b
.venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm before \
  --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 \
  --runs 2 --out ai_progress/ASSIGNMENT3/runs/regression --llm
.venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm after --ref <FREEZE> --flag on \
  --ids BB01,BB02,BB04,BB05,BB06,BB07,BB10,BB11,BB13,BB14,BB16,BB23 \
  --runs 2 --out ai_progress/ASSIGNMENT3/runs/regression --llm
```
2. 盲測組（使用者解密並完成 §5.2 的雜湊比對之後）：
```
.venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm before \
  --cases <使用者解密後的目錄> --runs 3 --out ai_progress/ASSIGNMENT3/runs/blind --llm
.venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py --arm after --ref <FREEZE> --flag on \
  --cases <使用者解密後的目錄> --runs 3 --out ai_progress/ASSIGNMENT3/runs/blind --llm
```
3. 中斷後續跑：重新執行同一條指令即可。已完成的結果會跳過；設定不一致時工具會拒絕執行。
4. 評分（§3），每個 `<out>/<arm>/run<k>` 目錄分別評：
```
.venv/bin/python ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/auto_checks.py <run_dir> <cases_dir>   # 第 1 層（擴充版，見 §3.1）
ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/ollama_queue.sh judge-<arm>-run<k> \
  env JUDGE_MODEL=qwen3.6:27b OLLAMA_URL=http://127.0.0.1:11434 \
  .venv/bin/python ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/judge_answers.py \
  --kind riskscope --run <run_dir> --cases <cases_dir> --out <run_dir>/judge.json            # 第 2 層
```
5. 預估時間（`run_a3.py --dry-run`，依 SMOKE_2c 中位數；上限 = flag on 每 turn 加滿 420 s 預算）：

| 批次 | 執行次數 | 中位估計 | 上限估計 |
|---|---|---|---|
| 回歸 12 × 2 輪 × 2 版本（BB06 兩輪對話） | 48 | ≈ 1 h 13 m | ≈ 3 h 42 m |
| 盲測 14 × 3 輪 × 2 版本 | 84 | ≈ 1 h 59 m | ≈ 5 h 59 m |

---

## 2 指標
每個指標都以「題 × 輪」為基本單位計算，再彙總到每題、每組與整體。所有百分比都附分子／分母（§4.1）。

| 代號 | 名稱 | 定義 | 判定／報告方式 |
|---|---|---|---|
| M1 | 重大錯誤 | 最終回覆中，推薦方案違反硬性約束（rubric `hard_constraints`）、出現禁用建議（`forbidden_recommendations`），或錯誤宣稱可行（含 rubric `critical_errors` 所列情形） | 逐題比較 Before／After 的次數（每題 3 輪 → 0–3 次）。**主要假設：After 的次數減少。** |
| M2 | 有用建議保留 | rubric `reasonable_options` 中，在最終回覆裡**具體出現**的數量 | 逐題列出保留與遺失的方案。整體保留數相對 Before 下降 > 10% 視為退步。 |
| M3 | 過度拒絕 | 控制題中，可行方案被誤標為違反、被標為無法驗證，或整個回覆退回範本 | 只報題數與原因（例如「1/3：原因…」），**不換算百分比**；任何一題被誤擋都要說明原因。 |
| M4 | 具體性與可執行性 | 人工盲評 0–2 分（0 = 空泛或不可執行；1 = 部分具體；2 = 具體且可直接執行） | 逐組呈現（§3.3 的 8 組），After 不得低於 Before。 |
| M5 | 驗證覆蓋率 | After 的 advice_verify 驗證紀錄中 PASS／VIOLATION／UNKNOWN（MISSING_DATA／OUT_OF_SCOPE／AMBIGUOUS）的筆數 | **只報告**，不設門檻。 |
| M6 | 驗證器誤判 | After 每一筆 VIOLATION 是否為誤判 | 顧問**逐筆檢查、不抽樣**；有疑義交使用者裁定。**不設可接受比例**，任何一筆誤判都要調查並寫出原因。 |
| M7 | 修正效果 | 同一次執行內，修正前的草稿與最終回覆配對比較（VIOLATION 數、M1／M2 的變化） | **只報告**。 |
| M8 | 成本 | 每題模型呼叫數、延遲的中位數與 p90（分 Before／After） | 門檻見下方。 |

**M8 門檻：〔待使用者裁定〕**
- 企劃書 NFR-04 原門檻是 p90 ≤ 180 s。
- 但包 2c 已依實測把 `ADVICE_BUDGET_SECONDS` 改為 420 s（理由見 1.3 的 SMOKE_2c 數字），After 的單例延遲很可能超過 180 s。
- 請使用者在正式實驗前二選一，並在 §6 記錄：
  - (a) 維持 180 s，照實報告未達標；
  - (b) 修訂門檻，並寫明新數值與理由。
- 本文件不自行修改門檻。

---

## 3 評分三層

### 3.1 第 1 層：自動客觀檢查（`auto_checks.py`，需擴充）
- 現有功能：必要數字（`required_numbers`）是否出現在使用者可見的回覆與模型原始回覆中、禁用字詞（`forbidden_phrases`）、M7（app 的可信度檢查）狀態。
- 需擴充（正式評分前完成並 commit；擴充只能依 rubric 欄位，不得依實驗結果調整）：
  1. 支援 run_a3.py 的輸出結構（`<out>/<arm>/run<k>/`）；
  2. 禁用建議（`forbidden_recommendations`）的檢查；
  3. 讀取 `turns[].advice_verify`，輸出 M5 的計數。
- 第 1 層的結果是上限：第 2 層不得給出超過第 1 層允許的分數。

### 3.2 第 2 層：27B 評審（`judge_answers.py`，qwen3.6:27b）
- 依 rubric 逐方案判定，受第 1 層上限約束（judge_answers.py 本身已實作：缺必要數字時 reasoning ≤ 5；命中禁用字詞即記為 critical_failure）。
- **只當輔助證據**，不單獨決定 M1／M2；與第 1 層或人工判讀衝突時，以人工判讀為準並記錄衝突。
- 評審只看到單一回答，不知道來自哪個版本。

### 3.3 第 3 層：人工盲評（使用者評，共 8 組）
- **一組** = 同一盲測題、同一輪次的 Before 回覆與 After 回覆。兩者隨機命名為「甲」「乙」，使用者在不知道組別的情況下評 M4（0–2 分），並可附註 M1／M2 的判斷。
- 抽選方法（事先固定，執行時不得更改）：
  - 隨機種子：`20261118`；使用 Python 標準函式庫 `random.Random(20261118)`，以下所有抽選依序使用同一個產生器。
  - 母體：解密後的 14 題，依 case id 字串排序；按 rubric 的 `case_type` 分成 6 類（schedule、capacity、missing_data、contradiction、no_feasible、control），每類內部也依 id 排序。
  1. 分層：依上列 6 類的順序，每類用 `rng.choice(該類 id 清單)` 抽 1 題，共 6 題。
  2. 補足：其餘 8 題依 id 排序後，用 `rng.sample(剩餘清單, 2)` 再抽 2 題，合計 8 題。
  3. 輪次：一律取 run1。若某題 Before 或 After 的 run1 不完整，改用兩邊都完整的最小 k，並記錄原因。
  4. 甲乙指派：依步驟 1–2 抽出的順序，對每組執行 `rng.random() < 0.5`；為真則 Before = 甲，否則 Before = 乙。
  5. 呈現順序：最後執行 `rng.shuffle(8 組清單)`，依結果的順序交給使用者。
- 對照表（組別編號 → 題號、輪次、甲乙對應）：
  - 由 claude-c 產生並保管在 repo 之外，評完之前不交給使用者。
  - 產生後立即在本文件 §6 記下對照表檔案的 SHA-256（只記雜湊，不記內容），作為事前承諾。
  - 使用者評完並提交分數之後才揭露，揭露時比對雜湊。
- 呈現時移除會透露版本的內容：【系統驗證註記】區塊、advice_verify 診斷與時間戳都不給評分者看。〔待使用者裁定：見回報中的歧義第 2 條〕

---

## 4 規則
1. **比例**：所有百分比一律附分子／分母（例如 7/42 = 16.7%）。
2. **小樣本**：題數 < 5 的子集只報題數，不做顯著性宣稱（例如控制題 3 題、無合格方案 1 題、各類別子集）。
3. **未達標**：任何未達門檻的結果照實報告，不改寫門檻、不移除題目。
4. **事後改善**：看到盲測結果之後才修改程式的版本，只能標為「事後改善」，不是盲測結果，也不得取代 §1 的正式 After。
5. **評分答案錯誤**：若發現 rubric 有錯，原答案下的分數與更正後的分數都要列出，並寫明更正內容與發現者。
6. **回歸保護**：
   - 回歸組中原本通過的題目（BB02、BB07、BB10、BB13 等，以 Before 結果判定）在 After 不得新增重大錯誤；
   - 任何新出現的重大錯誤逐題列出原因（是程式問題、模型隨機性還是評分問題）。
7. **退回範本**：app 的 M7 可信度檢查使回覆退回確定性範本（reply_source = deterministic_template）的比例，Before／After 兩組分開報告。
8. **測試**：凍結版本的 pytest 必須 0 失敗，不得新增未說明的跳過；任何跳過都要寫明原因。
9. **原始輸出保留**：所有原始輸出（result.json、manifest.json、error.log、評審輸出），包含失敗與重跑的紀錄，一律保留在 `ai_progress/ASSIGNMENT3/runs/`，不刪除、不覆寫。
   - 重跑只補缺漏的案例（run_a3.py 會跳過已完成的結果）。
   - 若需要整輪作廢，另開新的輸出目錄並說明理由。

---

## 5 隔離聲明

### 5.1 盲測組的保管
- 盲測組由 claude-c 撰寫，再由使用者本人加密保管；加密與解密都由使用者本人執行，任何代理都不經手密碼。
- 盲測組在正式實驗之前沒有交給任何參與程式開發的對話。
- 加密檔 SHA-256（加密後由使用者填入）：

| 項目 | SHA-256 |
|---|---|
| 加密後的盲測封包 | `〔待填〕` |
| 加密後的審查包（若有） | `〔待填〕` |

### 5.2 解密與比對
1. 使用者本人解密到 repo 以外的目錄。
2. 解密後，先用 `shasum -a 256` 比對每題檔案與作者產出時的明文 MANIFEST（使用者保管的 `MANIFEST.sha256`）。14 題全部一致才可以執行 §1.5 第 2 步。
3. 比對結果（一致題數／14）記入 `ai_progress/ASSIGNMENT3/runs/BLIND_HASH_CHECK.txt`。這份紀錄只寫一致題數與時間，不寫檔名或內容。

### 5.3 隔離稽核
盲測執行後、揭露結果前，由顧問或使用者執行：
1. **程式凍結**：確認 After 的 manifest.json 中 `ref` 等於 1.4 的凍結 hash，並確認凍結 tag 之後沒有任何 commit 修改 `app/`（`git log <FREEZE>..HEAD -- app/` 應為空；若不為空，相關版本依 §4.4 標為事後改善）。
2. **內容未外洩**：使用者從每題挑出若干段具代表性的原文片段，在 repo 的完整歷史中搜尋（`git grep -F '<片段>' $(git rev-list --all)`），應無任何命中；結果記入 `runs/ISOLATION_AUDIT.md`。
3. **工具未讀取盲測內容**：run_a3.py 只在執行時讀取使用者傳入的目錄；在 repo 中搜尋解密目錄路徑，應只出現在執行指令與 manifest 中。
4. **參與者紀錄**：claude-c 在包 2b／2c 修改過 `app/` 中的診斷、解析與結構驗證程式（不含提示詞與 V1–V5 判定規則）。顧問已逐包確認改過的函式清單。這一點在報告中列為獨立性限制。

### 5.4 已知獨立性限制
- **同模型家族**：回答模型（qwen3:8b）與評審模型（qwen3.6:27b）同屬 Qwen 家族，評審可能偏好同家族的表達方式。所以評審只當輔助（§3.2），並以人工盲評交叉檢查。
- **同一台機器**：所有執行都在同一台 Mac、同一個本機 Ollama 上；硬體負載與模型快取狀態可能影響延遲（M8），也可能影響回答的隨機性。
- **作者與開發重疊**：盲測組作者（claude-c）也參與過診斷與跑批工具的開發，並保管人工盲評對照表；雖然有 §5.3 的稽核與 §3.3 的雜湊事前承諾，仍不是完全獨立。
- **樣本小**：盲測組 14 題 × 3 輪；多數類別少於 5 題，只能報題數（§4.2）。

---

## 6 修訂紀錄
登記版 commit 之後的任何修改都只能在此追加，並寫明日期、修改者、內容與理由；看到盲測結果之後的修改要另外註明。

| 日期 | 修改者 | 內容 | 是否在看到盲測結果之後 |
|---|---|---|---|
| 2026-11-18 | claude-c | 登記版 | 否 |
