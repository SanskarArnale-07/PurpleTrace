from ipaddress import IPv4Address

import pytest
from pydantic import ValidationError

from lab_config import LabConfig


SETTINGS = {
    "name": " Ubuntu Lab ",
    "operating_system": "Ubuntu",
    "target": "192.168.56.10",
    "network_mode": "host-only",
    "permitted_subnet": "192.168.56.0/24",
}


def test_valid_settings():
    lab = LabConfig(**SETTINGS)
    assert lab.name == "Ubuntu Lab"
    assert lab.target == IPv4Address("192.168.56.10")
    assert lab.target in lab.permitted_subnet


@pytest.mark.parametrize("field, value", [
    ("name", "  "),
    ("operating_system", "Windows"),
    ("network_mode", "bridged"),
    ("target", "invalid"),
    ("target", "192.168.57.10"),
    ("target", "192.168.56.0"),
    ("target", "192.168.56.255"),
    ("permitted_subnet", "192.168.56.10/24"),
    ("permitted_subnet", "invalid"),
])
def test_invalid_settings(field, value):
    with pytest.raises(ValidationError):
        LabConfig(**{**SETTINGS, field: value})
