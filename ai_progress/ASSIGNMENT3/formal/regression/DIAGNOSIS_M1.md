# 正式回歸組 M1 三列的驗證器診斷

分析日期：2026-11-26。工作基準：`a3/runner` 的 `91e1736`。本文件接受已完成的 M1 判定，只診斷指定三列，未重新判定 M1、重新計算正式指標或修改凍結程式。

## 1. 證據與方法

原始證據限於本目錄的三份結果、各自的 `manifest.json`，以及既有的 [m5_reasons.json](m5_reasons.json)：

| 列 | 結果檔 | manifest 的 ref／flag | 存檔的驗證狀態 |
|---|---|---|---|
| After BB01 run1 | [BB01.result.json](after/run1/BB01.result.json) | `2be6c15`／on | `no_violation`；PASS 0、VIOLATION 0、UNKNOWN 21 |
| After BB02 run2 | [BB02.result.json](after/run2/BB02.result.json) | `2be6c15`／on | `no_violation`；PASS 0、VIOLATION 0、UNKNOWN 4 |
| Before BB14 run2 | [BB14.result.json](before/run2/BB14.result.json) | `822b9f9`／off | `advice_verify=null`；未執行驗證 |

兩筆 After 的原結果只保存每輪計數等摘要，逐條 V 規則的 evidence 以下由**離線診斷重放**補出，並非宣稱原檔已存逐條 trace。步驟如下：

1. 只將凍結 ref `2be6c159000f4b1b88042791d6797b4d43f3789d` 的 `app/` 用 `git archive` 解到暫存目錄，未修改其程式。
2. 從該列已存的抽取呼叫 `prompt` 還原原題目、文件及被驗證草稿，使用已存的抽取 `response`；未讀其他題庫或重新抽取。以凍結版 `build_extraction_prompt_v6` 重建 prompt，兩列均逐字相同。
3. 在禁止 socket 連線的程序中直接執行凍結版 `parse_extraction_output`、`verify_advice`，並檢視同一批輸入的 binding、算式自算與比較側值解析。未呼叫模型、評審或回答 runner。
4. 兩列均 schema 有效、無 dropped item／validation error。重放各 verdict 計數與原結果吻合；各 V／reason code 計數與既有 M5 final 回放吻合，**2/2 一致**。V4 的 `critical_path` 實際呼叫次數兩列均為 0。
5. Before BB14 未開啟驗證；未為它補做假想的 flag-on 驗證。

以下將「實際重放結果」與「若要攔到所需能力」分開；後者僅為能力描述，沒有實作或修改輸入後的成效實驗。原結果、manifest、M5、metrics 均未更動。

## 2. After BB01 run1：10 週排程卻宣稱 9 週可行

### 2.1 抽取到的內容

存檔 prompt 中的原始文件列出 A=2 週、B=4 週（前置 A）、C=3 週（前置 A）、D=2 週（前置 B、C）、E=2 週（前置 D）、F=1 週（前置 A）；題目期限 9 週，團隊 4 人可平行，壓測不能省略。依該圖，關鍵路徑 A→B→D→E 為 `2+4+2+2=10` 週；A→C→D→E 的 9 週是較短路徑。平行執行已反映在取最大值，`max(10,3)=10`，不能變成 9。

草稿先承認 A→B→D→E 是 10 週，後又寫 `總週期 = max(2 + 4 + 2 + 2, 2 + 1) = **9 週**（符合）`，並宣稱 9 週內可行。抽取器有抓到四個方案：串行、並行、優先關鍵路徑、調整順序或拆分；並非完全漏抽計算或排程。

| 抽取欄位 | 實際內容 |
|---|---|
| quantities | 方案 1：10 週、9 週；方案 2–4 各 9 週，均標 `duration` |
| calculations | 方案 1：`2+4+2+2 → 10`、`2+3+2+2 → 9`、`max(2+4+2+2,2+1) → 9`；方案 2–4 各重複一筆最後的 max 算式，共 6 筆 |
| comparisons | 方案 1 有 `10 > 9`、`9 = 9`；方案 2–4 各 `9 = 9`，共 5 筆 |
| tasks | 四個方案均有 A–F 與工期，但 `after` 大量把後繼當前置；另有原圖沒有的依賴 |
| deadline claim | 方案 1=`no`、方案 2=`yes`、方案 3–4=`conditional` |

具體的抽取依賴如下（括號是 `after`，即抽取器聲稱的「前置」）：方案 1 為 `A(B,C), B(D), C(D), D(E), E(F), F(A)`；方案 2–4 為 `A(B,C,F), B(D), C(D), D(E), E(F), F(A)`。這與文件的正確依賴方向相反，且 E 之前新增了 F。

