import json

import pytest

from lab_sessions import session_history, start_session, stop_session
from lab_storage import load_config, update_config
from test_cli import run_lab


def test_session_lifecycle(tmp_path):
    path = tmp_path / "lab.yaml"
    assert "No sessions" in run_lab(tmp_path, "session", "history").stdout
    run_lab(tmp_path, "init", answers="Lab\n192.168.56.10\n192.168.56.0/24\ny\n")
    blocked = run_lab(tmp_path, "session", "start")
    assert blocked.returncode == 1
    assert "lab confirm" in blocked.stderr
    assert not session_history(path)
    run_lab(tmp_path, "confirm", answers="y\ny\n")
    started = run_lab(tmp_path, "session", "start")
    assert started.returncode == 0, started.stderr
    with pytest.raises(ValueError, match="already active"):
        start_session(path)
    assert "Active" in run_lab(tmp_path, "session", "history").stdout
    update_config(path, load_config(path), target="192.168.56.11")
    assert run_lab(tmp_path, "session", "stop").returncode == 0
    with pytest.raises(ValueError, match="lab confirm"):
        start_session(path)
    with pytest.raises(ValueError, match="No active"):
        stop_session(path)
    run_lab(tmp_path, "confirm", answers="y\ny\n")
    assert start_session(path) == 2
    path.unlink()
    assert stop_session(path) == 2
    newer, older = session_history(path)
    assert json.loads(older["settings"])["target"] == "192.168.56.10"
    assert json.loads(newer["settings"])["target"] == "192.168.56.11"
    assert older["started"] <= older["stopped"]
    assert "#2 Stopped" in run_lab(tmp_path, "session", "history").stdout
