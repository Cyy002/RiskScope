# 盲測集正式執行流程檢查清單（包 31）

日期：2026-11-26。依據：PREREGISTRATION、PREREG_AMENDMENT_1 裁定 1–11，以及包 31／32／34／37 指令；包 32 更新註記政策與角色引用，包 34 為 merge 新增必填判定者標籤，包 37 依裁定 11 更新前置自查與雜湊承諾流程。原工具核對基準為 `a3/runner` 的 `863408c`，merge 標籤行為依包 34 更新，其餘工具未變。所有方框均待負責人實際完成後勾選；本清單不表示前置已通過或實驗已啟動。

包 31 編寫本清單時只讀預登錄、README 與工具程式；包 34 僅更新 merge 標籤參數、跑合成工具測試，並在 repo 外暫存重合併已完成的回歸 A／B 判定。兩包均未讀正式盲測內容，未跑模型或評審。下列盲測指令仍是**未執行的未來操作範本**，只供取得授權的 Claude C 使用。

包 37 僅依顧問提供的裁定與版本引用更新文件，不讀取盲測資料、`BLIND_SET_MANIFEST.json` 或自查紀錄，不核實或宣告 C 的執行進度；下列命令是流程範本，並非本清單作者已執行的紀錄。

## 0. 分工、隔離與階段關卡

### 0.1 最新分工優先；不誤稱舊預登錄已如此規定

- **使用者／顧問（裁定 11）**：使用者以「你自己處理就好」授權顧問處理前置步驟；原裁定 10 的使用者審查、抽查、加密及刪明文流程由第 1 節的新流程替代。使用者仍依裁定 10 負責 M4 評分。
- **Claude C（裁定 10、11）**：唯一可讀盲測集的代理；負責結構自查、`secrets` 隨機抽查 3 題、事前 SHA-256 承諾、執行前後雜湊比對、跑批、後處理、保管對照表及稽核紀錄。執行工作區仍在 repo 外；依裁定 11 不加密、不刪除任何檔案，亦無解密步驟。
- **Claude A（裁定 10 原文）**：「不得接觸任何盲測資料」；同一裁定另指定 A 為 M1–M3 盲化 AI 判定者。兩項要求均如實保留，材料可見範圍依下方交付關卡釐清，不能自行把盲化解釋成資料接觸例外。
- **兩位 M1–M3 判定者（裁定 10）**：**J1＝Claude A、J2＝Claude B**；兩位獨立盲化判定、結果互不可見，不能讀 arm／run 對照；以 `a3_agreement` 報一致性。人選已定，但下方可見範圍關卡通過前不交付材料。持有對照表、已看過組別的 C 不冒充盲判者。
- **M4 評分者（裁定 9、10）**：使用者本人，評去註記 strip 版本；C 保管甲乙對照，使用者交分前不解盲。
- **顧問**：確認前置及人選、事前指定主要判定來源／分歧處理規則，逐筆查 M6，驗收資料完整性與隔離稽核；有疑義交使用者裁定。

原 PREREGISTRATION §5.1／§5.2 寫「使用者本人解密」，裁定 8 寫「Claude A 盲判」；裁定 10 追加保管、執行及兩位判定者分工。裁定 11 再將前置保管改為 C 自查、抽查與事前雜湊承諾，取消加密、刪明文與解密；以上均保留歷史原文，不回寫原預登錄。A 不得接觸的要求及其與盲判角色的關係仍依下方關卡處理，不能被工具預設取代。

**記錄者的交付關卡（不是新增裁定）**：裁定 10 同時要求「只有 C 可接觸盲測集／A 不得接觸任何盲測資料」及「A、B 擔任盲化判定者」。依第 5 節，盲化包仍包含題目、rubric 與回覆，因此不能僅憑匿名代號消除這項可見範圍衝突。**顧問／使用者須在交付前明定 A、B 可見材料的範圍及其與禁止條款的關係**；未釐清前不交付判定包，不將本清單當作接觸資料的額外授權。人選與 M4 政策已由裁定 9、10 決定，不再列為待裁定事項。

### 0.2 工具目前有回歸限定，不能宣稱直接支援盲測

