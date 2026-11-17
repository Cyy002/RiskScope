"""Day-0 feasibility probe for Assignment 3: can qwen3:8b extract a structured
options/hard_constraints JSON out of an *already generated* free-form reply?

Read-only, no state mutation. Only imports app.ledger / app.binding as
permitted by the task scope (neither is actually required for this probe --
the probe reads case files and prior Before-run results directly -- but the
import is kept to document that read-only access was available and unused
beyond a presence check).

This measures ONLY feasibility (JSON validity, required-field completeness,
source_quote groundedness, call latency) -- it does NOT judge whether the
extracted content is correct.
"""
from __future__ import annotations
import json
import os
import re
import time
from pathlib import Path

import httpx

from app import ledger as _ledger_readonly_check  # noqa: F401  (permitted, read-only, unused)
from app import binding as _binding_readonly_check  # noqa: F401  (permitted, read-only, unused)

REPO_ROOT = Path(__file__).resolve().parents[3]
CASES_DIR = REPO_ROOT / "ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev"
RESULTS_DIR = REPO_ROOT / "ai_progress/ASSIGNMENT3/day0/runs/before_822b9f9"
OUT_JSON = REPO_ROOT / "ai_progress/ASSIGNMENT3/day0/extract_probe.json"
OUT_MD = REPO_ROOT / "ai_progress/ASSIGNMENT3/day0/EXTRACT_PROBE.md"

CASE_IDS = ["BB03", "BB08", "BB09", "BB12", "BB15"]

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:8b")
TIMEOUT = 60.0

# Fixed prompt template -- not iterated during this probe (see EXTRACT_PROBE.md
# for ideas on how it could be improved; those are NOT applied here).
PROMPT_TEMPLATE = """你是一個資訊抽取器。只能輸出合法 JSON，不要有任何其他文字、不要使用 markdown code fence（不要用 ```）。

根據下方「模型回覆」的內容，抽取其中提出的每一個方案（option）與每一個硬性限制（hard constraint），嚴格依照以下 JSON schema 輸出：

{{
  "options": [
    {{
      "id": "string",
      "summary": "string",
      "actions": ["string", ...],
      "claims_feasible": "yes" | "no" | "conditional",
      "quantities": [
        {{"value": "string", "unit": "string", "role": "duration|remaining_time|deadline|lead_time|capacity|cost|other", "source_quote": "string"}}
      ],
      "comparisons": [{{"left": "string", "op": "string", "right": "string"}}],
      "tasks": [{{"id": "string", "duration": "string", "unit": "string", "after": ["string", ...]}}],
      "assumptions": ["string", ...]
    }}
  ],
  "hard_constraints": [
    {{"text": "string", "source_quote": "string"}}
  ]
}}

規則：
1. source_quote 必須是「使用者問題」或「文件」中逐字出現的原文片段，不要改寫、不要翻譯、不要加標點、不要跨段落拼接。
2. 每個物件都要包含上面列出的所有欄位；沒有對應內容時輸出空陣列 []，不要省略欄位。
3. 只根據「模型回覆」的內容抽取，不要自己發明模型回覆沒有提到的方案或限制。
4. 只輸出 JSON 本身，不要有任何說明文字、前言或結語。

使用者問題：
{question}

文件：
{documents}

模型回覆：
{raw_reply}
"""


def format_documents(documents: list[dict]) -> str:
    if not documents:
        return "（無文件）"
    parts = []
    for doc in documents:
        parts.append(f"[文件 {doc.get('id', '')}] {doc.get('title', '')}：{doc.get('body', '')}")
    return "\n".join(parts)


def call_ollama(prompt: str) -> tuple[str | None, dict]:
    t0 = time.monotonic()
    try:
        r = httpx.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "think": False,
                "keep_alive": "10m",
            },
            timeout=TIMEOUT,
        )
    except httpx.TimeoutException:
        return None, {"status": "timeout", "elapsed_seconds": round(time.monotonic() - t0, 3)}
    except httpx.ConnectError as exc:
        return None, {"status": "connection_error", "detail": type(exc).__name__,
                       "elapsed_seconds": round(time.monotonic() - t0, 3)}
    except Exception as exc:
        return None, {"status": "unexpected_error", "detail": type(exc).__name__,
                       "elapsed_seconds": round(time.monotonic() - t0, 3)}
    elapsed = round(time.monotonic() - t0, 3)

    if r.status_code != 200:
        return None, {"status": "http_error", "detail": f"HTTP {r.status_code}", "elapsed_seconds": elapsed}
    try:
        payload = r.json()
    except Exception:
        return None, {"status": "invalid_json_envelope", "elapsed_seconds": elapsed}
    text = payload.get("response") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not text.strip():
        return None, {"status": "empty_response", "elapsed_seconds": elapsed}
    return text.strip(), {"status": "success", "elapsed_seconds": elapsed}


def try_parse_json(text: str) -> tuple[dict | None, str]:
    """Returns (parsed_or_None, how). Tries a direct parse first; only if
    that fails does it try to recover a JSON object embedded in extra text
    (e.g. the model wrapped it in a ```json fence despite instructions)."""
    try:
        return json.loads(text), "direct"
    except Exception:
        pass
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence:
        try:
            return json.loads(fence.group(1)), "fenced"
        except Exception:
            pass
    first = text.find("{")
    last = text.rfind("}")
    if first != -1 and last != -1 and last > first:
        try:
            return json.loads(text[first:last + 1]), "braces_substring"
        except Exception:
            pass
    return None, "failed"


