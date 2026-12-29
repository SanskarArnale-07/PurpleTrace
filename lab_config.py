from ipaddress import IPv4Address, IPv4Network
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator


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
        if self.target not in subnet:
            raise ValueError("Target is outside the permitted subnet")
        if self.target in (subnet.network_address, subnet.broadcast_address):
            raise ValueError("Choose a host address within the subnet")
        return self
