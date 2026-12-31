import io
import json
import subprocess

import pytest

import bench
from tasks import CODE, QA


def test_summary_and_choice():
    rows = [
        {"kind": "code", "ok": True, "tokens": 100},
        {"kind": "code", "ok": False, "tokens": 300},
        {"kind": "qa", "ok": True, "tokens": 200},
    ]
    s = bench.summarize("m", 50.0, rows)
    assert (s["code"], s["qa"], s["score"], s["sec_per_answer"]) == (50, 100, 75, 4)
    a, b, c = (
        {"model": m, "score": x, "sec_per_answer": t}
        for m, x, t in [("slow", 90, 60), ("fast", 86, 10), ("bad", 60, 1)]
    )
    assert bench.choose([a, b, c]) == "fast"
    assert bench.choose([a | {"score": 95}, b, c]) == "slow"


def fake_lm(monkeypatch, tmp_path, fail_at=None, finish="stop"):
    asked = []

    def ask(model, prompt):
        asked.append(prompt)
        if len(asked) == fail_at:
            raise OSError("LM Studio restarted")
        return {"text": "ANSWER: 1", "tokens": 10, "seconds": 1.0, "finish": finish}

    monkeypatch.setattr(bench, "RESULTS", tmp_path)
    monkeypatch.setattr(bench, "load", lambda model, workers: None)
    monkeypatch.setattr(bench, "ask", ask)
    return asked


def test_main_saves_every_reply_and_reports(monkeypatch, tmp_path, capsys):
    fake_lm(monkeypatch, tmp_path)
    bench.main(["m/one", "--repeats", "2"])
    saved = (tmp_path / "m_one.jsonl").read_text().splitlines()
    assert len(saved) == 2 * len(CODE + QA)
    assert "m/one" in capsys.readouterr().out


def test_interrupted_run_picks_up_where_it_stopped(monkeypatch, tmp_path):
    fake_lm(monkeypatch, tmp_path, fail_at=6)
    with pytest.raises(OSError):
        bench.main(["m/one", "--repeats", "1", "--workers", "1"])
    kept = len((tmp_path / "m_one.jsonl").read_text().splitlines())
    assert kept >= 4
    asked = fake_lm(monkeypatch, tmp_path)
    bench.main(["m/one", "--repeats", "1", "--workers", "1"])
    assert len(asked) == 1 + len(CODE + QA) - kept
    rows = [json.loads(x) for x in (tmp_path / "m_one.jsonl").read_text().splitlines()]
    assert sorted(r["id"] for r in rows) == sorted(t["id"] for t in CODE + QA)


def test_load_failure_shows_the_reason(monkeypatch):
    def run(cmd, **kwargs):
        failed = cmd[1] == "load"
        return subprocess.CompletedProcess(cmd, int(failed), "", "insufficient system resources" if failed else "")

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(SystemExit, match="insufficient system resources"):
        bench.load("m/one", 1)


def fake_http(monkeypatch):
    sent = []
    reply = {"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}], "usage": {"completion_tokens": 1}}

    def urlopen(req, timeout):
        sent.append(json.loads(req.data) | {"url": req.full_url, "auth": req.get_header("Authorization")})
        return io.BytesIO(json.dumps(reply).encode())

    monkeypatch.setattr(bench.urllib.request, "urlopen", urlopen)
    return sent


def test_effort_suffix_reaches_the_request_but_not_the_model_name(monkeypatch):
    sent = fake_http(monkeypatch)
    bench.ask("m/one@low", "q")
    bench.ask("m/one", "q")
    assert (sent[0]["model"], sent[0]["reasoning_effort"]) == ("m/one", "low")
    assert sent[1]["model"] == "m/one" and "reasoning_effort" not in sent[1]


def test_load_ignores_the_effort_suffix(monkeypatch):
    calls = []
    ok = subprocess.CompletedProcess([], 0, "", "")
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: calls.append(cmd) or ok)
    bench.load("m/one@low", 1)
    assert calls[-1][2] == calls[-1][-1] == "m/one"


def test_openrouter_models_go_to_openrouter_and_local_ones_never_do(monkeypatch):
    sent = fake_http(monkeypatch)
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    bench.load("openrouter/meta/x", 1)
    bench.ask("openrouter/meta/x", "q")
    bench.ask("m/one", "q")
    assert (sent[0]["model"], sent[0]["auth"]) == ("meta/x", "Bearer k")
    assert sent[0]["url"].startswith("https://openrouter.ai/")
    assert sent[1]["url"].startswith("http://localhost:") and sent[1]["auth"] is None


def test_tests_cannot_reach_lm_studio():
    with pytest.raises(AssertionError, match="test tried to run"):
        bench.load("m/one", 1)


def test_a_higher_limit_reasks_only_cut_off_answers_and_replaces_them(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(bench, "MAX_TOKENS", 10)
    fake_lm(monkeypatch, tmp_path, finish="length")
    bench.main(["m/one", "--max-tokens", "10"])
    asked = fake_lm(monkeypatch, tmp_path)
    bench.main(["m/one", "--max-tokens", "10"])
    assert len(asked) == 1, "same limit: only the speed check"
    asked = fake_lm(monkeypatch, tmp_path)
    capsys.readouterr()
    bench.main(["m/one", "--max-tokens", "99"])
    assert len(asked) == 1 + len(CODE + QA)
    assert "*" not in capsys.readouterr().out.split("missed:")[1].split("\n")[0], "old cut-off answers are replaced"
