from pathlib import Path

import pytest

import grading
import reference
from tasks import CODE

TASK = next(t for t in CODE if t["id"] == "cigar_to_bed")
GOOD = (
    "```python\nimport re\ndef cigar_to_bed(pos, cigar):\n    if cigar == '*': return None\n"
    "    n = sum(int(a) for a, b in re.findall(r'(\\d+)([MDN=X])', cigar))\n    return (pos - 1, pos - 1 + n)\n```"
)


def test_extract_code_takes_the_last_block():
    assert grading.extract_code("```python\na\n```\ntext\n```py\nb\n```") == "b\n"
    assert grading.extract_code("no code") == ""


def test_correct_code_passes_and_wrong_code_fails():
    assert grading.grade(TASK, GOOD)
    assert not grading.grade(TASK, GOOD.replace("pos - 1 + n", "pos + n"))
    assert not grading.grade(TASK, "```python\nraise SystemExit(0)\n```")
    assert not grading.grade(TASK, "I can't help")


def test_infinite_loop_is_a_failure(monkeypatch):
    monkeypatch.setattr(grading, "CODE_TIMEOUT", 1)
    assert not grading.grade(TASK, "```python\nwhile True: pass\n```")


@pytest.mark.parametrize(
    "body",
    [
        "open('/private/tmp/bench_escape', 'w')",
        "__import__('socket').create_connection(('1.1.1.1', 443), 2)",
        f"__import__('os').listdir('{Path.home()}')",
    ],
)
def test_sandbox_blocks_escape(body):
    assert grading.run_code("", "len", [["a"]]) == [1]
    assert grading.run_code(body, "len", [["a"]]) is None


def test_reference_solutions_pass_their_own_grader():
    source = Path(reference.__file__).read_text()
    for t in CODE:
        assert grading.grade(t, f"```python\n{source}\n```"), t["id"]


def test_numeric_grading():
    task = {"id": "x", "kind": "qa", "answer": 0.1654, "tol": 0.01}
    assert grading.grade(task, "so 3 of 5\n**ANSWER: 0.165**")
    assert grading.grade(task, "ANSWER: 9\nwait\nANSWER: 0.1654")
    assert not grading.grade(task, "ANSWER: 0.2")
    assert not grading.grade(task, "0.1654")
    assert grading.grade(task | {"answer": 48828}, "ANSWER: 48,828")
