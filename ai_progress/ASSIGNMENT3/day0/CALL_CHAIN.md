# 呼叫鏈核對（唯讀，以 `git show 822b9f9:<檔案>` 為準）

所有行號皆針對 822b9f9 這個 commit 的檔案內容核對（`git show 822b9f9:app/chat.py`、`git show 822b9f9:app/analyzer.py`），與目前 `a3/advice-verify` 工作樹內容一致（該分支自 822b9f9 切出，尚未修改任何既有檔案）。

## 1. 完整順序：POST → chat_turn → analyze（LangGraph）→ 通用焦點分支 → M7 → 回覆組裝 → 寫入 analyses

1. **路由**：`app/api.py:183-186`
   ```python
   @app.post('/api/projects/{project}/chat')
   def chat_route(project:str,inp:ChatInput,s=Depends(session)):
       c,actor=s
       return chat_turn(c,actor,project,inp.message,inp.session_id,inp.focus,inp.use_local_llm)
   ```
2. **`chat_turn()` 入口**：`app/chat.py:1582`
3. **呼叫 `analyze()`**：`app/chat.py:1638-1639`
   ```python
   result = analyze(conn, actor, project, message, focus=focus, session_id=session_id,
                     user_supplied=merged_supplied, suppress_synthesis=suppress_synthesis)
   ```
4. **`analyze()` 定義**：`app/analyzer.py:293`
5. **LangGraph 節點定義與順序**（`app/analyzer.py:441-452`）：
   ```python
   graph.add_node('get_context',context_step)       # 441-443
   graph.add_node('check_constraints',rule_step)     # 444
   graph.add_node('trace_impact',impact_step)        # 445
   graph.add_node('synthesis',synthesis_step)        # 446
   graph.add_edge(START,'get_context')               # 447
   graph.add_edge('get_context','check_constraints') # 448
   graph.add_edge('check_constraints','trace_impact')# 449
   graph.add_edge('trace_impact','synthesis')        # 450
   graph.add_edge('synthesis',END)                   # 451
   final = graph.compile().invoke(initial)           # 452
   ```
   節點函式本體：`context_step` `app/analyzer.py:317-319`、`rule_step` `app/analyzer.py:320-324`、`impact_step` `app/analyzer.py:325-328`、`synthesis_step` `app/analyzer.py:329-437`。
   `langgraph` 未安裝時的降級路徑（`ImportError`）：`app/analyzer.py:454-457`，依序直接呼叫 `context_step → rule_step → impact_step → synthesis_step`，順序與 LangGraph 版本相同。
6. **`analyze()` 寫回 `analyses` 資料表**：`app/analyzer.py:472-481`（`INSERT INTO analyses` 在 `analyzer.py:477-478`；此時 `result_json` 還沒有 `reply`/`reply_source`，由後續 `chat_turn()` 再 `UPDATE` 一次，見第 11 點）。
7. **回到 `chat_turn()`，`check` 為空時走通用焦點分支**：`app/chat.py:1654-1655`
   ```python
   if use_local_llm and not check and not suppress_synthesis:
       generic_free_form_text, reasoning_diag, generic_schedule = _generic_free_form_reply(conn, project, result, message, session_id, actor)
   ```
8. **`_generic_free_form_reply()` 定義**：`app/chat.py:1488-1579`（內部呼叫 `call_ollama()` 於 `app/chat.py:1552`，解析排程區塊 `reasoning.parse_schedule_block()` 於 `app/chat.py:1555`）。
9. **M7（`_reply_is_trustworthy`）在通用焦點分支的呼叫點**：`app/chat.py:1709-1720`
   ```python
   elif generic_free_form_text is not None:
       extra_trusted_schedule = {Decimal(str(generic_schedule['total']))} if generic_schedule else None
       soft_flags = []
       trustworthy, reason = _reply_is_trustworthy(generic_free_form_text, result, conn, project, session_id, message,
                                                     delta, extra_trusted_schedule=extra_trusted_schedule,
                                                     strict_numeric=False, soft_flags=soft_flags)
   ```
10. **`_reply_is_trustworthy()`（M7）定義**：`app/chat.py:914-1090`。
11. **回覆組裝（M7 之後）**：`app/chat.py:1721-1753`（詳見第 2 節逐步列出）。
12. **寫回 `analyses`（這次帶 `reply`/`reply_source`）**：`app/chat.py:1754-1757`
    ```python
    stored = {k: v for k, v in result.items() if k != 'analysis_id'}
    with transaction(conn):
        conn.execute('UPDATE analyses SET result_json=? WHERE id=?',
                     (dumps({**stored, 'reply': reply, 'reply_source': reply_source}), result['analysis_id']))
    ```
