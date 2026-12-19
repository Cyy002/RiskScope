# 評估材料（evaluation_materials/）

期末報告（`documents/FEEDBACK_RESPONSE.md` §2、§3.3）引用的評估都已完成。本目錄公開這些評估用到的題目、答案卷、評分要點與判分報告，讓結果可以重現與檢驗。

## 目錄

| 子目錄 | 內容 | 用途 |
|---|---|---|
| `a3_blind/` | 作業三盲測集 14 題（`cases/`，每題 JSON 內含 rubric）、逐檔雜湊 `MANIFEST.sha256`、出題說明 `AUTHOR_NOTES.md`、期末各版本判分（`A3BLIND_FINAL.md`＝U-6b、`A3BLIND_U8.md`、`A3BLIND_U8D.md`）、驗證說明 `VERIFY.md` | `VERIFY.md` 證明公開的題目與作業三預先承諾的雜湊（`ai_progress/ASSIGNMENT3/formal/blind/BLIND_SET_MANIFEST.json`）完全相同，實測 **MATCH** |
| `heldout/` | 期末保留題 HO01–HO12 的題目 `HELDOUT_SET.md`、答案卷 `HELDOUT_KEY.md`，以及判分（e89、U-7、U-8、U-8d） | 單位換算、算式等埋錯題 |
| `real_user/` | 真實使用者題 8 題與評分要點 `real_user_questions.md`，以及判分（D14、U-7、U-8d；U-8 的判分在 `REAL_COMPARE_U8D.md` 內） | 開放式真實提問 |
| `generated/` | 生成題對照表：`COMPARE_s15.md`（seed 20261215，評分器 v2；FEEDBACK §2「結論正確 36/60 → 57/60」的依據）、`COMPARE_s16_u8d.md`（seed 20261216，期末最終對照） | 題目可用 `python tools/gen_eval_cases.py --n 60 --seed <seed>` 重建 |

## 重要限制

- **公開後就不再是保留題。** 這些題目（含作業三盲測集與期末保留題）公開後已不能再當 hold-out。之後若再做評估，必須另建新題。
- **作業三盲測集在公開前就已不是嚴格的 hold-out。** 作業三結果已在 2026-11-27～28 揭露，期末改善是在揭露後才開發的（見 `a3_blind/A3BLIND_FINAL.md` 第 0 節）。
- **判分者的限制。** 期末各判分報告都由單一判定者 Claude C（AI）完成，不是人工判定，也沒有盲判：判定者知道每列來自哪個版本，也讀過答案卷。作業三原本的 M1–M3 由其他判定者盲判，寬嚴度不同，所以跨判定者的數字只能當參考。每題只跑 2–3 次，各版本也不在同一時段執行。
- 判分報告中的「給開發者」段落是開發過程中的內部建議，原文保留。

## 對內容做的修改（只有兩種）

1. **路徑**：絕對路徑改成 repo 內的相對路徑，或改成 `<local>`（本機私人目錄）。本次只有 `real_user/D14_REAL_USER_GRADING.md` 改了 1 處。
2. **個資與憑證**：Token、帳號、email、真實人名一律遮蔽（林浩誠除外）。本次掃描結果是 0 處需要遮蔽。

除此之外，**題目、答案、rubric 與判分內容都沒有修改**。`a3_blind/cases/*.json` 與原始檔逐位元組相同，否則雜湊驗證不會通過。

## 檔案索引（來源路徑與 SHA-256 前 16 碼；雜湊以本目錄中的檔案計算）

「來源」欄中，`runtime/…` 指主 repo 裡被 git 忽略的工作目錄，`<local>` 指盲測持有者的私人目錄。

