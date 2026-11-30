"""Chat command."""

import json

import click

from aichat_cli.core.client import get_client
from aichat_cli.core.exceptions import AichatError
from aichat_cli.core.output import (
    ACTIONS,
    ACTIONS2,
    DEFAULT_MODEL,
    DEFAULT_MODEL2,
    MODEL_GROUPS,
    MODELS,
    MODELS2,
    print_answer,
    print_error,
    print_json,
)


def _parse_json_option(
    value: str | None,
    param_hint: str,
    expected_types: tuple[type, ...],
) -> object | None:
    """Parse a JSON string option, raising BadParameter on invalid JSON."""
    if value is None:
        return None
    try:
        parsed_value = json.loads(value)
    except json.JSONDecodeError as exc:
        raise click.BadParameter("Must be a valid JSON string.", param_hint=param_hint) from exc
    if not isinstance(parsed_value, expected_types):
        expected = " or ".join(type_.__name__ for type_ in expected_types)
        raise click.BadParameter(f"Must be a JSON {expected}.", param_hint=param_hint)
    return parsed_value


def _parse_tool_results(value: str | None) -> object | None:
    tool_results = _parse_json_option(value, "--tool-results", (list,))
    if tool_results is None:
        return None
    assert isinstance(tool_results, list)
    for tool_result in tool_results:
        if (
            not isinstance(tool_result, dict)
            or not all(
                isinstance(tool_result.get(field), str) for field in ("tool_use_id", "output")
            )
            or ("is_error" in tool_result and not isinstance(tool_result["is_error"], bool))
        ):
            raise click.BadParameter(
                "Must be an array of objects with string tool_use_id and output, "
                "and optional boolean is_error.",
                param_hint="--tool-results",
            )
    return tool_results


@click.command()
@click.argument("question", required=False, default=None)
@click.option(
    "-m",
    "--model",
    default=None,
    type=click.Choice(MODELS, case_sensitive=True),
    help=f"Model for chat (default: {DEFAULT_MODEL}); omitted for management actions.",
)
@click.option(
    "--action",
    default="chat",
    type=click.Choice(ACTIONS),
    help="Case-sensitive action; management actions cost 0 Credits and need no question or model.",
    show_default=True,
)
@click.option("--ids", multiple=True, help="Conversation ID for batch retrieval (repeatable).")
@click.option("--user-id", default=None, help="User ID filter for batch retrieval.")
@click.option("--application-id", default=None, help="Application ID filter for batch retrieval.")
@click.option("--title", default=None, help="New conversation title for update.")
@click.option("--messages", default=None, help="Replacement message history as a JSON array.")
@click.option(
    "--id",
    "conversation_id",
    default=None,
    help="Conversation ID to continue an existing conversation.",
)
@click.option(
    "--preset",
    default=None,
    help="Preset model name.",
)
@click.option(
    "--stateful",
    is_flag=True,
    default=False,
    help="Enable stateful conversation (server remembers context).",
)
@click.option(
    "--ref",
    "references",
    multiple=True,
    help="Reference URL or text to include as context (can be repeated).",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def chat(
    ctx: click.Context,
    question: str | None,
    model: str | None,
    action: str,
    ids: tuple[str, ...],
    user_id: str | None,
    application_id: str | None,
    title: str | None,
    messages: str | None,
    conversation_id: str | None,
    preset: str | None,
    stateful: bool,
    references: tuple[str, ...],
    output_json: bool,
) -> None:
    """Chat or manage saved conversations via /aichat/conversations.

    QUESTION is required for chat; omit it for management actions.

    \b
    Examples:
      aichat chat "What is the capital of France?"
      aichat chat "Explain AI" -m gpt-4o
      aichat chat "Tell me more" --id 64a67fff-61dc-4801-8339-2c69334c61d6
      aichat chat "My name is Alice" --stateful
      aichat chat "Summarize this" --ref "https://example.com/doc.txt"
    """
    if action == "chat" and question is None:
        raise click.UsageError("QUESTION is required for chat.")
    if action in ("retrieve", "update", "delete") and not conversation_id:
        raise click.UsageError(f"--id is required for {action}.")
    if action == "retrieve_batch" and not (ids or user_id or application_id):
        raise click.UsageError("retrieve_batch requires --ids, --user-id or --application-id.")

    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "question": question,
            "model": model if model is not None else DEFAULT_MODEL if action == "chat" else None,
            "action": action,
            "id": conversation_id,
            "ids": list(ids) if ids else None,
            "user_id": user_id,
            "application_id": application_id,
            "title": title,
            "messages": _parse_json_option(messages, "--messages", (list,)),
            "preset": preset,
            "stateful": stateful if stateful else None,
            "references": list(references) if references else None,
        }

        result = client.converse(**payload)  # type: ignore[arg-type]
        if output_json or action != "chat":
            print_json(result)
        else:
            print_answer(result)
    except AichatError as e:
        print_error(e.message)
        raise SystemExit(1) from e


