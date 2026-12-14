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