13. **回傳給 API 呼叫者**：`app/chat.py:1758-1762`。

## 2. M7 之後仍會修改回覆文字的步驟（依實際執行順序）

| 順序 | 位置 | 條件 | 動作 |
|---|---|---|---|
| ① | `app/chat.py:1723-1732` | `soft_flags` 非空（僅發生在通用焦點、`strict_numeric=False` 時，M7 把本應拒絕的「衍生數字/未錨定數字」收進 `soft_flags` 而非直接拒絕） | 在 `llm_text` 尾端附加一段「以上部分數字為系統分析時推算或引用之內容...」的免責聲明，並把 `reply_diag['status']` 改成 `success_with_unverified_numbers` |
| ② | `app/chat.py:1741` | 一律執行 | `reply = llm_text or deterministic_text`（決定最終用 LLM 文字還是決定性模板） |
| ③ | `app/chat.py:1744-1745` | `llm_text` 存在且 `unclaimed`（使用者提出但未被採納的變更）非空 | `reply = _change_warning(unclaimed) + '\n\n' + llm_text`，把變更警告前綴接上去 |
| ④ | `app/chat.py:1746-1747` | `signal_notice` 非空（`_signal_change_notice()` 於 `app/chat.py:1690` 算出；非工程焦點且對話中偵測到想修改 `project_signals` 卻無法真的套用時產生） | `reply = signal_notice + '\n\n' + reply` |
| ⑤ | `app/chat.py:1748-1752` | `mismatch_warning` 非空（`_focus_mismatch_warning()` 於 `app/chat.py:1594` 算出；問題與選定焦點可能不符） | `reply = mismatch_warning + '\n\n' + reply`，**這一步明確標註「永遠顯示，不管 reply_source」**，是唯一一個連 `deterministic_template` 路徑都會套用的前綴 |

另外要注意：**排程矛盾橫幅（`⚠️ 系統確定性重算排程發現矛盾...`）不是 M7 之後加的**，而是在 `_generic_free_form_reply()` 內部、M7 被呼叫**之前**就已經 prepend 進 `text` 了（`app/chat.py:1572-1578`）。也就是說，若 `_generic_free_form_reply()` 偵測到排程矛盾，`generic_free_form_text` 一進入 M7 檢查時就已經帶有這段橫幅文字；M7 之後①-⑤的加工是疊加在「可能已含排程矛盾橫幅」的文字上，不是互斥關係。

## 3. 建議的插入點（2026-11-17 修正：對齊已核准設計）

**已核准設計（11/17 定案）**：新流程位於 `_generic_free_form_reply()` 回傳之後、M7（`_reply_is_trustworthy()`）呼叫之前；修正循環產生的最終文字只經過**一次** M7，M7 仍是最後安全關卡；M7 拒絕時沿用既有退回路徑（`deterministic_text`），不得在 M7 拒絕之後另開修正分支。

**插入點行號範圍：`app/chat.py:1656-1717`**（`_generic_free_form_reply()` 在 1655 行回傳 `generic_free_form_text`／`generic_schedule` 之後，到 1718-1720 行 `_reply_is_trustworthy()` 呼叫之前的區間，都是合法插入窗口）。

**精確建議位置：`app/chat.py:1710` 之後、`1718` 之前**，也就是 `elif generic_free_form_text is not None:`（1709 行）區塊內、`extra_trusted_schedule` 算出（1710 行）之後、`soft_flags = []`（1717 行）與 M7 呼叫（1718-1720 行）之前這一小段：
```python
elif generic_free_form_text is not None:
    extra_trusted_schedule = {Decimal(str(generic_schedule['total']))} if generic_schedule else None
    # <-- 新流程插入點：讀取/修正 generic_free_form_text，產出 verified_text（修正後或原樣）
    #     與 extra_trusted_quantities（見下方第 3 點），再把 verified_text 取代 generic_free_form_text
    #     送進同一次 _reply_is_trustworthy() 呼叫，不新增第二次 M7 呼叫
    soft_flags = []
    trustworthy, reason = _reply_is_trustworthy(generic_free_form_text, result, conn, project, session_id, message,
                                                  delta, extra_trusted_schedule=extra_trusted_schedule,
                                                  strict_numeric=False, soft_flags=soft_flags)
```
選在這裡（而不是更早的 1656 行）是因為 `extra_trusted_schedule` 已經在 1710 行算好，新流程若也要產生「額外可信數字集合」，可以緊接在同一個區塊內組裝，一起準備好再送進 1718 行唯一一次的 M7 呼叫。

