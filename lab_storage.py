"""Read and write a single local lab configuration."""

from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from lab_config import LabConfig


def confirmation_path(path: Path) -> Path:
    return path.with_name(path.name + ".confirmed")


def load_config(path: Path) -> LabConfig:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return LabConfig.model_validate(data)


def _serialize(config: LabConfig) -> str:
    # JSON mode converts the address and subnet to plain strings for YAML.
    data = config.model_dump(mode="json")
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def save_config(path: Path, config: LabConfig) -> None:
    content = _serialize(config)
    with path.open("x", encoding="utf-8") as file:
        confirmation_path(path).unlink(missing_ok=True)
        file.write(content)


def update_config(path: Path, expected: LabConfig, **changes) -> LabConfig:
    """Apply explicit field changes to the settings the caller reviewed."""
    updated = LabConfig.model_validate({**expected.model_dump(), **changes})
    content = _serialize(updated)
    file = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary = Path(file.name)
    try:
        with file:
            file.write(content)
        if load_config(path) != expected:
            raise ValueError("Lab settings changed. Reload before updating.")
        if updated != expected:
            confirmation_path(path).unlink(missing_ok=True)
            temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return updated
