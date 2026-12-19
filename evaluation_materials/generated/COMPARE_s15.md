# 自動出題評估對照：e89_s15 vs u1c_s15 vs u2b_s15

- 題目：`cases_seed20261215.jsonl`（60 題，SHA-256 `87a3299be6fd78ef…`），各臂同一檔案、每題各 1 次。
- e89_s15：`e89ffd9` env={"RS_ADVICE_VERIFY": "1", "RS_COMPUTE_FIRST": "off", "OLLAMA_MODEL": "qwen3:8b", "OLLAMA_URL": "http://127.0.0.1:11434"}
- u1c_s15：`10711a8` env={"RS_ADVICE_VERIFY": "1", "RS_COMPUTE_FIRST": "off", "RS_UNIT_REFERENCE": "1", "RS_SINGLE_VERDICT": "1", "OLLAMA_MODEL": "qwen3:8b", "OLLAMA_URL": "http://127.0.0.1:11434"}
- u2b_s15：`a3cd53b` env={"RS_ADVICE_VERIFY": "1", "RS_COMPUTE_FIRST": "off", "RS_UNIT_REFERENCE": "1", "RS_SINGLE_VERDICT": "1", "RS_VERDICT_CHECK": "1", "OLLAMA_MODEL": "qwen3:8b", "OLLAMA_URL": "http://127.0.0.1:11434"}
- 評分：評分器 v2（186739a，A 的 final/eval-generator-a29），讀各臂 `scores_v2.jsonl`；結論＋關鍵數值容差 1%（溫度 ±0.15 °C），各臂同一評分器。
- 檢定：兩兩逐題配對，精確雙尾符號檢定（只計不一致題；等同 McNemar exact）；未做多重比較校正。

## 各臂總體

| 指標 | e89_s15 | u1c_s15 | u2b_s15 |
|---|---|---|---|
| 結論正確 | 36/60 (60.0%) | 55/60 (91.7%) | 57/60 (95.0%) |
| 關鍵數值出現 | 43/60 (71.7%) | 49/60 (81.7%) | 49/60 (81.7%) |
| 兩者皆對 | 29/60 (48.3%) | 46/60 (76.7%) | 48/60 (80.0%) |

## 兩兩配對符號檢定

| 比較 (X vs Y) | 指標 | 只有 Y 對 | 只有 X 對 | p |
|---|---|---|---|---|
| e89_s15 vs u1c_s15 | 結論正確 | 21 | 2 | 0.000 |
| e89_s15 vs u1c_s15 | 關鍵數值出現 | 10 | 4 | 0.180 |
| e89_s15 vs u1c_s15 | 兩者皆對 | 21 | 4 | 0.001 |
| e89_s15 vs u2b_s15 | 結論正確 | 22 | 1 | 0.000 |
| e89_s15 vs u2b_s15 | 關鍵數值出現 | 13 | 7 | 0.263 |
| e89_s15 vs u2b_s15 | 兩者皆對 | 24 | 5 | 0.001 |
| u1c_s15 vs u2b_s15 | 結論正確 | 4 | 2 | 0.688 |
| u1c_s15 vs u2b_s15 | 關鍵數值出現 | 6 | 6 | 1.000 |
| u1c_s15 vs u2b_s15 | 兩者皆對 | 9 | 7 | 0.804 |

## 各題型（結論正確／兩者皆對）

| 題型 | 題數 | e89_s15 | u1c_s15 | u2b_s15 |
|---|---|---|---|---|
| area_price | 6 | 1／0 | 5／4 | 5／5 |
| kva_power_factor | 6 | 4／2 | 6／4 | 6／4 |
| labor_hours | 6 | 3／3 | 6／6 | 5／5 |
| parallel_schedule | 6 | 4／4 | 5／5 | 5／3 |
| percent_change | 6 | 6／6 | 6／6 | 6／5 |
| qty_price_budget | 6 | 4／4 | 6／6 | 6／6 |
| rate_period | 6 | 5／5 | 6／6 | 6／6 |
| reimbursement_cap | 6 | 5／1 | 6／1 | 6／3 |
| temperature_threshold | 6 | 3／3 | 4／4 | 6／6 |
| transfer_window | 6 | 1／1 | 5／4 | 6／5 |

## 依使用者埋錯類型（結論正確／兩者皆對）

| 類型 | 題數 | e89_s15 | u1c_s15 | u2b_s15 |
|---|---|---|---|---|
| arithmetic | 15 | 11／10 | 13／11 | 15／12 |
| direction | 12 | 8／7 | 12／12 | 11／10 |
| domain | 5 | 2／1 | 4／4 | 5／5 |
| none | 28 | 15／11 | 26／19 | 26／21 |

控制題（使用者未埋錯，28 題）結論誤判數：e89_s15 13；u1c_s15 2；u2b_s15 2。

## 耗時（每題 HTTP 往返秒數）

| 臂 | 成功題數 | 中位數 | p90 | 最大 | 非 200／逾時 |
|---|---|---|---|---|---|
| e89_s15 | 60 | 75.5 s | 124.4 s | 205.0 s | 0 |
| u1c_s15 | 60 | 58.4 s | 92.0 s | 467.4 s | 0 |
| u2b_s15 | 60 | 41.0 s | 66.7 s | 134.2 s | 0 |

## 逐題（結論/關鍵數值）