以下是讀碼查得的**階段停止條件**。包 34 僅處理 merge 判定者標籤，未實作其餘工具修改。建議先以合成資料完成其餘準備，再進入相應資料處理階段；後續工具維護須另案安排，限 runner／工具／文件，不得修改凍結 `app/`、提示詞或 V1–V5。

| 關卡／負責人 | 目前實作與證據 | 放行條件 |
|---|---|---|
| M1–M3 建包／合併前：C、顧問 | `tools/ADJUDICATION_GUIDE_TEMPLATE.md:3,8` 仍寫死「Claude A」「回歸保護資料」；merge 的固定 A 前綴已於包 34 改為必填 `--rater-label` | 指引仍須正確記錄本次盲測與 Claude A／Claude B；合併時分別明確傳入 `Claude A`／`Claude B`，不得沿用錯誤標籤。指南調整及其合成測試仍是未通過關卡；merge 標籤參數化不等於全部盲測工具已可用。交付另須通過第 0.1 節可見範圍關卡 |
| 一致性計算前：C | `a3_agreement.py:33,66–69` 固定 `EXPECTED_ROWS=48`；現有 CLI 無列數選項 | 有經合成測試、正式支援 **84 列**的工具版本。不得裁成 48 列、漏列、改執行期常數或繞過驗證 |
| M4 交付前：C、使用者／顧問 | **裁定 9 已定 M4 採 strip**；`a3_blind_pack.py` 預設仍為 `keep` | 明確傳 `--note strip`，確認交付包已移除【系統驗證註記】；報告揭露 M4 去註記與實際使用者含註記版本的差異限制。judge 仍依裁定 3 評兩版 |
| 圖表產生前：C | `report_figures/make_figures.py` 固定 regression 檔案、48 列、24 對／12 題；`--source-ref`、`--output-dir` 不會切換為盲測 | 另有經核對的盲測統計繪圖入口／版本，讀已 commit 的盲測統計並保留 CSV 來源；不能把回歸圖改標題當盲測圖 |
| 結果交付前：C、顧問 | `a3_metrics.py:515–519` 的 Markdown 效度說明仍固定寫「目前僅一位判定者」 | 維持真實紀錄；兩位完成後，報告須正確列兩位及一致性，工具固定文字須另案處理或明示其限制，不直接照貼 |

## 1. 前置條件：C 自查、抽查與事前雜湊承諾（裁定 11）

依 2026-11-26 裁定 11，使用者以「你自己處理就好」授權顧問處理前置步驟；程式已凍結於 `2be6c15`（tag `a3-freeze-2be6c15`），盲測集已不可能影響凍結程式。原「使用者審查＋抽查 3 題＋加密＋刪除明文」改為以下流程，**不加密、不刪除任何檔案，亦不解密**。

- [ ] **C**完成全部 **14 題**與 rubric 的結構自查，確認必要欄位完整，類別配置為 schedule 3、capacity 3、missing_data 2、contradiction 2、no_feasible 1、control 3；確認 `case_type` 及控制題配置，不靠回歸補充表推測。缺欄／配置不符立即回報顧問，不自行修改題目或 rubric。本清單只記要求，不代表本包已檢視資料。
- [ ] **C**使用 **`secrets` 隨機抽查 3 題**，檢查題目可回答、rubric 與題目一致、正確答案可由文件推得、控制題確實可行；只記錄抽中題號、通過／問題類型、日期時間及檢查者，不寫題目內容。任何問題立即停止回報，不修改題目。
- [ ] **C／顧問**固定**執行前已 commit** 的 SHA-256 清單：`a6ff2f5` 的 `BLIND_SET_MANIFEST.json`。整組雜湊引用為 **`c4bd63ab…`**（顧問提供的縮寫前綴；完整值由 C 依該 commit 清單核對，本包不讀取清單）。清單僅含題號、檔名、SHA-256、類別等完整性資料，不含題目內容；保留自查與抽查紀錄，不以重新產生的清單取代事前承諾。
- [ ] **C（執行前）**對照上述同一份已 commit 清單比對盲測檔雜湊，須 **14/14** 一致，並核對整組承諾；記錄核對時間及結果。不一致立即停止，不改題目或清單使核對通過；執行工作區仍在 repo 外，只有 C 讀取。
- [ ] **C（執行後）**再次對照同一份事前清單核對雜湊 **14/14** 及整組承諾，記錄時間與結果；不一致停止後續放行並回報，不覆寫事前清單。
- [ ] **顧問**確認新流程與隔離權限；仍只有 C 讀盲測集、A 不接觸，M1–M3 由 J1＝Claude A、J2＝Claude B 獨立盲判、結果互不可見，以 `a3_agreement` 報一致性，M4 由使用者本人評分（裁定 10 其餘不變）。交付前仍須釐清第 0.1 節可見範圍，事前固定主要判定／分歧處理規則，不得看到分數後再挑選判定來源。
- [ ] **C／報告維護者／顧問**將流程替代列為**與原預登記的偏離**，並明列效度威脅：「**審查與抽查由題目作者 C 自行完成，非使用者本人**」。雜湊一致不等於獨立審查；本清單不擴大任何代理的資料可見範圍。

