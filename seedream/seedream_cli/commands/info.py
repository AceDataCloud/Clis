"""Info and utility commands."""

import os

import click

from seedream_cli.core.config import settings
from seedream_cli.core.output import RESOLUTIONS, console, print_models


@click.command()
def models() -> None:
    """List available Seedream models."""
    print_models()


@click.command()
def resolutions() -> None:
    """List available output resolutions."""
    from rich.table import Table

    table = Table(title="Available Resolutions")
    table.add_column("Resolution", style="bold cyan")
    table.add_column("Description")

    desc_map = {
        "480p": "Standard",
        "720p": "HD",
        "1080p": "Full HD",
        "1K": "Default",
        "2K": "High resolution",
        "3K": "High resolution",
        "4K": "Ultra-high resolution",
    }
    for r in RESOLUTIONS:
        table.add_row(r, desc_map.get(r, r))

    console.print(table)


@click.command()
def config() -> None:
    """Show current configuration."""
    from rich.table import Table

    table = Table(title="Seedream CLI Configuration")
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
