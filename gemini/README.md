# Gemini CLI

A command-line tool for Gemini AI via [AceDataCloud](https://platform.acedata.cloud).

## Installation

```bash
python -m pip install "git+https://github.com/AceDataCloud/Clis.git@main#subdirectory=gemini"
```

## Get your Ace Data Cloud API key

1. Open [Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen) and sign in or register.
2. Find **General application**, or choose **Initialize General Application** if needed. Check model access, balance and [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Copy only the raw token, without spaces, quotes or `Bearer `. A `platform-...` management token cannot replace it.

![Copy the General application API key](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen). Keep the key out of prompts and Git commits.

## Quick Start

```bash
export ACEDATACLOUD_API_TOKEN=your_token
gemini generate-content --model gemini-3.1-flash-lite \
  --contents '[{"role":"user","parts":[{"text":"Reply with exactly: Hello!"}]}]' \
  --generation-config '{"maxOutputTokens":128}' --json
```

```json
{
  "candidates": [
    {
      "content": {
        "role": "model",
        "parts": [{"text": "Hello!"}]
      },
      "finishReason": "STOP"
    }
  ],
  "modelVersion": "gemini-3.1-flash-lite",
  "model": "gemini-3.1-flash-lite"
}
```

This is an excerpt of the Backend's documented response, omitting usage details; generated text and usage vary. Read `candidates[].content.parts[].text` and check `finishReason` for truncation. See the [native Generate Content guide (English)](https://platform.acedata.cloud/documents/gemini-generate-content-api?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

## Commands

| Command | Description |
|---------|-------------|
| `gemini chat <prompt>` | Chat with a Gemini model |
| `gemini generate <prompt>` | Generate a video from a text prompt |
| `gemini image-to-video <prompt>` | Generate a video from reference image(s) |
| `gemini video-to-video <prompt>` | Generate a video from a reference video |
| `gemini generate-content` | Generate content with the native Gemini API |
| `gemini stream-generate-content` | Generate streamed content with the native Gemini API |
| `gemini task <task_id>` | Query a task status |
| `gemini tasks <task_ids...>` | Query multiple tasks |
| `gemini wait <task_id>` | Wait for a task to complete |
| `gemini models` | List available Gemini models |
| `gemini config` | Show current configuration |

## Global Options

```
--token TEXT    API token (or set ACEDATACLOUD_API_TOKEN env var)
--version       Show version
--help          Show help message
```

## Available Chat Models

| Model | Notes |
|-------|-------|
| `gemini-4-carbon` | Advanced reasoning; Chat Completions available, native Generate Content temporarily unavailable |
| `gemini-4-neon` | Reasoning for software engineering and research; Chat Completions and native Generate Content |
| `gemini-helium` | Use `gemini chat`, not the native Generate Content commands |
| `gemini-4-hydrogen` | Fast reasoning; Chat Completions available, native Generate Content temporarily unavailable |
| `gemini-4-argon` | Deep reasoning; Chat Completions and native Generate Content |
| `gemini-3.7-flash` | Gemini 3.7 Flash |
| `gemini-3.6-flash` | Gemini 3.6 Flash |
| `gemini-3.5-flash` | Gemini 3.5 Flash |
| `gemini-3.5-flash-lite` | Gemini 3.5 Flash Lite |
| `gemini-3.1-flash-lite` | Gemini 3.1 Flash Lite |
| `gemini-3.1-pro-preview` | Gemini 3.1 Pro Preview |
| `gemini-3-flash-preview` | Gemini 3 Flash Preview |
| `gemini-2.5-pro` | Gemini 2.5 Pro |
| `gemini-2.5-flash` | Gemini 2.5 Flash (default) |
| `gemini-2.5-flash-lite` | Gemini 2.5 Flash Lite |

For `gemini-helium`, send text with `gemini chat "Explain rainbows in one sentence" --model gemini-helium --json` and read `choices[0].message.content`. The platform may use another model to fulfill the request; the response `model` field preserves `gemini-helium`. The [Chat Completions documentation (English)](https://platform.acedata.cloud/documents/gemini-chat-completions?lang=en) covers the request format.

The native `generate-content` and `stream-generate-content` commands default to the stable
`v1` API. Add `--api-version v1beta` to either command to use the beta endpoint.

## Native image generation and editing

Use `gemini generate-content` for these models, not `gemini chat` or the video
commands. Use the exact Gemini model ID, not an alias from Nano Banana Images.

| Model | Gemini model ID | Supported image sizes | SSE streaming |
|---|---|---|---|
| Nano Banana | `gemini-2.5-flash-image` | 1K | Yes |
| Nano Banana 2 | `gemini-3.1-flash-image` | 512px, 1K, 2K, 4K | Yes |
| Nano Banana Pro | `gemini-3-pro-image` | 1K, 2K, 4K | Yes |
| Nano Banana 2 Lite | `gemini-3.1-flash-lite-image` | 1K | No |
| Nano Banana 2.1 | `gemini-nano-banana-2.1` | 1K, 2K, 4K | No |
| Nano Banana 3 | `gemini-nano-banana-3` | 1K, 2K, 4K, 8K | No |

The server defaults to 1K. Nano Banana 2 also accepts `512` or `0.5K` for
512px, and 2 Lite accepts `1024px` for 1K. Image requests support only one
candidate (`candidateCount: 1`). If you set `responseModalities`, include `IMAGE`.

```bash
gemini generate-content --model gemini-nano-banana-3 \
  --contents '[{"role":"user","parts":[{"text":"A product photo of a blue ceramic mug"}]}]' \
  --generation-config '{"responseModalities":["IMAGE"],"imageConfig":{"imageSize":"1K","aspectRatio":"1:1"}}' \
  --json > response.json
```

The request is synchronous. Decode `candidates[].content.parts[].inlineData.data`
from Base64 and use `inlineData.mimeType` to choose the file extension. Skip any
part marked `thought`. To edit a reference image, include an `inlineData` part
with its MIME type and Base64 bytes alongside the edit instruction. When reusing
conversation history, preserve the original part order and `thoughtSignature`.
For models with SSE support, use `stream-generate-content --alt sse`. See the
[native API guide (English)](https://platform.acedata.cloud/documents/gemini-generate-content-api?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen)
for an image-saving example and [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen) for rates by model and size.

## Gemini 4 Argon

Use `gemini-4-argon` for ordinary or streaming text replies on Chat Completions and native Generate Content. Thinking consumes part of the output budget; Google's guidance recommends at least 32768 output tokens for routine tasks. Adjust the budget and `GEMINI_REQUEST_TIMEOUT` to your workload, and inspect the returned stop reason for incomplete output.

```bash
GEMINI_REQUEST_TIMEOUT=300 gemini chat "Review this design" \
  --model gemini-4-argon --max-tokens 32768 --json
GEMINI_REQUEST_TIMEOUT=300 gemini chat "Review this design" \
  --model gemini-4-argon --max-tokens 32768 --stream
GEMINI_REQUEST_TIMEOUT=300 gemini generate-content \
  --model gemini-4-argon \
  --contents '[{"role":"user","parts":[{"text":"Review this design"}]}]' \
  --generation-config '{"maxOutputTokens":32768}' --json
```

For native streaming, replace `generate-content` with `stream-generate-content` and add `--alt sse`. Streaming commands print raw SSE lines. These endpoints do not provide Google Interactions background long-output jobs or server-side sessions. Argon supports implicit caching only, not explicit cached content; its sampling parameters (`temperature`, `top_p`, `top_k`) are ignored. Model defaults are unchanged.

## Gemini 4 native pricing

For `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen` and `gemini-4-neon`, `generate-content` and `stream-generate-content` use native API pricing. At the maximum package's Credits exchange rate, input, output and cached-input rates are 70% of the corresponding Google Gemini API Standard rates; account usage discounts apply separately. Thinking tokens count as output, and tool-use prompt tokens count as input. A native price entry does not override the availability limitations in the model table above or set Chat Completions pricing.

Use [current platform pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen) rather than hard-coding promotional prices. Non-streaming JSON and terminal streaming events can include normalized `usage.cost` as a cost preview; it is optional, and final billing follows usage records. The CLI preserves the full response with `--json` and prints raw streaming events. See the [native API guide (English)](https://platform.acedata.cloud/documents/gemini-generate-content-api?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [Google Standard pricing](https://aistudio.google.com/docs/pricing).

## Native thought summaries

For `generate-content` and `stream-generate-content`, the API defaults
`generationConfig.thinkingConfig.includeThoughts` to `false`. Omit it or set it
to `false` to hide thought-summary text in JSON and SSE responses. To request
summaries, explicitly pass the JSON boolean `true`:

```bash
gemini generate-content --model gemini-2.5-flash \
  --contents '[{"role":"user","parts":[{"text":"Explain quantum entanglement"}]}]' \
  --generation-config '{"thinkingConfig":{"includeThoughts":true}}' --json
```

For streaming, use the same options with `stream-generate-content --alt sse`.
Summaries are not guaranteed even when requested. This setting does not enable
or disable internal thinking: `thinkingBudget` or `thinkingLevel` controls its
budget or depth where supported by the model. The CLI passes your generation
config unchanged and leaves API defaults to the server.

Hiding summaries does not guarantee lower thinking token usage or cost;
`usageMetadata`, `usage` and `thoughtsTokenCount` still reflect actual usage.
`thoughtSignature` is encrypted state for later turns, not summary text. When
manually reusing native history, preserve Part order and signature placement,
including empty-text or signature-only Parts. Use `--json` for the full
non-streaming response; streaming commands print raw SSE lines.

## Native audio input

`generate-content` and `stream-generate-content` accept audio alongside text,
images and video through the native `--contents` JSON array. Use `inlineData`
with `mimeType` and base64-encoded `data`, or `fileData` with `mimeType` and
`fileUri`.

For a remote recording, replace the example URL with your audio file's directly
accessible HTTPS URL. It must not require login; any signed URL must remain
valid throughout processing.

```bash
GEMINI_REQUEST_TIMEOUT=300 gemini generate-content \
  --model gemini-2.5-flash \
  --contents '[{"role":"user","parts":[
    {"text":"Summarize this recording."},
    {"fileData":{"mimeType":"audio/mpeg","fileUri":"https://example.com/audio.mp3"}}
  ]}]' \
  --json
```

Non-streaming audio analysis returns only when processing finishes and can take
more than 90 seconds. Set `GEMINI_REQUEST_TIMEOUT` before starting the CLI to a
sufficiently long value for the file size and workload; 300 seconds above is an
example, not a guaranteed processing limit. The default is 30 seconds. This
setting controls HTTPX network timeouts, not an overall wall-clock deadline.
For streaming, use `stream-generate-content` with the same contents and
`--alt sse`.

Audio output, built-in tools and explicit context caching do not have uniformly
guaranteed availability. Audio input support does not imply those capabilities
are supported by every model.

## Available Video Models

| Model | Notes |
|-------|-------|
| `omni-flash` | Gemini video generation model (default) |

### Omni 1.2 Flash video

Generate a three-second clip with `gemini generate "A blue paper boat" --model omni-1.2-flash --resolution 720p --duration 3`. Use `video-to-video --mode edit` with a source video to edit it or `--mode extend --duration 3` to append three seconds. The 360p, 720p/1080p and 4K rates are 0.40, 0.65 and 1.30 Credits per second.

## Configuration

Set environment variables or use a `.env` file:

```bash
ACEDATACLOUD_API_TOKEN=your_token
ACEDATACLOUD_API_BASE_URL=https://api.acedata.cloud
GEMINI_REQUEST_TIMEOUT=30
```

## License

MIT
