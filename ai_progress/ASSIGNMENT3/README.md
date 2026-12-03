# 作業三總索引：工具回饋驅動的決策建議驗證與有限修正

## 繳交入口（給評分者）

1. **精簡實驗報告**（建議先看，依課程規範 §7.2–§7.4 撰寫，控制在 2–3 頁）：[`report/EXPERIMENT_REPORT.md`](report/EXPERIMENT_REPORT.md)
2. **課程規範對照表**：[`COURSE_REQUIREMENTS_MAP.md`](COURSE_REQUIREMENTS_MAP.md)——§7.1–§7.5、評分配分、第十一節一般規範逐項對應到本 repo 的檔案／commit
3. **完整版報告總稿**：[`report/REPORT_DRAFT.md`](report/REPORT_DRAFT.md)

> 盲測集 14 題依預先登記留作期末 hold-out：題目內容不公開，repo 內只公開 SHA-256 雜湊清單（`a3/runner` 分支的 `BLIND_SET_MANIFEST.json`）與彙總統計，不含題目原文；詳見 `COURSE_REQUIREMENTS_MAP.md`「測試資料」一列。

> 本檔是給評分者／讀者的入口，說明去哪裡找報告、附錄與資料，以及各分支的用途。本檔本身不重算、不新增任何實驗數字，M4 數字只引用 `formal/blind/M4_RESULTS.md`（`a3/runner` `07b693a`），其他數字以 `report/REPORT_DRAFT.md` 為準。

## 研究問題

RiskScope 在「通用焦點」的自由格式建議回覆中，加入「抽取結構化宣稱 → 五個確定性驗證器（V1–V5）判定 → 有限修正（最多兩輪）→ 無法解決則由程式附【系統驗證註記】」的工具回饋驗證管線，是否能降低最終回覆中的重大錯誤（主要假設 H1），且不明顯犧牲建議的實用性（守門假設）？

## 主要假設 H1 的正式結論（一句話）

**未獲支持。** 唯一預先登記為正式證據來源的盲測集（14 題×3 輪×2 臂，84 次執行，2026-11-27 執行並完成判定）顯示：兩位獨立盲化判定者（Codex、Claude B）中，Codex 版的重大錯誤（M1）在 After 與 Before 持平（19/42→19/42），Claude B 版僅少 1 列（12/42→11/42）；在兩人原始一致率僅 0.821（kappa 0.627）的情形下，這個差距不構成「明顯下降」。守門指標（M2、M3）沒有明顯退步，但 After 的延遲中位數與 p90 皆升至 Before 的約 2.5–3 倍，且超過預先裁定的 180 秒門檻——即延遲的增加沒有換到任何已偵測到的正確性改善。詳見 `report/REPORT_DRAFT.md` §4.3、§4.3.1、§7。

## M4：兩位 AI 評分並列

依裁定 13、14，**Codex 與 ChatGPT 兩位 AI 評分者並列，不指定主分析**：Codex 11/16→11/16、ChatGPT 11/16→12/16；兩位逐組規則皆未達成（A3B11 2→0）。完全一致 15/16、線性加權 kappa 0.913。數字唯一來源為 `formal/blind/M4_RESULTS.md`（`a3/runner` `07b693a`）。ChatGPT 由使用者以 ChatGPT 輔助完成並提交，是**在看到盲測結果之後事後新增、非預先登記、非人工**。**整份實驗仍沒有任何人工評估**，AI 評分一致不代表評分正確。

## 如何親自看到作業三的改進

強化功能由環境變數 `RS_ADVICE_VERIFY` 控制。**預設關閉**，關閉時的行為與作業二相同；設為 `on`（或 `1`／`true`／`yes`）時開啟。

**(a) 離線測試**：不需要模型，也不需要容器。在 repo 根目錄執行：
```sh
python -m pytest -q tests/test_advice_verify*.py
```

**(b) 在容器內開啟旗標**：這個旗標只在建立容器時傳入，所以要先移除既有容器。資料保留在 volume 裡，不會因此消失。

macOS／Linux：
```sh
podman rm -f riskscope-portable
RS_ADVICE_VERIFY=on deploy/riskscope.sh up
```

