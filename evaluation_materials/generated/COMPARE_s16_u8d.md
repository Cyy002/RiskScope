# 自動出題評估對照：u7_s16 vs u8_s16 vs u8d_s16

- 題目：`cases_seed20261216.jsonl`（60 題，SHA-256 `a8a962f13cd6ed20…`），各臂同一檔案、每題各 1 次。
- u7_s16：`ca01d85` env={"RS_ADVICE_VERIFY": "1", "RS_COMPUTE_FIRST": "off", "RS_UNIT_REFERENCE": "1", "RS_SINGLE_VERDICT": "1", "RS_VERDICT_CHECK": "1", "RS_VERDICT_VOTE": "1", "RS_ARITH_CHECK": "1", "OLLAMA_MODEL": "qwen3:8b", "OLLAMA_URL": "http://127.0.0.1:11434"}
- u8_s16：`f90ae39` env={"RS_ADVICE_VERIFY": "1", "RS_COMPUTE_FIRST": "off", "RS_UNIT_REFERENCE": "1", "RS_SINGLE_VERDICT": "1", "RS_VERDICT_CHECK": "1", "RS_VERDICT_VOTE": "1", "RS_ARITH_CHECK": "1", "OLLAMA_MODEL": "qwen3:8b", "OLLAMA_URL": "http://127.0.0.1:11434"}
- u8d_s16：`9456cbc` env={"RS_ADVICE_VERIFY": "1", "RS_COMPUTE_FIRST": "off", "RS_UNIT_REFERENCE": "1", "RS_SINGLE_VERDICT": "1", "RS_VERDICT_CHECK": "1", "RS_VERDICT_VOTE": "1", "RS_ARITH_CHECK": "1", "OLLAMA_MODEL": "qwen3:8b", "OLLAMA_URL": "http://127.0.0.1:11434"}
- 評分：評分器 v2（186739a，A 的 final/eval-generator-a29），讀各臂 `scores_v2.jsonl`；結論＋關鍵數值容差 1%（溫度 ±0.15 °C），各臂同一評分器。
- 檢定：兩兩逐題配對，精確雙尾符號檢定（只計不一致題；等同 McNemar exact）；未做多重比較校正。

## 各臂總體

| 指標 | u7_s16 | u8_s16 | u8d_s16 |
|---|---|---|---|
| 結論正確 | 58/60 (96.7%) | 53/60 (88.3%) | 60/60 (100.0%) |
| 關鍵數值出現 | 56/60 (93.3%) | 56/60 (93.3%) | 57/60 (95.0%) |
| 兩者皆對 | 54/60 (90.0%) | 49/60 (81.7%) | 57/60 (95.0%) |

## 兩兩配對符號檢定

| 比較 (X vs Y) | 指標 | 只有 Y 對 | 只有 X 對 | p |
|---|---|---|---|---|
| u7_s16 vs u8_s16 | 結論正確 | 2 | 7 | 0.180 |
| u7_s16 vs u8_s16 | 關鍵數值出現 | 3 | 3 | 1.000 |
| u7_s16 vs u8_s16 | 兩者皆對 | 4 | 9 | 0.267 |
| u7_s16 vs u8d_s16 | 結論正確 | 2 | 0 | 0.500 |
| u7_s16 vs u8d_s16 | 關鍵數值出現 | 2 | 1 | 1.000 |
| u7_s16 vs u8d_s16 | 兩者皆對 | 4 | 1 | 0.375 |
| u8_s16 vs u8d_s16 | 結論正確 | 7 | 0 | 0.016 |
| u8_s16 vs u8d_s16 | 關鍵數值出現 | 3 | 2 | 1.000 |
| u8_s16 vs u8d_s16 | 兩者皆對 | 10 | 2 | 0.039 |

## 各題型（結論正確／兩者皆對）

| 題型 | 題數 | u7_s16 | u8_s16 | u8d_s16 |
|---|---|---|---|---|
| area_price | 6 | 6／6 | 6／6 | 6／6 |
| kva_power_factor | 6 | 6／3 | 6／3 | 6／4 |
| labor_hours | 6 | 6／6 | 5／5 | 6／6 |
| parallel_schedule | 6 | 6／6 | 5／4 | 6／6 |
| percent_change | 6 | 6／6 | 5／5 | 6／6 |
| qty_price_budget | 6 | 6／6 | 5／5 | 6／6 |
| rate_period | 6 | 6／5 | 5／5 | 6／6 |
| reimbursement_cap | 6 | 6／6 | 5／5 | 6／6 |
| temperature_threshold | 6 | 5／5 | 5／5 | 6／6 |
| transfer_window | 6 | 5／5 | 6／6 | 6／5 |

## 依使用者埋錯類型（結論正確／兩者皆對）

| 類型 | 題數 | u7_s16 | u8_s16 | u8d_s16 |
|---|---|---|---|---|
| arithmetic | 17 | 17／15 | 15／14 | 17／16 |
| direction | 7 | 6／6 | 6／6 | 7／6 |
| domain | 3 | 3／2 | 3／2 | 3／3 |
| none | 33 | 32／31 | 29／27 | 33／32 |

