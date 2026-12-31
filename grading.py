"""Decide whether a reply is right. Model-written code runs in the macOS sandbox."""

import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import reference

CODE_TIMEOUT = 20
PYTHON = shutil.which("python3", path="/opt/homebrew/bin:/usr/local/bin:/usr/bin")
SANDBOX = (
    '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (literal "/dev/null"))'
    f'(deny file-read* (subpath "{Path.home()}"))'
)


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else ""


def run_code(source, name, cases):
    """Run untrusted code with no network, no writes and no home folder. None if it breaks."""
    driver = f"\nimport json, sys\nprint('\\n@@' + json.dumps([{name}(*c) for c in json.load(sys.stdin)]))"
    cmd = ["sandbox-exec", "-p", SANDBOX, "/usr/bin/env", "-i", PYTHON, "-I", "-c", source + driver]
    try:
        out = subprocess.run(
            cmd, input=json.dumps(cases), capture_output=True, text=True, timeout=CODE_TIMEOUT, cwd="/"
        ).stdout
        return json.loads(out.rpartition("\n@@")[2])
    except (subprocess.TimeoutExpired, ValueError):
        return None


def same(got, want):
    if isinstance(want, float) and isinstance(got, (int, float)):
        return math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-9)
    if isinstance(want, list) and isinstance(got, list):
        return len(got) == len(want) and all(map(same, got, want))
    return got == want


def grade(task, text):
    if task["kind"] == "code":
        solve = getattr(reference, task["id"])
        want = json.loads(json.dumps([solve(*c) for c in task["cases"]]))
        return same(run_code(extract_code(text), task["id"], task["cases"]), want)
    found = re.findall(r"ANSWER:[\s*$]*(-?[\d,]*\.?\d+(?:[eE][-+]?\d+)?)", text)
    return bool(found) and math.isclose(float(found[-1].replace(",", "")), task["answer"], rel_tol=task["tol"])
