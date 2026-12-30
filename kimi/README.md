# Kimi CLI

A command-line tool for Kimi chat completions through the AceDataCloud platform.

## Installation

```bash
pip install kimi-cli
```

## Get your API key

Open [Applications](https://platform.acedata.cloud/console/applications), sign in and initialize **General application** if needed. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use the raw value, not a `platform-...` management token. Check service access, balance and [current pricing](https://platform.acedata.cloud/models). See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en).

![Copy the General application API KEY](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

## Quick Start

```bash
export ACEDATACLOUD_API_TOKEN=YOUR_API_TOKEN
kimi chat "Hello" --model kimi-k3 --reasoning-effort max --json
```

Documented K3 response excerpt (generated text and usage vary):

```json
{
  "model": "kimi-k3",
  "choices": [{"index": 0, "message": {"role": "assistant", "content": "Hello! How can I help you today?"}, "finish_reason": "stop"}],
  "usage": {"prompt_tokens": 86, "completion_tokens": 206, "total_tokens": 292}
}
```

Read `choices[0].message.content`. This recorded response is from the [Kimi guide (English)](https://platform.acedata.cloud/documents/kimi-chat-completions?lang=en), not a K2.7 Code result.

## More examples

```bash
# Set your API token
export ACEDATACLOUD_API_TOKEN=your_token

# Chat with Kimi
kimi chat "What is the capital of France?"

# Use a specific model
kimi chat "Explain quantum computing" -m kimi-k3.1-pro --reasoning-effort low

# List available models
kimi models

# Show configuration
kimi config
```

## Commands

### `chat`

Chat with a Kimi model.

```bash
kimi chat "Your prompt here" [OPTIONS]
```

Options:
- `-m, --model`: Model to use (default: `kimi-k3.1-pro`)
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
- `--reasoning-effort`: Reasoning effort level (`low`, `high`, or `max`)
- `--service-tier`: Service tier (auto/default/flex/scale/priority)
- `--logprobs`: Return log probabilities of output tokens
- `--top-logprobs`: Number of most likely tokens with log probabilities to return
- `--parallel-tool-calls`: Enable parallel function calling during tool use
- `--store`: Store the output of this completion request
- `--json`: Output raw JSON

K3.1 Pro always enables reasoning. Use `--reasoning-effort low`, `high`, or `max`
to select its reasoning effort; do not send thinking-disable settings. `kimi-k3`
remains available and should use `--reasoning-effort max`. For K2.6, use
`--thinking` with a JSON object instead of `--reasoning-effort`.

```bash
kimi chat "Review this code and suggest a fix" --reasoning-effort low
kimi chat "Explain this algorithm" -m kimi-k3 --reasoning-effort max
```

### `models`

List available Kimi models.

```bash
kimi models
```

### `config`

Show current configuration.

```bash
kimi config
```

## Available Models

| Model | Notes |
|-------|-------|
| `kimi-k3.1-pro` | Kimi K3.1 Pro (default) |
| `kimi-k3` | Kimi K3 |
| `kimi-k2.6` | Kimi K2.6 |
| `kimi-k2.7-code` | Kimi K2.7 Code for coding and tool calls |

For K2.7 Code, omit both `--thinking` and `--reasoning-effort`; it uses K2.6-tier pricing. The older K2.5 and K2 Thinking variants are retired on this endpoint. See the [Kimi API guide (English)](https://platform.acedata.cloud/documents/kimi-chat-completions?lang=en).

## Authentication

Set your API token via environment variable:

```bash
export ACEDATACLOUD_API_TOKEN=your_token
```

Or pass it directly:

```bash
kimi --token your_token chat "Hello"
```

See [Get your API key](#get-your-api-key) above.