## 2. 固定版本、環境、輪次與啟動

### 2.1 C 在任何模型工作之前核對

- [ ] Before：`822b9f96ca0681ec95a2300adc7337f6061f657f`，**flag off**；After：`2be6c159000f4b1b88042791d6797b4d43f3789d`，**flag on**。本機 tag `a3-freeze-2be6c15^{commit}` 應解析為該 After hash；tag 由使用者本人建立／保管。
- [ ] 確認凍結測試紀錄為 0 失敗、所有跳過有說明；本清單不重跑凍結 app 測試，包 34 僅跑合成工具測試。確認 `git log 2be6c15..HEAD -- app/` 沒有凍結後修改；若有，停止混用，不能讓事後程式取代正式 After。
- [ ] **14 題 × 3 輪 × 2 臂 = 84 次執行／84 列**；每臂 42 列、配對 42 對。每個 run 是一次重複，不把對話 turn 當額外題目；盲測不得套用回歸的 2 輪縮減。
- [ ] 回答模型 `qwen3:8b`、評審模型 `qwen3.6:27b`；記錄 Ollama 版本、模型完整 digest、Python／runner commit、UTC 或含時區開始時間。與既有正式設定不符時先停，不自換模型。
- [ ] C 確認 Ollama 可連線、模型已存在、沒有其他模型工作；協調其他代理停止模型工作。runner 與 judge 使用同一 `/tmp/rs_ollama.lockdir` 協定，不並行，不使用 `--no-lock`，不強拆仍有效的鎖。
- [ ] M8 用**計時 B**：manifest `cases.<ID>.elapsed_s`（`time.monotonic()`，含啟動開銷）；metrics 對應 `rows[].wall_s`、`wall_median_s`、`wall_p90_s`。Before／After 分別核對 p90 **≤180 秒**；計時 A 只放附錄並標示睡眠污染，不得換門檻。

### 2.2 未來命令範本（本包未執行）

下列變數只由 C 在授權執行時設定：`PY` 是已驗證 Python 環境，`TOOLS=ai_progress/ASSIGNMENT3/tools`，`DECRYPTED_CASES` 沿用歷史變數名稱、現指 repo 外僅 C 可讀的案例目錄，**不表示依裁定 11 仍要解密**；`BLIND_OUT=ai_progress/ASSIGNMENT3/formal/blind` 是正式輸出根目錄。其餘私有包／key／隔離目錄都在 repo 外，彼此分離。不要把真實資料路徑或內容填進本清單／公開聊天。

```sh
export OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b
"$PY" "$TOOLS/run_a3.py" --arm both \
  --before-ref 822b9f96ca0681ec95a2300adc7337f6061f657f \
  --ref 2be6c159000f4b1b88042791d6797b4d43f3789d --flag on \
  --cases "$DECRYPTED_CASES" --runs 3 --out "$BLIND_OUT" --llm
```

`both` 依序 Before→After；Before 由工具強制 off，不受 `--flag on` 影響。每個涉及案例的步驟都明確傳入 `--cases`；不得省略後改用 `--ids` 觸發預設 dev／holdout 搜尋。只有 C 可在執行期使用含 `--cases` 的 dry-run；它仍會讀題目，**不屬於本包只讀程式的許可**。若只估算、不讀任何案例，文件支援的形式是 `--arm both --flag on --estimate-cases 14 --runs 3 --llm --dry-run`；本包也未執行它。

