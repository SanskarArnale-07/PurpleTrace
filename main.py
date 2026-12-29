import json
import sqlite3
from pathlib import Path

import typer
import yaml
from pydantic import ValidationError

from lab_config import LabConfig
from lab_safety import is_confirmed, review
from lab_sessions import session_history, start_session, stop_session
from lab_storage import confirmation_path, load_config, save_config, update_config

app = typer.Typer()
lab = typer.Typer(help="Manage local lab settings.")
app.add_typer(lab, name="lab")
session = typer.Typer(help="Record local testing sessions.")
lab.add_typer(session, name="session")
CONFIG = Path("lab.yaml")


def show(settings: LabConfig):
    typer.echo("Manually configured")
    typer.echo(f"  VM name: {settings.name}")
    typer.echo(f"  OS: {settings.operating_system}")
    typer.echo(f"  Target: {settings.target}")
    typer.echo(f"  Network mode: {settings.network_mode}")
    typer.echo(f"  Permitted subnet: {settings.permitted_subnet}")


def prompt_settings(current: LabConfig | None = None) -> LabConfig:
    typer.echo("For an Ubuntu VM using host-only networking.")
    return LabConfig(
        name=typer.prompt("VM name", default=current.name if current else None),
        operating_system="Ubuntu",
        network_mode="host-only",
        target=typer.prompt("Target IPv4", default=str(current.target) if current else None),
        permitted_subnet=typer.prompt(
            "Permitted subnet (example 192.168.56.0/24)",
            default=str(current.permitted_subnet) if current else None,
        ),
    )


@lab.command()
def init():
    """Create lab.yaml in this directory."""
    if CONFIG.exists():
        raise FileExistsError
    settings = prompt_settings()
    show(settings)
    if typer.confirm("Create lab.yaml?", default=False):
        save_config(CONFIG, settings)
        typer.echo("Created lab.yaml. Run python main.py lab confirm.")
    else:
        typer.echo("Cancelled.")


@lab.command()
def config(edit: bool = typer.Option(False, "--edit", help="Review and confirm edits.")):
    """Display the saved configuration or edit it with --edit."""
    current = load_config(CONFIG)
    show(current)
    if edit:
        proposed = prompt_settings(current)
        if proposed == current:
            typer.echo("No changes.")
            return
        show(proposed)
        if typer.confirm("Replace lab.yaml with these settings?", default=False):
            update_config(CONFIG, current, **proposed.model_dump())
            typer.echo("Updated lab.yaml. Run python main.py lab confirm again.")
        else:
            typer.echo("Cancelled.")


@lab.command()
def confirm():
    """Renew both manual confirmations for this lab."""
    settings, version = review(CONFIG)
    show(settings)
    record = confirmation_path(CONFIG)
    record.unlink(missing_ok=True)
    authorized = typer.confirm("Do you own or have permission to test this target within this scope?", default=False)
    isolated = typer.confirm("Have you checked that the VM is isolated on host-only networking with no external connection?", default=False)
    if not (authorized and isolated):
        raise ValueError("Both confirmations are required. Lab unconfirmed.")
    if review(CONFIG)[1] != version:
        raise ValueError("Settings changed. Run lab confirm again.")
    with record.open("xb") as file:
        file.write(version.encode("ascii"))
    typer.echo("Authorization and isolation confirmed by you for this configuration.")


@lab.command()
def status():
    """Check the local configuration without contacting the VM."""
    settings, version = review(CONFIG)
    show(settings)
    typer.echo("Verified locally: YAML parsed, settings valid, target is a host in the declared subnet.")
    if is_confirmed(CONFIG, version):
        typer.echo("Manually confirmed: authorization and isolation for this file version.")
    else:
        typer.echo("Unconfirmed: run python main.py lab confirm.")
    typer.echo("Unverified: actual VM settings, isolation, reachability and authorization.")


@session.command()
def start():
    """Start a session for the confirmed configuration."""
    typer.echo(f"Started session {start_session(CONFIG)}.")


@session.command()
def stop():
    """End the active session."""
    typer.echo(f"Stopped session {stop_session(CONFIG)}.")


@session.command()
def history():
    """List sessions newest first with UTC timestamps."""
    rows = session_history(CONFIG)
    if not rows:
        typer.echo("No sessions recorded.")
    for row in rows:
        settings = json.loads(row["settings"])
        state = "Stopped" if row["stopped"] else "Active"
        typer.echo(f"#{row['id']} {state} | {settings['name']} | {settings['target']}")
        typer.echo(f"  Start: {row['started']}  Stop: {row['stopped'] or '-'}")


def main():
    try:
        app()
    except FileExistsError:
        message = "lab.yaml already exists. Use python main.py lab config --edit."
    except FileNotFoundError:
        message = "Missing lab.yaml. Run python main.py lab init."
    except ValidationError as error:
        message = str(error)
    except yaml.YAMLError as error:
        message = f"Invalid YAML in lab.yaml: {error}"
    except (OSError, ValueError, sqlite3.Error) as error:
        message = str(error)
    else:
        return
    typer.echo(f"Error: {message}", err=True)
    raise SystemExit(1)


if __name__ == "__main__":
    main()
