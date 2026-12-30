# MiniMax CLI

Chat with MiniMax M4 or generate videos with MiniMax H3 through the AceDataCloud platform.

## Get your API key

1. Open [Applications](https://platform.acedata.cloud/console/applications), sign in and open **General application**. Choose **Initialize General Application** if needed.
2. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use the raw token without quotes, spaces or `Bearer `; a `platform-...` management token cannot replace it.

![Copy the General application API KEY using button 1](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

Check MiniMax service access, allowed APIs and balance. See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en) and [current pricing](https://platform.acedata.cloud/services/minimax?tab=pricing). Store the key securely; never put it in a prompt or commit.

## Installation

```bash
python -m pip install "git+https://github.com/AceDataCloud/Clis.git#subdirectory=minimax"
```

## Configuration

```bash
export ACEDATACLOUD_API_TOKEN=your_token
```

Or copy `.env.example` to `.env` and fill in your token.

Generation waits for the completed video by default. Pass `--async` to return a task ID immediately, then use `minimax task` / `minimax wait` to retrieve the result. Providing `--callback-url` also enables asynchronous generation.

## Commands

### Chat Completions

`minimax chat` sends a conversation to `/minimax/chat/completions` using the case-sensitive public model ID `MiniMax-M4`:

```bash
minimax chat "Reply with just the word OK." --model MiniMax-M4 --max-completion-tokens 120 --json > completion.json
```

This saves the actual response JSON to `completion.json`; read the answer with `jq -r '.choices[0].message.content' completion.json`, and inspect `.usage` for token accounting. Without `--json`, the CLI prints the answer as plain text; tool-only or reasoning-only replies retain the full JSON instead.

Use `--system` with a prompt, or replace both with `--messages` containing the complete JSON message array. This preserves multimodal `image_url`/`video_url` content, assistant `reasoning_content`, `tool_calls` and tool results. Define functions with `--tools` (a JSON array); the CLI does not execute them. Preserve assistant reasoning and tool call IDs when continuing a tool conversation.

`--reasoning-effort` accepts `low`, `medium`, `high`, `xhigh` or `max`. Set `--max-completion-tokens` (1–262144) to budget reasoning plus final text; `--max-tokens` is an alternative, not an additional limit. No token limit is sent unless specified.

`--stream --include-usage` prints raw SSE lines, including deltas, returned usage events and `[DONE]`, not one JSON object. Read text from `choices[0].delta.content`. Non-streaming `usage.prompt_tokens` includes cache hits (`prompt_tokens_details.cached_tokens`); completion tokens already include reasoning. Chat is synchronous or streamed, not a video task: do not use `minimax task` to retrieve a chat completion.

See the [MiniMax chat integration guide (English)](https://platform.acedata.cloud/documents/minimax-chat-completions-integration?lang=en) for protocol details. `/v1/chat/completions` is the compatible API alias with the same MiniMax service permissions; `minimax chat` uses the dedicated route. For text requests, `MiniMax-M4` is also available through the [Messages API (English)](https://platform.acedata.cloud/documents/claude-messages?lang=en) and [Responses API (English)](https://platform.acedata.cloud/documents/openai-responses?lang=en), including streaming. The platform may use another model to fulfill the request while preserving `MiniMax-M4` in the response `model` field.

### Video Generation

| Command | Description |
|---------|-------------|
| `minimax generate <prompt>` | Generate a video from text (MiniMax-H3) |
| `minimax image-to-video <prompt> --image-url <url>` | Generate video from image + text |

### Task Management

| Command | Description |
|---------|-------------|
| `minimax task <task_id>` | Query a single task status |
| `minimax tasks <id1> <id2> [...]` | Query multiple tasks at once |
| `minimax delete <task_id>` | Delete a task |
| `minimax wait <task_id>` | Wait for task completion with polling |

### Utilities

| Command | Description |
|---------|-------------|
| `minimax models` | List available MiniMax models |
| `minimax config` | Show current configuration |

## Global Options

```
--token TEXT    API token (or set ACEDATACLOUD_API_TOKEN env var)
--version       Show version
--help          Show help message
```

Most commands support:

```
--json          Output raw JSON (for piping/scripting)
--async         Return immediately with a task ID
--callback-url  Webhook URL for async notifications
```

## Examples

```bash
# Generate a video from a text prompt
minimax generate "A cat playing in the snow"

# Generate from image reference
minimax image-to-video "Animate the scene" --image-url https://example.com/photo.jpg

# Use a specific model
minimax generate "Ocean waves" --model MiniMax-H3

# Check task status
minimax task abc123-def456

# Wait for completion
minimax wait abc123 --timeout 300
```

## Docker

```bash
# Pull the image
docker pull ghcr.io/acedatacloud/minimax-cli:latest

# Run a command
docker run --rm -e ACEDATACLOUD_API_TOKEN=your_token \
  ghcr.io/acedatacloud/minimax-cli generate "A happy scene"

# Or use docker-compose
docker compose run --rm minimax-cli generate "A happy scene"
```

## Project Structure

```
MiniMaxCli/
├── minimax_cli/             # Main package
│   ├── __init__.py
│   ├── __main__.py         # python -m minimax_cli entry point
│   ├── main.py             # CLI entry point
│   ├── core/               # Core modules
│   │   ├── client.py       # HTTP client for MiniMax API
│   │   ├── config.py       # Configuration management
│   │   ├── exceptions.py   # Custom exceptions
│   │   └── output.py       # Rich terminal formatting
│   └── commands/           # CLI command groups
│       ├── video.py        # Video generation commands
│       ├── task.py         # Task management commands
│       └── info.py         # Info and utility commands
└── tests/                  # Test suite
```

## License

MIT License — see [LICENSE](LICENSE) for details.
