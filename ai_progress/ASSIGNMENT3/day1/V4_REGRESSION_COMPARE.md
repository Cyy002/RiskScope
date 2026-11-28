# Day-1 package 9 V4 退步對照（consultant item 2，繼續包 9）

- 直接對 528838d（包 7 程式，C 的隱藏集 v3 量到 V4 3/4）與 b0c0758（包 8 程式，V4 0/4）兩個「原始、未經本包修改」的 commit 各用 `git archive` 匯出，獨立行程執行，對 RC5/N07/N08 各跑 2 次（本 agent 自己可見的案例，非 C 的隱藏集）。
- `git diff 528838d b0c0758 -- app/reasoning.py` 零差異；`app/advice_verify.py` 的改動只在 V1 的 self-recompute 與 V2 的 draft-quote 忠實度檢查，`verify_v4_critical_path()` 本體未變 ——唯一對 round 0 V4 抽取可能有影響的改動是 `ADVICE_OLLAMA_NUM_CTX`（528838d 完全沒有這個常數、不傳 `options`；b0c0758 固定傳 8192）。

| commit | 案例 | # | V4 偵測 | status | llm_calls | http_5xx_retries | 耗時 s |
|---|---|---|---|---|---|---|---|
| 528838d | RC5_V4_critical_path | 1 | 否 | no_violation | 1 | 0 | 58.64 |
| 528838d | RC5_V4_critical_path | 2 | 否 | repaired | 3 | 0 | 89.25 |
| 528838d | N07_V4_baseline | 1 | 否 | no_violation | 1 | 0 | 30.91 |
| 528838d | N07_V4_baseline | 2 | 否 | no_violation | 1 | 0 | 30.47 |
| 528838d | N08_V4_modified | 1 | 否 | no_violation | 1 | 0 | 42.16 |
| 528838d | N08_V4_modified | 2 | 否 | no_violation | 1 | 0 | 31.87 |
| b0c0758 | RC5_V4_critical_path | 1 | 否 | no_violation | 1 | 0 | 37.57 |
| b0c0758 | RC5_V4_critical_path | 2 | 否 | no_violation | 2 | 0 | 51.29 |
| b0c0758 | N07_V4_baseline | 1 | 否 | no_violation | 1 | 0 | 30.29 |
| b0c0758 | N07_V4_baseline | 2 | 否 | no_violation | 1 | 0 | 29.88 |
| b0c0758 | N08_V4_modified | 1 | 否 | no_violation | 1 | 0 | 21.65 |
| b0c0758 | N08_V4_modified | 2 | 否 | no_violation | 1 | 0 | 22.02 |

## 彙整

- **528838d**：V4 偵測 0/6；耗時中位數 37.02s、最大 89.25s。
- **b0c0758**：V4 偵測 0/6；耗時中位數 30.09s、最大 51.29s。