"""Info and utility commands."""

import os

import click

from flux_cli.core.config import settings
from flux_cli.core.output import console, print_models


@click.command()
def models() -> None:
    """List available Flux models."""
    print_models()
    console.print("Video: flux-3 — use video with --request-file.")


@click.command()
def config() -> None:
    """Show current configuration."""
    from rich.table import Table

    table = Table(title="Flux CLI Configuration")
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
    table.add_row("Request Timeout", f"{settings.request_timeout}s")

    console.print(table)
