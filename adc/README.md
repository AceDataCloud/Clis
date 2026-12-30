# AceDataCloud CLI

Unified command-line interface for all AceDataCloud AI services — images, videos, music, and search.

With the optional privacy setting below, `adc auth login` accepts the original application key via a hidden prompt and writes a private local configuration. This file contains the key. Prefer the process environment on shared machines.

## Get your Ace Data Cloud API key

Set `ACEDATACLOUD_API_KEY_ONCE=true` to hide key fragments in CLI status and configuration output. The setting is local and does not change server policy. Existing saved API keys continue to work. If the original key is lost, issue a replacement, update and verify every caller, then revoke the old key. Keep account, browser and MCP session tokens out of `ACEDATACLOUD_API_TOKEN`.

1. Open [Ace Data Cloud → Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen). Sign in, or register an account first.
2. Find **General application**. If it has not been created, choose **Initialize General Application**. A general key can use the services available to your account; a dedicated application's key is limited to its service. Check the required service/model access and [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use the raw token value without quotes, spaces or `Bearer `. A `platform-...` account-management token cannot replace it.

Check the key's service access and balance before submitting; task lookup permission alone does not permit generation. See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

![Copy an application API key or open Manage Keys](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

Save the key in the client's credential store or the environment variable shown below. Never put it in a prompt, shared workflow, screenshot, or Git commit. If authentication fails, check the full copied value, application/service access, expiration, usage limit, and balance before creating another key.

## Installation

```bash
pip install acedatacloud-cli
```

Use `adc services` to list the built-in routes. For Nano Banana, both `--service nano-banana` and `--service nanobanana` work for images and task lookups. Sora generation is retired. For new videos, select Seedance, Veo, Luma, Kling, HappyHorse, or Wan.

## Quick Start

```bash
export ACEDATACLOUD_API_TOKEN=YOUR_API_TOKEN
adc image "Minimal editorial product illustration: one plain white ceramic coffee mug centered on a solid cobalt blue tabletop, pale cream background, soft shadow, clean geometric shapes, no text, no logo, portrait composition" --service gpt-image --model gpt-image-2 --size 1024x1536 --json
```

Documented result, showing only the image-delivery field (your image will differ):

```json
{"data": [{"url": "https://cdn.acedata.cloud/18240dc44b9c.png"}]}
```

This synchronous command waits for the image. Open or download `data[0].url`. The [image generation guide (English)](https://platform.acedata.cloud/documents/openai-images-generations?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) records this prompt, model, size and result. Account and regional availability still apply.

## More examples

```bash
# Save your API token
adc auth login

# Generate an image
adc image "A sunset over mountains, photorealistic"

# Generate a video
adc video "A cinematic ocean scene"

# Generate music
adc music "Upbeat electronic dance track"

# Search the web
adc search "artificial intelligence"

# Check task status
adc task abc123 -s flux

# Wait for completion
adc wait abc123 -s flux
```

## Find a service by name

```bash
adc packages suno
adc packages "gpt image" --json
adc packages "nano banana"
```

This local directory shows Ace-maintained service packages and their observed publication state. It never installs a package or submits a request. HappyHorse's standalone CLI is published; its directory entry carries the exact first-release version/hash/install receipt. The independent MCP entry remains available. See the [service-name directory](https://github.com/AceDataCloud/Clis/blob/main/docs/SERVICE_PACKAGES.md) for publisher checks and first-use steps.

## GPT Image and Kling

Choose the GPT Image model explicitly. The default request waits for the images. Its result includes `data[].url` or `data[].b64_json`. Pass `--async` to request a task ID for later lookup, and `--json` to preserve the entire response. An image URL selects the edit operation.

```bash
adc image "A red fox in the snow" --service gpt-image --model gpt-image-2 --size 1024x1024
adc image "Add a blue scarf" --service gpt-image --model gpt-image-2 --image-url https://example.com/fox.png --async --json
adc task TASK_ID --service gpt-image --json
```

For Wan 2.7, use `--model wan2.7-t2v` for text or `--model wan2.7-i2v --image-url URL` for a first frame. Use the dedicated Wan CLI for typed references, clip continuation and video editing.

Kling returns a task ID for video generation. Use `--image-url` for an opening reference frame, or omit it for text-to-video. Model, mode, duration and aspect ratio are passed through to the Kling API.

```bash
adc video "A heron lands by the lake" --service kling --model kling-v3 --mode pro --duration 5 --aspect-ratio 16:9
adc video "Slow pan toward the horizon" --service kling --image-url https://example.com/landscape.jpg
adc wait TASK_ID --service kling --json
```

## HappyHorse and Wan

Both services submit video jobs asynchronously. Use `--image-url` to animate a first frame. Save the original `task_id` and use the same service for retrieval or waiting.

```bash
adc video "A paper boat drifting" --service happyhorse --resolution 720P --json
adc task TASK_ID --service happyhorse --json
adc video "Slow pan toward the horizon" --service wan --image-url https://example.com/frame.png --json
adc wait TASK_ID --service wan --json
```

`adc wait` exits nonzero when the task fails or finishes without a video. Explore advanced reference and editing options in the [HappyHorse CLI](https://github.com/AceDataCloud/HappyHorseCli) and [Wan CLI](https://github.com/AceDataCloud/WanCli).

## Concurrent requests and balance

Trial accounts can submit concurrent requests, subject to balance, API key quota
and endpoint rate limits. On pay-as-you-go requests that reserve Credits, the
hold reduces the balance available to other requests until settlement. See the
[application balance guide (English)](https://platform.acedata.cloud/documents/platform-application-consume-global?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

On HTTP 429 `too_many_requests`, reduce the request rate. The CLI exits nonzero
without automatically retrying. An accepted task can keep running after a
disconnect or proxy timeout. Use `adc task TASK_ID --service SERVICE` or
`adc wait TASK_ID --service SERVICE` to check the original task before resubmitting.
If it remains unsettled, retain its `trace_id` and contact support.

## Configuration

Get your API token at [platform.acedata.cloud](https://platform.acedata.cloud?utm_source=github&utm_medium=referral&utm_campaign=evergreen).

```bash
# Option 1: Login command (saves to ~/.config/adc/config)
adc auth login

# Option 2: Environment variable
export ACEDATACLOUD_API_TOKEN=your_token

# Option 3: Per-command flag
adc --token your_token image "A sunset"
```

## Commands

### Image Generation

```bash
adc image "A sunset over mountains"                        # Flux (default)
adc image "Logo design" --service seedream                  # Seedream
adc image "Add sunglasses" --image-url https://...         # Edit with Flux
adc image "A landscape" -m flux-pro-1.1-ultra -s 16:9     # Custom model & size
```

When editing with Nano Banana, omit `--size` to let the model use reference-guided framing.
For Nano Banana, `--size auto` selects prompt-inferred aspect ratio (not
resolution); explicit ratios such as `16:9` and resolutions such as `2K`
retain their meanings. Both service aliases work for generation and editing:

```bash
adc image "A wide landscape" --service nano-banana --model nano-banana-2.1 --size auto --json
```

Use `--model nano-banana-3` for 1K/2K/4K/8K generation or reference-image editing. `--size 1:4`, `4:1`, `1:8`, or `8:1` selects its extended aspect ratios; `--size 8K` selects resolution instead (Nano Banana 3 only). Available ratios depend on the model. Neither Nano Banana 2.1 nor 3 has an `:official` variant; omitting `--model` still uses the API default `nano-banana`.

With `--service nano-banana` or `nanobanana` and `--model nano-banana-3`, add `--background transparent` for an alpha-channel PNG. Use `--layers` for ordered raster layers; the CLI submits `count=1`. Omit `--background` or choose `auto` or `opaque` when splitting layers; `transparent` cannot be combined with `--layers`. Add `--image-url` to split a reference image. These options are not available for other models or services.

ADC submits Nano Banana requests asynchronously. Save the returned `task_id` and poll that same task with `adc wait TASK_ID --service nano-banana --json` (or the `nanobanana` alias); do not resubmit while pending. In the completed task's `response.data[]`, read `image_url` and stack layers by ascending `z_index`: 0 is the opaque base with occluded areas filled in; higher indices are transparent foreground PNGs on the same canvas. One successfully delivered layer set is billed once at the selected resolution, not once per layer.

Nano Banana 3 charges 0.28 Credits per successful image at 1K/2K, 0.44 Credits at 4K and 0.71 Credits at 8K. Nano Banana 2's 4K tier remains 0.33 Credits. `--count` supports 1–4; billing uses the actual successful count. See [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen) and the [Nano Banana guide (English)](https://platform.acedata.cloud/documents/nano-banana-images?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

### Video Generation

```bash
adc video "A cinematic sunset"                              # Luma (default)
adc video "Clouds moving" --service veo                     # Veo
adc video "Dance scene" --service seedance                  # Seedance
adc video "Cat playing" --loop -a 16:9                      # Loop + aspect ratio
```

### Music Generation

```bash
adc music "An upbeat electronic dance track"
adc music "Calm piano jazz" --instrumental
```

### Web Search

```bash
adc search "artificial intelligence"
adc search "tech news" -t news --time-range qdr:d
adc search "sunset photos" -t images -c us
adc search "apple inc" --resolve-links --json
```

`--resolve-links` sends `resolve_links: true` to the API; it is off by default. The API resolves Google redirect URLs in result `link` fields in parallel, waiting at most **2 seconds per page**. Entries that time out or cannot be resolved retain their original links; the CLI does not resolve URLs itself. See the [Google SERP documentation (English)](https://platform.acedata.cloud/documents/serp-google?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

### Task Management

```bash
adc task abc123 -s flux          # Check task status
adc task def456 -s luma --json   # JSON output
adc wait abc123 -s flux          # Wait for completion
adc wait def456 -s suno --interval 10 --timeout 300
```

Suno queries can return HTTP 200 before the task finishes or when the task itself failed. `adc wait TASK_ID --service suno --json` polls that same ID until `finished_at` has a value, then checks `response.success`. It prints the terminal record, including `response.data` or `response.error`, and exits nonzero on failure without resubmitting music generation. See the [Suno task guide (English)](https://platform.acedata.cloud/documents/suno-tasks-integration?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

### Info & Auth

```bash
adc services                     # List all available services
adc config                       # Show configuration
adc auth login                   # Save API token
adc auth status                  # Check auth status
```

## JSON Output

All commands support `--json` for machine-readable output:

```bash
adc image "A sunset" --json | jq '.task_id'
adc search "test query" --json | jq '.organic[].title'
```

## Supported Services

| Service      | Type   | Command                    |
| ------------ | ------ | -------------------------- |
| Flux         | Image  | `adc image --service flux` |
| Seedream     | Image  | `adc image --service seedream` |
| NanoBanana   | Image  | `adc image --service nanobanana` |
| Suno         | Music  | `adc music`                |
| Luma         | Video  | `adc video --service luma` |
| Veo          | Video  | `adc video --service veo`  |
| Seedance     | Video  | `adc video --service seedance` |
| SERP         | Search | `adc search`               |

## Development

```bash
# Install with dev dependencies
pip install -e ".[all]"

# Run tests
pytest

# Lint
ruff check .
ruff format --check .
```

## License

MIT

### HappyWan Standard

Use `adc video "A paper boat on a pond" --service wan --model happywan --resolution 480P --duration 2 --json`. Add `--image-url` to supply a first frame. The dedicated Wan CLI also exposes editing, extension and last-frame options.

Choose `happywan-prime` for accelerated HappyWan or `wan3.0-video-prime` for accelerated Wan 3. Prime retains the input contract of its family; task results include actual usage and cost.
