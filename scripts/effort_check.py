"""Does the effort setting reach a loaded model? python3 -m scripts.effort_check <model>

With randomness off, two levels that print the same hash are the same setting.
"""

import hashlib
import json
import sys
import urllib.error
import urllib.request

import bench
from tasks import QA

PROMPT = next(t["prompt"] for t in QA if t["id"] == "samtools_filter")


def first_words(model, effort):
    body = {"model": model, "messages": [{"role": "user", "content": PROMPT}], "max_tokens": 160, "temperature": 0}
    if effort:
        body["reasoning_effort"] = effort
    req = urllib.request.Request(bench.URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            message = json.load(resp)["choices"][0]["message"]
    except urllib.error.HTTPError as e:
        return f"rejected: {e.read()[:200]}"
    return (message.get("reasoning_content") or "") + (message.get("content") or "")


if __name__ == "__main__":
    for level in ("", "low", "medium", "high", "xhigh"):
        text = first_words(sys.argv[1], level)
        print(f"{level or 'default':8} {hashlib.sha256(text.encode()).hexdigest()[:8]}  {text[:70]!r}", flush=True)