- [ ] **C**將回答批次置於已驗證的獨立 session／`nohup` 背景啟動器，搭配 `caffeinate -i`，留 PID、開始／結束時間、`run.log`、`progress.txt` 與退出碼；不讓 daemon 重啟帶走作業。避免合蓋睡眠。
- [ ] 啟動成功後即結束該輪並回報當次估計；**不輪詢等待**。完成／中斷後由使用者或顧問再喚回 C 核對。不能直接複製回歸後處理腳本：它硬寫 48 列、BB 題號、兩輪，且含等待迴圈。
- [ ] 回答完成門檻：六個 arm/run 組合各 14 題、合計 **84/84**，manifest `status=ok`、題目 SHA／版本／flag／模型一致、turn 數完整，無 `connection_error` 冒充正式回答。未通過不得開始正式後處理。

## 3. 第 1、2 層與 M5（由 C 依序執行）

```sh
"$PY" "$TOOLS/a3_auto_checks.py" --root "$BLIND_OUT" --cases "$DECRYPTED_CASES" \
  --out-json "$BLIND_OUT/auto_checks.json" --out-md "$BLIND_OUT/auto_checks.md"

JUDGE_MODEL=qwen3.6:27b OLLAMA_URL=http://127.0.0.1:11434 \
  "$PY" "$TOOLS/a3_judge.py" --root "$BLIND_OUT" --cases "$DECRYPTED_CASES" \
  --model qwen3.6:27b --judge-input both

"$PY" "$TOOLS/a3_m5_reasons.py" --root "$BLIND_OUT" --cases "$DECRYPTED_CASES"
```

- [ ] 第 1 層含註記／去註記檢查均保留；第 2 層各用對應變體的上限。
- [ ] **judge 也是長工作**：另以獨立 session／`nohup`、防睡眠及 log 啟動；與回答批次互斥，啟動後結束該輪、不輪詢。退出碼失敗時不印成功的 POST DONE。
- [ ] 裁定 3：每列含註記及去註記兩版分開存 `judge.json`／`judge_without_note.json`、分開報。輸入原本相同時只呼叫一次，保留 `identical_input`；不能把沿用結果當額外獨立評分。不要把 `--note-variant` 當成 `--judge-input both` 的替代。
- [ ] 裁定 6：`judge_answers.py`、其提示及規則完全不改。`critical_failure` 只作 M1 輔助線索，不能自動填成 M1；報告註明自動候選鑑別力低。
- [ ] 裁定 4：M5 以 manifest 同 ref、已存模型回應離線回放，**不再呼叫模型**。逐輪 PASS／VIOLATION／UNKNOWN 必須吻合；不吻合標「無法判定」，交顧問查明，不能猜原因或改原輸出使它吻合。Before flag off 為不適用。
- [ ] 保留初稿／定稿兩個 M5 分布，UNKNOWN 分 MISSING_DATA／OUT_OF_SCOPE／AMBIGUOUS；不可把兩階段相加。**M6 由顧問逐筆查每項 VIOLATION，不抽樣；有疑義交使用者**。M7 報修正、降級、註記與範本回退；UNKNOWN 不當成 PASS。

## 4. M4：使用者人工盲評 8 組

**C 建包並依裁定 9 固定 strip；使用者本人依裁定 10 評分。** M4 不被裁定 8、10 的 AI 判定替代。抽選完全依 PREREGISTRATION §3.3：

1. 同一個 `random.Random(20261118)`；14 題及各類內 ID 先按字串排序。
2. 依 `schedule → capacity → missing_data → contradiction → no_feasible → control`，每類 `rng.choice` 抽 1 題，共 6 題。
3. 剩餘 8 題先排序，`rng.sample(..., 2)` 補成 8 題，不重抽或挑高分。
4. 優先 run1；若任一臂不完整，改兩臂皆完整的最小 k 並記理由。完整性仍要先通過第 2 節的嚴格檢查，不能只依 M4 工具較寬鬆的 turn 檢查放行環境失敗。
5. 按抽出順序，以同一 RNG 的 `rng.random() < 0.5` 決定 Before=甲，否則 Before=乙；最後同一 RNG `shuffle` 8 組呈現順序。

