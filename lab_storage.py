"""Read and write a single local lab configuration."""

from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from lab_config import LabConfig


def confirmation_path(path: Path) -> Path:
    return path.with_name(path.name + ".confirmed")


class LabLoader(yaml.SafeLoader):
    """Reject ambiguous settings before YAML can discard earlier values."""

    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        fields = {}
        for key, value in self.construct_pairs(node, deep=deep):
            if not isinstance(key, str):
                raise ValueError("Lab field names must be text")
            if key in fields:
                raise ValueError(f"Duplicate lab field: {key}")
            fields[key] = value
        return fields


def parse_config(content: bytes) -> LabConfig:
    data = yaml.load(content.decode("utf-8"), Loader=LabLoader)
    return LabConfig.model_validate(data)


def load_config(path: Path) -> LabConfig:
    return parse_config(path.read_bytes())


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
