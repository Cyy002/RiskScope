#!/usr/bin/env python3
"""Render report figures from five committed statistics files, without models.

No case files, result files, hidden-set inputs, or adjudication branches are read.
The CSVs contain every plotted value and its source locator. Missing RECALL
cells remain blank (and NaN in the plot); they are never estimated.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import statistics
import subprocess
from collections import Counter

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager, ft2font, pyplot as plt
from matplotlib.ticker import PercentFormatter


SOURCE_REF = "02bdddfe2aef40072ae7d4015f135df16c99386f"
BASE = "ai_progress/ASSIGNMENT3/"
METRICS = BASE + "formal/regression/metrics.json"
REASONS = BASE + "formal/regression/m5_reasons.json"
VERSIONS = ("2746cee", "a5583e5", "2be6c15")
RECALL = {v: BASE + "day1/RECALL_V3_" + v + ".md" for v in VERSIONS}
RECALL_METRICS = (
    ("overall_detection", "偵測率（預期驗證器）"),
    ("v1_detection", "└ V1"),
    ("v4_detection", "└ V4"),
    ("control_false_positive", "控制組誤判"),
    ("repair_success_given_detected", "偵測後修正成功"),
)
REASON_ORDER = ("AMBIGUOUS", "OUT_OF_SCOPE", "MISSING_DATA")
COLORS = {"before": "#247BA0", "after": "#DE8F05", "PASS": "#26836B",
          "VIOLATION": "#BF3945", "AMBIGUOUS": "#DF9C28",
          "OUT_OF_SCOPE": "#777FA8", "MISSING_DATA": "#59A5A0"}
ZH = {
    "recall_title": "隱藏驗收集 v3：三版本統計趨勢",
    "overall_detection": "整體偵測率（預期驗證器）",
    "v1_detection": "V1 偵測率",
    "v4_detection": "V4 偵測率",
    "control_false_positive": "控制組誤判率",
    "repair_success_given_detected": "偵測後修正成功率",
    "rate": "比例", "version": "程式版本",
    "recall_note": "各點標示原表分子／分母。\n修正成功以已偵測執行為分母；\n不以 status=repaired 代替成功。\n缺格留空，不推估。\n\n這是開發歷程的摘要統計，\n不是獨立正式驗證或因果比較。",
    "recall_footer": "來源：RECALL_V3 統計摘要；未讀取隱藏題目或逐執行明細。",
    "missing": "未提供",
    "m5_title": "正式回歸 M5：After 定稿的驗證分布",
    "m5_total": "全部驗證項目（n=217）",
    "m5_unknown": "UNKNOWN 原因依 V 規則分組（n=200）",
    "m5_footer": "計數單位為驗證項目；24 列回覆。UNKNOWN 拆成三類，初稿與定稿相同，僅計定稿一次。",
    "count": "驗證項目數", "verifier": "V 規則",
    "latency_title": "正式回歸 M8：計時 B 延遲分布",
    "latency_subtitle": "每點為題目 × 執行輪（每組 24 列、12 題）；BB06 每列含兩個對話 turn",
    "seconds": "延遲（秒）", "threshold": "門檻 180 秒",
    "latency_footer": "計時 B = metrics.rows[].wall_s（manifest elapsed_s，monotonic）；箱形圖疊加全部觀測值。",
    "judge_title": "Judge 分數的 24 對配對差",
    "judge_subtitle": "含註記版；去註記版逐列同分，沿用結果，不是另一批獨立評分",
    "judge_x": "分數差（After - Before，滿分 100）",
    "judge_footer": "按題號、run 配對；24 對來自 12 題各兩輪。點為配對差，細線連到零差。",
}
EN = {
    "recall_title": "Hidden acceptance v3: three-version statistics",
    "overall_detection": "Overall detection (expected verifier)",
    "v1_detection": "V1 detection", "v4_detection": "V4 detection",
    "control_false_positive": "Control false positives",
    "repair_success_given_detected": "Successful repair given detection",
    "rate": "Rate", "version": "Code version",
    "recall_note": "Labels retain source numerators / denominators.\nRepair success is conditional on detection;\nstatus=repaired is not the success measure.\nMissing cells remain blank, without estimation.\n\nDevelopment history only; not an independent\nformal evaluation or a causal comparison.",
    "recall_footer": "Source: RECALL_V3 summary statistics only; no hidden questions or execution details read.",
    "missing": "Not reported",
    "m5_title": "Formal regression M5: After final verification",
    "m5_total": "All verification items (n=217)",
    "m5_unknown": "UNKNOWN reasons by verifier (n=200)",
    "m5_footer": "Unit: verification item, across 24 response rows. UNKNOWN is split by reason; identical initial/final counts are counted once.",
    "count": "Verification items", "verifier": "Verifier",
    "latency_title": "Formal regression M8: timing B latency",
    "latency_subtitle": "One point per case x run (24 rows / 12 cases per arm); each BB06 row includes two dialogue turns",
    "seconds": "Latency (seconds)", "threshold": "180-second threshold",
    "latency_footer": "Timing B = metrics.rows[].wall_s (manifest elapsed_s, monotonic); boxplots show all observations as overlaid dots.",
    "judge_title": "Judge score differences for 24 matched pairs",
    "judge_subtitle": "With-note scores; every without-note score is identical and reused, not an independent additional rating",
    "judge_x": "Score difference (After - Before, out of 100)",
    "judge_footer": "Matched by case and run; 24 pairs from 12 cases x 2 runs. Points show differences; stems connect to zero.",
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def read_source(repo, snapshot, path):
    data = git(repo, "show", snapshot + ":" + path)
    commit = git(repo, "log", "-1", "--format=%H", snapshot, "--", path).decode().strip()
    return data, {"path": path, "commit": commit,
                  "sha256": hashlib.sha256(data).hexdigest(), "snapshot": snapshot}


def summary_table(text):
    """Only parse section 1; never interpret hidden execution detail sections."""
    match = re.search(r"^## 1\. 摘要\s*$", text, re.M)
    if not match:
        raise ValueError("RECALL summary section not found")
    section = re.split(r"^## ", text[match.end():], maxsplit=1, flags=re.M)[0]
    return [[c.strip().replace("**", "") for c in line.strip().strip("|").split("|")]
            for line in section.splitlines() if line.lstrip().startswith("|")]


def recall_rows(text, version, source):
    table = summary_table(text)
    if not table or version not in table[0]:
        return [dict(version=version, metric=m, numerator="", denominator="", rate="",
                     source_cell="", status="missing version column", **provenance(source, "section 1 summary"))
                for m, _ in RECALL_METRICS]
    col = table[0].index(version)
    result = []
    for metric, label in RECALL_METRICS:
        found = [r for r in table[1:] if r and r[0] == label]
        if len(found) > 1:
            raise ValueError("Duplicate RECALL metric: " + label)
        cell = found[0][col] if found and len(found[0]) > col else ""
        ratio = re.fullmatch(r"(\d+)\s*/\s*(\d+)", cell)
        numerator = denominator = rate = ""
        status = "missing cell"
        if ratio:
            numerator, denominator = map(int, ratio.groups())
            if numerator > denominator:
                raise ValueError("Invalid source ratio: " + cell)
            rate = numerator / denominator if denominator else ""
            status = "ok" if denominator else "undefined denominator 0"
        elif cell not in ("", "—", "-", "NA", "N/A", "未提供"):
            raise ValueError("Unrecognized RECALL statistic: " + cell)
        result.append(dict(version=version, metric=metric, numerator=numerator,
                           denominator=denominator, rate=rate, source_cell=cell, status=status,
                           **provenance(source, "section 1 summary: " + label + "; column " + version)))
    return result


def provenance(source, locator):
    return dict(source_file=source["path"], source_commit=source["commit"],
                source_snapshot=source["snapshot"], source_locator=locator)


def close(a, b):
    if not math.isclose(a, b, rel_tol=1e-10, abs_tol=1e-9):
        raise ValueError("Statistic mismatch: %r != %r" % (a, b))


def percentile(values, q):
    v = sorted(values)
    index = (len(v) - 1) * q
    lower, upper = math.floor(index), math.ceil(index)
    return v[lower] + (v[upper] - v[lower]) * (index - lower)


def formal_rows(metrics, reasons, sources):
    rows = metrics["rows"]
    keys = [(r["arm"], r["case"], r["run"]) for r in rows]
    if len(rows) != 48 or len(set(keys)) != 48 or any(r["state"] != "ok" for r in rows):
        raise ValueError("Expected 48 unique successful formal rows")
    if metrics["reporting"]["m8_primary_timing"] != "B" or metrics["reporting"]["m8_primary_row_field"] != "wall_s":
        raise ValueError("Timing B must be the committed primary timing")
    after = [r for r in rows if r["arm"] == "after"]
    m5 = metrics["summary"]["arms"]["after"]["M5"]
    counts = Counter()
    for r in after:
        counts.update(r["verdicts_final"])
    if dict(counts) != m5["final"] or m5["initial"] != m5["final"]:
        raise ValueError("M5 summary / row counts differ")
    m5_rows = [r for r in reasons["rows"] if r["arm"] == "after"]
    if {(r["case"], r["run"]) for r in m5_rows} != {(r["case"], r["run"]) for r in after} or len(m5_rows) != 24:
        raise ValueError("M5 replay rows do not match After rows")
    primary, by_v = Counter(), Counter()
    for r in m5_rows:
        if r["status"] != "ok" or r["initial"] != r["final"]:
            raise ValueError("M5 replay unavailable or initial/final differ")
        primary.update(r["final"]["primary"])
        by_v.update(r["final"]["by_verifier"])
    if sum(primary.values()) != counts["UNKNOWN"] or dict(primary) != m5["unknown_reasons"]["final"]["primary"]:
        raise ValueError("M5 UNKNOWN reasons do not reconcile")
    if counts != Counter(PASS=17, VIOLATION=0, UNKNOWN=200) or primary != Counter(AMBIGUOUS=117, OUT_OF_SCOPE=42, MISSING_DATA=41):
        raise ValueError("Pinned formal M5 statistics changed")
    if any(sum(by_v[v + "/" + c] for v in ("V1", "V2", "V3", "V4", "V5")) != primary[c] for c in REASON_ORDER):
        raise ValueError("M5 verifier breakdown does not reconcile")
    total = sum(counts.values())
    dist = []
    for category in ("PASS", "VIOLATION", *REASON_ORDER):
        count = counts[category] if category in ("PASS", "VIOLATION") else primary[category]
        source = sources[METRICS] if category in ("PASS", "VIOLATION") else sources[REASONS]
        locator = "summary.arms.after.M5.final." + category if category in ("PASS", "VIOLATION") else "sum(rows[arm=after].final.primary." + category + ")"
        dist.append(dict(panel="all_final_items", verifier="ALL", category=category, count=count,
                         denominator=total, ratio=count / total, **provenance(source, locator)))
    for v in ("V1", "V2", "V3", "V4", "V5"):
        for c in REASON_ORDER:
            dist.append(dict(panel="unknown_by_verifier", verifier=v, category=c, count=by_v[v + "/" + c],
                             denominator=counts["UNKNOWN"], ratio=by_v[v + "/" + c] / counts["UNKNOWN"],
                             **provenance(sources[REASONS], "sum(rows[arm=after].final.by_verifier." + v + "/" + c + ")")))
    latency = []
    for arm in ("before", "after"):
        selected = sorted((r for r in rows if r["arm"] == arm), key=lambda r: (r["case"], r["run"]))
        if len(selected) != 24:
            raise ValueError("Expected 24 rows in each arm")
        values = [r["wall_s"] for r in selected]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) and v >= 0 for v in values):
            raise ValueError("Invalid timing B observation")
        summary = metrics["summary"]["arms"][arm]["M8"]
        close(statistics.median(values), summary["wall_median_s"])
        close(percentile(values, .9), summary["wall_p90_s"])
        for r in selected:
            latency.append(dict(arm=arm, case=r["case"], run=r["run"], turns=r["turns"], timing="B",
                                wall_s=r["wall_s"], threshold_s=180, exceeds_threshold=r["wall_s"] > 180,
                                **provenance(sources[METRICS], "rows[arm=%s,case=%s,run=%s].wall_s" % (arm, r["case"], r["run"]))))
    pairs, seen = [], set()
    row_map = dict(zip(keys, rows))
    for p in sorted(metrics["pairs"], key=lambda p: (p["case"], p["run"])):
        key = p["case"], p["run"]
        if key in seen:
            raise ValueError("Duplicate Judge pair")
        seen.add(key)
        scores = {}
        for arm in ("before", "after"):
            r = p[arm]
            if r != row_map[(arm, *key)] or not r["judge"]["judge_raw_ok"] or not r["judge_without_note"]["judge_raw_ok"]:
                raise ValueError("Judge pair / row mismatch or invalid stored score")
            scores[arm] = r["judge"]["total_100"]
            if not isinstance(scores[arm], (int, float)) or not math.isfinite(scores[arm]) or not 0 <= scores[arm] <= 100:
                raise ValueError("Invalid Judge score")
            if r["judge_without_note"]["total_100"] != scores[arm] or not r["judge_without_note"]["identical_input"] or r["has_note"]:
                raise ValueError("Pinned Judge variants are no longer identical")
        pairs.append(dict(case=key[0], run=key[1], before=scores["before"], after=scores["after"],
                          difference=scores["after"] - scores["before"],
                          before_without_note=scores["before"], after_without_note=scores["after"],
                          difference_without_note=scores["after"] - scores["before"],
                          variant="with_note; without_note identical/reused",
                          highlighted=key == ("BB01", 1),
                          **provenance(sources[METRICS], "pairs[case=%s,run=%s].{before,after}.judge.total_100" % key)))
    if len(pairs) != 24 or len({p["case"] for p in pairs}) != 12 or seen != {(r["case"], r["run"]) for r in after}:
        raise ValueError("Expected 24 complete Judge pairs from 12 cases")
    return dist, latency, pairs


def choose_font(english=False):
    if not english:
        required = {ord(c) for text in ZH.values() for c in text if "\u3400" <= c <= "\u9fff"}
        paths = sorted(set(font_manager.findSystemFonts()), key=lambda p: (
            next((i for i, name in enumerate(("PingFang", "Heiti", "NotoSansCJK", "Arial Unicode")) if name.lower() in p.lower()), 99), p))
        for path in paths:
            try:
                face = ft2font.FT2Font(path)
                if required.issubset(face.get_charmap()):
                    font_manager.fontManager.addfont(path)
                    name = font_manager.FontProperties(fname=path).get_name()
                    return ZH, {"language": "zh-TW", "family": name, "path": path, "fallback": False}
            except (OSError, RuntimeError):
                continue
    return EN, {"language": "en", "family": "DejaVu Sans", "path": "matplotlib bundled font", "fallback": True}


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save(fig, output, name, title, footer):
    fig.text(.5, .035, footer, ha="center", va="center", fontsize=9, color="#4A5560")
    fig.savefig(output / (name + ".png"), dpi=200, facecolor="white",
                metadata={"Title": title, "Description": "Committed sources and exact values are recorded in the paired CSV and README.md",
                          "Software": "matplotlib " + matplotlib.__version__})
    plt.close(fig)


def plot_recall(rows, output, t):
    fig, axes = plt.subplots(2, 3, figsize=(14, 8.5))
    fig.subplots_adjust(top=.87, bottom=.15, left=.065, right=.98, hspace=.62, wspace=.32)
    fig.suptitle(t["recall_title"], x=.065, y=.97, ha="left", fontsize=19, fontweight="normal")
    for ax, (metric, _) in zip(axes.flat, RECALL_METRICS):
        selected = [next(r for r in rows if r["metric"] == metric and r["version"] == v) for v in VERSIONS]
        values = [r["rate"] if r["rate"] != "" else math.nan for r in selected]
        ax.plot(range(3), values, color="#247BA0", marker="o", lw=2, ms=7)
        for i, (r, y) in enumerate(zip(selected, values)):
            if math.isnan(y):
                ax.text(i, .1, t["missing"], ha="center", fontsize=9)
            else:
                ax.annotate("%s/%s\n%.1f%%" % (r["numerator"], r["denominator"], y * 100),
                            (i, y), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=10)
        ax.set(title=t[metric], ylim=(-.04, 1.15), xlim=(-.3, 2.3), xticks=range(3), xticklabels=VERSIONS)
        ax.set_yticks([0, .25, .5, .75, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_xlabel(t["version"])
        ax.grid(axis="y", alpha=.2)
    axes.flat[-1].axis("off")
    axes.flat[-1].text(0, .95, t["recall_note"], va="top", fontsize=11, linespacing=1.65)
    save(fig, output, "a_recall_v3_trend", t["recall_title"], t["recall_footer"])


def plot_m5(rows, output, t):
    fig, (a, b) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={"width_ratios": [1.2, 1]})
    fig.subplots_adjust(top=.8, bottom=.25, left=.07, right=.98, wspace=.34)
    fig.suptitle(t["m5_title"], x=.07, y=.96, ha="left", fontsize=19)
    selected = [r for r in rows if r["panel"] == "all_final_items"]
    categories = [r["category"] for r in selected]
    bars = a.bar(range(5), [r["count"] for r in selected], color=[COLORS[c] for c in categories], width=.65)
    a.bar_label(bars, padding=4, fontsize=11)
    a.set(xticks=range(5), xticklabels=["PASS", "VIOLATION", "UNKNOWN\nAMBIGUOUS", "UNKNOWN\nOUT_OF_SCOPE", "UNKNOWN\nMISSING_DATA"],
          ylim=(0, 140), title=t["m5_total"], ylabel=t["count"])
    a.tick_params(axis="x", labelsize=9)
    a.grid(axis="y", alpha=.2)
    verifiers = ["V1", "V2", "V3", "V4", "V5"]
    left = [0] * 5
    for reason in REASON_ORDER:
        values = [next(r["count"] for r in rows if r["panel"] == "unknown_by_verifier" and r["verifier"] == v and r["category"] == reason) for v in verifiers]
        bars = b.barh(verifiers, values, left=left, color=COLORS[reason], label=reason)
        for bar, n in zip(bars, values):
            if n:
                b.text(bar.get_x() + bar.get_width() / 2, bar.get_y() + bar.get_height() / 2, str(n), ha="center", va="center", fontsize=10)
        left = [x + y for x, y in zip(left, values)]
    b.invert_yaxis()
    b.set(title=t["m5_unknown"], xlabel=t["count"], xlim=(0, max(left) * 1.12))
    b.legend(loc="upper center", bbox_to_anchor=(.5, -.18), frameon=False, fontsize=9)
    b.grid(axis="x", alpha=.2)
    save(fig, output, "b_m5_after_distribution", t["m5_title"], t["m5_footer"])


def plot_latency(rows, output, t):
    fig, ax = plt.subplots(figsize=(9, 6.5))
    fig.subplots_adjust(top=.78, bottom=.19, left=.12, right=.94)
    fig.suptitle(t["latency_title"], x=.12, y=.97, ha="left", fontsize=19)
    fig.text(.12, .88, t["latency_subtitle"], ha="left", fontsize=10)
    for x, arm in enumerate(("before", "after"), 1):
        values = [r["wall_s"] for r in rows if r["arm"] == arm]
        box = ax.boxplot([values], positions=[x], widths=.38, patch_artist=True, showfliers=False,
                         medianprops={"color": "#25303B", "linewidth": 1.5})
        box["boxes"][0].set(facecolor=COLORS[arm], alpha=.16, edgecolor=COLORS[arm])
        offsets = [(((i * 7) % 24) - 11.5) / 120 for i in range(24)]
        ax.scatter([x + dx for dx in offsets], values, s=27, color=COLORS[arm], alpha=.85, edgecolor="white", linewidth=.35, zorder=3)
        ax.text(x, 1.035, "median %.1f s; p90 %.1f s\n>180 s: %s/24" % (statistics.median(values), percentile(values, .9), sum(v > 180 for v in values)),
                transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=10, color=COLORS[arm])
    ax.axhline(180, color="#BF3945", ls="--", lw=1.5)
    ax.text(.52, 185, t["threshold"], fontsize=10, color="#BF3945")
    ax.set(xlim=(.5, 2.5), ylim=(0, 335), xticks=[1, 2], xticklabels=["Before (n=24)", "After (n=24)"], ylabel=t["seconds"])
    ax.set_yticks(range(0, 301, 60))
    ax.grid(axis="y", alpha=.2)
    save(fig, output, "c_m8_timing_b_latency", t["latency_title"], t["latency_footer"])


def plot_judge(rows, output, t):
    fig, ax = plt.subplots(figsize=(10.5, 10))
    fig.subplots_adjust(top=.85, bottom=.14, left=.18, right=.94)
    fig.suptitle(t["judge_title"], x=.18, y=.97, ha="left", fontsize=19)
    fig.text(.18, .91, t["judge_subtitle"], ha="left", fontsize=10)
    for i, row in enumerate(rows):
        color = "#BF3945" if row["highlighted"] else "#247BA0"
        ax.hlines(i, 0, row["difference"], color=color, alpha=.45, lw=1.3)
        ax.scatter(row["difference"], i, color=color, s=60 if row["highlighted"] else 32, zorder=3)
        ax.annotate("%+g" % row["difference"] if row["difference"] else "0", (row["difference"], i),
                    xytext=(-8 if row["difference"] < 0 else 8, 0), textcoords="offset points",
                    ha="right" if row["difference"] < 0 else "left", va="center", fontsize=9, color=color)
    ax.axvline(0, color="#596572", lw=1)
    ax.set(yticks=range(24), yticklabels=["%s run%s" % (r["case"], r["run"]) for r in rows],
           xlim=(-75, 48), ylim=(23.7, -1), xlabel=t["judge_x"])
    highlight_index = next(i for i, r in enumerate(rows) if r["highlighted"])
    highlight = rows[highlight_index]
    ax.get_yticklabels()[highlight_index].set_color("#BF3945")
    ax.get_yticklabels()[highlight_index].set_weight("bold")
    fig.text(.18, .875, "BB01 run1: %g → %g (%+g)" % (highlight["before"], highlight["after"], highlight["difference"]),
             color="#BF3945", fontsize=11)
    ax.grid(axis="x", alpha=.2)
    save(fig, output, "d_judge_paired_difference", t["judge_title"], t["judge_footer"])


def write_readme(output, sources, font, recall, latency, pairs, snapshot):
    missing = [r for r in recall if r["status"] != "ok"]
    table = "\n".join("| `%s` | `%s` | `%s` |" % (s["path"], s["commit"], s["sha256"]) for s in sources.values())
    missing_text = "本次三版本的五格統計均有提供，無缺格。" if not missing else "\n".join("- `%s / %s`：%s；CSV 數值留空，圖不連接缺點。" % (r["version"], r["metric"], r["status"]) for r in missing)
    font_text = ("使用系統中文字型 `%s`（`%s`），已檢查圖中文字的 CJK 字形覆蓋。" % (font["family"], font["path"])) if not font["fallback"] else "找不到涵蓋圖中文字的系統中文字型（或指定 --english），本次使用英文標籤與 DejaVu Sans。"
    values = {arm: [r["wall_s"] for r in latency if r["arm"] == arm] for arm in ("before", "after")}
    diffs = [r["difference"] for r in pairs]
    highlight = next(r for r in pairs if r["highlighted"])
    readme = f"""# Assignment 3 報告圖表

