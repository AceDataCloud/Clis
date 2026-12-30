# Wan CLI

[![PyPI version](https://img.shields.io/pypi/v/wan-cli.svg)](https://pypi.org/project/wan-cli/)
[![PyPI downloads](https://img.shields.io/pypi/dm/wan-cli.svg)](https://pypi.org/project/wan-cli/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A command-line tool for AI video generation using [Tongyi Wansiang](https://platform.acedata.cloud/?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) through the [AceDataCloud API](https://platform.acedata.cloud/?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

Generate AI videos directly from your terminal — no MCP client required.

## Quickstart

1. Sign in at [Applications](https://platform.acedata.cloud/console/applications?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).
2. Open **General application**, choosing **Initialize General Application** if needed.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Save the raw value in `ACEDATACLOUD_API_TOKEN` without `Bearer `.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) and [current pricing](https://platform.acedata.cloud/models?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

```bash
pip install wan-cli
export ACEDATACLOUD_API_TOKEN='YOUR_API_KEY'
wan generate "Astronauts shuttle from space to volcano" --model wan2.6-t2v --json
```

```json
{
  "state": "completed",
  "prompt": "Astronauts shuttle from space to volcano",
  "success": true,
  "task_id": "5636d6ba-957f-475e-a98a-718a07ee89a6",
  "video_id": "b4ef4c5e-9680-41c8-a678-0ce2ce6194de",
  "video_url": "https://cdn.acedata.cloud/43a57990c0.mp4",
  "video_width": 1552,
  "video_height": 656,
  "thumbnail_url": "https://cdn.acedata.cloud/4hfydw.jpg",
  "thumbnail_width": 1552,
  "thumbnail_height": 656
}
```

Open the `video_url` in the documented synchronous result above. See the [video API reference (English)](https://platform.acedata.cloud/documents/wan-videos?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

## Wan 2.7 and Wan 2.6 Reference Flash

These five models support `720P` (default) and `1080P`. Choose the exact public model ID:

| Model | Input | Output duration |
|---|---|---|
| `wan2.7-t2v` | Prompt; optional `--audio-url` | 2–15 seconds |
| `wan2.7-i2v` | `first_frame` or `first_clip`, optionally `last_frame`; `driving_audio` with first-frame input | 2–15 seconds |
| `wan2.7-r2v` | Prompt and one to five `reference_image` or `reference_video` items; optional `first_frame` | 2–15 seconds, capped at 10 with video references |
| `wan2.7-videoedit` | One `video` and up to four `reference_image` items | Omit or set `0` to keep the source length; use 2–10 seconds to trim |
| `wan2.6-r2v-flash` | Prompt and one to five `reference_image` or `reference_video` items (up to three videos); use `--audio` or `--no-audio` to choose the audio tier | 2–10 seconds |

```bash
wan generate 'Sunlight on the ocean' -m wan2.7-t2v --duration 5 --resolution 720P
wan image-to-video 'Pan left' -m wan2.7-i2v -i https://example.com/frame.png
wan generate 'A slow walk through the park' -m wan2.7-r2v \
  --media reference_image=https://example.com/character.png \
  --reference-voice 1=https://example.com/voice.wav
wan generate -m wan2.7-videoedit --media video=https://example.com/source.mp4 \
  --duration 0 --audio-setting origin
```

`--reference-voice INDEX=URL` attaches an optional voice to the specified reference image or video in `wan2.7-r2v` (1-based media order). `--audio-setting origin` retains the source audio for video editing. For async submission, add `--async --json`, save the returned `task_id`, then use `wan wait "$TASK_ID" --json` to poll that same ID. Read the completed URL from `response.data.video_url` on the task record. Check pricing before submitting; reference and editing models can bill for input video seconds as well as output.

## Commands

| Command | Description |
|---------|-------------|
| `wan generate [prompt]` | Generate or edit video; prompt optional for Wan 2.7 I2V and editing |
| `wan image-to-video <prompt> -i <url>` | Generate a video from a reference image |
| `wan task <task_id>` | Query a single task status |
| `wan tasks <id1> <id2>...` | Query multiple tasks at once |
| `wan wait <task_id>` | Wait for task completion with polling |
| `wan models` | List available Wan models |
| `wan resolutions` | List available resolutions |
| `wan config` | Show current configuration |


## Global Options

```
--token TEXT    API token (or set ACEDATACLOUD_API_TOKEN env var)
--version       Show version
--help          Show help message
```

Most commands support:

```
--json                        Output raw JSON (for piping/scripting)
--model TEXT                  Wan model version (default: wan2.6-t2v)
--resolution TEXT             Output resolution: 480P, 720P, 1080P
--duration TEXT               Model-specific duration; see wan generate --help
--shot-type TEXT              Shot type: single, multi
--audio/--no-audio            Whether the video has sound
--prompt-extend/--no-prompt-extend  Enable prompt intelligent rewriting
--media TYPE=URL              Media item (repeatable)
--ratio TEXT                  Aspect ratio: adaptive, 16:9, 4:3, 1:1, 3:4, 9:16
--seed INTEGER                Random seed (0-2147483647)
--watermark/--no-watermark    Whether to add a watermark
```

## Available Models

| Model | Type | Notes |
|-------|------|-------|
| `wan2.6-t2v` | Text-to-Video | Text-to-video generation (default) |
| `wan2.6-i2v` | Image-to-Video | Image-to-video generation |
| `wan2.6-i2v-flash` | Image-to-Video Flash | Fast image-to-video generation |
| `wan2.6-r2v` | Reference-to-Video | Reference video-to-video generation |
| `wan3.0-video` | Video Generation | Wan 3.0 video generation |


## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ACEDATACLOUD_API_TOKEN` | API token from AceDataCloud | *Required* |
| `ACEDATACLOUD_API_BASE_URL` | API base URL | `https://api.acedata.cloud` |
| `WAN_DEFAULT_MODEL` | Default model | `wan2.6-t2v` |
| `WAN_REQUEST_TIMEOUT` | Timeout in seconds | `1800` |

## Development

### Setup Development Environment

```bash
git clone https://github.com/AceDataCloud/WanCli.git
cd WanCli
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,test]"
```

### Run Tests

```bash
pytest
pytest --cov=wan_cli
pytest tests/test_integration.py -m integration
```

### Code Quality

```bash
ruff format .
ruff check .
mypy wan_cli
```

## Docker

```bash
docker pull ghcr.io/acedatacloud/wan-cli:latest
docker run --rm -e ACEDATACLOUD_API_TOKEN=your_token \
  ghcr.io/acedatacloud/wan-cli generate "Astronauts shuttle from space to volcano"
```

## Project Structure

```
WanCli/
├── wan_cli/                # Main package
│   ├── __init__.py
│   ├── __main__.py            # python -m wan_cli entry point
│   ├── main.py                # CLI entry point
│   ├── core/                  # Core modules
│   │   ├── client.py          # HTTP client for Wan API
│   │   ├── config.py          # Configuration management
│   │   ├── exceptions.py      # Custom exceptions
│   │   └── output.py          # Rich terminal formatting
│   └── commands/              # CLI command groups
│       ├── video.py           # Video generation commands
│       ├── task.py            # Task management commands
│       └── info.py            # Info & utility commands
├── tests/                     # Test suite
├── Dockerfile                 # Container image
├── deploy/                    # Kubernetes deployment configs
├── .env.example               # Environment template
├── pyproject.toml             # Project configuration
└── README.md
```

## License

This project is licensed under the MIT License — see the [LICENSE](https://github.com/AceDataCloud/Clis/blob/main/wan/LICENSE) file for details.

## HappyWan Standard

```bash
wan generate "A paper boat drifting across a lake" --model happywan --resolution 480P --duration 2 --return-last-frame --async --json
wan task TASK_ID --json
```

Use a typed `--media reference_video=URL` with `--reference-task-type edit` or `extend`. The output can be MP4 or MOV. HappyWan accepts 2–45 seconds or automatic duration (`-1`).

Choose `happywan-prime` for accelerated HappyWan or `wan3.0-video-prime` for accelerated Wan 3. Prime retains the input contract of its family; task results include actual usage and cost.
