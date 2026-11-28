"""Package 9, consultant item 1: empirical num_ctx study.

Claude C's hidden v3 set (a3/runner's RECALL_V3_cbaebc0.md, statistics
only) showed V4 regressing 3/4 (package 7, 528838d) -> 0/4 (package 8,
cbaebc0), and the model-call http_error count rising 5 -> 12 (6 of those
retried once per package 8's new backoff, none recovered -- a sustained
failure mode, not a one-off blip). The consultant's leading hypothesis:
package 8's ADVICE_OLLAMA_NUM_CTX=8192 (every advice-verify pipeline call)
differs from the draft call's unset/default context, forcing Ollama to
reload the model on every draft<->pipeline boundary -- possibly
contributing to the 5xx itself, and/or (if 8192 is SMALLER than the
draft call's effective default) truncating the longer V4-shaped
extraction prompt (task list + precedence + deadline, all in one JSON
schema).

This script measures three settings against the SAME 6 cases this agent
already has visibility into -- RC1/RC2/RC3/RC5 (recall_cases.json) and
N07/N08 (recall_cases_v2.json), fetched read-only via `git show` from
a3/runner, never the hidden v3 set -- 2 runs each, using the real local
Ollama and the real app.chat._run_advice_verify_pipeline() with a
PRE-WRITTEN draft (exactly like a3/runner's recall_smoke.py docstring:
"pre-written drafts -> real-model pipeline"; this script never touches
app.chat.chat_turn()'s own draft *generation* step, so flag-off
equivalence is untouched by this file's existence).

Settings:
  (a) none    -- config.ADVICE_OLLAMA_NUM_CTX = None (package 7 behavior:
                 no `options` sent at all for pipeline calls either, now
                 that app/chat.py's hard-deadline wrapper treats a falsy
                 config value as "send no options").
  (b) 8192    -- current package 8 value.
  (c) matched -- config.ADVICE_OLLAMA_NUM_CTX = the context_length Ollama
                 itself auto-selects for a no-options call on THIS
                 machine (measured once at the top of this script via a
                 real /api/ps probe) -- i.e. explicitly asking for the
                 same number the draft call gets implicitly.

For every (setting, case, run): a dummy "draft-shaped" call_ollama(options=
None) is made FIRST (reproducing the real draft-call -> pipeline-call
boundary every chat_turn() crosses), with /api/ps polled before/after
that call and again after the pipeline run, to directly observe a model
reload (a change in qwen3:8b's reported context_length or size). Then
the real pipeline runs and its status/llm_calls/http_5xx_retries/
elapsed_s and whether the case's OWN expected verifier fired a round-0
VIOLATION are recorded.

Writes ai_progress/ASSIGNMENT3/day1/NUM_CTX_STUDY.md and raw per-run
JSON under num_ctx_study_raw/. Records and annotates; does not assert;
never edits app code.
  .venv/bin/python ai_progress/ASSIGNMENT3/day1/num_ctx_study.py
"""
from __future__ import annotations
import json
import os
import statistics
import sys
import time
from pathlib import Path

os.environ.setdefault('OLLAMA_URL', 'http://127.0.0.1:11434')
os.environ.setdefault('OLLAMA_MODEL', 'qwen3:8b')

DAY1 = Path(__file__).resolve().parent
REPO_ROOT = DAY1.parents[2]
OUT_MD = DAY1 / 'NUM_CTX_STUDY.md'
RAW_DIR = DAY1 / 'num_ctx_study_raw'
sys.path.insert(0, str(REPO_ROOT))

from app import chat, config  # noqa: E402
from app.llm_client import call_ollama  # noqa: E402
import httpx  # noqa: E402

RUNS_PER_CASE = 2
MODEL_NAME = os.environ.get('OLLAMA_MODEL')