@click.command(name="chat2")
@click.argument("question", required=False, default=None)
@click.option(
    "-m",
    "--model",
    default=None,
    type=click.Choice(MODELS2, case_sensitive=True),
    help=f"Model for chat (default: {DEFAULT_MODEL2}); optional filter for retrieve_batch.",
)
@click.option(
    "--action",
    default="chat",
    type=click.Choice(ACTIONS2),
    help="Case-sensitive action; management actions cost 0 Credits and need no model.",
    show_default=True,
)
@click.option(
    "--id",
    "conversation_id",
    default=None,
    help="Conversation ID to continue an existing conversation.",
)
@click.option(
    "--preset",
    default=None,
    help="Preset model name.",
)
@click.option(
    "--stateful/--no-stateful",
    default=None,
    help="Enable or disable stateful conversation (omitted by default; server default: true).",
)
@click.option(
    "--ref",
    "references",
    multiple=True,
    help="Reference URL or text to include as context (can be repeated).",
)
@click.option(
    "--model-group",
    default=None,
    type=click.Choice(MODEL_GROUPS),
    help="Model group to use (e.g. chatgpt, claude, gemini).",
)
@click.option(
    "--max-turns",
    default=None,
    type=click.IntRange(min=1, max=500),
    help="Maximum number of agent iterations (1-500; omitted by default; server default: 500).",
)
@click.option(
    "--title",
    default=None,
    help="Title for the conversation.",
)
@click.option(
    "--user-id",
    default=None,
    help="User ID for the conversation.",
)
@click.option(
    "--callback-url",
    default=None,
    help="Callback URL for async results.",
)
@click.option(
    "--async-mode",
    "async_mode",
    is_flag=True,
    default=False,
    help="Enable asynchronous processing.",
)
@click.option(
    "--application-id",
    default=None,
    help="Application ID for the conversation.",
)
@click.option(
    "--allowed-skill",
    "allowed_skills",
    multiple=True,
    help="Allowed skill name (can be repeated).",
)
@click.option(
    "--allowed-mcp-server",
    "allowed_mcp_servers",
    multiple=True,
    help="Allowed MCP server name (can be repeated).",
)
@click.option(
    "--offset",
    default=None,
    type=click.IntRange(min=0),
    help="Offset for paginated retrieval (minimum: 0).",
)
@click.option(
    "--limit",
    default=None,
    type=click.IntRange(min=1, max=100),
    help="Limit for paginated retrieval (1-100).",
)
@click.option(
    "--message",
    default=None,
    help="Single message value as a JSON string (alternative to --question for complex message types).",
)
@click.option(
    "--messages",
    default=None,
    help='Conversation messages as a JSON array, e.g. \'[{"role":"user","content":"Hello"}]\'.',
)
@click.option(
    "--tool-results",
    default=None,
    help='Tool call results as a JSON array, e.g. \'[{"tool_use_id":"id","output":"result"}]\'.',
)
@click.option(
    "--unattended-policy",
    default=None,
    help=(
        "Unattended agent policy as a JSON object, "
        'e.g. \'{"allowed_skills":["web_search"],"allowed_mcp_servers":[],"expires_at":1790000000}\'.'
    ),
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON.")
@click.pass_context
def chat2(
    ctx: click.Context,
    question: str | None,
    model: str | None,
    action: str,
    conversation_id: str | None,
    preset: str | None,
    stateful: bool | None,
    references: tuple[str, ...],
    model_group: str | None,
    max_turns: int | None,
    title: str | None,
    user_id: str | None,
    callback_url: str | None,
    async_mode: bool,
    application_id: str | None,
    allowed_skills: tuple[str, ...],
    allowed_mcp_servers: tuple[str, ...],
    offset: int | None,
    limit: int | None,
    message: str | None,
    messages: str | None,
    tool_results: str | None,
    unattended_policy: str | None,
    output_json: bool,
) -> None:
    """Send a question or conversation payload to an AI model via the aichat2 endpoint.

    QUESTION is an optional prompt or question to send to the model.
    Omit it for actions like retrieve, or when sending structured payloads
    with --message or --messages.

    \b
    Examples:
      aichat chat2 "What is the capital of France?"
      aichat chat2 "Explain AI" -m claude-sonnet-5
      aichat chat2 "Tell me more" --id 64a67fff-61dc-4801-8339-2c69334c61d6
      aichat chat2 "Summarize this" --ref "https://example.com/doc.txt" --model-group claude
      aichat chat2 "Hello" --allowed-skill web_search --allowed-mcp-server my-server
      aichat chat2 --action retrieve --id 64a67fff-61dc-4801-8339-2c69334c61d6
      aichat chat2 --action share --id 64a67fff-61dc-4801-8339-2c69334c61d6
    """
    if action in ("retrieve", "update", "delete", "share", "unshare") and not conversation_id:
        raise click.UsageError(f"--id is required for {action}.")

    client = get_client(ctx.obj.get("token"))
    try:
        payload: dict[str, object] = {
            "question": question,
            "model": model if model is not None else DEFAULT_MODEL2 if action == "chat" else None,
            "action": action,
            "id": conversation_id,
            "preset": preset,
            "stateful": stateful,
            "references": list(references) if references else None,
            "model_group": model_group,
            "max_turns": max_turns,
            "title": title,
            "user_id": user_id,
            "application_id": application_id,
            "callback_url": callback_url,
            "async": async_mode if async_mode else None,
            "allowed_skills": list(allowed_skills) if allowed_skills else None,
            "allowed_mcp_servers": list(allowed_mcp_servers) if allowed_mcp_servers else None,
            "offset": offset,
            "limit": limit,
            "message": _parse_json_option(message, "--message", (str, list)),
            "messages": _parse_json_option(messages, "--messages", (list,)),
            "tool_results": _parse_tool_results(tool_results),
            "unattended_policy": _parse_json_option(
                unattended_policy, "--unattended-policy", (dict,)
            ),
        }

        result = client.converse2(**payload)  # type: ignore[arg-type]
        if output_json or action != "chat":
            print_json(result)
        else:
            print_answer(result)
    except AichatError as e:
        print_error(e.message)
        raise SystemExit(1) from e