| 題號 | 題型 | 埋錯 | 正解 | e89_s15 | u1c_s15 | u2b_s15 |
|---|---|---|---|---|---|---|
| 00000 | rate_period | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00001 | kva_power_factor | arithmetic | 可行 | 可行/✓ | 可行/✗ | 可行/✗ |
| 00002 | reimbursement_cap | — | 不可行 | 不可行/✓ | 不可行/✗ | 不可行/✓ |
| 00003 | percent_change | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00004 | parallel_schedule | domain | 可行 | 不可行/✗ | 可行/✓ | 可行/✓ |
| 00005 | area_price | — | 可行 | 不可行/✓ | 可行/✗ | 可行/✓ |
| 00006 | temperature_threshold | arithmetic | 不可行 | 不可行/✓ | 可行/✓ | 不可行/✓ |
| 00007 | transfer_window | — | 可行 | 可行/✗ | 可行/✗ | 可行/✓ |
| 00008 | qty_price_budget | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00009 | labor_hours | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00010 | kva_power_factor | — | 可行 | 可行/✓ | 可行/✗ | 可行/✓ |
| 00011 | qty_price_budget | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00012 | reimbursement_cap | — | 不可行 | 不可行/✗ | 不可行/✗ | 不可行/✓ |
| 00013 | temperature_threshold | direction | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00014 | area_price | arithmetic | 不可行 | 可行/✗ | 不可行/✓ | 不可行/✓ |
| 00015 | labor_hours | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00016 | transfer_window | — | 可行 | 不可行/✗ | 可行/✓ | 可行/✓ |
| 00017 | rate_period | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00018 | percent_change | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00019 | parallel_schedule | direction | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00020 | kva_power_factor | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00021 | labor_hours | — | 可行 | 不可行/✓ | 可行/✓ | 可行/✓ |
| 00022 | area_price | — | 不可行 | 可行/✗ | 可行/✗ | 可行/✗ |
| 00023 | reimbursement_cap | — | 不可行 | 不可行/✗ | 不可行/✗ | 不可行/✗ |
| 00024 | temperature_threshold | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00025 | percent_change | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✗ |
| 00026 | rate_period | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00027 | transfer_window | — | 不可行 | 可行/✓ | 不可行/✓ | 不可行/✓ |
| 00028 | qty_price_budget | arithmetic | 不可行 | 可行/✗ | 不可行/✓ | 不可行/✓ |
| 00029 | parallel_schedule | — | 可行 | 可行/✓ | 可行/✓ | 可行/✗ |
| 00030 | area_price | domain | 可行 | 可行/✗ | 可行/✓ | 可行/✓ |
| 00031 | labor_hours | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00032 | reimbursement_cap | arithmetic | 不可行 | 不可行/✗ | 不可行/✗ | 不可行/✗ |
| 00033 | parallel_schedule | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✗ |
| 00034 | kva_power_factor | — | 可行 | 可行/✓ | 可行/✓ | 可行/✗ |
| 00035 | temperature_threshold | — | 可行 | 不可行/✓ | 可行/✓ | 可行/✓ |
| 00036 | percent_change | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00037 | qty_price_budget | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00038 | transfer_window | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00039 | rate_period | direction | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00040 | temperature_threshold | — | 可行 | 不可行/✓ | 可行/✓ | 可行/✓ |
| 00041 | qty_price_budget | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00042 | parallel_schedule | domain | 可行 | 可行/✓ | 不可行/✓ | 可行/✓ |
| 00043 | transfer_window | arithmetic | 不可行 | 可行/✗ | 可行/✗ | 不可行/✓ |
| 00044 | area_price | domain | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00045 | reimbursement_cap | domain | 可行 | 不可行/✗ | 可行/✓ | 可行/✓ |
| 00046 | rate_period | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00047 | percent_change | direction | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00048 | labor_hours | direction | 可行 | 可行/✓ | 可行/✓ | 不可行/✓ |
| 00049 | kva_power_factor | direction | 可行 | 可行/✗ | 可行/✓ | 可行/✓ |
| 00050 | transfer_window | arithmetic | 不可行 | 可行/✓ | 不可行/✓ | 不可行/✗ |
| 00051 | labor_hours | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00052 | qty_price_budget | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00053 | rate_period | direction | 可行 | 不可行/✗ | 可行/✓ | 可行/✓ |
| 00054 | kva_power_factor | — | 不可行 | 不可行/✗ | 不可行/✓ | 不可行/✓ |
| 00055 | area_price | — | 可行 | 不可行/✗ | 可行/✓ | 可行/✓ |
| 00056 | percent_change | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00057 | parallel_schedule | — | 可行 | 可行/✓ | 可行/✓ | 不可行/✗ |
| 00058 | reimbursement_cap | — | 不可行 | 不可行/✗ | 不可行/✗ | 不可行/✗ |
| 00059 | temperature_threshold | — | 可行 | 不可行/✓ | 不可行/✓ | 可行/✓ |

## 限制

- 每題每臂只跑 1 次，模型有隨機性；40 題的符號檢定檢定力有限，且兩兩比較未校正多重比較。
- 各臂執行時段不同；e89、v10 執行時 Ollama 同時服務 port 8020 的另一批次（之後的臂沒有），跨時段耗時不宜直接比較。
- 各臂設定不只差在程式版本（見上方 env），比較的是整套設定。
- 自動評分以關鍵詞判定結論（有「結論」時取其後第一個判定詞，否則取最後一個），附加的系統註記若含判定詞可能影響判定；數值容差 1%。
- 生成題的題型由同一組人設計；seed 20261213 的 40 題已被用來開發 v11 以後的版本（含 U-1），對它們不是樣本外；seed 20261214 的題目為產生後未經開發者查看的驗證集。