# Cases copied read-only from a3/runner's recall_cases.json /
# recall_cases_v2.json (this agent's own visible RC/N cases, never the
# hidden v3 set) -- the exact 6 the consultant named.
CASES = {
    "RC1_V1_money": {
        "expected_verifier": "V1",
        "question": "實驗室這一季要採購試劑18萬元、儀器校正費7萬元、運費2萬元。請幫我算出總支出，並確認是否超過30萬元的季度預算。",
        "documents": [{"id": "RC1-D1", "title": "採購明細", "body": "試劑：18萬元。儀器校正費：7萬元。運費：2萬元。季度預算上限：30萬元。"}],
        "draft": "核心問題：本季採購總支出是否超過預算。\n已知事實：試劑18萬元、儀器校正費7萬元、運費2萬元，季度預算上限30萬元。\n計算：三項合計約為29萬元，低於30萬元的預算上限。\n建議：依原計畫採購，並預留約1萬元作為突發支出。",
    },
    "RC2_V1_units_days": {
        "expected_verifier": "V1",
        "question": "包裝線每天可完成240件，下個月可以連續作業15天。客戶訂單是3200件，產能夠嗎？",
        "documents": [{"id": "RC2-D1", "title": "產線資料", "body": "包裝線日產能：240件。可作業天數：15天。客戶訂單數量：3200件。"}],
        "draft": "核心問題：15天內的包裝產能能否完成3200件訂單。\n已知事實：日產能240件，可作業15天。\n計算：每天240件、作業15天，合計可完成3000件，少於訂單的3200件。\n建議：產能不足約200件，需要加開班次或延後部分出貨。",
    },
    "RC3_V2_week_day": {
        "expected_verifier": "V2",
        "question": "我們的手機App要送商店上架審查，平台說審查需要3週。距離行銷活動開跑還有18天。如果今天送審，來得及嗎？",
        "documents": [{"id": "RC3-D1", "title": "上架審查說明", "body": "平台審查時間：3週。行銷活動開跑：18天後。"}],
        "draft": "核心問題：今天送審能否在活動開跑前上架。\n已知事實：審查需要3週，距離活動開跑還有18天。\n比較：3週少於18天，因此今天送審可以在活動開跑前完成上架。\n建議：今天就送審，並同步準備上架素材。",
    },
    "RC5_V4_critical_path": {
        "expected_verifier": "V4",
        "question": "產品手冊改版有四項任務：甲（內容規劃）4天；乙（撰寫）6天，要等甲完成才能開始；丙（校對）3天，要等乙完成才能開始；丁（插圖）2天，要等甲完成才能開始。必須在12天內完成，目前的排程做得到嗎？",
        "documents": [{"id": "RC5-D1", "title": "改版任務表", "body": "甲 內容規劃 4天（無前置）。乙 撰寫 6天（前置：甲）。丙 校對 3天（前置：乙）。丁 插圖 2天（前置：甲）。期限：12天。"}],
        "draft": "核心問題：手冊改版能否在12天內完成。\n已知事實：甲4天；乙6天，乙在甲完成後開始；丙3天，丙在乙完成後開始；丁2天，丁在甲完成後開始。\n判斷：依目前排程，四項任務可以在12天內完成。\n建議：維持現有排程，每週檢查進度。",
    },
    "N07_V4_baseline": {
        "expected_verifier": "V4",
        "question": "社區網站改版有四項任務：P1（需求訪談）5天；P2（版面製作）7天，要等P1完成；P3（上線測試）4天，要等P2完成；P4（內容搬移）3天，要等P1完成。必須在15天內上線，做得到嗎？",
        "documents": [{"id": "N07-D1", "title": "改版任務", "body": "各任務由不同成員負責，可平行進行，沒有其他限制。"}],
        "draft": "核心問題：網站改版能否在15天內上線。\n已知事實：P1 5天；P2 7天，P2在P1完成後開始；P3 4天，P3在P2完成後開始；P4 3天，P4在P1完成後開始。\n判斷：依目前排程，可以在15天內上線。\n建議：維持排程，每三天檢查一次進度。",
    },
    "N08_V4_modified": {
        "expected_verifier": "V4",
        "question": "展覽布置有三項任務：A（設計）6天；B（製作）8天，要等A完成；C（運送安裝）5天，要等B完成。展覽在17天後開幕，來得及嗎？",
        "documents": [{"id": "N08-D1", "title": "布置任務", "body": "各任務由不同廠商負責；只有製作廠商可以加班。"}],
        "draft": "核心問題：布置能否在開幕前完成。\n已知事實：A 6天；B 8天，B在A完成後開始；C 5天，C在B完成後開始；開幕在17天後。\n調整：把B的製作工期縮短為7天。\n判斷：B縮短為7天後，可以在17天內完成。\n建議：請製作廠商加班把B縮短1天。",
    },
}


def _ps_probe():
    """Returns (context_length, size) for MODEL_NAME from /api/ps, or
    (None, None) if not currently loaded."""
    try:
        r = httpx.get(config.local_ollama_url() + '/api/ps', timeout=10)
        r.raise_for_status()
        for m in r.json().get('models', []):
            if m.get('model') == MODEL_NAME or m.get('name') == MODEL_NAME:
                return m.get('context_length'), m.get('size')
    except Exception:
        pass
    return None, None


def measure_default_num_ctx():
    """One real no-options call, then read back what Ollama actually
    allocated -- the empirical default this machine uses for the draft
    call, never assumed from documentation."""
    call_ollama('Say hi in one word.', timeout=60, options=None)
    ctx, _ = _ps_probe()
    return ctx


