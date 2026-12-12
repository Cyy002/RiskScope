# 對 D-3 文件與程式一致性稽核的逐條處理（期末包 F-A10）

- 來源：`deepseek-oc`（`openagents-gateway/deepseek-v4.1-flash`）於主 repo
  `runtime/D3_CODE_AUDIT.md` 的唯讀稽核，9 條問題，針對 `final/submission` 的
  `documents/PROJECT_PLAN_FINAL.md`／`documents/TECHNICAL_REPORT.md` 對程式行為的
  敘述與實際 `app/` 程式碼的一致性。
- 處理方式：延續本專案一貫作法，**9 條全部逐一重新對照原始碼（必要時實際執行）
  後才修正**，不直接採信審查報告。9 條全部核對屬實，**0 條被拒絕**。

| # | 嚴重度 | 問題 | 本包獨立核對 | 處理 |
|---|---|---|---|---|
| D3-1 | 中 | `PROJECT_PLAN_FINAL.md:60`（FR-12）「沒有任何程式碼把過去 analyses 讀回」為絕對句，與 `analyzer._open_session` 不符 | **屬實**——`grep` 確認 `app/analyzer.py:288` 的 `_open_session()` 確實用 `SELECT result_json FROM analyses WHERE session_id=? ORDER BY created_at DESC LIMIT 1` 讀回同 session 上一輪的 `unknowns`，並在 `:469-470` 寫入 `previously_unresolved`／`now_resolved` | 已修：FR-12 列改為「同一 session 內會讀回上一輪未解決項目，但這不是跨 session／跨專案的歷史決策檢索」，後者仍列未做 |
| D3-2 | 中 | `TECHNICAL_REPORT.md:112`（§7）同一絕對句 | **屬實**（同上核對） | 已修：改為先說明同 session 讀回的範圍與行號，再明確界定「跨 session／跨專案」才是真正缺漏的部分 |
| D3-3 | 中低 | `PROJECT_PLAN_FINAL.md:24`（§2）「強制呼叫三工具」只對 motor/power focus 成立，`custom` 只跑 `get_context` | **屬實**——核對 `app/analyzer.py:318-327`：`get_context` 無條件；`power_continuous` 限 `focus in ('motor_upgrade','power')`；`trace_impact` 限 `FOCUS_ROOTS.get(focus, [])`，且 `FOCUS_ROOTS`（`analyzer.py:15-21`）確認無 `custom` 鍵 | 已修：改為依 focus 分述三種呼叫情形，不再用「強制呼叫三工具」概括全稱 |
| D3-4 | 中低 | `TECHNICAL_REPORT.md:179`（§11.3）「V1–V5 判定三態」與程式「V5 僅註記、永不產出 VIOLATION」不符 | **屬實**——核對 `app/advice_verify.py` 模組 docstring：「Four deterministic verifiers (V1-V4) plus one self-declaration recorder (V5)」「V5 constraint self-relaxation -- annotation only, never a verdict trigger」 | 已修：改為「V1–V4 判定三態…V5 只做自我宣告的註記，不參與這三態判定」，並附引 docstring 原文 |
| D3-5 | 中低 | `TECHNICAL_REPORT.md:261`（§15）`python -m pytest -q` 卻稱「2 deselected」，缺 `-k "not opportunistic"` | **屬實，並已實際重跑驗證**——在 `final/submission` 上跑 `AGENT_DB_PATH=/tmp/… AGENT_CREDENTIALS_PATH=/tmp/… python -m pytest -q`（無 `-k`）得到 **610 passed**（無 deselected）；加上 `-k "not opportunistic"` 才是 608 passed, 2 deselected | 已修：指令改為 `python -m pytest -q -k "not opportunistic"`，並註明不加 `-k` 時為 610 passed，與 `INSTALL_AND_RUN.md` 對齊 |
| D3-6 | 低 | `PROJECT_PLAN_FINAL.md:56`（FR-08）把限深度／限路徑套在 `direct_links()` 上，實際只 `trace_impact()` 有 | **屬實**——核對 `app/impact.py`：`direct_links()`（8-23 行）的 `suppressed = {'stale':0,'unauthorized':0}`，無深度／路徑上限；`trace_impact()`（26 行起）才有 `max_depth`（受 `MAX_IMPACT_DEPTH` 限制）與 `MAX_IMPACT_PATHS` 截斷 | 已修：FR-08 列改為「`trace_impact()` 限深度限路徑；`direct_links()` 只取一跳直接邊，不套用上限」 |
| D3-7 | 低 | `PROJECT_PLAN_FINAL.md:58`（FR-10）「唯一與工期相關的程式是 advice_verify 的 V4」，實際計算在 `app/binding.py:critical_path()` | **屬實**——`grep` 確認 `app/binding.py:129 def critical_path(tasks)`；`advice_verify.py` 模組 docstring 本身也寫「V4 critical path -- app.binding.critical_path()」，即 V4 是驗證器入口，不是計算本身所在處 | 已修：FR-10 列改為「工期／關鍵路徑的實際計算在 `app/binding.py:critical_path()`，由 V4 驗證器呼叫」 |
| D3-8 | 低 | `TECHNICAL_REPORT.md:39`（§3）稱「三種抑制計數（unauthorized／stale／cycle）」，程式為四種（含 `depth_limit`） | **屬實**——核對 `app/impact.py:32`：`trace_impact()` 的 `suppressed = {'unauthorized':0,'stale':0,'cycle':0,'depth_limit':0}`，共四種；`direct_links()` 只有 `stale`／`unauthorized` 兩種 | 已修：分別列出 `trace_impact()` 四種、`direct_links()` 兩種抑制計數，不再合併成單一「三種」 |
| D3-9 | 低 | `TECHNICAL_REPORT.md:78`（§5 表）`ADVICE_MIN_CALL_SECONDS` 列「qwen3:8b 預設值」欄未填數值，誤填說明文字 | **屬實**——核對 `app/config.py:144`：`ADVICE_MIN_CALL_SECONDS = 60` | 已修：該欄填入「60 秒」，原說明文字移入括號附註，不再佔用數值欄 |

## 修改範圍小結

- 已修改檔案：`documents/PROJECT_PLAN_FINAL.md`（D3-1、D3-3、D3-6、D3-7、D3-2 對應的
  FR-12 列）、`documents/TECHNICAL_REPORT.md`（D3-2、D3-4、D3-5、D3-8、D3-9）。
- 未修改：`app/`、`tests/`、根目錄 `README.md`、`documents/SELF_EVALUATION.md`、
  `documents/INSTALL_AND_RUN.md`、`documents/TEST_CASES.md`（D-3 的稽核範圍本就只
  涵蓋 `PROJECT_PLAN_FINAL.md`／`TECHNICAL_REPORT.md`，其餘文件未被本輪稽核觸及，
  本包也未主動擴大範圍）。
- 修完後已重跑 `scripts/build_docs_pdf.sh`，`documents/pdf/PROJECT_PLAN_FINAL.pdf`
  與 `documents/pdf/TECHNICAL_REPORT.pdf` 已更新為反映以上 9 項修正的版本。
- 本包同時口頭印證了 D-3 報告自己的結論：「均為文件措辭／範圍與程式實作不符，未發現
  任何函式名稱、資料表、常數或路由是憑空捏造」——9 條全部是措辭精確度問題（絕對句
  過度概括、三態/四態數錯、表格欄位誤用），逐一核對後沒有發現任何一條指向真正捏造
  或不存在的程式事實。