Windows（PowerShell）：
```powershell
podman rm -f riskscope-portable
$env:RS_ADVICE_VERIFY="on"; .\deploy\riskscope.ps1 up
```

不設定 `RS_ADVICE_VERIFY`，照原方式啟動（例如 `Start_RiskScope.command`），就是作業二的行為。

> **注意：開啟旗標後，預設畫面不一定看得到效果。** 驗證管線只接在通用焦點的自由回答路徑（`app/chat.py` 的 generic free-form 分支），三個條件都成立才會觸發：使用本機模型（`use_local_llm`）、問題沒有命中既有的確定性工程檢查、沒有被 `suppress_synthesis` 抑制。預設 demo 專案的評估情境是 `motor_upgrade`，它有確定性工程檢查，回答走原本的工程計算路徑，所以回覆中不會出現 `advice_verify`。正式實驗是由 `run_a3.py` 呼叫 `ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/run_cases.py`，以 `focus='custom'` 搭配案例文件建立隔離專案來執行。
>
> 要確實看到作業三的改進，最可靠的方式是上面的 (a) 離線測試，或 (c) 只重跑單一公開案例（需要本機 Ollama 與 `qwen3:8b`，結果寫到 `--out` 指定的目錄）：
> ```sh
> OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b .venv/bin/python ai_progress/ASSIGNMENT3/tools/run_a3.py \
>   --arm after --ref 2be6c15 --flag on --ids BB01 --runs 1 --out /tmp/a3_single --llm
> ```

**(c) 重現正式實驗**：完整步驟見 [`report/APPENDIX_REPRODUCIBILITY.md`](report/APPENDIX_REPRODUCIBILITY.md) §C.3；只想看單一案例，用上面的單案指令即可。

## 報告與附錄位置（本分支 `a3/report-results`）

| 文件 | 內容 |
|---|---|
| `report/REPORT_DRAFT.md` | **報告總稿**：中／英摘要、動機與問題、方法、實驗設計、結果（回歸集 §4.1、隱藏集 §4.2、盲測集 §4.3／§4.3.1）、討論、限制與效度威脅、結論與後續、附錄 A–C、與草稿差異 |
| `report/RESULTS_DISCUSSION_DRAFT.md`、`report/RESULTS_TABLES.md` | 結果與討論的草稿框架；盲測集最終數字已改為指向 `REPORT_DRAFT.md` §4.3，不重複列出 |
| `report/APPENDIX_REPRODUCIBILITY.md` | 附錄 C：版本清單、環境、重跑步驟、不可重現因素、盲測集保管方式（裁定 11） |
| `report/POST_FREEZE_IMPROVEMENTS.md` | 凍結後改進設計書（給期末裁定是否實作）：依證據排序的問題清單、設計方案、驗證計畫、風險與不做的事 |
| `report/AUDIT_RESPONSE.md` | 對 Claude B 兩輪事實稽核（`REPORT_AUDIT.md`／`REPORT_AUDIT_RECHECK.md`／`REPORT_AUDIT_BLIND.md`）的逐條回應紀錄 |
| `report/SUBMISSION_CHECKLIST.md` | 繳交清單（本檔的姊妹文件，聚焦「要交什麼、不能交什麼」） |
| `report/SLIDES_OUTLINE.md`、`report/SPEAKER_NOTES.md` | 簡報大綱（11 頁）與逐頁口語講稿 |
| `report/figures/` | 4 張圖（隱藏集 v3 趨勢、M5 判定分布、M8 延遲分布、Judge 配對差）＋ README |
| `FREEZE_CHECKLIST.md` | 凍結前的已知限制與設定值清單（來自 `a3/advice-verify`） |

## 如何閱讀 HTML 預覽（給不想讀原始 Markdown 的讀者）

