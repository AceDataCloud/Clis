# Claude CLI

A command-line tool for Claude AI models via AceDataCloud.

## Installation

```bash
pip install claude-cli
```

## Get your API key

Open [Applications](https://platform.acedata.cloud/console/applications), sign in and initialize **General application** if needed. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use the raw value, not a `platform-...` management token. Check service access, balance and [current pricing](https://platform.acedata.cloud/models). See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en).

![Copy the General application API KEY](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

## Quick Start

```bash
export ACEDATACLOUD_API_TOKEN=YOUR_API_TOKEN
claude messages "Hello, Claude" --model claude-fable-5-1 --max-tokens 1024 --json
```

Documented response excerpt, showing the content fields (generated text and usage vary):

```json
{
  "type": "message",
  "role": "assistant",
  "content": [{"type": "text", "text": "Hi! My name is Claude. How can I help you today?"}],
  "stop_reason": "end_turn",
  "usage": {"input_tokens": 12, "output_tokens": 15}
}
```

Read text blocks in `content`. This excerpt comes from the [Messages guide (English)](https://platform.acedata.cloud/documents/claude-messages?lang=en); it is not a recorded result for the newly added Gemini or Grok models.

## More examples

```bash
# Set your API token
export ACEDATACLOUD_API_TOKEN=your_token

# Chat with a Claude model (OpenAI-compatible endpoint)
claude chat "What is the capital of France?"

# Use the native Claude Messages API
claude messages "Tell me a joke" --max-tokens 1024

# Count tokens for a prompt
claude count-tokens "Hello, how are you?" --model claude-haiku-4-5-20251001

# List available models
claude models

# Show configuration
claude config
```

## Commands

- `chat` — Chat completions via the OpenAI-compatible endpoint
- `messages` — Claude native Messages API
- `count-tokens` — Count tokens for a given prompt
- `models` — List models available to Chat Completions and Messages
- `config` — Show current configuration

## Chat and Messages billing

Accepted compatible-model requests are billed for the selected model's input, output and cache usage, not a fixed fee per request. Switching interface formats does not change this to per-request billing. Check current model prices in the console and the returned `usage.cost` for the charge; billing support alone does not establish model availability or account access.

- Chat Completions `usage.prompt_tokens` includes cached tokens. Reported cache usage is settled at the corresponding cache price; do not add it to the prompt total again.
- Messages `usage.input_tokens` excludes separately reported cache-read and cache-creation tokens. Those dimensions are settled separately, so input tokens alone do not describe all billed input usage.

Use `--json` to inspect the full returned usage, including cache details and `usage.cost` when present; the default terminal summary is not a billing breakdown. These commands submit billable requests:

```bash
claude chat "Hello" --model claude-haiku-4-5-20251001 --json | jq '.usage'
claude messages "Hello" --model claude-haiku-4-5-20251001 --max-tokens 1024 --json | jq '.usage'
```

### Opus 5.6 and Sonnet 5.6 compatibility IDs

Use `claude-opus-5-6` or `claude-sonnet-5-6` with `chat` or `messages`, not `count-tokens`. These IDs also work on the [Responses API (English)](https://platform.acedata.cloud/documents/openai-responses?lang=en). The platform may use another model to fulfill the request; the response `model` field preserves the ID you sent.

```bash
claude chat "Summarize this topic in one sentence" --model claude-opus-5-6 --json
claude messages "Summarize this topic in one sentence" --model claude-sonnet-5-6 --max-tokens 1024 --json
```

### Fable 5.2

Use the full model ID `claude-fable-5-2` with `chat` or `messages`; Fable 5.1 and Fable 5 remain separate choices. Fable 5.2 currently has no Responses or Count Tokens support. Inspect generation `usage` rather than substituting another model's token count.

Adaptive thinking is always on for this model. Omit `--temperature`, `--top-p` and `--top-k`; do not try to disable thinking or force a tool call. Use Chat's `--tool-choice auto` or Messages' `--tool-choice '{"type":"auto"}'`. Prefer Messages for native thinking blocks and tool semantics, and adjust effort with `--output-config`. The output budget covers both thinking and final text:

```bash
claude messages "Review this design and its tradeoffs" --model claude-fable-5-2 \
  --max-tokens 32768 --output-config '{"effort":"high"}' --json
claude chat "Review this design and its tradeoffs" --model claude-fable-5-2 --max-tokens 32768 --json
```

At the current largest package's purchase cost (142,800 Credits / $13,584), input and output cost $3.20 and $16 per million tokens; cache reads cost $0.08 and 5-minute / 1-hour cache writes cost $4 / $6.40 per million tokens. These are 40% of official standard API prices, not a guarantee for every package or special pricing mode. Check current model pricing and your actual bill for account discounts.

### Sonnet 5.5

`claude-sonnet-5-5` is available through `chat` (ordinary or streaming Chat Completions), `messages` and `count-tokens`. Defaults and older public model IDs are unchanged. Choose Messages for native thinking blocks, signatures and tool semantics; Chat Completions returns the OpenAI-compatible format.

```bash
claude chat "Review this design and its tradeoffs" --model claude-sonnet-5-5 --json
claude messages "Review this design and its tradeoffs" --model claude-sonnet-5-5 --max-tokens 32768 --json
```

See the [Chat Completions guide (English)](https://platform.acedata.cloud/documents/claude-chat-completions?lang=en) and [Messages guide (English)](https://platform.acedata.cloud/documents/claude-messages?lang=en) for the respective parameters and response formats. Check [current pricing](https://platform.acedata.cloud/models) before changing models.

### Opus 5.5

`claude-opus-5-5` supports ordinary and streaming Chat Completions, as well as Messages. Chat compatibility does not return native thinking blocks; use Messages for complete thinking blocks, signatures and native tool semantics.

For this model's Chat requests, use only `--count 1`, omit `--temperature` or set it to at least 1, and omit `--top-p` or use its default value of 1. When calling tools, use `--tool-choice auto`, not a forced tool. Leave sufficient output budget for thinking and the final text.

```bash
claude chat "Review these tradeoffs" --model claude-opus-5-5 --max-tokens 32768
claude chat "Review these tradeoffs" --model claude-opus-5-5 --max-tokens 32768 --stream
```

`chat --stream` prints raw SSE lines, including any terminal marker and usage events returned by the server; it does not assemble a single JSON response. Use each command's `--help` to check supported model choices; model defaults are unchanged.

## Sol Fast

The public alias `gpt-5.6-sol-fast` is available through `chat`, `messages` and `count-tokens`; Claude model defaults are unchanged.

```bash
claude chat "Explain the tradeoffs" --model gpt-5.6-sol-fast
claude messages "Explain the tradeoffs" --model gpt-5.6-sol-fast --max-tokens 1024
```

## Messages model selection and structured output

`messages` and `count-tokens` also accept `gpt-6.3-astra`, `gpt-6.2-astra`
and `gpt-6.2-sol`, as well as the published GPT-6.1 Sol/Terra,
GPT-6 Sol/Luna/Astra, GPT-5.6 Sol, GLM-5/5-turbo/5.1/5.2/5.3/5.3 Flash/5.3 FlashX/5.4 and Gemini-3.6
Flash IDs. Keep the same model for token counting and generation. These additions
do not change `chat` model choices or defaults, and MiMo is not a Messages model.
Check current account access and prices before switching models.

`messages` additionally accepts `gemini-3.8-flash`, `gemini-4-argon`,
`gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemini-helium`,
`deepseek-v4.1-flash-1214`, `MiniMax-M4`, `grok-3`, `grok-4`, `grok-4.5` and
`grok-4.7`. These are not available in this CLI's `count-tokens` or `chat`
commands. For the new Gemini, DeepSeek and MiniMax compatibility IDs, start
with text and read `content` text blocks; the response `model` field preserves
the requested ID, even when another model fulfills the request.
See the [Messages guide (English)](https://platform.acedata.cloud/documents/claude-messages?lang=en).

Requests and responses retain the Messages format. Supply tools with
`tools[].input_schema`; `--tool-choice '{"type":"auto","disable_parallel_tool_use":true}'`
disables parallel tool calls. Structured output uses `output_config.format`, and
returned text remains in Messages `content` blocks:

```bash
claude messages "Return an answer" --model gpt-6.1-terra --max-tokens 1024 \
  --output-config '{"effort":"low","format":{"type":"json_schema","schema":{"type":"object","properties":{"answer":{"type":"string"}},"required":["answer"],"additionalProperties":false}}}' --json
```

## Thinking options

`messages` and `count-tokens` send thinking settings without fixed mode/display enums, a minimum budget, or model-specific combination rules in the CLI. The platform passes or maps these fields according to the selected generation protocol; support depends on the model, and parameter errors are returned to the caller.

Use `--thinking` for a JSON object, including extension fields. The convenience flags `--thinking-type`, `--thinking-budget-tokens`, and `--thinking-display` override only their corresponding fields if supplied alongside `--thinking`. `messages --output-config` likewise preserves JSON fields and effort values.

```bash
claude messages "Explain the tradeoffs" --max-tokens 16000 \
  --thinking '{"type":"adaptive","display":"summarized"}' \
  --output-config '{"effort":"high"}'

claude messages "Explain the tradeoffs" --max-tokens 16000 \
  --thinking-type adaptive --thinking-display updates \
  --anthropic-beta thinking-display-updates-2026-08-18

claude count-tokens "Explain the tradeoffs" \
  --thinking '{"type":"adaptive","display":"updates"}' \
  --anthropic-beta thinking-display-updates-2026-08-18
```

`display=updates` is a beta mode that requires the `anthropic-beta: thinking-display-updates-2026-08-18` header. Supply it with `--anthropic-beta` (comma-separated values can be used for multiple betas); the CLI does not add it automatically. Actual support and output depend on the selected model. Thinking and final text share the `max_tokens` output budget, so allow enough tokens for both.

## API key help

See [Get your API key](#get-your-api-key) above.
