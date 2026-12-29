from ipaddress import IPv4Address, IPv4Network
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator


PRIVATE_RANGES = (
    IPv4Network("10.0.0.0/8"),
    IPv4Network("172.16.0.0/12"),
    IPv4Network("192.168.0.0/16"),
)


class LabConfig(BaseModel):
    """User-declared settings for one VM."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)

    name: str
    operating_system: Literal["Ubuntu"]
    target: IPv4Address
    network_mode: Literal["host-only"]
    permitted_subnet: IPv4Network

    @model_validator(mode="after")
    def check_settings(self):
        if not self.name:
            raise ValueError("Enter a VM name")
        subnet = self.permitted_subnet
        if not any(subnet.subnet_of(block) for block in PRIVATE_RANGES):
            raise ValueError("Choose a private IPv4 subnet for the host-only lab")
        if self.target not in subnet:
            raise ValueError("Target is outside the permitted subnet")
        if self.target in (subnet.network_address, subnet.broadcast_address):
            raise ValueError("Choose a host address within the subnet")
        return self
