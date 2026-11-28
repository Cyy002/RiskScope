# 作業三：繳交整合分支就緒檢查（`a3/submission`）

> 本檔記錄建立繳交整合分支 `a3/submission` 的過程與結果，供使用者裁定是否、何時推送與合併 `main`。本檔本身不重算任何實驗數字，只記錄合併、掃描與測試結果。

## 1. 分支與 commit

- **工作樹**：新建獨立 git worktree `../rs_wt_submission`（不影響 `a3/report-results` 原工作樹）。
- **基底**：從 `a3/runner` 的 `12b21dd`（isolation audit 完成後的最新 commit）建立新分支 `a3/submission`。
- **依序合併**：
  1. `git merge a3/report-results`（`79ec62c`，包 28 的最終版文件）→ **`4258c1c`**，自動合併成功，**無衝突**。
  2. `git merge a3/review-b-report`（`60e5e2f`，Claude B 對報告的三輪事實稽核）→ **`d94342e`**，自動合併成功，**無衝突**。
- **`a3/submission` 目前 HEAD：`d94342e83637b722a1cd6340555bfb1b6eecc18b`**。
- 兩次合併皆為 `ort` 策略的乾淨自動合併，未發生任何衝突，因此未對任何內容做取捨或編輯——本包按指示只負責合併與驗證，不涉入內容判斷。

## 2. 一致性驗證

- **`app/` 與凍結版 `2be6c15` 完全相同**：`git diff 2be6c159000f4b1b88042791d6797b4d43f3789d a3/submission -- app/` 輸出為空。
- **`main` 是 `a3/submission` 的祖先**：`git merge-base --is-ancestor main a3/submission` 為真；`git merge-base main a3/submission` 回傳 `822b9f96ca0681ec95a2300adc7337f6061f657f`，與 `main` 本身的 hash 完全相同——代表 `main` 目前可以直接 fast-forward 到 `a3/submission`（若使用者決定這麼做）。

## 3. 公開前掃描（只讀，未刪除任何檔案）

### 3.1 憑證樣式掃描（全部 163 個 commit，`git log -p a3/submission`）

依指示搜尋樣式：`ghp_`、`github_pat_`、`sk-`、`AKIA`、`BEGIN ... PRIVATE KEY`、`password=`、`token=`。逐一人工核對每筆命中：

| 樣式 | 命中數 | 判斷 |
|---|---|---|
| `ghp_` | 1 | **非真憑證**——出現在 `ai_progress/ASSIGNMENT2/.../INDEPENDENT_REVIEW_claude-b_20261110.md`，是一段描述「對全歷史做過 `sk-`/`ghp_`/`AKIA` 樣式掃描、0 命中」的審查文字本身，不是憑證值 |
| `github_pat_` | 0 | — |
| `sk-` | 14 | **全部誤判**——皆為英文複合詞被攔到的子字串，例如 `ri**sk-**intelligence`、`ta**sk-**dependency`（程式註解與文件中的一般詞彙），逐筆核對原文確認非金鑰格式 |
| `AKIA` | 2 | **非真憑證**——同一份 `INDEPENDENT_REVIEW_claude-b_20261110.md` 審查文字，以及另一處描述「找到 11 組一次性測試 Token 已用 `git-filter-repo` 從全歷史清除」的歷史紀錄（Assignment 2 階段的既有歷史重寫紀錄，非本次新增、也非殘留憑證） |
| `BEGIN ... PRIVATE KEY` | 0 | — |
| `password=` | 0 | — |
| `token=` / `token = ` | 31 | **全部為程式碼結構，非字面值**——例如 `token = authorization[7:]`（從請求標頭取子字串的程式邏輯）、`def call(path, token=None, ...)`（函式參數預設值）、`LOGIN_URL="$URL/#token=$M"`（shell 變數插值）、JS 的 `state.token=token`；逐筆檢查皆為變數/參數名稱或執行期才決定的值，沒有任何一筆是寫死的字面憑證 |

**結論：全部命中逐筆核對後，0 筆為真實洩漏憑證**；少數命中是過去（Assignment 2 階段）審查文件中「描述掃描過程」的文字，以及程式碼中的變數/參數名稱。

### 3.2 已知歷史重寫紀錄（非本次發現，供記錄）

Assignment 2 階段的審查文件（`ai_progress/ASSIGNMENT2/...`）記載：曾在正式推送前以 `git log -p --all` 掃描全歷史，找到 11 組一次性測試 Token，已用 `git-filter-repo` 從全歷史清除，清除前備份過 `.git`。這是歷史紀錄的一部分，本包未重新執行、也未驗證該次重寫本身，僅記錄其存在供使用者參考。

