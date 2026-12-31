"""Model-written code must not get out of the sandbox. Each test first shows the attempt works without it."""

import os
import socket
from pathlib import Path

import pytest

import grading

ANSWER = "\ndef solve(x): return len(x)"
READ_PARENT_ENV = """
import ctypes, os
def solve(x):
    libc, size = ctypes.CDLL(None), ctypes.c_size_t(1 << 20)
    buf, mib = ctypes.create_string_buffer(1 << 20), (ctypes.c_int * 3)(1, 49, os.getppid())
    libc.sysctl(mib, 3, buf, ctypes.byref(size), None, 0)
    return x.encode() in buf.raw
"""


def attempt(body):
    return grading.run_code(body + ANSWER, "solve", [["a"]])


@pytest.fixture
def open_sandbox(monkeypatch):
    def off():
        monkeypatch.setattr(grading, "SANDBOX", "(version 1)(allow default)")

    return off


@pytest.mark.parametrize(
    "body",
    [
        f"__import__('os').listdir('{Path.home()}')",
        f"open('{Path(grading.__file__).parent.resolve() / 'reference.py'}')",
        "__import__('subprocess').run(['/usr/bin/true'])",
        f"__import__('os').kill({os.getpid()}, 0)",
    ],
)
def test_blocked(body, open_sandbox):
    assert attempt(body) is None
    open_sandbox()
    assert attempt(body) == [1]


def test_no_writes(tmp_path, open_sandbox):
    body = f"open('{tmp_path.resolve() / 'escape'}', 'w')"
    assert attempt(body) is None and not list(tmp_path.iterdir())
    open_sandbox()
    assert attempt(body) == [1]


def test_no_network_even_on_this_machine(open_sandbox):
    with socket.create_server(("127.0.0.1", 0)) as server:
        body = f"__import__('socket').create_connection(('127.0.0.1', {server.getsockname()[1]}), 2)"
        assert attempt(body) is None
        open_sandbox()
        assert attempt(body) == [1]


def test_environment_is_empty(monkeypatch):
    monkeypatch.setenv("BENCH_SECRET", "s3cret")
    code = "import os\ndef solve(x): return x in os.environ"
    assert grading.run_code(code, "solve", [["BENCH_SECRET"]]) == [False]


def test_grader_environment_cannot_be_read_back():
    """The grader is the parent process; its environment may hold an API key."""
    name = next(k for k in os.environ if len(k) > 3)
    assert grading.run_code(READ_PARENT_ENV, "solve", [[name]]) in (None, [False])


def test_startup_check(monkeypatch):
    grading.check_sandbox()
    monkeypatch.setattr(grading, "SANDBOX", "(version 1)(deny default)")
    with pytest.raises(SystemExit, match="sandbox"):
        grading.check_sandbox()
