"""The real request, save and grade path against a small fake server that knows the answers."""

import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import bench
import lookup
import reference
from tasks import CODE, QA

KEY = f"```python\n{Path(reference.__file__).read_text()}\n```"
RIGHT = {t["prompt"]: KEY for t in CODE} | {t["prompt"]: f"ANSWER: {t['answer']}" for t in QA}
RIGHT |= {t["prompt"]: f"ANSWER: {(t['answers'] or ['UNKNOWN'])[0]}" for t in lookup.ITEMS}


@pytest.fixture
def server(monkeypatch, tmp_path):
    seen, state = [], {"answers": RIGHT, "finish": "stop", "error": None}

    class Fake(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            text = state["answers"].get(body["messages"][0]["content"], "hello")
            choice = {"message": {"content": text}, "finish_reason": state["finish"]}
            out = state["error"] or {"choices": [choice], "usage": {"completion_tokens": 70}}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(out).encode())

        def log_message(self, *args):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setattr(bench, "URL", f"http://127.0.0.1:{httpd.server_port}/")
    monkeypatch.setattr(bench, "RESULTS", tmp_path)
    monkeypatch.setattr(bench, "load", lambda *a: None)
    yield seen, state
    httpd.shutdown()


def test_right_answers_score_100(server, tmp_path, capsys):
    seen, _ = server
    bench.main(["m/one", "--max-tokens", "500"])
    out = capsys.readouterr().out
    assert "score 100 (code 100, qa 100)" in out and "missed: none" in out
    assert {(b["model"], b["max_tokens"]) for b in seen} == {("m/one", 500)}
    rows = [json.loads(x) for x in (tmp_path / "m_one.jsonl").read_text().splitlines()]
    assert {(r["tokens"], r["finish"]) for r in rows} == {(70, "stop")}
    assert {r["prompt"]: r["text"] for r in rows} == {t["prompt"]: RIGHT[t["prompt"]] for t in CODE + QA}


def test_wrong_answers_score_0(server, capsys):
    server[1]["answers"] = {}
    bench.main(["m/one"])
    assert "score 0 (code 0, qa 0)" in capsys.readouterr().out


def test_lookup_asks_every_item_twice(server, monkeypatch, capsys):
    for name in ("CODE", "QA"):
        monkeypatch.setattr(bench, name, getattr(bench, name))
    lookup.main(["m/one"])
    assert "right 100%" in capsys.readouterr().out
    assert len(server[0]) == 1 + 2 * len(lookup.ITEMS)


@pytest.mark.parametrize("change", [{"error": {"error": {"message": "model crashed"}}}, {"finish": "error"}])
def test_a_server_error_stops_the_run_and_is_not_saved(server, tmp_path, change):
    server[1].update(change)
    with pytest.raises(SystemExit, match="m/one"):
        bench.main(["m/one"])
    assert not list(tmp_path.glob("*.jsonl")) or not (tmp_path / "m_one.jsonl").read_text()


def test_a_half_written_line_is_asked_again(server, tmp_path):
    bench.main(["m/one"])
    path = tmp_path / "m_one.jsonl"
    path.write_text(path.read_text()[:-40])
    server[0].clear()
    bench.main(["m/one"])
    assert len(server[0]) == 2, "the speed check and the damaged answer"


def test_published_answers_are_not_mistaken_for_a_readers_own():
    cmd = ["git", "ls-files", "results"]
    tracked = subprocess.run(cmd, capture_output=True, text=True, cwd=Path(bench.__file__).parent).stdout.split()
    assert tracked and all(p.startswith("results/published/") for p in tracked)