| 檔案 | 來源 | SHA-256（16） | 修改 |
|---|---|---|---|
| `a3_blind/A3BLIND_FINAL.md` | `runtime/gen_eval/A3BLIND_FINAL.md` | `9123c49dfb07fc71` | 未修改 |
| `a3_blind/A3BLIND_U8.md` | `runtime/gen_eval/A3BLIND_U8.md` | `e9850e602d261d59` | 未修改 |
| `a3_blind/A3BLIND_U8D.md` | `runtime/gen_eval/A3BLIND_U8D.md` | `1aabc5f567a1ca28` | 未修改 |
| `a3_blind/AUTHOR_NOTES.md` | `<local>/a3_blind/AUTHOR_NOTES.md` | `88bbe75fa213c1eb` | 未修改 |
| `a3_blind/MANIFEST.sha256` | `<local>/a3_blind/MANIFEST.sha256（盲測持有者私人目錄）` | `d0c235f9ae652d31` | 未修改 |
| `a3_blind/VERIFY.md` | `本次新寫` | `d6073d3cf00bef25` | — |
| `a3_blind/cases/A3B01.json` | `<local>/a3_blind/cases/A3B01.json（與 MANIFEST.sha256 相同）` | `3554a2558272c58b` | 未修改 |
| `a3_blind/cases/A3B02.json` | `<local>/a3_blind/cases/A3B02.json（與 MANIFEST.sha256 相同）` | `f29ac417f75c0f79` | 未修改 |
| `a3_blind/cases/A3B03.json` | `<local>/a3_blind/cases/A3B03.json（與 MANIFEST.sha256 相同）` | `ed1cde7b5399adbc` | 未修改 |
| `a3_blind/cases/A3B04.json` | `<local>/a3_blind/cases/A3B04.json（與 MANIFEST.sha256 相同）` | `5dfada8b74f4009a` | 未修改 |
| `a3_blind/cases/A3B05.json` | `<local>/a3_blind/cases/A3B05.json（與 MANIFEST.sha256 相同）` | `e0762d21cbd938b8` | 未修改 |
| `a3_blind/cases/A3B06.json` | `<local>/a3_blind/cases/A3B06.json（與 MANIFEST.sha256 相同）` | `f5ea85b9ff5c26e0` | 未修改 |
| `a3_blind/cases/A3B07.json` | `<local>/a3_blind/cases/A3B07.json（與 MANIFEST.sha256 相同）` | `c9d6f31cdc163e05` | 未修改 |
| `a3_blind/cases/A3B08.json` | `<local>/a3_blind/cases/A3B08.json（與 MANIFEST.sha256 相同）` | `a989fad119fcf1d0` | 未修改 |
| `a3_blind/cases/A3B09.json` | `<local>/a3_blind/cases/A3B09.json（與 MANIFEST.sha256 相同）` | `723d6b2a1b08760f` | 未修改 |
| `a3_blind/cases/A3B10.json` | `<local>/a3_blind/cases/A3B10.json（與 MANIFEST.sha256 相同）` | `6815206bbcd57171` | 未修改 |
| `a3_blind/cases/A3B11.json` | `<local>/a3_blind/cases/A3B11.json（與 MANIFEST.sha256 相同）` | `938129b773752fdd` | 未修改 |
| `a3_blind/cases/A3B12.json` | `<local>/a3_blind/cases/A3B12.json（與 MANIFEST.sha256 相同）` | `ad390fba24807f02` | 未修改 |
| `a3_blind/cases/A3B13.json` | `<local>/a3_blind/cases/A3B13.json（與 MANIFEST.sha256 相同）` | `51c15dfb44098043` | 未修改 |
| `a3_blind/cases/A3B14.json` | `<local>/a3_blind/cases/A3B14.json（與 MANIFEST.sha256 相同）` | `b1951c56f3cd3444` | 未修改 |
| `generated/COMPARE_s15.md` | `runtime/gen_eval/COMPARE_s15.md` | `dee098dfc02d118e` | 未修改 |
| `generated/COMPARE_s16_u8d.md` | `runtime/gen_eval/COMPARE_s16_u8d.md` | `d830dd7a06eb7682` | 未修改 |
| `heldout/HELDOUT_E89_GRADING.md` | `runtime/deep_test/HELDOUT_E89_GRADING.md` | `ed40c3342c926de7` | 未修改 |
| `heldout/HELDOUT_KEY.md` | `runtime/heldout/HELDOUT_KEY.md` | `076b5635cbd96ce0` | 未修改 |
| `heldout/HELDOUT_SET.md` | `runtime/heldout/HELDOUT_SET.md` | `317993a245443ec8` | 未修改 |
| `heldout/HELDOUT_U7_GRADING.md` | `runtime/gen_eval/HELDOUT_U7_GRADING.md` | `22680cff06da45aa` | 未修改 |
| `heldout/HELDOUT_U8D_GRADING.md` | `runtime/gen_eval/HELDOUT_U8D_GRADING.md` | `62f245a21bde0a57` | 未修改 |
| `heldout/HELDOUT_U8_GRADING.md` | `runtime/gen_eval/HELDOUT_U8_GRADING.md` | `70aa81f0b013c91e` | 未修改 |
| `real_user/D14_REAL_USER_GRADING.md` | `runtime/D14_REAL_USER_GRADING.md` | `c83c642249ba2e61` | 路徑遮蔽 1 處 |
| `real_user/REAL_COMPARE_U7.md` | `runtime/gen_eval/REAL_COMPARE_U7.md` | `aad4fb9fcdd0515f` | 未修改 |
| `real_user/REAL_COMPARE_U8D.md` | `runtime/gen_eval/REAL_COMPARE_U8D.md` | `abc33aa33c1a27a0` | 未修改 |
| `real_user/real_user_questions.md` | `runtime/real_user_questions.md` | `684400b6bb47ac52` | 未修改 |