只讀已 commit 的五份統計文件，未跑模型、評審或回答，未讀隱藏題目、盲測集或任何 B 判定分支。`make_figures.py` 從 Git blob 讀取固定快照，不採用來源工作檔的未提交變更，也不重新計算正式 metrics。

## 來源與重現

來源快照：`{snapshot}`。下表 commit 是各來源在該快照以前最後一次修改的 commit；圖中的程式版本標籤不是統計文件的 commit。

| 來源檔（相對 repo） | 來源檔 commit | blob 內容 SHA-256 |
|---|---|---|
{table}

生成環境：Python {platform.python_version()}、matplotlib {matplotlib.__version__}、Agg 後端。{font_text}

從 repo 根目錄執行（依賴可放在 repo 外的虛擬環境）：

```sh
python3 -m venv /tmp/a3-report-figures
/tmp/a3-report-figures/bin/python -m pip install matplotlib==3.9.4
/tmp/a3-report-figures/bin/python ai_progress/ASSIGNMENT3/report_figures/make_figures.py
```

預設 `--source-ref {SOURCE_REF}`，輸出到腳本所在目錄；可用 `--output-dir /tmp/a3-report-preview` 產生副本。`--english` 可強制英文。字型、作業系統或 matplotlib 版本不同可能改變 PNG 排版；CSV 的統計值由固定 Git 快照決定。PNG 為 200 dpi。所有 CSV 都有來源檔、來源 commit、快照及欄位定位，原始數值不先四捨五入；圖上的比例／摘要為顯示精度。

