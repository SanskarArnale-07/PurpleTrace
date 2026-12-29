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

### Step 2 — Store settings in YAML

Run the installation and test commands above again. requirements.txt now
includes PyYAML so we can read and write a text file with one field per line.
After creating lab in the example above, continue in the same Python shell.

```python
from pathlib import Path
from lab_storage import save_config, load_config, update_config

path = Path("lab.yaml")
save_config(path, lab)  # First use only
current = load_config(path)
print(current)
updated = update_config(path, current, target="192.168.56.11")
print(load_config(path))
```

Both developers should understand these rules in lab_storage.py.

- Save uses exclusive creation (x). If lab.yaml exists, Python raises
  FileExistsError. Load it and review the settings before updating.
- Load uses safe_load to read ordinary YAML data. LabConfig checks the
  result every time. Missing files raise FileNotFoundError, broken YAML
  raises yaml.YAMLError and invalid settings raise ValidationError.
- Update merges the requested fields with the reviewed settings and validates
  the full result. It writes a temporary file beside the original, checks
  the saved settings against the reviewed values and replaces the file
  only for a valid change. If settings changed, reload and review them.
  Use one writer at a time. Another write between checking and replacing
  can still be lost. Rewriting removes comments and custom formatting.

test_lab_storage.py uses pytest's tmp_path to keep test files separate.
Run python -m pytest -q test_lab_storage.py to check storage alone.
The future CLI will use these functions to show and confirm changes.
Loading a file still gives only user declarations.

### Remaining work

2. Add Typer commands for setup and inspection. Label user declarations and software checks.
3. Require authorization and isolation confirmations for the current configuration.
4. Record session start, stop and history in SQLite. Future activity records
   and timeline events can use the session ID to link evidence to reports.
