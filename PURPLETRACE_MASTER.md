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
The CLI uses these functions to show and confirm changes.
Loading a file still gives only user declarations.

### Step 3 — Manage the lab from a terminal

From the project folder run python -m pip install -r requirements.txt.
In main.py, Typer groups functions under lab. Each @lab.command() registers
a function by name. The Boolean option --edit switches editing on. Typer
uses the function descriptions for help and collects answers with prompts.

```powershell
python main.py lab --help
python main.py lab init
python main.py lab config
python main.py lab config --edit
python main.py lab status
```

Init creates lab.yaml in the current directory after confirmation. If it
already exists, go straight to config. Enter the VM name, target and subnet
from your own lab. Ubuntu and host-only are fixed assumptions for this version.
Config displays all five fields. With --edit, press Enter to keep a field.
Review the proposed settings and type y to save. The default answer is no.

Status separates three kinds of information.

- Manually configured shows the five declarations from the file.
- Verified locally means the YAML parsed, the fields passed LabConfig and
  the target fits the declared subnet and passes the host address checks.
- Unverified covers the real VM settings, isolation, reachability and
  permission to test. These commands send no network traffic to the VM.

Both developers should understand that a successful status only checks the
file. Errors print to standard error and return exit code 1 for configuration
failures. Run python -m pytest -q for all tests. test_cli.py runs main.py
in temporary folders with scripted keyboard input to check the user workflow.

### Step 4 — Confirm permission and network isolation

Run python main.py lab confirm and review all five displayed settings.
Check that you own the target or have permission for the proposed test.
In VirtualBox, check every enabled adapter and verify that the VM is isolated
from external networks. If unsure, answer no. Both questions default to no.
Starting a new review clears the previous answers. Only two yes answers
and an unchanged configuration allow the command to save confirmation.

Run python main.py lab status to see the result. A successful status command
can still say Unconfirmed. Manual answers cannot independently prove permission
or isolation. Repeat confirmation whenever the real environment changes,
even if the file stays the same.

In lab_safety.py, review validates the YAML and calculates a fingerprint
using Python's built-in hashlib and the file modification time. The local
lab.yaml.confirmed file stores this version after both answers. Git ignores
it. lab_storage.py clears the record on creation or a saved change. External
edits that change the fingerprint or timestamp invalidate the match too.
Deleting the record revokes confirmation. This local record can be edited
by anyone with file access and has no expiry or user identity.

Both developers should use require_confirmation(path) before starting a
future session. It returns the checked settings or raises an error. Use
those returned settings for the session. Run python -m pytest -q to exercise
the prompts, declined answers, successful confirmation and stale settings
in test_cli.py. No VM connections or sessions are started.

### Remaining work

4. Record session start, stop and history in SQLite. Future activity records
   and timeline events can use the session ID to link evidence to reports.
