# PurpleTrace

## Feature 1 — Safe Test Lab (in progress)

### Step 1 — Check a proposed configuration

Both developers should understand how a setting becomes a checked Python value.
In lab_config.py, LabConfig describes one VM. Pydantic reads the type hints,
rejects unexpected fields and turns address strings into Python ipaddress
objects. Literal limits the OS and network mode to the exact choices below.
The validator runs after parsing so it can compare two fields together.

| Field | Example |
| --- | --- |
| name | Ubuntu Lab |
| operating_system | Ubuntu |
| target | 192.168.56.10 |
| network_mode | host-only |
| permitted_subnet | 192.168.56.0/24 |

In this example /24 fixes the first three parts of the address. The model
reserves .0 for the network and .255 for broadcast. Try changing the target
to 192.168.57.10 in a Python shell to see a validation error.

From the project directory, requirements.txt supplies Pydantic for validation
and pytest for running the examples in test_lab_config.py.

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
```

To try one configuration, run python and enter

```python
from lab_config import LabConfig
lab = LabConfig(
    name="Ubuntu Lab",
    operating_system="Ubuntu",
    target="192.168.56.10",
    network_mode="host-only",
    permitted_subnet="192.168.56.0/24",
)
print(lab)
```

All values are manual declarations. A user can supply a broad or public
subnet. Even a private address inside the declared range proves neither
isolation nor authorization. This step runs entirely in memory and makes
no network connections. The developers configure VirtualBox themselves.

### Remaining work

1. Save and reload YAML with explicit updates and validate each load.
2. Add Typer commands for setup and inspection. Label user declarations and software checks.
3. Require authorization and isolation confirmations for the current configuration.
4. Record session start, stop and history in SQLite. Future activity records
   and timeline events can use the session ID to link evidence to reports.
