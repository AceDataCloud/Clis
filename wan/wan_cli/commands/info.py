"""Info and utility commands."""

import os

import click

from wan_cli.core.config import settings
from wan_cli.core.output import RESOLUTIONS, console, print_models


@click.command()
def models() -> None:
    """List available Wan models."""
    print_models()


@click.command()
def resolutions() -> None:
    """List available resolutions."""
    from rich.table import Table

    table = Table(title="Available Resolutions")
    table.add_column("Resolution", style="bold cyan")
    table.add_column("Description")

    descriptions = {
        "480P": "Standard definition",
        "720P": "High definition",
        "1080P": "Full high definition",
    }

    for res in RESOLUTIONS:
        table.add_row(res, descriptions.get(res, ""))

    console.print(table)


@click.command()
def config() -> None:
    """Show current configuration."""
    from rich.table import Table

    table = Table(title="Wan CLI Configuration")
    table.add_column("Setting", style="bold cyan")
    table.add_column("Value")

    table.add_row("API Base URL", settings.api_base_url)
    if os.getenv("ACEDATACLOUD_API_KEY_ONCE", "").strip().lower() in {"true", "1"}:
        table.add_row("API Token", "Configured" if settings.api_token else "Not set")
    else:
        table.add_row(
            "API Token",
            f"{settings.api_token[:8]}..." if settings.api_token else "[red]Not set[/red]",
        )
    table.add_row("Default Model", settings.default_model)
    table.add_row("Request Timeout", f"{settings.request_timeout}s")

    console.print(table)
