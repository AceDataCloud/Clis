# GLM CLI

A command-line tool for GLM chat completions via [AceDataCloud](https://platform.acedata.cloud?utm_source=github&utm_medium=referral&utm_campaign=evergreen).

## Quickstart

1. Sign in at [Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
2. Open **General application**, choosing **Initialize General Application** if needed.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen).

```bash
pip install glm-pro-cli
export ACEDATACLOUD_API_TOKEN='YOUR_API_KEY'
glm chat "hello" --model glm-5.2 --json
```

```json
{
  "id": "msg_202604262252030313862701a04e33",
  "model": "glm-5.2",
  "object": "chat.completion",
  "created": 1777215124,
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Hello! 👋 How can I assist you today?"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 23,
    "total_tokens": 33
  }
}
```

Read `choices[0].message.content` for the reply. See the [GLM API documentation (English)](https://platform.acedata.cloud/documents/glm-chat-completions?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

## Commands

| Command | Description |
|---------|-------------|
| `glm chat <prompt>` | Chat with a GLM model |
| `glm models` | List available GLM models |
| `glm config` | Show current configuration |

## Global Options

```
--token TEXT    API token (or set ACEDATACLOUD_API_TOKEN env var)
--version       Show version
--help          Show help message
```

## Available Models

| Model | Notes |
|-------|-------|
| `glm-5.4` | Flagship for reasoning and coding |
| `glm-5.3-flash` | Low-cost text and image chat |
| `glm-5.3-flashx` | FlashX text and image chat |
| `glm-5.3` | GLM-5 reasoning model |
| `glm-5.2` | GLM-5 series |
| `glm-5` | GLM-5 base model |
| `glm-5-turbo` | GLM-5 Turbo |
| `glm-5.1` | Earlier GLM-5 release |
| `glm-4.7` | GLM-4 series (default) |
| `glm-4.6` | GLM-4 series |
| `glm-4.5` | GLM-4 series |
| `glm-4.5v` | Vision-capable GLM-4 model |
| `glm-3-turbo` | GLM-3 Turbo |

## Configuration

Set environment variables or use a `.env` file:

```bash
ACEDATACLOUD_API_TOKEN=your_token
ACEDATACLOUD_API_BASE_URL=https://api.acedata.cloud
GLM_REQUEST_TIMEOUT=30
```

## License

MIT
