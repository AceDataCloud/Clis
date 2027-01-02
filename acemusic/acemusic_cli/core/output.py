"""JSON output helpers for the AceMusic CLI."""

import json
from typing import Any

import click


def print_json(data: Any) -> None:
    """Print data as formatted JSON."""
    click.echo(json.dumps(data, indent=2, ensure_ascii=False))


SUBMISSION_UNKNOWN_HELP = "Contact support with the original task ID and trace ID. Do not resubmit."


def print_submission_result(data: dict[str, Any]) -> None:
    print_json(data)
    if data.get("status") == "submission_unknown":
        raise click.ClickException(SUBMISSION_UNKNOWN_HELP)
