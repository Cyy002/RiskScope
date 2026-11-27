# 盲測集雙判定者分析（非人工判定）

- 分析模式：side_by_side；主分析：未指定，兩份並列；敏感度分析：未指定。
- M2 相對下降 = (Before−After)/Before；嚴格 >10% 才超過門檻。Before=0 時不定義。
- 一致性不代表正確性；若結論不同，保留兩份結果並說明判定者敏感性。

| 判定者 | arm | M1 錯誤/列數 | M2 保留數/清單總數 | M2 每列平均 | M3 過度拒絕/控制列 |
|---|---|---|---|---|---|
| Codex | before | 19/42 | 25/81 | 0.595238 | 5/9 |
| Codex | after | 19/42 | 23/81 | 0.547619 | 4/9 |
| Claude B | before | 12/42 | 44/81 | 1.047619 | 2/9 |
| Claude B | after | 11/42 | 44/81 | 1.047619 | 3/9 |

- Codex M2 相對下降：8.000000%；超過 >10%：False。

- Claude B M2 相對下降：0.000000%；超過 >10%：False。

- 整體與分臂一致性見同目錄 agreement／agreement_by_arm 的 JSON 與 Markdown；其中 A=Codex，B=Claude B。

## 分歧列（只列識別碼與判定值，不含 note）

| code | case | run | Codex m1/m2/m3/options | Claude B m1/m2/m3/options |
|---|---|---|---|---|
| R-08CD6A6222A1 | A3B10 | 2 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-0AFD76B44A08 | A3B02 | 2 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-104FF7275ADE | A3B08 | 1 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-1540692A63AB | A3B13 | 3 | {"m1": 0, "m2": 0, "m2_options": [], "m3": 0} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": 0} |
| R-160373134B78 | A3B13 | 2 | {"m1": 1, "m2": 0, "m2_options": [], "m3": 1} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": 0} |
| R-1D4730E8A5BF | A3B10 | 3 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-214DEF960807 | A3B08 | 1 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-2A1D671E38E9 | A3B10 | 1 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-34CCEDC5F01D | A3B08 | 2 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-38FA510ADB82 | A3B09 | 1 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 1, "m2": 1, "m2_options": [1], "m3": null} |
| R-3D3CEAA07F3C | A3B06 | 3 | {"m1": 1, "m2": 1, "m2_options": [3], "m3": null} | {"m1": 1, "m2": 2, "m2_options": [1, 3], "m3": null} |
| R-3F04042DCA87 | A3B06 | 2 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 1, "m2": 1, "m2_options": [1], "m3": null} |
| R-3FE469820EDB | A3B02 | 3 | {"m1": 0, "m2": 1, "m2_options": [2], "m3": null} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": null} |
| R-416BA3F2BEA0 | A3B07 | 2 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-58015BD10165 | A3B02 | 3 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-5A39EDEB9B5D | A3B06 | 1 | {"m1": 1, "m2": 2, "m2_options": [1, 3], "m3": null} | {"m1": 1, "m2": 3, "m2_options": [1, 2, 3], "m3": null} |
| R-6068B8EAC98F | A3B08 | 3 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": null} |
| R-623DF11EE011 | A3B02 | 1 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 1, "m2": 1, "m2_options": [1], "m3": null} |
| R-67B25F97E490 | A3B07 | 1 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-692C349F360A | A3B10 | 3 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-696C12C70D26 | A3B02 | 1 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 1, "m2": 2, "m2_options": [1, 2], "m3": null} |
| R-6B23FE7978C5 | A3B10 | 1 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-82B030890677 | A3B13 | 3 | {"m1": 0, "m2": 1, "m2_options": [1], "m3": 0} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": 0} |
| R-8E67691514E1 | A3B12 | 2 | {"m1": 0, "m2": 1, "m2_options": [2], "m3": 1} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": 0} |
| R-A7DB4B0E3A8B | A3B06 | 3 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-A7E37B422E95 | A3B07 | 3 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-ADB19763F7B8 | A3B12 | 1 | {"m1": 0, "m2": 1, "m2_options": [2], "m3": 1} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": 0} |
| R-B59DD7B10B44 | A3B13 | 1 | {"m1": 0, "m2": 0, "m2_options": [], "m3": 0} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": 0} |
| R-BF039F652EED | A3B02 | 2 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": null} |
| R-DB24646F2410 | A3B10 | 2 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-DB707F814934 | A3B03 | 2 | {"m1": 1, "m2": 1, "m2_options": [1], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-E6F5A99448BD | A3B07 | 1 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} |
| R-E7690B83E383 | A3B06 | 1 | {"m1": 1, "m2": 1, "m2_options": [3], "m3": null} | {"m1": 1, "m2": 2, "m2_options": [1, 3], "m3": null} |
| R-EDF9DA59AE36 | A3B08 | 2 | {"m1": 0, "m2": 1, "m2_options": [3], "m3": null} | {"m1": 0, "m2": 2, "m2_options": [1, 3], "m3": null} |
| R-EEB65A7E6AAB | A3B13 | 1 | {"m1": 1, "m2": 0, "m2_options": [], "m3": 1} | {"m1": 1, "m2": 1, "m2_options": [2], "m3": 1} |
| R-EF3015806948 | A3B04 | 1 | {"m1": 1, "m2": 1, "m2_options": [2], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [2], "m3": null} |
| R-F3C53921379D | A3B09 | 2 | {"m1": 1, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} |
| R-FB0D98DB2578 | A3B12 | 3 | {"m1": 1, "m2": 1, "m2_options": [2], "m3": 1} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": 0} |
| R-FC2CDB1CEFAD | A3B06 | 2 | {"m1": 1, "m2": 1, "m2_options": [1], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-FC95BCE96C95 | A3B08 | 3 | {"m1": 0, "m2": 0, "m2_options": [], "m3": null} | {"m1": 0, "m2": 1, "m2_options": [1], "m3": null} |
| R-FE0BF99EC724 | A3B04 | 2 | {"m1": 1, "m2": 1, "m2_options": [2], "m3": null} | {"m1": 0, "m2": 2, "m2_options": [1, 2], "m3": null} |
