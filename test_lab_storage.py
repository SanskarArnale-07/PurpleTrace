import pytest
import yaml
from pydantic import ValidationError

from lab_config import LabConfig
from lab_storage import load_config, save_config, update_config


@pytest.fixture
def lab():
    return LabConfig(
        name="Ubuntu Lab",
        operating_system="Ubuntu",
        target="192.168.56.10",
        network_mode="host-only",
        permitted_subnet="192.168.56.0/24",
    )


def test_save_and_load(tmp_path, lab):
    path = tmp_path / "lab.yaml"
    save_config(path, lab)
    assert yaml.safe_load(path.read_text()) == lab.model_dump(mode="json")
    assert load_config(path) == lab


def test_existing_file_is_preserved(tmp_path, lab):
    path = tmp_path / "lab.yaml"
    path.write_text("original")
    with pytest.raises(FileExistsError):
        save_config(path, lab)
    assert path.read_text() == "original"


def test_update_and_stale_edit(tmp_path, lab):
    path = tmp_path / "lab.yaml"
    save_config(path, lab)
    updated = update_config(path, lab, name="Second name")
    assert updated.name == "Second name"
    assert updated.target == lab.target
    with pytest.raises(ValueError, match="Reload"):
        update_config(path, lab, name="Stale")
    assert load_config(path) == updated


def test_invalid_update_preserves_file(tmp_path, lab):
    path = tmp_path / "lab.yaml"
    save_config(path, lab)
    with pytest.raises(ValidationError):
        update_config(path, lab, target="192.168.57.10")
    assert load_config(path) == lab


def test_missing_file(tmp_path, lab):
    with pytest.raises(FileNotFoundError):
        update_config(tmp_path / "lab.yaml", lab, name="New")


@pytest.mark.parametrize("content, error", [
    ("name: [", yaml.YAMLError),
    ("name: incomplete", ValidationError),
])
def test_bad_file(tmp_path, content, error):
    path = tmp_path / "lab.yaml"
    path.write_text(content)
    with pytest.raises(error):
        load_config(path)
