"""Track manual confirmations for one reviewed version of a lab file."""

import os
from hashlib import sha256
from pathlib import Path

import yaml

from lab_config import LabConfig
from lab_storage import confirmation_path


def review(path: Path) -> tuple[LabConfig, str]:
    with path.open("rb") as file:
        content = file.read()
        modified = os.fstat(file.fileno()).st_mtime_ns
    settings = LabConfig.model_validate(yaml.safe_load(content.decode("utf-8")))
    return settings, f"{modified}:{sha256(content).hexdigest()}"


def is_confirmed(path: Path, version: str) -> bool:
    try:
        return confirmation_path(path).read_bytes() == version.encode("ascii")
    except FileNotFoundError:
        return False


def require_confirmation(path: Path) -> LabConfig:
    settings, version = review(path)
    if not is_confirmed(path, version):
        raise ValueError("Run python main.py lab confirm for the current settings.")
    return settings
