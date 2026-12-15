# A34：準備「換保底」交付包（分支、文件、全新 clone 驗證）

- `final/submission`（`b8fb79b`）與標籤 `baseline-v1`（`a7a2425`→`b8fb79b`）**未變動**，確認於下方第四節。
- 本包純粹是「準備好，結果出來即可切換」，不代表已經決定採用，README.md 與新文件都明確這樣標註。

## 一、分支

| 分支 | 內容 | commit |
|---|---|---|
| `final/submission-v2` | `final/submission`（`b8fb79b`）快轉合入 `final/verdict-check-u2b-a33`（`a3cd53b`，含 U-1/U-1b/U-2/U-2b 全部功能與 A30/A32/A33 的修正），再加上本包的文件 commit | `980bfef` |
| `final/submission-v2-on` | 與上者相同，另外只有一個 commit 把 `app/config.py` 的 `RS_UNIT_REFERENCE`／`RS_SINGLE_VERDICT`／`RS_VERDICT_CHECK` 三個預設值改成 `True`（仍可用環境變數個別覆寫回關閉） | `2d396c7`（merge `final/submission-v2` 進來帶文件） |

`final/submission` → `final/submission-v2` 是乾淨的 fast-forward（因為 `final/verdict-check-u2b-a33` 本來
就是從 `b8fb79b` 一路長出來的，U-1 全系列的每個 package 都是直接建立在前一個 commit 上），沒有合併衝突。
`git diff --stat final/submission-v2 final/submission-v2-on` 核對過**只有 `app/config.py` 一個檔案不同**
（9 行新增、5 行刪除），其餘程式碼逐位元組相同。

worktree：`rs_wt_submission_v2`（`final/submission-v2`）、`rs_wt_submission_v2_on`
（`final/submission-v2-on`）；`final/submission` 本身仍在它原本的 worktree 裡，本包全程沒有進入或修改
那個 worktree。

## 二、文件

1. `ai_progress/FINAL/U1_SERIES_CANDIDATE.md`（新檔）：整份候選包的狀態頁——做什麼/為什麼、三次程式碼
   審查各自修好的問題、六個已有真機數據的來源（40 題自動評分、60 題人工校正、保留集、真實使用者題、
   U-2 的 60 題自動評分）各自的數字，以及兩個明確留白的項目（U-2b 尚無真機比較、s15 第三批驗證集
   仍在背景執行中，寫作當下 `u1c_s15` 約完成 47/60）。誠實列出負面結果（計算優先、14B 模型）與兩個
   尚未修的已知缺口（U-1c 不主動點名使用者錯誤說法；`HELDOUT_U1C_GRADING.md` 記錄過、A30/A32/A33 都
   沒追查根因的「結論：」後面空白但不是【排程計算】截斷那種成因的殘留案例）。結尾是決定後的五步切換
   清單。
2. `README.md`：在既有「期末系統版本決定」提示框下方新增一段，說明候選包現況、已有的改善數字（結論
   正確率 66.7%→93.3%、控制題誤判 11/30→1/30）、明確寫「尚未決定是否切換、`final/submission` 本身未
   變動」，並指向上面那份文件。只動這一個段落，沒有改動 `documents/PROJECT_PLAN_FINAL.md`、
   `documents/TECHNICAL_REPORT.md`、`documents/SELF_EVALUATION.md` 這三份已經定案送交的正式文件——
   這是刻意的判斷：結果（尤其 s15）還沒確認前先改動已送交的正式敘事，一旦最後決定不採用，等於要再改
   一次、徒增風險；`U1_SERIES_CANDIDATE.md` 第五節已經把「決定後要回頭改哪些文件」寫清楚，留給收到
   結果後的那個人（可能是下一個套件）去做。
3. 新增文字逐行檢查過沒有密碼、Token 值、或任何新的個人路徑／個資——`README.md` 裡既有的「Token」字樣
   全部是原文既有、泛指示範登入機制，不是本次新增，本次新增的段落與新文件裡沒有任何 `/Users/`、email
   或其他個資。

## 三、全新 clone 驗證

把 `final/submission-v2`、`final/submission-v2-on` 兩個分支一起包成 bundle
（`runtime/x0/submission_v2_a34.bundle`，`git bundle verify` 確認「records a complete history」，即不依賴
外部物件），在 `/tmp` 用 `git clone` 真正重新複製一份（不是沿用任何既有 worktree），分別 checkout 兩個分支：

| 分支 | `pytest -q -k "not opportunistic"` | `app.api` import | `scripts.init_demo` + `scripts.evaluate` |
|---|---|---|---|
| `final/submission-v2` | **637 passed, 2 deselected** | — | — |
| `final/submission-v2-on`（旗標預設 `True True True` 已核對） | **637 passed, 2 deselected** | ✓ | ✓（`multi_hop` path_recall/precision = 1.0，與既有基準一致） |