`a3/runner` 分支的 `ai_progress/ASSIGNMENT3/report_build/` 提供一個單檔 HTML 預覽產生器（`build_html.py`，見其 README）：讀取指定 commit 的 `REPORT_DRAFT.md`／`APPENDIX_REPRODUCIBILITY.md`／`figures/`，產出不含外部字型、JavaScript 或 Mermaid 服務的 `REPORT_PREVIEW.html`，可直接雙擊開啟離線閱讀，或用瀏覽器「列印→另存為 PDF」。**既有快照固定指向 `a3/report-results` 的 `e3afbe9`，早於盲測集 M1–M3 最終結果（包 26）與措辭修正（包 27）**；若需要反映目前分支頭的最終內容，需以該工具的 `--source-ref` 參數重新執行一次（指令見 `report_build/README.md`）。

## 各分支用途

| 分支 | 用途 |
|---|---|
| `a3/advice-verify` | 被評估的系統本體：`app/` 的建議驗證與修正管線；凍結於 `2be6c159000f4b1b88042791d6797b4d43f3789d`（裁定 1），凍結後不再修改 |
| `a3/runner` | 實驗工具與正式資料：執行器、評分各層、`PREREGISTRATION.md`／`PREREG_AMENDMENT_1.md`（預先登記與裁定 1–14）、回歸集與盲測集的正式輸出、判定包、診斷、圖表、`report_build/` HTML 預覽產生器 |
| `a3/report-results`（本分支） | 報告總稿與附錄，只新增 `ai_progress/ASSIGNMENT3/report/` 底下的文件，未修改 `app/`／`tests/` |
| `a3/adjudication` | 回歸集盲化判定者 A（Claude A）的判定檔 |
| `a3/adjudication-b` | 回歸集盲化判定者 B（Claude B）的判定檔 |
| `a3/review-codex`、`a3/review-b`、`a3/review-b-report` | 獨立審查紀錄（Codex review r1；Claude B review r2／r3；Claude B 對報告本身的三輪事實稽核） |

## 重要 commit（完整清單見 `report/APPENDIX_REPRODUCIBILITY.md` §C.1）

| Commit | 角色 |
|---|---|
| `822b9f96ca0681ec95a2300adc7337f6061f657f` | Before 基準（作業二已繳交版本，`main`） |
| `2be6c159000f4b1b88042791d6797b4d43f3789d` | After 凍結程式（tag `a3-freeze-2be6c15`） |
| `36b63c9` | 回歸集解盲合併後的正式 metrics |
| `02bdddf` | 回歸集 M1 三案例事後診斷（`DIAGNOSIS_M1.md`） |
| `661ecce` | 回歸集第二判定者（B）結果與一致性 |
| `a6ff2f5` | 盲測集事前雜湊承諾清單 |
| `24763fa` | 盲測集 M5–M8 不需判定的彙總指標 |
| `07b693a` | 盲測集 M4 兩位 AI 並列結果與一致性 |
| `e732e84` | 盲測集 M1–M3 兩判定者分析與一致性 |
| `f598a42` | 本報告總稿目前分支頭（`a3/report-results`） |

## 隔離與標準限制（適用於本索引引用的所有文件）

本專案全程遵守：程式凍結後不再修改 `app/`／`tests/`；盲測集題目內容、判定對照表、M4 盲評對照表全程只留在授權保管者手中，不進 git 追蹤；報告撰寫者（Claude A）不接觸任何盲測原始資料；所有結論只引用已 commit 的彙總檔，不重算、不外推。完整規則見 `report/REPORT_DRAFT.md` §3、§6 與 `report/SUBMISSION_CHECKLIST.md` 第 5 節「哪些檔不能交」。

## 回歸集判定對照表（公開，與盲測集不同）

`ai_progress/ASSIGNMENT3/formal/regression_adjudication_key/key.csv`（代號 → arm／run／題號／是否為控制題／`reasonable_options` 數量）**解盲後公開以利重現**，與盲測集的判定對照表（全程只留在保管者私人目錄、不進 git）性質不同：回歸集只做回歸保護、不是改善的正式證據（§3.3.2），其判定過程已完全結束且雙方判定者（Claude A、Claude B）的結果已並列呈現於報告，公開對照表不會影響任何已下的結論，只是方便讀者核對代號與題號、重現一致性計算。盲測集的對照表（`key.csv`／`KEY_COMMITMENT.txt` 的 key、各判定者 filled CSV 原檔）則不在此列，繼續依裁定 11、12 的隔離規則保管在 repo 外。