OPTION_REQUIRED_FIELDS = [
    "id", "summary", "actions", "claims_feasible", "quantities",
    "comparisons", "tasks", "assumptions",
]
CONSTRAINT_REQUIRED_FIELDS = ["text", "source_quote"]


def collect_source_quotes(parsed: dict) -> list[str]:
    quotes = []
    for opt in parsed.get("options", []) if isinstance(parsed, dict) else []:
        if not isinstance(opt, dict):
            continue
        for q in opt.get("quantities", []) or []:
            if isinstance(q, dict) and isinstance(q.get("source_quote"), str) and q["source_quote"]:
                quotes.append(q["source_quote"])
    for hc in parsed.get("hard_constraints", []) if isinstance(parsed, dict) else []:
        if isinstance(hc, dict) and isinstance(hc.get("source_quote"), str) and hc["source_quote"]:
            quotes.append(hc["source_quote"])
    return quotes


def field_completeness(parsed: dict) -> tuple[int, int]:
    """Returns (present_count, required_count) across every option and every
    hard_constraint object found in `parsed`."""
    present = 0
    required = 0
    for opt in parsed.get("options", []) if isinstance(parsed, dict) else []:
        if not isinstance(opt, dict):
            continue
        for field in OPTION_REQUIRED_FIELDS:
            required += 1
            if field in opt and opt[field] not in (None, ""):
                present += 1
    for hc in parsed.get("hard_constraints", []) if isinstance(parsed, dict) else []:
        if not isinstance(hc, dict):
            continue
        for field in CONSTRAINT_REQUIRED_FIELDS:
            required += 1
            if field in hc and hc[field] not in (None, ""):
                present += 1
    return present, required


def main():
    records = []
    for case_id in CASE_IDS:
        case = json.loads((CASES_DIR / f"{case_id}.json").read_text(encoding="utf-8"))
        result = json.loads((RESULTS_DIR / f"{case_id}.result.json").read_text(encoding="utf-8"))
        raw_reply = result["turns"][0]["raw_model_reply"]
        question = case["question"]
        documents = case.get("documents", [])
        doc_text = format_documents(documents)
        haystack = question + "\n" + "\n".join(d.get("body", "") for d in documents)

        prompt = PROMPT_TEMPLATE.format(question=question, documents=doc_text, raw_reply=raw_reply)

        attempts = []
        parsed = None
        for attempt_num in (1, 2):
            raw_out, diag = call_ollama(prompt)
            attempt_record = {
                "attempt": attempt_num,
                "prompt": prompt,
                "raw_output": raw_out,
                "diag": diag,
            }
            if raw_out is not None:
                parsed_try, how = try_parse_json(raw_out)
                attempt_record["json_valid"] = parsed_try is not None
                attempt_record["parse_method"] = how
            else:
                attempt_record["json_valid"] = False
                attempt_record["parse_method"] = None
                parsed_try = None
            attempts.append(attempt_record)
            if parsed_try is not None:
                parsed = parsed_try
                break
            # retry once on invalid JSON (same fixed prompt, no modification)

        present, required = (0, 0)
        quotes = []
        quote_hits = 0
        if parsed is not None:
            present, required = field_completeness(parsed)
            quotes = collect_source_quotes(parsed)
            quote_hits = sum(1 for q in quotes if q in haystack)

        records.append({
            "case_id": case_id,
            "attempts": attempts,
            "final_json_valid": parsed is not None,
            "parsed": parsed,
            "field_completeness_present": present,
            "field_completeness_required": required,
            "source_quotes_total": len(quotes),
            "source_quotes_hit": quote_hits,
        })
        print(f"{case_id}: json_valid={parsed is not None} "
              f"attempts={len(attempts)} "
              f"fields={present}/{required} "
              f"quotes={quote_hits}/{len(quotes)}")

    OUT_JSON.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")

    valid_count = sum(1 for r in records if r["final_json_valid"])
    total_present = sum(r["field_completeness_present"] for r in records)
    total_required = sum(r["field_completeness_required"] for r in records)
    total_quotes = sum(r["source_quotes_total"] for r in records)
    total_hits = sum(r["source_quotes_hit"] for r in records)
    call_times = [a["diag"]["elapsed_seconds"] for r in records for a in r["attempts"]
                  if "elapsed_seconds" in a["diag"]]
    call_times_sorted = sorted(call_times)
    median_time = (
        call_times_sorted[len(call_times_sorted) // 2]
        if len(call_times_sorted) % 2 == 1
        else (call_times_sorted[len(call_times_sorted) // 2 - 1] + call_times_sorted[len(call_times_sorted) // 2]) / 2
    ) if call_times_sorted else None

    summary = {
        "valid_json_count": valid_count,
        "total_cases": len(records),
        "field_completeness_present": total_present,
        "field_completeness_required": total_required,
        "source_quote_hits": total_hits,
        "source_quote_total": total_quotes,
        "call_times_seconds": call_times,
        "median_call_time_seconds": median_time,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    (REPO_ROOT / "ai_progress/ASSIGNMENT3/day0/extract_probe_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
