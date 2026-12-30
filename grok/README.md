# Grok CLI

A command-line tool for Grok chat completions and video generation through the AceDataCloud platform.

## Installation

```bash
python -m pip install "git+https://github.com/AceDataCloud/Clis.git#subdirectory=grok"
```

## Quickstart

1. Sign in to [Ace Data Cloud → Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
2. Open **General application**. If it does not exist yet, choose **Initialize General Application**.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use the raw key, without a `Bearer ` prefix.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [current Grok pricing](https://platform.acedata.cloud/services/grok?tab=pricing&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

Generate a six-second video and wait for the result:

```bash
export ACEDATACLOUD_API_TOKEN=your_token

grok video "A cinematic shot of a kitten chasing a butterfly in a sunlit garden" \
  --model grok-imagine-video-1.5-fast:reverse --resolution 480p --duration 6 --json
```

```json
{
  "success": true,
  "task_id": "b8976e18-32dc-4718-9ed8-1ea090fcb6ea",
  "trace_id": "fb751e1e-4705-49ea-9fd4-5024b7865ea2",
  "data": [
    {
      "id": "grok-imagine-video-1.5-fast:reverse:41eb9a5f-3b2d-4d1e-9f5a-6c2f1a0b9e77",
      "video_url": "https://cdn.acedata.cloud/c8cbf53aa0.mp4",
      "state": "succeeded"
    }
  ]
}
```

Open `data[0].video_url` to play the generated video.

## Commands

### `chat`

Chat with a Grok model.

```bash
grok chat "Your prompt here" [OPTIONS]
```

Options:
- `-m, --model`: Model to use (`grok-4.5`, `grok-4`, `grok-3`, default: `grok-4`)
- `-s, --system`: System prompt
- `--temperature`: Sampling temperature (0-2)
- `--max-tokens`: Maximum tokens to generate
- `--max-completion-tokens`: Upper bound on tokens that can be generated for a completion
- `-n, --count`: Number of completion choices
- `--top-p`: Nucleus sampling probability
- `--frequency-penalty`: Frequency penalty (-2.0 to 2.0)
- `--presence-penalty`: Presence penalty (-2.0 to 2.0)
- `--seed`: Seed for deterministic sampling
- `--stop`: Stop sequences (repeatable)
- `--user`: End-user identifier
- `--reasoning-effort`: Reasoning effort level (minimal/low/medium/high)
- `--service-tier`: Service tier (auto/default/flex/scale/priority)
- `--logprobs`: Return log probabilities of output tokens
- `--top-logprobs`: Number of most likely tokens with log probabilities to return
- `--parallel-tool-calls`: Enable parallel function calling during tool use
- `--store`: Store the output of this completion request
- `--json`: Output raw JSON

### `video`

Generate a video using Grok.

```bash
grok video [PROMPT] [OPTIONS]
```

Options:
- `-m, --model`: Video model (`grok-imagine-video-1.5-fast:reverse`, `grok-imagine-video:reverse`, `grok-imagine-video:official`, `grok-imagine-video-1.5:official`, `grok-imagine-video`, default: `grok-imagine-video-1.5-fast:reverse`)
- `--image-url`: Reference image URL for image-to-video
- `--reference-image-url`: Additional reference image URLs (repeatable)
- `-a, --aspect-ratio`: Aspect ratio (1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3)
- `-r, --resolution`: Output resolution (480p, 720p, 1080p)
- `--duration`: Duration in seconds (default: `6`)
- `--callback-url`: Webhook callback URL
- `--async`: Submit asynchronously
- `--json`: Output raw JSON

#### Video pricing

| Model | Billing |
| --- | --- |
| `grok-imagine-video-1.5-fast:reverse` (default) | 0.77 Credits per video for 6–10 seconds, 1.97 for 11–20 seconds, and 3.06 for 21–30 seconds, regardless of resolution. |
| `grok-imagine-video:reverse` | 0.126 Credits per output second (1.26 Credits for 10 seconds). |

See the [Grok Videos API reference (English)](https://platform.acedata.cloud/documents/grok-videos?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) for model limits and other billing details.

### `task`

Query a single task status.

```bash
grok task <task_id>
```

### `tasks`

Query multiple tasks at once.

```bash
grok tasks <task_id1> <task_id2> ...
```

### `wait`

Wait for a task to complete, polling periodically.

```bash
grok wait <task_id> [--interval SECONDS] [--timeout SECONDS]
```

### `models`

List available Grok models.

```bash
grok models [--type chat|video|all]
```

### `config`

Show current configuration.

```bash
grok config
```

## Optional: use a separate API credential

For independent expiration or revocation, create a credential under **General application → Keys / Manage Keys → Create**. Allow video generation and, if you submit jobs asynchronously, task retrieval. Set `ACEDATACLOUD_API_TOKEN` to the new raw key. A separate credential is not required if you use the General application key.