## 圖清單與計算方式

### (a) 隱藏 v3 三版本趨勢

- [a_recall_v3_trend.png](a_recall_v3_trend.png)；[對應 CSV](a_recall_v3_trend.csv)，15 列。
- 各版本分別取自己的 `RECALL_V3_<ref>.md` 中 `## 1. 摘要` 的同名欄與五行：偵測率（預期驗證器）、V1、V4、控制組誤判、偵測後修正成功。不解析逐執行明細，也不讀題目檔。
- 百分比 = 原表分子／原表分母；分子、分母與原儲存格文字均保留在 CSV。修正成功是條件於已偵測的成功率，不能改用全部正例或全部執行作分母，也不用 `status=repaired` 代替成功。
- {missing_text} 若將來來源缺格，CSV 留空、圖上標示未提供；分母 0 時比例留空，不當成 0%。
- 版本開發歷程統計僅作描述；不據此估計因果改善或視為獨立正式驗證。

### (b) 正式回歸 M5 After 分布

- [b_m5_after_distribution.png](b_m5_after_distribution.png)；[對應 CSV](b_m5_after_distribution.csv)，5 列總分布＋15 列 V 規則 UNKNOWN 分布。
- 左圖：`metrics.json` 的 `summary.arms.after.M5.final` 提供 PASS 17、VIOLATION 0、UNKNOWN 200；將 UNKNOWN 換成 `m5_reasons.json` After 各列 `final.primary` 合計：AMBIGUOUS 117、OUT_OF_SCOPE 42、MISSING_DATA 41，合計仍為 217 個驗證項目。
- 右圖只畫 UNKNOWN，依 `final.by_verifier` 加總 V1–V5 × 三原因（合計 200）；不推估各 V 的 PASS 數。CSV 的右圖 ratio 分母是所有 UNKNOWN 200，不是各 V 自己的總數。
- 這是 24 列回覆中的驗證項目計數；初稿與定稿一致，只用定稿，不能相加成兩批。Before flag off 不適用，未當作零畫入。

