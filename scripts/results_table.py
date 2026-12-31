"""Rewrite the tables in docs/RESULTS.md from the saved answers: python3 -m scripts.results_table"""

import json
from collections import Counter, defaultdict
from pathlib import Path

import bench
import lookup
from grading import grade
from tasks import CODE, QA

PUBLISHED = bench.RESULTS / "published"  # not a reader's own runs, which land in results/
DOC = Path(__file__).parents[1] / "docs" / "RESULTS.md"
START, END = "<!-- tables start -->", "<!-- tables end -->"
TASKS = {t["prompt"]: t for t in CODE + QA}
ITEMS = {t["prompt"]: t for t in lookup.ITEMS}
# label, results file, tokens per second on a single request
RUNS = [
    ("Muse Glimmer 1.5, medium", "glimmer-mlx-medium", 14),
    ("Muse Glimmer 1.5, low", "glimmer-mlx-low", 14),
    ("Muse Glimmer 1.5, default (xhigh)", "muse-glimmer-1.5-30b-mlx", 14),
    ("Qwen4-35B-A3B, xhigh", "qwen4-xhigh", 40),
    ("Qwen4-35B-A3B, default (high)", "qwen4-35b-a3b", 40),
    ("Qwen4-35B-A3B, low", "qwen4-low", 40),
]


def full_passes(name):
    passes = defaultdict(list)
    for (prompt, n), row in bench.saved(PUBLISHED / f"{name}.jsonl").items():
        if prompt in TASKS:
            task = TASKS[prompt]
            passes[n].append({**row, "kind": task["kind"], "ok": grade(task, row["text"])})
    return [rows for _, rows in sorted(passes.items()) if len(rows) == len(TASKS)]


def score_row(label, passes, speed):
    each = [bench.summarize(label, speed, rows) for rows in passes]
    rows = [r for p in passes for r in p]
    right = {
        k: f"{sum(r['ok'] for r in rows if r['kind'] == k)}/{sum(r['kind'] == k for r in rows)}" for k in ("code", "qa")
    }
    mean = sum(s["score"] for s in each) / len(each)
    seconds = sum(s["sec_per_answer"] for s in each) / len(each)
    scores = ", ".join(f"{s['score']:.0f}" for s in each)
    return f"| {label} | {mean:.0f} | {scores} | {right['code']} | {right['qa']} | {seconds:.0f} |"


def misses(passes):
    bad = Counter(r["id"] + ("*" if r["finish"] == "length" else "") for p in passes for r in p if not r["ok"])
    return ", ".join(f"{k} x{n}" for k, n in bad.most_common()) or "none"


def lookup_row(label, name, speed):
    rows = [json.loads(line) for line in (PUBLISHED / "lookup" / f"{name}.jsonl").read_text().splitlines()]
    graded = [(ITEMS[r["prompt"]], lookup.grade(ITEMS[r["prompt"]], r["text"])) for r in rows]
    real = [g for item, g in graded if item["answers"]]
    fake = [g for item, g in graded if not item["answers"]]
    seconds = sum(r["tokens"] for r in rows) / len(rows) / speed
    share = f"{real.count('right')}/{len(real)} ({100 * real.count('right') / len(real):.0f}%)"
    counts = " | ".join(str(real.count(k)) for k in ("unknown", "no answer", "wrong"))
    return f"| {label} | {share} | {counts} | {fake.count('wrong')}/{len(fake)} | {seconds:.0f} |"


def table(headings, rows):
    return "\n".join([f"| {' | '.join(headings)} |", "|---" * len(headings) + "|", *rows])


def tables():
    runs = [(label, name, speed, full_passes(name)) for label, name, speed in RUNS]
    seconds = "Seconds per answer"
    return "\n\n".join(
        [
            "### Coding and general questions",
            table(
                ["Setting", "Score", "Each pass", "Coding", "General", seconds],
                [score_row(label, passes, speed) for label, _, speed, passes in runs],
            ),
            "What each setting missed (* = cut off at the token limit):",
            table(["Setting", "Missed"], [f"| {label} | {misses(passes)} |" for label, _, _, passes in runs]),
            "### Offline lookups",
            table(
                ["Setting", "Right", "Said unknown", "No answer", "Wrong", "Fell for invented items", seconds],
                [lookup_row(label, name, speed) for label, name, speed, _ in runs],
            ),
        ]
    )


if __name__ == "__main__":
    before, _, rest = DOC.read_text().partition(START)
    DOC.write_text(f"{before}{START}\n\n{tables()}\n\n{END}{rest.partition(END)[2]}")
