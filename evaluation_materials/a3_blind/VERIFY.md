# 驗證：公開的盲測集就是作業三預先承諾的那一組

作業三正式盲測前（2026-11-26），只把**雜湊承諾**提交進 repo：`ai_progress/ASSIGNMENT3/formal/blind/BLIND_SET_MANIFEST.json`。這份檔案不含題目內容。本目錄的 `cases/A3B01–A3B14.json` 與當時的原始檔逐位元組相同，沒有做任何修改。

## 驗證方法

在 repo 根目錄執行：

```bash
cd evaluation_materials/a3_blind && shasum -a 256 -c MANIFEST.sha256   # 14 個檔案都應顯示 OK
cd ../.. && python3 - <<'PY'
import hashlib, json
man = json.load(open('ai_progress/ASSIGNMENT3/formal/blind/BLIND_SET_MANIFEST.json'))
rows = [(c['id'], hashlib.sha256(open('evaluation_materials/a3_blind/cases/' + c['file'], 'rb').read()).hexdigest()) for c in man['cases']]
assert all(h == c['sha256'] for (i, h), c in zip(rows, man['cases']))
s = hashlib.sha256(''.join(f'{i}:{h}\n' for i, h in sorted(rows)).encode()).hexdigest()
print(s, 'MATCH' if s == man['set_sha256'] else 'MISMATCH')
PY
```

整組雜湊的計算規則與 manifest 的 `set_sha256_rule` 相同：把每一列寫成「`<id>:<file sha256>\n`」，依 id 排序後串接，再取 SHA-256。

## 實測結果（2026-12-19，Claude C）

- `shasum -c`：14/14 OK。
- 逐檔 SHA-256：14/14 與 manifest 的 `cases[].sha256` 相同。
- 整組雜湊：`c4bd63abd251ee33c8e78b513941990086b7b239b51922f85a6a55e2d033cb2e`，與 manifest 的 `set_sha256` 相同（**MATCH**）。