### 3.3 檔名掃描（憑證/機密檔名）

搜尋 `.env`、`credential`、`id_rsa`、`.pem`、`.key`、`secret` 等檔名：命中 4 個（`ai_progress/codex-review-reverify/DB_CREDENTIAL_RESULT.md`、`credential-collision.json`、`credential-repro.txt`、`tests/test_db_credentials_isolation.py`）。逐一開啟核對：皆是 Assignment 2 階段一個資料庫憑證隔離缺陷的獨立複驗紀錄與對應測試，內容只有臨時測試路徑、布林結果與 pytest 失敗訊息，**沒有任何真實帳密或 Token 字面值**。

### 3.4 盲測集資料範圍檢查

檢查 `ai_progress/ASSIGNMENT3/formal/blind/` 目錄樹：只包含彙總檔（`BLIND_AGGREGATE_NO_ADJ.md`／`.json`、`adjudication_summary/`）、狀態檔（`ADJ_PACK_STATUS.md`、`M4_PACK_STATUS.md` 等）、雜湊清單（`BLIND_SET_MANIFEST.json`）、`ISOLATION_AUDIT.md`，以及 `before/`／`after/` 各 run 目錄下的 `manifest.json`。逐一核對 `manifest.json` 結構：只含 `arm`／`ref`／`flag`／`model`／`cases`（每題只有檔名、SHA-256、輪數、status、耗時），**沒有題目文字、文件內容、模型草稿或回覆原文**，也沒有任何 `*.result.json` 或逐題內容檔。確認與裁定 11、12 的隔離規則一致。

### 3.5 回歸集判定對照表（刻意保留，已在指示中列為例外）

`ai_progress/ASSIGNMENT3/formal/regression_adjudication_key/key.csv`（49 行：代號→arm／run／題號／是否控制題／`reasonable_options` 數量）與 `formal/regression/blind_adjudication/KEY_COMMITMENT.txt`（僅 SHA-256 雜湊，非原始 key）**依指示保留**，因回歸集判定已完全結束、雙方判定者結果已並列公開，對照表只是方便重現一致性計算，不影響任何結論。已在 `ai_progress/ASSIGNMENT3/README.md` 新增一節「回歸集判定對照表（公開，與盲測集不同）」說明此區別。沒有找到任何盲測集自己的 `key.csv`（盲測集的判定對照表全程留在保管者私人目錄，從未進 git）。

## 4. pytest（未跑任何模型）

在本 worktree（`a3/submission`，`app/` 已確認與 `2be6c15` 位元組相同）執行：

```sh
AGENT_DB_PATH=/tmp/a3_submission_pkg29_db.sqlite3 \
AGENT_CREDENTIALS_PATH=/tmp/a3_submission_pkg29_cred.json \
<repo>/.venv/bin/python -m pytest -q -k "not opportunistic" -p no:cacheprovider
```

**結果：608 passed, 2 deselected, 0 failed（12 warnings）**，與既有 `APPENDIX_REPRODUCIBILITY.md`／`FREEZE_CHECKLIST.md` 記錄的數字一致。使用 repo 既有 `.venv`（worktree 本身不含 `.venv`，`.gitignore` 排除），資料庫與憑證路徑導向 `/tmp`，未影響任何正式 runtime 資料；全程未呼叫任何模型。

## 5. 其他統計（供參考）

- 追蹤檔案數：3186。
- `.git`（主 repo，worktree 共用同一物件庫）大小：約 36MB。
- 單檔最大者為既有截圖與報告預覽 HTML（約 1–1.6MB 等級），無異常大型二進位檔。

## 6. 給使用者的推送步驟（本包未執行，僅列出）

1. 確認本檔與上述掃描結果後，若要推送：於 `../rs_wt_submission` 或任何已 fetch 此 repo 的環境執行 `git push origin a3/submission`（需要使用者本人的推送權限／認證）。
2. 推送後，是否、何時把 `main` fast-forward 到 `a3/submission`，由使用者本人決定：因 `main` 已確認是 `a3/submission` 的祖先（第 2 節），可用 `git push origin a3/submission:main`（遠端允許 fast-forward 時）或在 GitHub 上開 PR／直接更新預設分支，依使用者習慣的流程操作，本包不代為執行。
3. 若课程平台只需要一個 repo 連結：確認 `https://github.com/Cyy002/RiskScope` 的預設分支與繳交時希望呈現的分支一致（目前 `main` 落後於 `a3/submission`；是否需要先完成第 2 步再繳交，由使用者決定）。

## 7. 標準確認

未改 `app/`、未 push、未動 `main`、未讀 `~/Developer/claude-c`、未跑任何模型、未刪除任何檔案。合併過程零衝突，未對任何內容做取捨。
