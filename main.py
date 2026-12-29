from pathlib import Path

import typer
import yaml
from pydantic import ValidationError

from lab_config import LabConfig
from lab_storage import load_config, save_config, update_config

app = typer.Typer()
lab = typer.Typer(help="Manage local lab settings.")
app.add_typer(lab, name="lab")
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
        typer.echo("Created lab.yaml.")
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
            typer.echo("Updated lab.yaml.")
        else:
            typer.echo("Cancelled.")


@lab.command()
def status():
    """Check the local configuration without contacting the VM."""
    show(load_config(CONFIG))
    typer.echo("Verified locally: YAML parsed, settings valid, target is a host in the declared subnet.")
    typer.echo("Unverified: actual VM settings, isolation, reachability and authorization.")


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
    except (OSError, ValueError) as error:
        message = str(error)
    else:
        return
    typer.echo(f"Error: {message}", err=True)
    raise SystemExit(1)


if __name__ == "__main__":
    main()