兩項 `opportunistic` 測試（會嘗試連本機即時 Ollama）依 README §4 慣例排除，與旗標或本次改動無關
（A32/A33 審查時已確認是伺服器計時波動造成的既有不穩定測試）。驗證完成後已清除 `/tmp` 下的暫存
clone 與資料庫檔案。

## 四、`final/submission` 與 `baseline-v1` 未變動核對

```
final/submission → b8fb79b0fed5cfcce001678dcbf2b052af7f1289
baseline-v1      → a7a24258f5b5923d6169a349aa08f1b7ed65210d（annotated tag，指向同一個 b8fb79b）
```

與任務開始前、以及 A27 當初建立保底標籤時記錄的 commit 完全一致，全程沒有對這兩個 ref 執行任何寫入
操作（沒有 checkout 進它們的 worktree，沒有 push，沒有 tag -f）。

## 五、一句話結論

交付包已經準備好、可隨時切換：兩個分支都是從保底乾淨長出來的（無合併衝突），三個新旗標的程式碼審查與
真機數據（除了 U-2b 與 s15）都已齊全並誠實記錄在 `U1_SERIES_CANDIDATE.md`，全新 clone 驗證兩個分支都是
637 passed；`final/submission`／`baseline-v1` 全程未被觸碰。真正的採用決定要等 s15 跑完（目前進度約
47/60）並比照 `ADJUDICATE_s14.md` 的方法人工校正後才能下，本包只是把「決定後只剩下 fast-forward 一個
分支、改一段 README」這件事準備好。

---

# A35：讓「預設執行的設定」等於「驗證過的設定」（只動 `final/submission-v2-on`）

- 本包**只**改動 `final/submission-v2-on`；`final/submission-v2`（旗標全關、逐位元組等於保底）與
  `final/submission`／標籤 `baseline-v1` 完全未碰，核對同 A34 第四節方法，結果一致。

## 一、問題的根因（兩端都是「空值＝關閉」，疊在一起變成雙重保險失靈）

`RS_ADVICE_VERIFY` 這類旗標過去的設計是「空字串或未設定＝關閉」，這個慣例同時存在於**兩個獨立的地方**：

1. `app/config.py`：`os.getenv('RS_ADVICE_VERIFY', '').strip().lower() in ('1','true','yes','on')`——
   環境變數不存在時用空字串當預設，空字串不在「開啟」清單裡，所以是 `False`。
2. `deploy/riskscope.sh`／`riskscope.ps1`：`-e RS_ADVICE_VERIFY="${RS_ADVICE_VERIFY:-}"`——host 端沒設
   這個變數時，傳進容器的仍然是**空字串**（不是「不傳這個變數」），所以容器裡 `os.environ` 一定有
   `RS_ADVICE_VERIFY` 這個 key，只是值是空的，第 1 點的 python 端邏輯因此也判定關閉。

兩層疊在一起的結果：這四個旗標（`RS_ADVICE_VERIFY` 原本就有，`RS_UNIT_REFERENCE`／`RS_SINGLE_VERDICT`／
`RS_VERDICT_CHECK` 是 A34 新增、根本還沒接進 Podman 腳本）**在使用者用 Podman 跑起來時全部是關閉的**，
但 `ai_progress/FINAL/U1_SERIES_CANDIDATE.md` 列出的每一筆真機數據都是在這四個旗標開啟下跑的——使用者
拿到的容器設定，和已經驗證過的設定，根本不是同一組。

## 二、修正（兩端都改，互為保險，不是只改一端碰運氣）

1. **`app/config.py`**：四個旗標的預設字串從 `''`（空）改成 `'1'`，判斷邏輯從「在開啟清單裡才算開」
   改成「**不在**明確的關閉清單（`0`/`false`/`no`/`off`，不分大小寫）裡就算開」。`RS_ADVICE_VERIFY` 的
   註解保留原本「Assignment 3 時代預設關閉」那段完全不動，另外接一段新註解說明 `final/submission-v2-on`
   這個分支為何改成預設開啟，不要混在一起變成改寫歷史敘述。
2. **`deploy/riskscope.sh`**：在既有的 `OLLAMA_MODEL`/`TIMEOUT` 那幾行旁邊新增四個變數
   （`ADVICE_VERIFY`/`UNIT_REFERENCE`/`SINGLE_VERDICT`/`VERDICT_CHECK`），各自用 `${RS_XXX:-1}` 取得
   「host 沒設就是 1」的值，`podman run` 那行把全部四個 `-e` 都加上去。`bash -n` 語法檢查通過。