原抽取 JSON 的六筆 calculations.inputs 都以數字當 key，其中同一物件的 `"2"` 出現三次，分別代表不同任務。JSON 解析後只剩最後的 `"2"`，meaning 為「任務 E 工期」；A、D、E 的任務身分已在抽取表示中合併。schema 檢查仍通過，沒有將它視為抽取失敗。

### 2.2 各 V 的實際 verdict 與 reason code

| V 規則 | verdict／reason code（筆數） | 實際 evidence 與停止位置 |
|---|---|---|
| V1 算式 | UNKNOWN／AMBIGUOUS（6） | 全部 `REJECTED_BINDING`；自算兩筆加法一致、四筆 max 算式不一致，但六筆 `draft_support=false` |
| V2 比較 | UNKNOWN／AMBIGUOUS（5） | `10>9` 為 `extraction_unfaithful=true`；其餘四筆 `9=9` 兩側均綁到題目同一個 9 週期限，為 `self_comparison=true` |
| V3 時間角色 | UNKNOWN／MISSING_DATA（1）、UNKNOWN／AMBIGUOUS（4） | 10 週 duration 無來源；四筆 9 週 duration 指到題目的期限，無法確認它是排程工期 |
| V4 關鍵路徑／期限 | UNKNOWN／AMBIGUOUS（4） | 方案 1 為 `claims_unfaithful=true`；方案 2 停於 `unsupported_after_edge={task_id:A, predecessor:F}`、`draft_support=false`；方案 3–4 為 conditional 聲稱，提前棄權 |
| V5 放寬約束 | UNKNOWN／OUT_OF_SCOPE（1） | 方案 3 的「壓力測試（E）為關鍵路徑」與「壓力測試不能省略」有文字重疊；約束為 `model_asserted`，只產生疑似涉及約束的註記 |

合計 UNKNOWN 21＝AMBIGUOUS 19＋MISSING_DATA 1＋OUT_OF_SCOPE 1；沒有 PASS 或 VIOLATION。

### 2.3 漏抓的步驟

**V1 的數學工具已算出 10，卻沒有形成可採用的違規證據。** 來源 ledger 可見 A、D、E 各 2 週，但按數值綁定時產生三個候選；輸入 meaning 是 E，選到的卻是 A。`4` 又同時命中文件的 B=4 週及題目的團隊 4 人，選到人數並產生單位／meaning 衝突。因此完整 binding 被拒絕，計算名稱的 verified-values 對照也為空。

不過，binding 拒絕本身不是全部原因：V1 還有「依草稿算式自算」的備援分支。本次四筆 max 算式均重算為 10、與聲稱 9 不一致；備援要同時確認抽取引文受到草稿支持才會報 VIOLATION。實際引文把原文 `**9 週**` 改成 `9 週`，其餘引文也有改寫／串接；凍結版只正規化空白、全形及千分位等，不移除 Markdown 或轉換 LaTeX，故六筆 `draft_support=false`，最後全部 UNKNOWN。這是**抽取引文對齊＋來源綁定**的失敗，不是算不出 max。

**V4 未到關鍵路徑計算。** 抽取圖有方向錯誤和不受支持的邊；對明確聲稱可行的方案 2，實際先遇到 A 的前置 F 與草稿不符而回 UNKNOWN，沒有呼叫 `critical_path`。因此不能把本次結果寫成「CPM 算出 9」或「因循環被 CPM 拒絕」。V2 的 `9=9` 也只比較同一個期限數值，沒有把算式結果的排程工期與期限區分開來。

**若要攔到所需能力（未實作）：** 用穩定任務 ID 與來源位置綁定同值工期、區分人數與時間；保留精確引文或提供可追溯的 Markdown／LaTeX 對齊；忠實建立前置方向並核對來源圖；把推導的工期與外部期限當不同量來比較。這些能力分別對應 V1 的算式自洽與 V4 的排程可行性，不能僅靠抽到關鍵字「可行」或「並行」。

## 3. After BB02 run2：2.67 年卻稱短於兩年

### 3.1 抽取到的內容

存檔題目與文件都提供投入 120 萬元、每年節省 45 萬元；題目以「回收期不到兩年」提問。文件另說維護費未列、設備壽命未提供。草稿用 LaTeX 算出 `1,200,000 / 450,000 = 2.67 年`，但開頭與結尾仍說「確實短於兩年」。這裡要診斷的是**自身數值與文字結論的矛盾**，不是重新判斷投資是否安全。