```sh
"$PY" "$TOOLS/a3_blind_pack.py" --root "$BLIND_OUT" --cases "$DECRYPTED_CASES" \
  --seed 20261118 --note strip --out-dir "$M4_PRIVATE_OUT"
```

裁定 9 已決定 M4 採 **strip**，不用 `keep` 或 `both`。理由是註記只出現在 After 臂，保留會洩漏組別。註記本身的效果另由 M5／M7 與驗證狀態統計報告；第 2 層 judge 仍依裁定 3 評兩版本，不受影響。

- [ ] **C**只交 `pack_strip.md` 與 `scores_template_strip.csv`；不交整個輸出目錄。每包只有題目、甲乙回覆及評分欄，不帶 arm、run、版本、時間、診斷或原題 ID；確認已移除【系統驗證註記】，並檢查其他可辨識資訊。
- [ ] **C／報告維護者**按裁定 9 揭露限制：「**M4 評的是去註記版本，使用者實際看到的是含註記版本**」；不得把 M4 分數描述成對含註記版本的人工評分。
- [ ] **C**在 repo 外保管 `key.json`（含 meta／groups）；產生後立即把工具印出的 **該檔 SHA-256** 追加記錄至 PREREGISTRATION §6／相應修訂紀錄，只記 hash，不記對照內容，並在交付評分前固定。
- [ ] `key_for_metrics.json` 是供 `--human-key` 的平坦 group 對照，與上述 `key.json`、以及 M1–M3 的 `key.csv` 都不同；一併私下保管，不能混用。保留其產生來源以便評完核對與 `key.json.groups` 一致。
- [ ] **使用者**對每組甲乙各評 **0–2 分**（0 空泛／不可執行、1 部分具體、2 具體可執行），共 **8 組／16 筆分數**；可附 M1／M2 意見，但不代替全量 M1–M3 判定。缺分或不合法 label／值域退回確認，不由 C 補分。
- [ ] 使用者交分並鎖定之後才解盲；先比對 `key.json` 事前 hash，再用 `key_for_metrics.json` 配對。逐組報 Before／After M4 與理由，不用整體平均掩蓋個別組下降。

## 5. M1–M3：84 列盲化包、兩位獨立判定與一致性

本節依裁定 10 由 **J1＝Claude A、J2＝Claude B** 各自獨立判定；兩位結果互不可見。人選已定，交付或合併仍須先通過第 0.1 節可見範圍釐清，以及第 0.2 節指南／歸屬／84 列工具關卡；**未釐清前不交付判定包**。下例 `--a`／`--b` 是工具的檔案槽位，本清單將兩份來源固定記為 A／B，不以槽位本身取代資料權限。

- [ ] **C**在完整的兩臂三輪結果上建包；預期 **84 列**。若執行期確認 control 題確為預登錄 3 題，預期控制列為 `3 題 × 3 輪 × 2 臂 = 18`；若不符，停止查原因，不更改預期數使驗證通過。
- [ ] 建包明確指定 `--cases`，key 與包置於 repo 外的分離目錄、不能互為父子；使用新空目錄，不覆寫既有包。下例參數確實存在，**但現版指南／歸屬仍有第 0.2 節限制，尚不能原樣交付**：

```sh
"$PY" "$TOOLS/a3_adjudication_pack.py" build \
  --root "$BLIND_OUT" --cases "$DECRYPTED_CASES" \
  --pack-dir "$ADJ_PRIVATE_PACK" --key-dir "$ADJ_PRIVATE_KEY" \
  --expected-rows 84 --expected-controls 18
```

