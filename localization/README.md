# Localization CLI

Translate Markdown or a JSON localization object with the Ace Data Cloud Localization API.

## Quickstart

1. Sign in at [Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen).
2. Open **General application**, choosing **Initialize General Application** if needed.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen).

```bash
pip install localization-cli
export ACEDATACLOUD_API_TOKEN='YOUR_API_KEY'
localization translate $'# Title 1\n\nThis is a paragraph.\n\n## Title 2\n\nThis is another paragraph.' \
  --locale zh-CN --extension md --model gpt-4o-mini --json
```

```json
{
  "data": "# 标题 1\n\n这是一个段落。\n\n## 标题 2\n\n这是另一个段落。",
  "usage": {"prompt_tokens": 172, "completion_tokens": 25},
  "model": "gpt-4o-mini",
  "locale": "zh-CN"
}
```

Read `data` for the translated Markdown. Omitting `--model` uses the same `gpt-4o-mini` service default.

## JSON localization

Use `--extension json` with an object, not a JSON string or array:

```bash
localization translate '{"message.clickButton":{"message":"Please click button to apply"}}' \
  --extension json --locale zh-CN
```

See the [Localization Translate API (English)](https://platform.acedata.cloud/documents/localization-translate?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).