3. **`deploy/riskscope.ps1`**：同樣的邏輯，比照既有的 `$Name`/`$Port` 那種
   `if ($env:X) { $env:X } else { 預設 }` 寫法（這個檔案裡已經用了 6 次，風格一致），新增四個變數並接進
   `Pod run` 那一行的 `-e` 參數。這台機器沒有 `pwsh` 可以實際跑語法檢查，用與既有程式碼逐字對照寫法的
   方式確認一致，沒有引入新的語法結構。

這樣兩端都改之後，即使有人的部署流程只套用了其中一端的修正，另一端也還是會把預設值撐住（例如：就算
`riskscope.sh` 哪天又被改回傳空字串，`config.py` 新的「不在關閉清單裡就是開」邏輯，空字串仍然不在
`0`/`false`/`no`/`off` 裡，照樣會解讀成開啟）。

## 三、文件

- `deploy/README_PODMAN.md` 第 0 節的環境變數說明：原本只提 `RS_ADVICE_VERIFY` 且描述「空或未設＝關閉＝
  作業二行為」，改寫成列出全部四個旗標、說明**這個分支**預設全部開啟，並指回 `app/config.py` 裡
  `RS_ADVICE_VERIFY` 的註解做歷史對照（`final/submission` 仍是舊的預設關閉）。
- `.env.example`：在既有的 Ollama 變數後面新增一個新區塊，列出四個旗標、各自的用途一行說明，以及
  「設 0/false/no/off 可以關閉某一個」的提示。
- `README.md`：**沒有改寫**作業三段落「預設關閉，關閉時行為與作業二相同」那句話本身，只在句子後面
  加了一個括號註記「以上是作業三繳交當時的狀態；此分支把這個預設改成開啟...作業三報告本身未改寫」；
  另外延伸 A34 已經寫好的「候選包」段落，補一句說明這個分支額外做了旗標預設開啟與 Podman 腳本改動。
  `documents/` 下三份正式文件（`PROJECT_PLAN_FINAL.md`／`TECHNICAL_REPORT.md`／`SELF_EVALUATION.md`）
  一樣沒有碰，理由同 A34。

## 四、測試

新增 `tests/test_config_defaults.py`（44 項）：對四個旗標逐一用 `monkeypatch.setenv` + `importlib.reload`
（必須真的重新 import `app.config`，否則測的是 monkeypatch 蓋掉的屬性，不是 `os.getenv()` 本身的解析
邏輯）驗證：(a) 環境變數完全不存在時預設是 `True`；(b) 用 `0`/`false`/`False`/`no`/`off`/`OFF` 六種
寫法明確關閉時變成 `False`，且**其他三個旗標不受影響、仍是預設的 `True`**；(c) `1`/`true`/`yes`/`on`
明確開啟時仍然是 `True`（確認新舊兩種「開啟」寫法行為一致）。測試用 `autouse` fixture 在每次測試後把
`app.config` reload 回真實環境狀態，避免汙染其他測試檔案的模組狀態。

全測試（既有 637＋新增 44）：**681 passed, 2 deselected**（與本次無關的即時 Ollama 依賴測試，同 A32/A33/
A34 的既有排除）。

## 五、未變動的確認

```
final/submission      → b8fb79b0fed5cfcce001678dcbf2b052af7f1289
baseline-v1            → a7a24258f5b5923d6169a349aa08f1b7ed65210d
final/submission-v2    → 53e2e839f0e58cde50ee75f0c55ddc1e5d71f9e7（A34 結尾狀態，本包沒有再合併進去）
```

本包所有變動只發生在 `final/submission-v2-on`（worktree `rs_wt_submission_v2_on`），沒有 checkout 進
`final/submission`、`final/submission-v2` 的工作區，沒有執行任何會寫入那些 ref 的 git 指令，沒有 push。

## 六、一句話結論

根因是兩個獨立地方（`app/config.py` 的預設值、Podman 腳本「host 沒設就傳空字串」的轉接邏輯）各自用
「空值＝關閉」的慣例，疊在一起讓使用者透過 Podman 拿到的實際設定，和所有真機評估數據實際驗證過的設定
不一致——不是單一處的筆誤，是兩處同一種慣例互相疊加造成的系統性落差。兩端都已修正並讓其中一端可以
單獨兜底，四個旗標在 `final/submission-v2-on` 上預設開啟、仍可個別關閉，`deploy/riskscope.sh`／
`riskscope.ps1` 會把全部四個傳進容器；`final/submission`、`final/submission-v2`、標籤 `baseline-v1`
全程未被觸碰。
