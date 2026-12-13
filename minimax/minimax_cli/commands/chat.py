"""MiniMax chat completions."""

import json
from typing import Any

import click

from minimax_cli.core.client import get_client
from minimax_cli.core.exceptions import MiniMaxError
from minimax_cli.core.output import print_error, print_json


@click.command()
@click.argument("prompt", required=False)
@click.option(
    "-m", "--model", type=click.Choice(["MiniMax-M4"]), default="MiniMax-M4", show_default=True
)
@click.option("-s", "--system", help="System prompt; use with PROMPT, not --messages.")
@click.option("--messages", help="Complete conversation as a JSON array, instead of PROMPT.")
@click.option("--tools", help="Function tool definitions as a JSON array.")
@click.option("--max-completion-tokens", type=click.IntRange(1, 262144))
@click.option(
    "--max-tokens", type=click.IntRange(1, 262144), help="Alternative output token limit."
)
@click.option("--reasoning-effort", type=click.Choice(["low", "medium", "high", "xhigh", "max"]))
@click.option("--stream", is_flag=True, help="Print raw SSE lines, not a single JSON object.")
@click.option("--include-usage", is_flag=True, help="Request usage events with --stream.")
@click.option(
    "--json", "output_json", is_flag=True, help="Preserve the full non-streaming response."
)
@click.pass_context
def chat(
    ctx: click.Context,
    prompt: str | None,
    model: str,
    system: str | None,
    messages: str | None,
    tools: str | None,
    max_completion_tokens: int | None,
    max_tokens: int | None,
    reasoning_effort: str | None,
    stream: bool,
    include_usage: bool,
    output_json: bool,
) -> None:
    """Chat with MiniMax M4 using PROMPT or a complete --messages conversation."""
    if messages is not None and (prompt is not None or system is not None):
        raise click.UsageError("Use either --messages or PROMPT with optional --system.")
    if messages is None and not prompt:
        raise click.UsageError("Provide PROMPT or --messages.")
    if max_tokens is not None and max_completion_tokens is not None:
        raise click.UsageError("Use only one of --max-tokens and --max-completion-tokens.")
    if include_usage and not stream:
        raise click.UsageError("--include-usage requires --stream.")

    payload: dict[str, Any] = {
        "model": model,
        "max_completion_tokens": max_completion_tokens,
        "max_tokens": max_tokens,
        "reasoning_effort": reasoning_effort,
    }
    for option, value in (("messages", messages), ("tools", tools)):
        if value is not None:
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError as error:
                raise click.BadParameter(
                    "Expected a JSON array.", param_hint=f"--{option}"
                ) from error
            if not isinstance(parsed, list) or not all(isinstance(item, dict) for item in parsed):
                raise click.BadParameter("Expected an array of objects.", param_hint=f"--{option}")
            if option == "messages" and not parsed:
                raise click.BadParameter("Provide at least one message.", param_hint="--messages")
            payload[option] = parsed
    if messages is None:
        payload["messages"] = []
        if system is not None:
            payload["messages"].append({"role": "system", "content": system})
        payload["messages"].append({"role": "user", "content": prompt})
    if include_usage:
        payload["stream_options"] = {"include_usage": True}

    client = get_client(ctx.obj.get("token"))
    try:
        if stream:
            for line in client.stream_chat_completions(**payload):
                click.echo(line)
            return
        result = client.chat_completions(**payload)
        if output_json:
            print_json(result)
        else:
            choices = result.get("choices", [])
            if choices and choices[0].get("message", {}).get("content"):
                click.echo(choices[0]["message"]["content"])
            else:
                print_json(result)
    except MiniMaxError as error:
        print_error(error.message)
        raise SystemExit(1) from error
