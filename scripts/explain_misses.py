"""Show how each failed coding answer differs from the key.

Usage: python3 -m scripts.explain_misses results/published/<model>.jsonl
"""

import json
import sys

import reference
from grading import extract_code, grade, run_code, same
from tasks import CODE

TASKS = {t["prompt"]: t for t in CODE}


def explain(task, text, show=2):
    """Run one case at a time, so one crash doesn't hide the other cases."""
    solve, source, bad = getattr(reference, task["id"]), extract_code(text), []
    for case in task["cases"]:
        want = json.loads(json.dumps(solve(*case)))
        got = run_code(source, task["id"], [case])
        if got is None or not same(got[0], want):
            bad.append((case, "crashed" if got is None else got[0], want))
    print(f"{len(bad)} of {len(task['cases'])} cases differ")
    for case, got, want in sorted(bad, key=lambda b: len(str(b[0])))[:show]:
        print(f"  in   {str(case)[:300]}\n  got  {str(got)[:200]}\n  want {str(want)[:200]}")


if __name__ == "__main__":
    for row in map(json.loads, open(sys.argv[1])):
        task = TASKS.get(row["prompt"])
        if task and row["finish"] != "length" and not grade(task, row["text"]):
            print(f"== {task['id']}, pass {row['pass']}")
            explain(task, row["text"])