### (c) M8 計時 B 延遲

- [c_m8_timing_b_latency.png](c_m8_timing_b_latency.png)；[對應 CSV](c_m8_timing_b_latency.csv)，48 列。
- 唯一觀測值來源是 `metrics.json` 的 `rows[].wall_s`，依裁定 7 代表 manifest 的 monotonic `elapsed_s`（計時 B），**不使用受睡眠污染的 `latency_s` 計時 A**。
- 每組 24 個點＝12 題各兩輪；BB06 的每列含兩個對話 turn。箱形圖使用中位數、四分位與 1.5 IQR 鬚線；全部觀測點都疊加，沒有刪除離群點。水平線為 180 秒。
- Before 中位 {statistics.median(values['before']):.3f} 秒、p90 {percentile(values['before'], .9):.3f} 秒；After 中位 {statistics.median(values['after']):.3f} 秒、p90 {percentile(values['after'], .9):.3f} 秒。p90 使用排序後 `(n−1)×0.9` 線性內插，並核對已存 summary。超過 180 秒：Before {sum(v > 180 for v in values['before'])}/24、After {sum(v > 180 for v in values['after'])}/24。

### (d) Judge 24 對配對差

- [d_judge_paired_difference.png](d_judge_paired_difference.png)；[對應 CSV](d_judge_paired_difference.csv)，24 列。
- `metrics.json` 的 `pairs` 依 `(case, run)` 連接 Before／After，且逐列核對 `rows`。取 `judge.total_100` 含註記版，差值 = After − Before，未使用四捨五入後的兩臂平均相減。
- 全部 48 列的 `judge_without_note.total_100` 都與含註記版相同、`identical_input=true` 且無註記；CSV 另保留去註記兩邊分數與差值，圖只畫一次。沿用評審結果不算額外獨立評分。
- BB01 run1 以紅色標示：Before {highlight['before']:g}、After {highlight['after']:g}、差值 {highlight['difference']:+g}。配對差平均 {statistics.mean(diffs):.8f}、中位 {statistics.median(diffs):g}；{sum(v < 0 for v in diffs)} 負、{sum(v > 0 for v in diffs)} 正、{sum(v == 0 for v in diffs)} 零。
- 24 對來自 12 題各兩輪，不是 24 個獨立題目；未作顯著性檢定或新增結論。評審分數也不代替 M1–M3 的盲化 AI 判定。

