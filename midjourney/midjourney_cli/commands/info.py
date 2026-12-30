"""Info and utility commands."""

import os

import click

from midjourney_cli.core.config import settings
from midjourney_cli.core.output import IMAGINE_ACTIONS, IMAGINE_MODES, IMAGINE_VERSIONS, console


@click.command()
def config() -> None:
    """Show current configuration."""
    from rich.table import Table

    table = Table(title="Midjourney CLI Configuration")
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


@click.command()
def actions() -> None:
    """List supported image actions."""
    click.echo("\n".join(IMAGINE_ACTIONS))


@click.command()
def modes() -> None:
    """List supported generation modes."""
    click.echo("\n".join(IMAGINE_MODES))


@click.command()
def versions() -> None:
    """List supported Midjourney versions."""
    click.echo("\n".join(IMAGINE_VERSIONS))
