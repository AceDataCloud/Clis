# Seedream CLI

[![PyPI version](https://img.shields.io/pypi/v/seedream-cli.svg)](https://pypi.org/project/seedream-cli/)
[![PyPI downloads](https://img.shields.io/pypi/dm/seedream-cli.svg)](https://pypi.org/project/seedream-cli/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://github.com/AceDataCloud/SeedreamCli/actions/workflows/ci.yaml/badge.svg)](https://github.com/AceDataCloud/SeedreamCli/actions/workflows/ci.yaml)

A command-line tool for AI image generation using [Seedream](https://platform.acedata.cloud/?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) through the [AceDataCloud API](https://platform.acedata.cloud/?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

Generate AI images directly from your terminal — no MCP client required.

## Features

- **Image Generation** — Generate images from text prompts with multiple models
- **Image Editing** — Edit, combine, and transform images with AI
- **Multiple Models** — doubao-seedream-5-0-pro-260628, doubao-seedream-5-0-lite-260128, doubao-seedream-4-5-251128, doubao-seedream-4-0-250828
- **Task Management** — Query tasks, batch query, wait with polling
- **Rich Output** — Beautiful terminal tables and panels via Rich
- **JSON Mode** — Machine-readable output with `--json` for piping

## Quick Start

### 1. Get API Token

1. Open [Ace Data Cloud → Applications](https://platform.acedata.cloud/console/applications?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen). Sign in, or register an account first.
2. Find **General application**. If it has not been created, choose **Initialize General Application**. A general key can use the services available to your account; a dedicated application's key is limited to its service. Check the required service/model access and [current pricing](https://platform.acedata.cloud/models?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use only the raw token, without quotes, spaces or `Bearer `. A `platform-...` account-management token cannot replace it.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

Save the key in the client's credential store or the environment variable shown below. Never put it in a prompt, shared workflow, screenshot, or Git commit. If authentication fails, check the full copied value, application/service access, expiration, usage limit, and balance before creating another key.

### 2. Install

```bash
# Install with pip
pip install seedream-cli

# Or with uv (recommended)
uv pip install seedream-cli

# Or from source
git clone https://github.com/AceDataCloud/SeedreamCli.git
cd SeedreamCli
pip install -e .
```

### 3. Configure

```bash
# Set your API token
export ACEDATACLOUD_API_TOKEN=your_token_here

# Or use .env file
cp .env.example .env
# Edit .env with your token
```

### 4. Generate an image

Run one synchronous request (no `--async` or callback):

```bash
seedream generate "A single matte blue cube centered on a clean white studio background, neutral lighting" \
  --model doubao-seedream-5-0-lite-260128 --resolution 2K --response-format url --json
```

```json
{
  "success": true,
  "task_id": "80ceeed1-17d4-4eb7-82e0-18b34290f36e",
  "trace_id": "96b7fdc8-0fc8-4e2e-82a9-83c0a82f0a08",
  "data": [
    {
      "prompt": "A single matte blue cube centered on a clean white studio background, neutral lighting",
      "size": "2048x2048",
      "image_url": "https://cdn.acedata.cloud/assets/examples/seedream/db93b46e-c302-4676-8a11-63f0ba638a27-1c6f66f6b7e8.jpg"
    }
  ]
}
```

This is the documented result from the [generation guide (English)](https://platform.acedata.cloud/documents/seedream-images-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen); your IDs and image URL will differ. When `success` is true, open or download `data[0].image_url`. Save the top-level `task_id` for later lookup. A timeout does not prove failure; do not blindly resubmit.

## Optional separate key

For independent revocation or rotation, open **General application → Keys / Manage Keys → Create**. Name the key and review expiration, usage limits and allowed APIs. Allow generation as well as the task queries you need, then copy and securely store the raw token. This is optional, not a Quickstart prerequisite.

## More examples

```bash
# Edit an image
seedream edit "Make it look like a painting" -i https://example.com/photo.jpg

# Decompose a poster into editable layers
seedream decompose https://example.com/poster.png --model doubao-seedream-5-5-261028 --max-images 12 --text-recognition --json

# Stream Lite image events as NDJSON
seedream generate "A four-panel storyboard" --sequential-image-generation auto \
  --sequential-max-images 4 --stream --json

# Check task status
seedream task <task-id>

# Wait for completion
seedream wait <task-id> --interval 5

# List available models
seedream models
```

## Commands

| Command | Description |
|---------|-------------|
| `seedream generate <prompt>` | Generate an image from a text prompt |
| `seedream edit <prompt> -i <url>...` | Edit images, including Pro transparent backgrounds |
| `seedream decompose <url>` | Split one image into a base and editable transparent layers |
| `seedream task <task_id>` | Query a single task status |
| `seedream tasks <id1> <id2>...` | Query multiple tasks at once |
| `seedream wait <task_id>` | Wait for task completion with polling |
| `seedream models` | List available Seedream models |
| `seedream config` | Show current configuration |
| `seedream resolutions` | List available output resolutions |


## Global Options

```
--token TEXT    API token (or set ACEDATACLOUD_API_TOKEN env var)
--version       Show version
--help          Show help message
```

Most commands support:

```
--json          Output raw JSON (for piping/scripting)
--model TEXT    Seedream model version (default: doubao-seedream-5-0-lite-260128)
```

## Available Models

| Model | Version | Notes |
|-------|---------|-------|
| `doubao-seedream-5-5-261028` | V5.5 | Native transparent generation, editing, and up to 99 layers with OCR |
| `doubao-seedream-5-0-flash-260915` | V5.0 Flash | Fast single images, reference edits, and up to 16 layers |
| `doubao-seedream-5-0-pro-260628` | V5.0 Pro | Single image, 1K/1.5K/2K, transparent background, layer decomposition |
| `doubao-seedream-5-0-lite-260128` | V5.0 Lite | Sequential images, streaming, web search (default) |
| `doubao-seedream-4-5-251128` | V4.5 | Flagship model, best quality |
| `doubao-seedream-4-0-250828` | V4.0 | Standard quality |


## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ACEDATACLOUD_API_TOKEN` | API token from AceDataCloud | *Required* |
| `ACEDATACLOUD_API_BASE_URL` | API base URL | `https://api.acedata.cloud` |
| `SEEDREAM_DEFAULT_MODEL` | Default model | `doubao-seedream-5-0-lite-260128` |
| `SEEDREAM_REQUEST_TIMEOUT` | Timeout in seconds | `1800` |

## Development

### Setup Development Environment

```bash
git clone https://github.com/AceDataCloud/SeedreamCli.git
cd SeedreamCli
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,test]"
```

### Run Tests

```bash
pytest
pytest --cov=seedream_cli
pytest tests/test_integration.py -m integration
```

### Code Quality

```bash
ruff format .
ruff check .
mypy seedream_cli
```

## Seedream 5.0 constraints

- Pro supports 1K/1.5K/2K, prompt optimization standard/fast, transparent-background editing, and layer decomposition. It does not support sequential generation, streaming, or web search.
- Lite supports 2K/3K/4K, sequential generation, streaming, web search, and standard prompt optimization. It does not support layer decomposition or transparent-background mode.
- `--stream` uses AceDataCloud normalized NDJSON and cannot be combined with `--async` or `--callback-url`.
- Layer results include `z_index`, `name`, `description`, and absolute/normalized bounding boxes. JSON output preserves every field.

## Estimates and final billing

- **5.5:** each successful output costs **0.226 Credits** at up to **2,610,000 pixels**, or **0.400 Credits** above that threshold within supported sizes. Each input reference image costs **0.087 Credits**, charged once per request, not once per output. Decomposition is billed on all successful outputs, including the base image.
- **5.0 Flash:** each successful output costs **0.209 Credits**; input reference images are free. Decomposition is billed on the successful base image and layers, not just one image.
- **5.0 Pro:** the first reference image is free; each additional reference costs **0.035 Credits**, charged once per request, not once per output. Ordinary successful outputs cost **0.53 / 1.06 Credits** for the low/high pixel tiers; layer outputs cost **0.265 / 0.53 Credits** respectively. For one low-tier ordinary output, 1, 2 or 7 references cost 0.53, 0.565 or 0.74 Credits respectively.
- The low tier is up to **2,610,000 output pixels**. Before actual output usage is available, Pro estimates use `1K` / `1.5K` for the low tier and the higher tier otherwise. Decomposition estimates allow up to **17 outputs including the base**, not just one image; final settlement uses successful outputs and their actual pixel tiers.
- **Lite, 4.5 and 4.0:** sequential-generation estimates use the requested maximum output count (`--sequential-max-images`), with **inputs plus outputs limited to 15**. Final settlement uses the actual successful output count, not the estimate. Inspect the full returned `usage` with `--json`.

See [current pricing](https://platform.acedata.cloud/services/seedream?tab=pricing&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) and the [generation guide (English)](https://platform.acedata.cloud/documents/seedream-images-integration?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen). These rules do not change the CLI's default model or add a client-side billing calculation.

## Docker

```bash
docker pull ghcr.io/acedatacloud/seedream-cli:latest
docker run --rm -e ACEDATACLOUD_API_TOKEN=your_token \
  ghcr.io/acedatacloud/seedream-cli generate "A test image"
```

## Project Structure

```
SeedreamCli/
├── seedream_cli/                # Main package
│   ├── __init__.py
│   ├── __main__.py            # python -m seedream_cli entry point
│   ├── main.py                # CLI entry point
│   ├── core/                  # Core modules
│   │   ├── client.py          # HTTP client for Seedream API
│   │   ├── config.py          # Configuration management
│   │   ├── exceptions.py      # Custom exceptions
│   │   └── output.py          # Rich terminal formatting
│   └── commands/              # CLI command groups
│       ├── image.py           # Image generation commands
│       ├── task.py            # Task management commands
│       └── info.py            # Info & utility commands
├── tests/                     # Test suite
├── .github/workflows/         # CI/CD (lint, test, publish to PyPI)
├── Dockerfile                 # Container image
├── deploy/                    # Kubernetes deployment configs
├── .env.example               # Environment template
├── pyproject.toml             # Project configuration
└── README.md
```

## Seedream CLI vs Seedream MCP

| Feature | Seedream CLI | Seedream MCP |
|---------|-----------|-----------|
| Interface | Terminal commands | MCP protocol |
| Usage | Direct shell, scripts, CI/CD | Claude, VS Code, MCP clients |
| Output | Rich tables / JSON | Structured MCP responses |
| Automation | Shell scripts, piping | AI agent workflows |
| Install | `pip install seedream-cli` | `pip install mcp-seedream-pro` |

Both tools use the same AceDataCloud API and share the same API token.

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing`)
5. Open a Pull Request

### Development Requirements

- Python 3.10+
- Dependencies: `pip install -e ".[all]"`
- Lint: `ruff check . && ruff format --check .`
- Test: `pytest`

## License

This project is licensed under the MIT License — see the [LICENSE](https://github.com/AceDataCloud/Clis/blob/main/seedream/LICENSE) file for details.