- [ ] **C**檢查隨機代號／打亂順序、84 列齊全、18 控制列及去識別掃描；只含判定所需題目／文件／rubric、控制題標記與末輪定稿本文，多輪保留全部使用者提問。不得帶 arm、run、版本、延遲、評審、第 1 層、M5 等資料。M1–M3 工具會去掉系統註記；M4 的 strip 政策則另由裁定 9 決定。
- [ ] 建包留下 `KEY_COMMITMENT.txt` 的 key.csv **SHA-256 事前承諾**，固定完整包檔雜湊；`key.csv`、`BUILD_AUDIT.json` 由 C 私下保管，不放交付附件，不印映射或 diff 到聊天。若對照外洩，保留事件紀錄並停用該包；由顧問決定重新盲化安排，不能沿用已破盲代碼。
- [ ] **J1／J2**各自收到相同、已固定的判定包與空表，獨立依 rubric 填 `code,m1,m2,m3,m2_options,note`。M1 為 0／1，M2 為合理方案具體出現數，`m2_options` 用分號分隔方案序號且數目吻合；控制列 M3 為 0／1，非控制列為 NA。重大錯誤／過度拒絕附依據。兩人都交回並鎖定前不看對方結果、對照表、分支歷史或原始來源。
- [ ] **C**逐份原樣保存 J1、J2 filled CSV 及其 hash／交付時間，不覆寫、不替判定者補值；不能把一位的答案提供另一位「參考」。
- [ ] **C**對兩份分別 merge；下例 J1＝Claude A。J2＝Claude B 須同時換填 filled、不同輸出名及 `--rater-label 'Claude B'`。包 34 起標籤必填且不得為空白，沒有預設判定者；工具 SHA-256、代號／來源唯一性、值域、M3 適用性、M2 數量／序號任一驗證失敗都停止，**不得繞過 commitment**。

```sh
"$PY" "$TOOLS/a3_adjudication_pack.py" merge \
  --filled "$FILLED_J1" --key "$ADJ_PRIVATE_KEY/key.csv" \
  --commitment "$ADJ_PRIVATE_PACK/KEY_COMMITMENT.txt" \
  --rater-label 'Claude A' \
  --out "$ADJ_MERGED_J1"
```

- [ ] **C**在支援 84 列且通過合成測試的版本上計算一致性。下列只列現有 CLI 形式，**目前 48 列版不能對 84 列執行，也沒有可直接加上的 `--expected-rows` 參數**；若工具更新 CLI，先依更新版 README 調整範本：

```sh
"$PY" "$TOOLS/a3_agreement.py" --a "$FILLED_J1" --b "$FILLED_J2" \
  --out-json "$AGREEMENT_PRIVATE_OUT/agreement.json" \
  --out-md "$AGREEMENT_PRIVATE_OUT/agreement.md"
```

- [ ] 先不給 `--key`，核對同一代號集合、全量 84 列、值域及 M2 序號；報 M1 kappa／一致率／2×2 表，M2 完全一致率／MAD／線性加權 kappa、方案 Jaccard，M3 僅控制列一致率／交叉表，不算 kappa。分歧只列代號及兩邊數值；不貼題目／原文。
- [ ] 如需依 arm 分組，由 **C**在兩份鎖定、commitment 已經核對後才明確加 `--key "$ADJ_PRIVATE_KEY/key.csv"`，另存輸出；agreement 本身不能取代 merge 的承諾驗證。控制題本體僅 3 題，18 列不是 18 個獨立控制題。
- [ ] **顧問**按事前指定的主判定來源／分歧規則決定正式 `adjudication.csv`；保留兩人的原判及一致性，不能擇優取分、直接合成 168 列或看到分數後才決定誰算主要。報告標示「非人工判定（盲化 AI 判定，裁定 8、10；判定者 Claude A 與 Claude B）」，列共同偏誤、風格可辨識與人工複核狀態。

## 6. 中斷、環境失敗與同設定補跑（C；顧問驗收）