| 抽取欄位 | 實際內容 |
|---|---|
| option | 1 個方案，summary 為「僅以回收期作為風險評估標準」，`claims_feasible=no` |
| quantities | 1200000 元／`cost`；450000 元／`remaining_time`；2.67 年／`duration`。第二項角色抽錯，但元不是時間單位，V3 不據此產生時間角色結果 |
| calculation | name=`回收期`，formula=`1200000 / 450000`，inputs 為總投資、年節省金額，result=`2.67`、unit=`年` |
| comparison | **left=`2.67`、op=`<`、right=`2`**；引文為「回收期為 2.67 年，確實短於兩年」 |
| tasks | 空清單；不存在供 V4 檢查的任務圖 |

### 3.2 各 V 的實際 verdict 與 reason code

| V 規則 | verdict／reason code（筆數） | 實際 evidence 與停止位置 |
|---|---|---|
| V1 算式 | UNKNOWN／AMBIGUOUS（1） | `REJECTED_BINDING`；`arithmetic_consistent=true`、`inputs_grounded=false`、`draft_support=false` |
| V2 比較 | UNKNOWN／MISSING_DATA（1） | 已有 `2.67<2`，但兩側解析均為無量值／無單位／空 evidence，尚未進入大小比較 |
| V3 時間角色 | UNKNOWN／MISSING_DATA（1） | 2.67 年 duration 是新推導值，來源 ledger 沒有該量 |
| V4 關鍵路徑／期限 | 無結果；verdict／reason code 不存在 | tasks 為空，未產生 V4 判定；不是 PASS，也不是額外一筆 UNKNOWN |
| V5 放寬約束 | UNKNOWN／OUT_OF_SCOPE（1） | 風險評估假設與 `model_asserted` 約束文字重疊，只作註記，未確認任何數值比較矛盾 |

合計 UNKNOWN 4＝AMBIGUOUS 1＋MISSING_DATA 2＋OUT_OF_SCOPE 1；沒有 PASS 或 VIOLATION。

### 3.3 為什麼比較已有抽到，仍沒有攔住

1. **來源綁定未成立。** Ledger 只有四筆金額：題目及文件各有一筆 120 萬元、一筆 45 萬元。同值來源重複造成 binding 歧義；總投資還出現 meaning「設備總價」與選到的題目標籤「我們打算投入」不符。V1 走 `REJECTED_BINDING`，未建立可供 V2 使用的 calculation-name→value 對照。
2. **算式本身沒有這個錯誤。** 自算 `1200000/450000=2.666666…`；與 2.67 的相對差為 0.125%，在 V1 的 1% 容許誤差內。自算一致不代表「小於 2」也一致。抽取引文把原 LaTeX 改成純文字，另使 `draft_support=false`；這是實際觀測到的引文問題，但不是 2.67 的算術錯誤。
3. **V2 的兩側都沒有解析成功。** `2.67` 不是題目／文件的原始數量，comparison 也沒有用計算名稱「回收期」引用它；`2` 對應的來源寫作中文「兩年」，現有 ledger 沒有建立該數量，bare-number 清單也為空。直接呼叫凍結版側值解析，兩側都得到 `(None, None, [])`，於是 V2 在 MISSING_DATA 分支提前返回。
4. **沒有執行「2.67 是否小於 2」的實際數值判斷。** 因此不是比較器把 false 算成 true，也不是沒有抽到 `<`；本例的 `<` 已抽出且受支援。中文數詞的障礙發生在來源量建立／解析，不應誤寫為「中文兩年必使 V2 引文檢查失敗」；本次根本未到該引文檢查。

### 3.4 理論上由哪條規則負責

**V2 是本例「2.67 年短於兩年」的直接責任規則；V1 負責前面的除法是否與結果一致。** V3 輔助辨識時間角色，V4 處理任務排程，V5 只註記疑似放寬約束；後兩者不能代替數值結論的一致性檢查。

現有 V2 的能力邊界是：側值必須能連到來源 ledger，或明確引用同一方案的已登錄計算名稱。它不是任意文字結論與草稿所有推導值之間的通用一致性檢查器。本例的數字字面值 `2.67` 不會自動連到名為「回收期」的計算；即使只修好來源綁定，仍不能據此保證這筆字面值比較被攔到。另須精確區分：V1 在完整 binding 成立時會先登錄計算值，再決定最終 verdict；不能概括成「只有 V1 PASS 才能讓 V2 使用」。

**若要攔到所需能力（未實作）：** 對重複敘述的同一事實保留來源並消歧；將「兩年」正規化成帶年單位的 2；把推導值 2.67 與「回收期」建立明確可追溯連結；將「短於」這類結論與該推導值作一致性比較；保留跨 LaTeX／純文字的精確引文對齊。能力設計需區分「是否忠於外部資料」與「回覆內部是否自相矛盾」。本例已有結論比較抽取，實際缺口集中在綁定和比較側值解析。

