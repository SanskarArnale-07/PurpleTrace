import subprocess
import sys
from pathlib import Path

import pytest

from lab_safety import require_confirmation
from lab_storage import load_config, update_config


def run_lab(directory, *args, answers=""):
    return subprocess.run(
        [sys.executable, str(Path(__file__).resolve().with_name("main.py")), "lab", *args],
        cwd=directory, input=answers, capture_output=True, text=True, timeout=20,
    )


def test_lab_workflow(tmp_path):
    path = tmp_path / "lab.yaml"
    result = run_lab(tmp_path, "init", answers="Lab\n192.168.56.10\n192.168.56.0/24\ny\n")
    assert result.returncode == 0, result.stderr
    original = path.read_bytes()
    assert run_lab(tmp_path, "init").returncode == 1
    assert "Lab" in run_lab(tmp_path, "config").stdout
    status = run_lab(tmp_path, "status")
    assert status.returncode == 0
    for label in ("Manually configured", "192.168.56.10", "Verified locally", "Unverified"):
        assert label in status.stdout
    edit = "Renamed\n\n\n"
    assert run_lab(tmp_path, "config", "--edit", answers=edit + "n\n").returncode == 0
    assert path.read_bytes() == original
    saved = run_lab(tmp_path, "config", "--edit", answers=edit + "y\n")
    assert saved.returncode == 0, saved.stderr
    assert load_config(path).name == "Renamed"


def test_status_errors(tmp_path):
    assert "lab init" in run_lab(tmp_path, "status").stderr
    path = tmp_path / "lab.yaml"
    path.write_text("name: [")
    result = run_lab(tmp_path, "status")
    assert result.returncode == 1
    assert "Invalid YAML" in result.stderr
    assert "Verified locally" not in result.stdout


def test_invalid_target(tmp_path):
    result = run_lab(tmp_path, "init", answers="Lab\n10.0.0.1\n192.168.56.0/24\n")
    assert result.returncode == 1
    assert "outside" in result.stderr
    assert not (tmp_path / "lab.yaml").exists()


def test_confirmation_lifecycle(tmp_path):
    path = tmp_path / "lab.yaml"
    run_lab(tmp_path, "init", answers="Lab\n192.168.56.10\n192.168.56.0/24\ny\n")
    original = path.read_bytes()
    with pytest.raises(ValueError, match="lab confirm"):
        require_confirmation(path)
    for answer in ("y\nn\n", "\ny\n"):
        result = run_lab(tmp_path, "confirm", answers=answer)
        assert result.returncode == 1
        with pytest.raises(ValueError, match="lab confirm"):
            require_confirmation(path)
    result = run_lab(tmp_path, "confirm", answers="y\ny\n")
    assert result.returncode == 0, result.stderr
    assert require_confirmation(path) == load_config(path)
    assert "Manually confirmed" in run_lab(tmp_path, "status").stdout
    assert original == path.read_bytes()
    path.write_bytes(original.replace(b"56.10", b"56.11"))
    with pytest.raises(ValueError, match="lab confirm"):
        require_confirmation(path)
    assert "Unconfirmed" in run_lab(tmp_path, "status").stdout
    run_lab(tmp_path, "confirm", answers="y\ny\n")
    update_config(path, require_confirmation(path), name="Changed")
    with pytest.raises(ValueError, match="lab confirm"):
        require_confirmation(path)
