"""Exercise the public CLI across independent terminal processes."""

import json
import sqlite3
from contextlib import closing

from test_cli import run_lab


def test_lab_end_to_end(tmp_path):
    def cli(*args, answers="", code=0):
        result = run_lab(tmp_path, *args, answers=answers)
        assert result.returncode == code, (args, result.stdout, result.stderr)
        return result.stdout + result.stderr

    path = tmp_path / "lab.yaml"
    cli("init", answers="Lab\n192.168.56.10\n0.0.0.0/0\ny\n", code=1)
    assert not path.exists()
    cli("init", answers="Lab\n192.168.56.10\n192.168.56.0/24\ny\n")
    original = path.read_bytes()
    cli("init", code=1)
    assert path.read_bytes() == original
    assert "192.168.56.10" in cli("config")
    assert "Unconfirmed" in cli("status")
    cli("confirm", answers="y\nn\n", code=1)
    cli("session", "start", code=1)
    cli("confirm", answers="y\ny\n")
    assert "Manually confirmed" in cli("status")
    cli("session", "start")
    cli("session", "start", code=1)
    assert "#1 Active" in cli("session", "history")
    cli("session", "stop")
    cli("config", "--edit", answers="\n192.168.56.11\n\ny\n")
    cli("session", "start", code=1)
    cli("confirm", answers="y\ny\n")
    cli("session", "start")
    cli("session", "stop")
    history = cli("session", "history")
    assert history.index("#2 Stopped") < history.index("#1 Stopped")
    with closing(sqlite3.connect(tmp_path / "lab.sqlite3")) as db:
        rows = db.execute("SELECT settings, started, stopped FROM sessions ORDER BY id").fetchall()
        assert [json.loads(row[0])["target"] for row in rows] == ["192.168.56.10", "192.168.56.11"]
        assert all(start and stop for _, start, stop in rows)
    with path.open("a") as file:
        file.write("target: 192.168.56.12\n")
    for command in (("config",), ("status",), ("confirm",), ("session", "start")):
        assert "Duplicate lab field" in cli(*command, code=1)