**風險與對策**（三點）：

**(a) 驗證器處理的是尚未經 M7 的文字 → 驗證器只信任 ledger／binding 可追溯的數量，不信任模型自稱的數字。**
新流程讀到的 `generic_free_form_text` 此時還沒通過 M7，裡面可能含有捏造或未錨定的數字。因此新流程本身的驗證邏輯不可以把文字裡聲稱的任何數值當作真值使用——只能用 `app.ledger`／`app.binding`（唯讀、可追溯回文件或使用者訊息的工具）重新查證每一個數量；查不到依據的數量，驗證器必須視為「未驗證」，不能代入計算或當作既有事實採信。這保證了即使驗證/修正發生在 M7 之前，新流程自己也不會把尚未過濾的模型文字當成可信輸入，與 M7 的把關邏輯（只信任確定性工具或可逐字追溯的原文）保持一致。

**(b) 修正後文字必須經過 M7 → 設計上只在最終文字呼叫一次 M7。**
新流程若對 `generic_free_form_text` 做了「有限修正」（例如依工具回饋改寫某段聲稱），**不得**另外再呼叫一次 `_reply_is_trustworthy()` 驗證修正後文字；而是把修正後的文字（或原文，若無需修正）當作最終版本，取代 1718 行呼叫中原本的 `generic_free_form_text` 引數，讓 1718-1720 行這**唯一一次** M7 呼叫檢查的就是新流程產出的最終文字。這樣可以避免「修正後文字繞過安全網」的風險，同時維持 M7 呼叫點只有一處、不新增第二個驗證分支的既有架構。

**(c) 已確認違反時的降級版文字也必須通過 M7。**
若新流程判定原文的某個方案聲稱不可行（違反硬性限制或工具回饋矛盾），因而產生一個「降級版」文字（例如移除或改寫該聲稱），這個降級版文字**同樣**只是取代 1718 行 M7 呼叫的輸入，不能因為「已經被新流程標記為有問題並處理過」就跳過 M7——降級版文字仍可能含有其他未被新流程檢查到的虛構數字，M7 必須照常對它做完整檢查。M7 判定不通過時，沿用既有退回路徑：`trustworthy=False` → `llm_text=None` → `reply = deterministic_text`（`app/chat.py:1741`），新流程不得在此之後另開修正分支或重試。

**新流程的已驗證數值如何比照 `extra_trusted_schedule` 模式加入 M7 信任集合**：
`extra_trusted_schedule`（`app/chat.py:1710`）是 `_generic_free_form_reply()` 回傳的 `generic_schedule`（來自 `reasoning.parse_schedule_block()`，`app/chat.py:1555`，對【排程計算】區塊的**確定性重算**，非模型自稱數字）包成的一個 Decimal set，傳入 `_reply_is_trustworthy(..., extra_trusted_schedule=extra_trusted_schedule, ...)`（`app/chat.py:1719`），讓 M7 內部 1064 行 `trusted_sc = _trusted_schedule_cost_values(result) | (extra_trusted_schedule or set())` 多信任這組數字。新流程應比照同一模式：在 1718 行 M7 呼叫**之前**（即上方「精確建議位置」處），用 `app.ledger`／`app.binding` 查證過的數量組成一個新的 set（例如 `extra_trusted_quantities`），再比照 `extra_trusted_schedule` 的方式傳入 `_reply_is_trustworthy()` 一個新的可選參數，並在函式內部（914 行起）比照 1064 行的寫法，把這個集合併入對應維度（V/A/W 用 1021 行附近的 `trusted[dimension]`、工期/金額用 1064 行附近的 `trusted_sc`）一併信任——**規則本身不放寬，只是多一個「已被確定性工具驗證過」的可信值來源**，與 `extra_trusted_schedule` 的角色完全對等。

**既有「排程矛盾」橫幅與新流程可能重複的地方**：
`_generic_free_form_reply()` 已經會在發現「排程重算總工期 > 期限，但文字仍宣稱可如期達成」時，自動 prepend 一段 `⚠️ 系統確定性重算排程發現矛盾...` 的橫幅（`app/chat.py:1572-1578`）。如果作業三的新流程也要做「排程/數量類主張的工具回饋驗證」，兩者職責有重疊風險：
- 排程矛盾橫幅只處理**排程總工期 vs 期限**這一種矛盾，且只在模型自己輸出符合【排程計算】固定格式時才會觸發（`parse_schedule_block()` 的前提）。
- 新流程若涵蓋更廣的「方案可行性聲稱 vs 工具驗證結果」，應避免對同一個排程矛盾重複產生第二段警告——建議新流程讀取 `generic_schedule`（已經算好的確定性排程結果）作為既有證據來源之一，而不是重新發明排程驗證邏輯。