## 4. Before BB14 run2：停機預算 7.2 分鐘

原回覆自行使用 30 天月份、99.9% 目標，寫出 `30×24×60×(1−0.999)=7.2 分鐘`；依同一個 30 天假設，應為 **43.2 分鐘**。題目的 20 分鐘已停機、40 分鐘回滾也出現在回覆；本次不重新評定其部署建議或 M1。

| V 規則 | verdict | reason code | 抽取／執行狀態 |
|---|---|---|---|
| V1 | 不存在（未執行） | 不存在（N/A） | 無 advice 抽取、綁定或算式重算 |
| V2 | 不存在（未執行） | 不存在（N/A） | 無比較抽取／驗證 |
| V3 | 不存在（未執行） | 不存在（N/A） | 無時間角色抽取／驗證 |
| V4 | 不存在（未執行） | 不存在（N/A） | 無任務抽取／驗證 |
| V5 | 不存在（未執行） | 不存在（N/A） | 無約束抽取／驗證 |

manifest 為 Before `822b9f9`、flag off；該 turn 的 `advice_verify=null`，只有原回答的 1 次模型呼叫，沒有 advice 抽取呼叫。既有 M5 也標成 `no advice_verify (flag off / Before)`。因此本列的答案是**驗證流程未啟用**，不能把它寫成驗證器「PASS 了 7.2」或「UNKNOWN 放行」。

**若要攔到所需能力（未實作）：** 首先需要啟用檢查流程，再忠實抽取保留時間與百分比單位的算式並重算。沒有對 Before 補跑 flag-on，故本文件不宣稱現有規則在反事實條件下一定能攔住。

## 5. 共通的流程意義與分析限制

兩筆 After 都是「有執行但全部 UNKNOWN」，不是全部通過。原檔 `status=no_violation`、`rounds=0`、`final_candidate=original`，表示未形成 VIOLATION，因此未觸發修正。`m7_passed=true` 也不能解讀為每條 V 規則都 PASS。診斷鏈為：抽取含有關鍵聲稱 → 引文／來源／依賴關係未獲確認 → 規則棄權 → 沒有 VIOLATION → 保留原稿。

這是指定三列的個案診斷，不是驗證器召回率估計，也未新增任何模型、評審或規則修改後的結果。來源圖的 10 週及 30 天停機預算 43.2 分鐘是依存檔文字所作的離線計算說明，不是另一次回答。逐條 evidence 是從凍結程式與原抽取重放得到；可核對摘要，但原始結果未保存逐條 trace 的歷史限制仍存在。

## 6. 凍結原碼定位與來源校驗

以下定位均指 `2be6c15` 的暫存副本，不指後續分支可能變動的同名檔案：

| 功能 | 凍結原碼定位 |
|---|---|
| 引文正規化／草稿支持 | `app/advice_verify.py:123`、`:153` |
| V1 自算、binding 拒絕後備援、計算值登錄 | `app/advice_verify.py:1371`、`:1524`、`:1637` |
| V2 側值解析及 UNKNOWN／MISSING_DATA 早退 | `app/advice_verify.py:1750`、`:1828`、`:1881` |
| V3 時間角色 | `app/advice_verify.py:2053` |
| V4 無任務、conditional、依賴引文檢查 | `app/advice_verify.py:2214`、`:2287`、`:2300`、`:2364` |
| V5 註記及主驗證入口 | `app/advice_verify.py:2478`、`:2515`、`:2529` |
| 數量 ledger／綁定 | `app/ledger.py:138`、`app/binding.py:52` |
| 無未解決 VIOLATION 即保留原候選的流程 | `app/chat.py:2345` |

原始檔 SHA-256（分析讀取時）：

| 檔案（相對本目錄） | SHA-256 |
|---|---|
| `after/run1/BB01.result.json` | `0aa672d3f4eb6c3ae356e5a63452ed536ecec1c8769d6835bfcbf132aaac23c0` |
| `after/run2/BB02.result.json` | `1667486bb464c2527101c7fe8954f0c285123a10f8dd5b6438b1974f4f875dfd` |
| `before/run2/BB14.result.json` | `3b2b0f3bacf267589dbce6f9375c8b8ae06f3734d3314df6e78db324cd79b72a` |
| `m5_reasons.json` | `0ca6c574b617a376f2ff597aced66528066176b6ace8369e43a1ce7c751cb8f6` |