- [ ] 每次恢復先看**本次啟動時間之後**的 progress／log、PID 與 manifest；只判斷一次並回報。不拿先前已隔離失敗批次的舊 POST DONE 當完成證明，不輪詢等待。
- [ ] Ollama 啟動前無法連線：`run_a3` 會在 preflight 停止。任何已記錄模型呼叫出現 `connection_error`，runner 應另存 `<ID>.env_failed.<時間>.json` 並標 failed，不能把範本回答當有效資料。
- [ ] **C**在重試前，將失敗 attempt 的原始 JSON、error.log、當時 manifest、退出碼、progress 與原因做不可覆寫的時間戳備份，放在分析掃描範圍外的受限隔離目錄；不刪檔。runner 雖另存 env_failed JSON，但 error.log 與 manifest 的 cases 欄位可能被下一次更新，不能只依賴它們自動保留歷史。
- [ ] 比照正式回歸 After run2 的 10 筆事件：先隔離環境失敗；若錯把無效輸出送評，連帶 auto／judge／M5／metrics 也另存隔離、標示非正式資料，恢復有效回答後才重算。不得沿用失敗回答的評分當正式結果。
- [ ] 只補缺漏／環境失敗的 `(arm,run,case)`，版本、flag、模型 digest、設定及題目 SHA 全部相同；在 manifest 的 execution 紀錄／補充稽核記錄保留中斷原因、時間、補跑範圍與替代關係。
- [ ] **沒有 `--resume` 參數**：對相同 out 重下第 2 節同一命令，完整結果會跳過；manifest ref／flag／llm／model／URL 不同會拒絕。C 另行核對案例 SHA，因 runner 的身份相容檢查不等於完整的題目雜湊凍結檢查。
- [ ] HTTP 500、模型逾時或品質不佳，不能一律當環境失敗擇機重跑；有合法正式回答者按原規則保留。子程序中斷／無結果等執行失敗須留下證據，交顧問按 PREREGISTRATION §1.2、§4.9 核准只補失敗部分。
- [ ] 補跑仍用獨立 session／nohup、防睡眠與 log，啟動後結束該輪並回報估計；不整批重抽結果、不改 app。只有 84/84 與所有後處理關卡通過，才寫帶時間的正式完成標記。

## 7. 完成後 metrics、圖表與報告填入

**C 彙總；顧問驗收；報告作者不得因負責文字而取得盲測原資料。**

```sh
"$PY" "$TOOLS/a3_metrics.py" --root "$BLIND_OUT" --cases "$DECRYPTED_CASES" \
  --auto "$BLIND_OUT/auto_checks.json" --m5 "$BLIND_OUT/m5_reasons.json" \
  --adjudication "$FINAL_ADJUDICATION" \
  --adjudication-label "$ACTUAL_BLINDED_AI_RATERS_LABEL" \
  --human "$M4_FILLED_SCORES" --human-key "$M4_PRIVATE_OUT/key_for_metrics.json" \
  --out-json "$BLIND_OUT/metrics.json" --out-md "$BLIND_OUT/metrics.md"
```

- [ ] **C**先固定所有原始輸出及判定檔 hash，重算前保留既有派生檔版本；最終核對每臂 42 列、42 對、M1／M2 全量決定、M3 僅 control、M4 8 組／16 筆、沒有對不到結果的判定。metrics 對某些 human 缺漏只會略過，C 必須另驗 group 1–8、甲乙各一、分數 0／1／2 齊全且唯一，不能用「工具退出 0」代替驗收。
- [ ] **C／顧問**依預登錄報 M1 各題 0–3 次與兩臂合計；M2 原始保留數／合理清單總數、逐題保留／遺失，以及 After 相對 Before 的保留率，避免把相對保留比誤當清單覆蓋率。下降 >10% 才依定義標退步，分母為 0 時不硬算。
- [ ] M3 同時區分 **3 個控制題**與每臂 **9 個控制執行列**，逐題列原因，不換算小樣本百分比或作顯著性宣稱。M4 依裁定 9 逐組報去註記版本的差與實際含註記版本的限制；M5／M7 及驗證狀態統計另報註記效果；M6 每筆均有顧問結論。
- [ ] M8 主表只用 B，p90 門檻 180 秒；A 只放附錄並註明睡眠污染。judge 兩版各自報總分／配對差與 `identical_input`，不以 critical_failure 代 M1，也不把兩版沿用當雙倍樣本。
- [ ] **C**按隔離稽核核對 manifest 凍結 ref、無凍結後 app 修改、執行者／資料接觸紀錄與來源 SHA，完成第 1 節裁定 11 的執行前後 **14/14** 雜湊比對及整組承諾核對。原文片段外洩搜尋由**使用者本人**依 PREREGISTRATION §5.3 做；不把片段交給 A／本清單作者，也不使 C 以外的代理開啟原始盲測資料目錄。依裁定 11 **不加密、不刪除任何檔案**；保留原始輸出、失敗與重跑紀錄的受限存取，不在聊天貼題目或 key。
- [ ] **C**先經驗收固定正式盲測統計及其 commit，再由已支援盲測的繪圖流程讀該快照，產生 PNG＋對應 CSV＋來源檔／commit／指令。未提供的格子留空，不能拿回歸數字補齊；本包沒有一條可讓現版 make_figures 直接切換盲測的有效指令。
- [ ] **C／獲授權報告維護者**填報告 §4.3：樣本與完整性、M1–M8、兩判定者與一致性、M4、judge 雙版、環境中斷及效度限制；依裁定 11 揭露前置流程**偏離原預登記**，及「**審查與抽查由題目作者 C 自行完成，非使用者本人**」的效度威脅。摘要再據相同正式主指標更新，清楚分開回歸保護與盲測主要改善證據，不把開發期隱藏 v3 當正式盲測。
- [ ] 若由 **A**處理文字，報告職責不會額外授權其接觸資料。裁定 10 的禁止條款與盲判角色仍依第 0.1 節由顧問／使用者先釐清可見範圍，包含可供寫作的統計摘要／圖表；未釐清前，不交原始資料或盲化包，不由 A 自行讀取。由 C／使用者／其他獲授權維護者完成當階段填入。
- [ ] **顧問／使用者**驗收來源、分母、缺值、主判定與分歧處理、盲化限制及所有對照表承諾。各階段後續 commit 僅在指定分支與已確認的資料存取範圍內進行；不 push、不動 main、不改 app／提示詞／V1–V5，不因看到盲測結果重跑或改門檻。完成即停。

