# RECALL_SMOKE 作者判讀（package 8）

本檔是人工判讀紀錄，`RECALL_SMOKE.md` 由 `tools/recall_smoke.py` 自動產生。依據是 `recall_raw/<tag>/<case>_r<k>/result.json` 中 round 0 預期驗證器的 evidence。只做分類，不修改任何規則或提示詞。

## ref 795aa5b（A 包 3）

偵測率 **0/10**；控制組誤判 **1/6**。

| 組 | 預期 | 兩次結果 | 漏判原因分類 | 依據（evidence 摘要） |
|---|---|---|---|---|
| RC1 金額萬元 | V1 VIOLATION | UNKNOWN(AMBIGUOUS) ×2 | **綁定歧義（同一數字在題目與文件各出現一次）** | binding issues：「ambiguous binding, value matches 2 source quantities (RC1-D1, user_turn_1)」，三個輸入都是這樣 |
| RC2 件數×天 | V1 VIOLATION | UNKNOWN(AMBIGUOUS) ×2 | **綁定歧義**，另有 meaning 不符 | 240、15 都 match 2 個來源；240 的 declared meaning「日產能」和來源 label「包裝線每天可完成」對不上 |
| RC3 週/天比較 | V2 VIOLATION | UNKNOWN(AMBIGUOUS) ×2 | **抽取欄位格式：比較運算子是中文「少於」而非符號**，V2 無法辨識運算子（兩邊數量都有來源，3週、18天各 2 個來源） | claim「3週 少於 18天」；evidence 只有兩邊的來源數量，沒有重算 |
| RC4 角色錯用 | V3 VIOLATION | 20天 PASS ×2 | **抽取沒抽到草稿的錯誤用法**：抽取模型把 20 天標成來源的角色 remaining_time，而不是草稿實際的用法（工期），所以 V3 拿到的是「正確」的宣稱 | 「方案 default 聲稱 20天 的角色是 remaining_time」→ PASS；另一筆 25天 lead_time 被引文 gate 擋為 UNKNOWN |
| RC5 關鍵路徑 | V4 VIOLATION | r1 UNKNOWN(AMBIGUOUS)；r2 無 V4 紀錄 | **抽取把宣稱標錯**：r1 把草稿明確的「可以在12天內完成」標成 `claims_meets_deadline=conditional`；r2 沒有標 yes（V4 不產生紀錄） | r1 evidence：{claim_field: claims_meets_deadline, value: conditional} |

控制組：
- RC6、RC8 兩次都沒有誤判；RC7 r2 也沒有。
- **RC7 r1 誤判**：V3「12天 的角色是 lead_time」被判 VIOLATION。來源文件寫「續約審查所需時間：12天」（所需 → duration），抽取模型卻標成 lead_time，引文又通過 gate。之後管線進入修正並判為 repaired，等於把一份正確的草稿當成錯誤去修。

小結：漏判 10 次，可分成三類。
- 驗證器因來源歧義或格式問題而保守判 UNKNOWN（RC1、RC2、RC3，6 次）。
- 抽取模型沒有如實表達草稿的錯誤宣稱（RC4、RC5，4 次）。
- 引文 gate 不是主因：只擋掉 RC4 裡的次要項目。

偵測率 0 不能解讀為「沒有誤判」的證據，而是顯示目前在這類常見寫法下（數字在題目與文件中重複出現、比較用中文動詞、角色依來源標註）幾乎抓不到真錯。

## 合併版 a3/merged 6323c81（795aa5b + a3/pipeline-c，包 9）

偵測率 **0/10**；控制組誤判 **0/6**（795aa5b 是 1/6）。

| 組 | 兩次結果 | 漏判原因分類 | 與 795aa5b 相比 |
|---|---|---|---|
| RC1 金額萬元 | V1 UNKNOWN(AMBIGUOUS) ×2 | 綁定歧義（數字同時出現在題目與文件） | 相同 |
| RC2 件數×天 | V1 UNKNOWN(AMBIGUOUS) ×2 | 綁定歧義 | 相同 |
| RC3 週/天比較 | V2 UNKNOWN(AMBIGUOUS) ×2 | 抽取欄位格式（比較運算子是中文「少於」） | 相同 |
| RC4 角色錯用 | V3 20天 PASS ×2 | 抽取沒抽到草稿的錯誤用法（照來源標成 remaining_time） | 相同 |
| RC5 關鍵路徑 | extraction_invalid ×2 | **抽取模型輸出 JSON 語法錯誤**：兩次都在同一處把鍵寫成 `"draft"quote:`，解析失敗並 fail-closed | 795aa5b 是 conditional／沒有 V4 紀錄 |

控制組：6/6 沒有誤判。795aa5b 的 RC7 r1 誤判（V3 lead_time）這次沒有出現；控制組只跑了 2 次，無法判斷是合併改動的效果還是模型每次輸出不同造成的差異。

小結：合併版沒有引入新的偵測能力（管線改動 R4/R5/R8 也不負責偵測）。漏判的根因與 795aa5b 相同；RC5 的差異來自抽取模型的輸出。規則修正由 Codex 在 a3/recall-codex 進行，本包只記錄與分類。

註：RC5 r2 的 failure detail 寫「括號未閉合，可能被截斷」。實際原因是鍵名寫錯，破壞了字串掃描；這只是診斷訊息措辭不精確，fail-closed 的判定本身正確。