## 執行核對

腳本檢查 48 列／24 對唯一性、兩組各 24 列成功、M5 來源逐列與摘要相符、UNKNOWN 原因及 V 規則加總、兩種 judge 變體同分、計時 B 中位與 p90 相符。缺漏／重複／不符時停止；RECALL 缺格依要求留空，不推估。此工具只繪圖，不呼叫任何模型或修改正式統計。
"""
    (output / "README.md").write_text(readme, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-ref", default=SOURCE_REF)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--english", action="store_true")
    args = parser.parse_args()
    repo = Path(git(Path(__file__).resolve().parent, "rev-parse", "--show-toplevel").decode().strip())
    snapshot = git(repo, "rev-parse", "--verify", args.source_ref + "^{commit}").decode().strip()
    blobs, sources = {}, {}
    for path in (METRICS, REASONS, *RECALL.values()):
        blobs[path], sources[path] = read_source(repo, snapshot, path)
    metrics, reasons = json.loads(blobs[METRICS]), json.loads(blobs[REASONS])
    recall = [row for v in VERSIONS for row in recall_rows(blobs[RECALL[v]].decode("utf-8"), v, sources[RECALL[v]])]
    dist, latency, pairs = formal_rows(metrics, reasons, sources)
    t, font = choose_font(args.english)
    plt.rcParams.update({"font.family": [font["family"], "DejaVu Sans"], "font.size": 11,
                         "axes.unicode_minus": False, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.axisbelow": True})
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("a_recall_v3_trend", recall), ("b_m5_after_distribution", dist),
                       ("c_m8_timing_b_latency", latency), ("d_judge_paired_difference", pairs)):
        write_csv(args.output_dir / (name + ".csv"), rows)
    plot_recall(recall, args.output_dir, t)
    plot_m5(dist, args.output_dir, t)
    plot_latency(latency, args.output_dir, t)
    plot_judge(pairs, args.output_dir, t)
    write_readme(args.output_dir, sources, font, recall, latency, pairs, snapshot)
    print(json.dumps({"snapshot": snapshot, "font": font, "figures": 4,
                      "csv_rows": [len(recall), len(dist), len(latency), len(pairs)]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