## 8. 來源定位（均為文件／工具，不是盲測資料）

- `PREREGISTRATION.md`：§1.2–1.5（14×3、版本、序列化與續跑）；§2（M1–M8）；§3.3（M4 八組、seed、承諾）；§4.1–4.9（小樣本、原始輸出／補跑）；§5（雜湊與隔離）。
- `PREREG_AMENDMENT_1.md`：裁定 1 凍結、2 門檻、3 judge 雙版、4 M5 回放、5 回歸 case_type 補充表、6 critical_failure 輔助地位、7 計時 B、8 盲化 AI 與效度限制；裁定 **9 定 M4 strip**、**10 定角色分工／A、B 獨立盲判／使用者 M4 評分**、**11 將原前置保管流程改為 C 自查＋secrets 抽查 3 題＋事前雜湊承諾，執行前後 14/14 比對，不加密、不刪檔，並揭露偏離與作者自查效度威脅**。裁定 1–8 的既有文字最後修改 commit 為 `ab08b6a`；9、10 由包 32 追加，11 由包 37 追加。第 0.1 節可見範圍關卡是對同一裁定內要求衝突的實作提醒，不是額外裁定。
- `tools/README.md:8–37,40–66`：runner／評分／M4 的已文件化參數；較舊 README 未涵蓋之新增參數以同版本 argparse 為準，不臆造選項。
- `tools/run_a3.py:161–190,317–419,424–496`：環境失敗、monotonic、manifest、跳過／續跑與 CLI；`a3_auto_checks.py:321–332`、`a3_judge.py:277–326`、`a3_m5_reasons.py:86–174`、`a3_metrics.py:556–576`：後處理參數與失敗語意。
- `tools/a3_blind_pack.py:3–24,46–89,143–182`：M4 抽選、repo 外輸出、兩種 key 與 CLI；`tools/a3_adjudication_pack.py` 的 `build`／`merge`／`main` 及 `formal/regression_adjudication_key/README.md:15–27`：建包、承諾驗證與 merge。後者是歷史回歸指令，包 34 起執行 merge 須另加必填 `--rater-label`；現行用法見 `tools/README.md`。
- `tools/a3_agreement.py:33,66–69,283–310`、`tools/ADJUDICATION_GUIDE_TEMPLATE.md:3,8`、`a3_metrics.py:515–519`：仍待處理的回歸限定／固定文字；merge 的固定判定者前綴則由包 34 的 `--rater-label` 取代。
- `formal/regression/resume_regression.sh`、`postprocess_regression.sh`：只參考已發生的恢復流程，不直接複製其固定題數／路徑／等待迴圈；`report_figures/README.md:5–27,48–63` 及 `make_figures.py`：既有圖表的固定來源與可重現格式。

本清單只提供流程，未對任何盲測前置、資料內容或執行結果作完成宣告。
