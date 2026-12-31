"""Score local LM Studio models on tasks with known answers. Usage: see README.md."""

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from time import monotonic

from grading import check_sandbox, grade
from tasks import CODE, QA

URL = "http://localhost:1234/v1/chat/completions"
HOSTED = "openrouter/"  # prefix for hosted models; needs OPENROUTER_API_KEY
HOSTED_URL = "https://openrouter.ai/api/v1/chat/completions"
RESULTS = Path(__file__).parent / "results"
MAX_TOKENS = 12000
TIE = 5  # points; about one task in twenty
LOCK = Lock()


def load(name, workers):
    if name.startswith(HOSTED):
        return
    model = name.partition("@")[0]
    context = str(workers * (MAX_TOKENS + 4000))
    for args in (
        ["server", "start"],
        ["unload", "--all"],
        ["load", model, "-y", "-c", context, "--parallel", str(workers), "--identifier", model],
    ):
        out = subprocess.run(["lms", *args], capture_output=True, text=True)
        if out.returncode:
            sys.exit(f"lms {args[0]} failed: {(out.stdout + out.stderr).strip()[-600:]}")


def request(name, prompt):
    model, _, effort = name.partition("@")
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": MAX_TOKENS}
    if effort:
        body["reasoning_effort"] = effort
    url, headers = URL, {"Content-Type": "application/json"}
    if name.startswith(HOSTED):
        body["model"] = model.removeprefix(HOSTED)
        url, headers["Authorization"] = HOSTED_URL, f"Bearer {os.environ['OPENROUTER_API_KEY']}"
    return urllib.request.Request(url, json.dumps(body).encode(), headers)


def ask(name, prompt):
    start = monotonic()
    with urllib.request.urlopen(request(name, prompt), timeout=1800) as resp:
        out = json.load(resp)
    choice = (out.get("choices") or [{}])[0]
    if choice.get("finish_reason") not in ("stop", "length"):  # an error is not a wrong answer
        sys.exit(f"{name} did not answer; run the same command again to continue. It sent: {json.dumps(out)[:600]}")
    return {
        "text": choice["message"]["content"] or "",
        "tokens": out["usage"]["completion_tokens"],
        "seconds": monotonic() - start,
        "finish": choice["finish_reason"],
    }


def summarize(model, tok_s, rows):
    pct = {
        k: 100 * sum(r["ok"] for r in rows if r["kind"] == k) / sum(r["kind"] == k for r in rows)
        for k in ("code", "qa")
    }
    tokens = sum(r["tokens"] for r in rows) / len(rows)
    return {
        "model": model,
        **pct,
        "score": (pct["code"] + pct["qa"]) / 2,
        "tok_s": tok_s,
        "sec_per_answer": tokens / tok_s,
    }


def choose(summaries):
    top = max(s["score"] for s in summaries)
    return min((s for s in summaries if s["score"] >= top - TIE), key=lambda s: s["sec_per_answer"])["model"]


def saved(path):
    """Latest reply per question and pass: a retry with more room replaces a cut-off one."""
    return {(r["prompt"], r["pass"]): r for r in map(json.loads, path.read_text().splitlines())}


def collect(model, args):
    """Ask whatever the results file lacks, saving each reply at once so a crash loses little."""
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{model.replace('/', '_')}.jsonl"
    path.touch()
    text = path.read_text()
    if not text.endswith("\n"):  # a run killed mid-write leaves half a line
        path.write_text(text[: text.rfind("\n") + 1])
    have = {k for k, r in saved(path).items() if r["finish"] != "length" or r["tokens"] >= MAX_TOKENS}
    jobs = [(t, n) for n in range(args.repeats) for t in CODE + QA if (t["prompt"], n) not in have]

    def save(job):
        task, n = job
        row = {"id": task["id"], "pass": n, "prompt": task["prompt"], **ask(model, task["prompt"])}
        with LOCK, path.open("a") as f:
            f.write(json.dumps(row) + "\n")

    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(save, jobs))
    return saved(path).values()


def evaluate(model, args):
    load(model, args.workers)
    solo = ask(model, "Explain how the Benjamini-Hochberg procedure works, in about 300 words.")
    print(f"{model}: {solo['tokens'] / solo['seconds']:.0f} tok/s on a single request", flush=True)
    tasks = {t["prompt"]: t for t in CODE + QA}
    rows = [
        r | {"kind": tasks[r["prompt"]]["kind"], "ok": grade(tasks[r["prompt"]], r["text"])}
        for r in collect(model, args)
        if r["prompt"] in tasks and r["pass"] < args.repeats
    ]
    missed = {r["id"] + ("*" if r["finish"] == "length" else "") for r in rows if not r["ok"]}
    return summarize(model, solo["tokens"] / solo["seconds"], rows), sorted(missed)


def main(argv=None):
    global MAX_TOKENS
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", nargs="+", help="names from `lms ls`; add @low, @high... to set reasoning effort")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS, help="raise it to retry cut-off answers")
    args = ap.parse_args(argv)
    MAX_TOKENS = args.max_tokens
    check_sandbox()
    done = []
    for model in args.models:
        s, failed = evaluate(model, args)
        done.append(s)
        print(
            f"{model}: score {s['score']:.0f} (code {s['code']:.0f}, qa {s['qa']:.0f}), {s['tok_s']:.0f} tok/s, "
            f"{s['sec_per_answer']:.0f} s per answer; missed: {', '.join(failed) or 'none'}",
            flush=True,
        )
    print("* = ran out of tokens\nPick:", choose(done))


if __name__ == "__main__":
    main()