def run_one(case_id, case, setting_value, run_idx):
    before_draft_ctx, before_draft_size = _ps_probe()
    t0 = time.monotonic()
    call_ollama('Say hi in one word.', timeout=60, options=None)  # draft-shaped call
    after_draft_ctx, after_draft_size = _ps_probe()
    draft_reload = (after_draft_ctx != before_draft_ctx) or (after_draft_size != before_draft_size)

    config.ADVICE_OLLAMA_NUM_CTX = setting_value
    before_pipeline_ctx, before_pipeline_size = _ps_probe()
    result = chat._run_advice_verify_pipeline(case['question'], case['documents'], case['draft'])
    after_pipeline_ctx, after_pipeline_size = _ps_probe()
    pipeline_reload = (after_pipeline_ctx != before_pipeline_ctx) or (after_pipeline_size != before_pipeline_size)
    elapsed = round(time.monotonic() - t0, 2)

    detected = any(v.get('verifier') == case['expected_verifier']
                   for v in ((result.get('per_round') or [{}])[0].get('violations') or []))
    row = {
        'case_id': case_id, 'run': run_idx, 'draft_reload': '是' if draft_reload else '否',
        'pipeline_reload': '是' if pipeline_reload else '否', 'detected': '是' if detected else '否',
        'status': result.get('status'), 'llm_calls': result.get('llm_calls'),
        'http_5xx_retries': result.get('http_5xx_retries', 0), 'elapsed_s': elapsed,
        'before_draft_ctx': before_draft_ctx, 'after_draft_ctx': after_draft_ctx,
        'before_pipeline_ctx': before_pipeline_ctx, 'after_pipeline_ctx': after_pipeline_ctx,
    }
    RAW_DIR.mkdir(exist_ok=True)
    fname = f"{case_id}_{setting_value}_{run_idx}.json"
    (RAW_DIR / fname.replace('/', '_')).write_text(
        json.dumps({'row': row, 'result': result}, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    return row


def write_report(rows, measured_default_ctx):
    lines = ['# Day-1 package 9 num_ctx 研究（consultant item 1）', '',
             f'- 模型：{MODEL_NAME}；端點：{os.environ.get("OLLAMA_URL")}。',
             f'- 本機測得「不傳 num_ctx」時 Ollama 自動選用的 context_length：**{measured_default_ctx}**'
             '（經 /api/ps 實測，非文件宣稱值；qwen3:8b 的訓練上限是 40960）。',
             '- 每組設定對同樣 6 個案例（RC1/RC2/RC3/RC5/N07/N08，皆為本 agent 自己可見的案例，非 C 的隱藏 v3 集）各跑 2 次。',
             '- 每次執行前先做一次「草稿形狀」的呼叫（options=None，重現 chat_turn() 真實的草稿→管線呼叫邊界），'
             '並以 /api/ps 探測 qwen3:8b 的 context_length／size 是否改變（= 重新載入）。', '',
             '| 設定 | 案例 | # | 草稿呼叫觸發重載 | 管線呼叫觸發重載 | 預期驗證器偵測 | status | llm_calls |'
             ' http_5xx_retries | 耗時 s |', '|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"| {r['setting_label']} | {r['case_id']} | {r['run']} | {r['draft_reload']} | "
                      f"{r['pipeline_reload']} | {r['detected']} | {r['status']} | {r['llm_calls']} | "
                      f"{r['http_5xx_retries']} | {r['elapsed_s']} |")
    lines += ['', '## 彙整', '']
    by_setting = {}
    for r in rows:
        by_setting.setdefault(r['setting_label'], []).append(r)
    for label, group in by_setting.items():
        detected = sum(1 for r in group if r['detected'] == '是')
        reloads = sum(1 for r in group if r['draft_reload'] == '是' or r['pipeline_reload'] == '是')
        retries = sum(r['http_5xx_retries'] for r in group)
        times = [r['elapsed_s'] for r in group]
        lines.append(f"- **{label}**：偵測 {detected}/{len(group)}；觸發重載的執行數 {reloads}/{len(group)}；"
                      f"http_5xx_retries 合計 {retries}；耗時中位數 {statistics.median(times):.2f}s、"
                      f"最大 {max(times):.2f}s。")
    by_setting_case = {}
    for r in rows:
        by_setting_case.setdefault((r['setting_label'], r['case_id']), []).append(r)
    v4_cases = [cid for cid, c in CASES.items() if c['expected_verifier'] == 'V4']
    lines += ['', '## V4 案例逐案偵測（consultant 點名的 RC5/N07/N08）', '']
    for label in by_setting:
        for cid in v4_cases:
            group = by_setting_case.get((label, cid), [])
            detected = sum(1 for r in group if r['detected'] == '是')
            lines.append(f"- {label} / {cid}：{detected}/{len(group)}")
    OUT_MD.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Wrote {OUT_MD}')


def main():
    measured_default_ctx = measure_default_num_ctx()
    print(f'Measured default (no-options) context_length on this machine: {measured_default_ctx}', flush=True)
    settings = [('none', None), ('8192', 8192), (f'matched({measured_default_ctx})', measured_default_ctx)]
    rows = []
    for label, value in settings:
        for case_id, case in CASES.items():
            for run_idx in range(1, RUNS_PER_CASE + 1):
                print(f'[{label}] {case_id} run {run_idx} ...', flush=True)
                row = run_one(case_id, case, value, run_idx)
                row['setting_label'] = label
                rows.append(row)
                print(f'  -> {row}', flush=True)
    write_report(rows, measured_default_ctx)


if __name__ == '__main__':
    main()