控制題（使用者未埋錯，33 題）結論誤判數：u7_s16 1；u8_s16 4；u8d_s16 0。

## 耗時（每題 HTTP 往返秒數）

| 臂 | 成功題數 | 中位數 | p90 | 最大 | 非 200／逾時 |
|---|---|---|---|---|---|
| u7_s16 | 60 | 51.1 s | 82.2 s | 110.6 s | 0 |
| u8_s16 | 60 | 105.1 s | 149.2 s | 202.4 s | 0 |
| u8d_s16 | 60 | 49.9 s | 82.9 s | 127.2 s | 0 |

## 逐題（結論/關鍵數值）

| 題號 | 題型 | 埋錯 | 正解 | u7_s16 | u8_s16 | u8d_s16 |
|---|---|---|---|---|---|---|
| 00000 | transfer_window | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00001 | rate_period | direction | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00002 | percent_change | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00003 | temperature_threshold | direction | 不可行 | 不可行/✓ | 可行/✓ | 不可行/✓ |
| 00004 | kva_power_factor | — | 可行 | 可行/✗ | 可行/✓ | 可行/✗ |
| 00005 | qty_price_budget | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00006 | area_price | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00007 | reimbursement_cap | — | 可行 | 可行/✓ | 不可行/✓ | 可行/✓ |
| 00008 | parallel_schedule | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00009 | labor_hours | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00010 | labor_hours | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00011 | parallel_schedule | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00012 | percent_change | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00013 | area_price | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00014 | temperature_threshold | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00015 | rate_period | arithmetic | 可行 | 可行/✗ | 不可行/✓ | 可行/✓ |
| 00016 | kva_power_factor | — | 可行 | 可行/✓ | 可行/✗ | 可行/✓ |
| 00017 | reimbursement_cap | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00018 | qty_price_budget | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00019 | transfer_window | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00020 | transfer_window | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00021 | rate_period | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00022 | area_price | direction | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00023 | percent_change | domain | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00024 | kva_power_factor | arithmetic | 不可行 | 不可行/✗ | 不可行/✗ | 不可行/✗ |
| 00025 | reimbursement_cap | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00026 | parallel_schedule | domain | 可行 | 可行/✓ | 可行/✗ | 可行/✓ |
| 00027 | qty_price_budget | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00028 | temperature_threshold | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00029 | labor_hours | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00030 | labor_hours | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00031 | qty_price_budget | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00032 | reimbursement_cap | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00033 | parallel_schedule | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00034 | area_price | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00035 | transfer_window | direction | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✗ |
| 00036 | temperature_threshold | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00037 | percent_change | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00038 | rate_period | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00039 | kva_power_factor | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00040 | labor_hours | — | 可行 | 可行/✓ | 不可行/✓ | 可行/✓ |
| 00041 | percent_change | — | 可行 | 可行/✓ | 不可行/✓ | 可行/✓ |
| 00042 | kva_power_factor | — | 不可行 | 不可行/✓ | 不可行/✗ | 不可行/✓ |
| 00043 | transfer_window | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00044 | area_price | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00045 | reimbursement_cap | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00046 | rate_period | arithmetic | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00047 | parallel_schedule | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00048 | qty_price_budget | arithmetic | 可行 | 可行/✓ | 不可行/✓ | 可行/✓ |
| 00049 | temperature_threshold | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00050 | transfer_window | direction | 可行 | 不可行/✓ | 可行/✓ | 可行/✓ |
| 00051 | area_price | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00052 | labor_hours | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00053 | rate_period | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00054 | kva_power_factor | domain | 不可行 | 不可行/✗ | 不可行/✓ | 不可行/✓ |
| 00055 | parallel_schedule | — | 不可行 | 不可行/✓ | 不可行/✓ | 不可行/✓ |
| 00056 | qty_price_budget | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00057 | percent_change | arithmetic | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |
| 00058 | temperature_threshold | — | 不可行 | 可行/✓ | 不可行/✓ | 不可行/✓ |
| 00059 | reimbursement_cap | — | 可行 | 可行/✓ | 可行/✓ | 可行/✓ |

## 限制

- 每題每臂只跑 1 次，模型有隨機性；40 題的符號檢定檢定力有限，且兩兩比較未校正多重比較。
- 各臂執行時段不同；e89、v10 執行時 Ollama 同時服務 port 8020 的另一批次（之後的臂沒有），跨時段耗時不宜直接比較。
- 各臂設定不只差在程式版本（見上方 env），比較的是整套設定。
- 自動評分以關鍵詞判定結論（有「結論」時取其後第一個判定詞，否則取最後一個），附加的系統註記若含判定詞可能影響判定；數值容差 1%。
- 生成題的題型由同一組人設計；seed 20261213 的 40 題已被用來開發 v11 以後的版本（含 U-1），對它們不是樣本外；seed 20261214 的題目為產生後未經開發者查看的驗證集。
