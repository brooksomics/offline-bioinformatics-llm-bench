"""Decide whether a reply is right. Model-written code runs in the macOS sandbox."""

import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import reference

CODE_TIMEOUT = 20
# Not "__main__", so a model's own demo or tests do not run and cannot fail a correct function
DRIVER = """import json, sys
source, name, cases = json.load(sys.stdin)
space = {"__name__": "answer"}
exec(source, space)
print("\\n@@" + json.dumps([space[name](*c) for c in cases]))"""
PYTHON = shutil.which("python3", path="/opt/homebrew/bin:/usr/local/bin:/usr/bin")
# lsopen, mach-lookup and process-fork: otherwise code can ask macOS to start a program outside the sandbox.
# sysctl-read: otherwise it can read this process's environment. The repo folder holds the answer key.
SANDBOX = (
    "(version 1)(allow default)(deny network*)(deny process-fork)(deny signal)(deny lsopen)(deny mach-lookup)"
    '(deny sysctl-read)(deny file-write*)(allow file-write* (literal "/dev/null"))'
    f'(deny file-read* (subpath "{Path.home().resolve()}") (subpath "{Path(__file__).resolve().parent}"))'
)


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else ""


def run_code(source, name, cases):
    """Run untrusted code with no network, no writes and no home folder. None if it breaks."""
    cmd = ["sandbox-exec", "-p", SANDBOX, "/usr/bin/env", "-i", PYTHON, "-I", "-c", DRIVER]
    try:
        out = subprocess.run(
            cmd, input=json.dumps([source, name, cases]), capture_output=True, text=True, timeout=CODE_TIMEOUT, cwd="/"
        ).stdout
        return json.loads(out.rpartition("\n@@")[2])
    except (subprocess.TimeoutExpired, ValueError):
        return None


def check_sandbox():
    """Stop before asking anything if the answers could not be graded."""
    ready = sys.version_info >= (3, 12) and shutil.which("sandbox-exec") and PYTHON
    if not ready or run_code("def one(): return 1", "one", [[]]) != [1]:
        sys.exit(
            "Cannot run model-written code here. This needs macOS, Python 3.12+, a python3 from Homebrew or Apple, "
            "and a terminal that is not itself inside a sandbox (some coding agents' terminals are)."
        )


def same(got, want):
    if isinstance(want, float) and isinstance(got, (int, float)):
        return math.isclose(got, want, rel_tol=1e-6)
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