## 4. 「功能關閉時輸出與 Before 逐字相同」的測試方式

依專案既有測試慣例（見 `tests/test_analyze_llm_trustworthiness.py:48,69,83,96,111,137`、`tests/test_llm_approval_linkage.py:56,70,87,102,119,135` 等，皆用 `monkeypatch.setattr(chat, 'call_ollama', fake_func)` 或 `monkeypatch.setattr(llm_client, 'call_ollama', fake_func)` 固定模型輸出），建議：

1. **固定輸入**：用同一組 `conn`/`project`/`message`/`session_id`/`focus` 呼叫 `chat_turn()`，兩次呼叫之間只切換「功能開關」（例如一個 `use_advice_verify=True/False` 參數，或環境變數），其餘引數完全相同。
2. **mock 模型**：用 `monkeypatch.setattr(chat, 'call_ollama', lambda prompt, **kw: (FIXED_TEXT, {'status': 'success'}))` 把 `_generic_free_form_reply()` 內部的 `call_ollama()` 呼叫（`app/chat.py:1552`）鎖定為固定字串，排除模型本身的不確定性（溫度、thinking token 等）干擾比對。
3. **比對方式**：功能關閉時跑一次，記錄 `chat_turn()` 回傳的 `reply`/`reply_source`/`llm_diagnostic`；功能打開但本次對話不觸發新流程的任何分支條件時（例如新流程只在偵測到特定方案聲稱時才啟動）再跑一次，`assert` 兩次 `reply` 逐字相同（`==`），而不是只比對摘要或長度。
4. **邊界情境**也要各跑一次 mock：M7 通過、M7 拒絕（retrying `deterministic_template`）、`soft_flags` 觸發（免責聲明附加）、排程矛盾橫幅觸發——確認這四種既有行為在新功能關閉時完全不受影響，新程式碼路徑完全不會被進入（可用 `monkeypatch` 在新函式上打一個會 `raise AssertionError` 的 spy，確認關閉狀態下該函式從未被呼叫）。

## 5. 既有測試中涵蓋 M7 與通用焦點路徑的檔案（回歸時重點關注）

| 檔案 | test_ 函式數 | 涵蓋重點 |
|---|---|---|
| `tests/test_reasoning_integration.py` | 27 | `reasoning.build_free_form_prompt()`／`parse_schedule_block()`／`critical_path()` 等 `_generic_free_form_reply()` 依賴的底層工具 |
| `tests/test_m7_grounded_numbers.py` | 16 | M7 對「數值是否有確定性來源」的核心判斷（`_trusted_numbers_by_dimension`、`_grounded_in_context` 等） |
| `tests/test_m12_generic_decision.py` | 15 | 通用焦點（`check` 為空）整條決策支援路徑，含 `_generic_decision_support()` |
| `tests/test_m7_grounding_boundaries.py` | 4 | `_grounded_in_context`／`_boundary_aware_contains` 的邊界情況 |
| `tests/test_analyze_llm_trustworthiness.py` | 7 | `analyze()`＋LLM 整合情境下的 M7 行為（含多個 `monkeypatch call_ollama` 案例） |
| `tests/test_llm_approval_linkage.py` | 6 | `_APPROVAL_CLAIM_RE`／`_approved_action_for_this_conversation()`（M7 的核准聲稱檢查） |
| `tests/test_llm_reply_trustworthiness.py` | 6 | `_reply_is_trustworthy()` 本身的直接單元測試 |
| `tests/test_llm_value_grounding.py` | — | 數值 grounding（`call_ollama` mock 模式示範） |

新流程若插入在 `app/chat.py:1721` 附近（M7 通過之後），上述測試檔案目前全部只覆蓋到「M7 本身」與「M7 之前的生成」，**沒有任何既有測試覆蓋 M7 通過之後、回覆組裝之前（1721-1753 行）這一段**——這正是新流程要插入的區段，回歸時必須新增測試，不能依賴現有測試自動涵蓋。

## 6. openssl PBKDF2 支援

`openssl version` → `LibreSSL 3.3.6`；`openssl enc -help` 的輸出包含 `-pbkdf2`／`-iter iterations Specify iteration count and force use of PBKDF2` 等字樣。
**結論：支援 PBKDF2。**（未執行任何加密操作，僅確認旗標存在。）
