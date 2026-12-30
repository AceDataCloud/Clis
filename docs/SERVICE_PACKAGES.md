# Find a service package by name

[简体中文](SERVICE_PACKAGES_zh-CN.md)

Find the CLI and MCP maintained by Ace Data Cloud for each service. Package availability was checked on 2026-12-08.

| Service | CLI installation | MCP package | Local check |
|---|---|---|---|
| ACE Music | [acemusic-cli](https://pypi.org/project/acemusic-cli/) | [mcp-acemusic](https://pypi.org/project/mcp-acemusic/) | `acemusic models` |
| Face Transform | [Source install](https://github.com/AceDataCloud/Clis/tree/main/face-change) | [mcp-face-transform](https://pypi.org/project/mcp-face-transform/) | `face-change analyze --help` |
| Fish Audio | [fish-cli](https://pypi.org/project/fish-cli/) | [mcp-fish](https://pypi.org/project/mcp-fish/) | `fish-cli tts-models` |
| Flux | [flux-pro-cli](https://pypi.org/project/flux-pro-cli/) | [mcp-flux-pro](https://pypi.org/project/mcp-flux-pro/) | `flux --help` |
| Google Search | [serp-cli](https://pypi.org/project/serp-cli/) | [mcp-serp](https://pypi.org/project/mcp-serp/) | `serp search --help` |
| GPT Image | [openai-pro-cli](https://pypi.org/project/openai-pro-cli/) | [mcp-openai-pro](https://pypi.org/project/mcp-openai-pro/) | `openai-cli image --help` |
| Grok Video | [Source install](https://github.com/AceDataCloud/Clis/tree/main/grok) | [mcp-grok](https://pypi.org/project/mcp-grok/) | `grok video --help` |
| HappyHorse | [happyhorse-cli](https://pypi.org/project/happyhorse-cli/) | [mcp-happyhorse](https://pypi.org/project/mcp-happyhorse/) | `happyhorse models` |
| Kling | [kling-pro-cli](https://pypi.org/project/kling-pro-cli/) | [mcp-kling](https://pypi.org/project/mcp-kling/) | `kling --help` |
| Midjourney | [midjourney-pro-cli](https://pypi.org/project/midjourney-pro-cli/) | [mcp-midjourney](https://pypi.org/project/mcp-midjourney/) | `midjourney --help` |
| MiniMax | [Source install](https://github.com/AceDataCloud/Clis/tree/main/minimax) | [mcp-minimax](https://pypi.org/project/mcp-minimax/) | `minimax --help` |
| Nano Banana | [nano-banana-pro-cli](https://pypi.org/project/nano-banana-pro-cli/) | [mcp-nanobanana-pro](https://pypi.org/project/mcp-nanobanana-pro/) | `nano-banana-pro models` |
| Qwen Image | [qwen-image-cli](https://pypi.org/project/qwen-image-cli/) | [mcp-qwen-image](https://pypi.org/project/mcp-qwen-image/) | `qwen-image --help` |
| Seedance | [seedance-cli](https://pypi.org/project/seedance-cli/) | [mcp-seedance](https://pypi.org/project/mcp-seedance/) | `seedance models` |
| Seedream | [seedream-cli](https://pypi.org/project/seedream-cli/) | [mcp-seedream-pro](https://pypi.org/project/mcp-seedream-pro/) | `seedream --help` |
| Suno | [suno-cli](https://pypi.org/project/suno-cli/) | [mcp-suno](https://pypi.org/project/mcp-suno/) | `suno models` |
| Tripo | [tripo-cli](https://pypi.org/project/tripo-cli/) | [mcp-tripo](https://pypi.org/project/mcp-tripo/) | `tripo --help` |
| Veo | [veo-cli](https://pypi.org/project/veo-cli/) | [mcp-veo](https://pypi.org/project/mcp-veo/) | `veo --help` |
| Wan | [wan-cli](https://pypi.org/project/wan-cli/) | [mcp-wan](https://pypi.org/project/mcp-wan/) | `wan --help` |

Run `adc packages` for the offline directory in your installed version, or search with `adc packages "Google Search"`. Source-install links open the service README with the installation command.

## 1. Install the service you need

Open the linked PyPI page, check its source repository is owned by AceDataCloud, and install it in an isolated Python environment. For example:

```bash
python -m pip install suno-cli
suno --help
suno models
```

The [HappyHorse CLI 2026.10.19.4](https://pypi.org/project/happyhorse-cli/2026.10.19.4/) is now published (2026-10-20 Asia/Shanghai, with a UTC-based version). Its official wheel/sdist hashes, exact-source README and clean install/local help/models were verified through the existing publisher flow. You may use `python -m pip install happyhorse-cli`; this is not proof of a video-generation result or bill. The independently published HappyHorse MCP remains available. The GPT Image CLI uses the existing `openai-pro-cli`. Its MCP has a separately named service entry, `io.github.AceDataCloud/mcp-gpt-image`, while reusing **mcp-openai-pro>=2026.10.18.2** with **--profile gpt-image**. That profile exposes five image/task tools; it is not a separate PyPI distribution. Preserve the profile arguments instead of substituting the generic OpenAI hosted URL. Do not install the unrelated third-party PyPI package named `mcp-gpt-image`. Follow the [complete service guide](https://github.com/AceDataCloud/OpenAIMCP/blob/main/GPT_IMAGE.md):

```bash
uvx --from 'mcp-openai-pro>=2026.10.18.2' mcp-openai-pro --profile gpt-image
```

Configure your own application key in this server's `ACEDATACLOUD_API_TOKEN` field, then begin with the free static `gpt_image_list_models`. Do not submit a generation for installation validation. The Registry entry does not prove every downstream client's GUI installation. Install separate MCP packages in separate environments, such as each host's `uvx` launcher, because they may share top-level Python module names.

## 2. Register/sign in and create the right API key

1. Open [Ace Data Cloud → Applications](https://platform.acedata.cloud/console/applications?utm_source=opensource&utm_medium=referral&utm_campaign=evergreen). Register/sign in. If General application does not exist, choose **Initialize General Application**.
2. Use the application key you saved when it was issued. Protected keys are shown only once. If needed, use **Manage Keys → Create** to create one named for this integration. Check service/model access, expiration, usage limits and account balance against [current pricing](https://platform.acedata.cloud/models?utm_source=opensource&utm_medium=referral&utm_campaign=evergreen).
3. If **Allowed APIs** is enabled, allow both the generation and task-query operations needed by the service. A query permission alone does not allow generation. Do not substitute a `platform-...` account-management token or a Discord proxy credential.

![Copy an application API key](https://raw.githubusercontent.com/AceDataCloud/SunoDify/8d3d03570e73324220f111f7fe343da0792a8071/_assets/tutorial/get-api-key-en.png)

This is an existing, redacted platform screenshot archived in the Suno Dify tutorial (source commit `8d3d0357`). It shows only shared key steps, not CLI installation or a new run. Choose a CLI-specific name yourself.

## 3. Configure this terminal, then use the service

Copy only the raw token, without `Bearer `, quotation marks or spaces. Set `ACEDATACLOUD_API_TOKEN` in the environment launching the CLI; for an MCP host, set it in that server's credential/environment field. Never paste it in prompts, commit it, or expose it in screenshots. Follow your shell's secure input method; no key is needed for `--help` or static reference commands.

Only after checking current access, balance and price should you submit a generation. Keep the returned task ID. Query the same ID using the service README's `task`/`wait` command until terminal; do not regenerate because it is pending. A process exit code or running preview is not final media. Open the returned media link after completion, and inspect the corresponding usage record separately.

| Symptom | Next step |
|---|---|
| 401/403 | Check the full raw token, expiration, and application/service permissions. If the key has [API or source IP restrictions](https://platform.acedata.cloud/documents/platform-credential-create?lang=en), verify them for both generation and task queries. Do not share the key with support. |
| 400 | Use the exact command/model parameters in that service's current README; services are not interchangeable. |
| Pending / no final URL | Retrieve the same task ID. Do not resubmit generation to poll. |
| 429 `too_many_requests` | Reduce the request rate and wait. Endpoint rate limits still apply to trial accounts; there is no separate single-request trial limit. Do not silently retry billable requests. |
| 5xx / timeout | Inspect the existing task/trace before deciding on another billable attempt. |

## For integration maintainers

Use `service-packages.json` as a service-name-to-owned-package reference. Preserve the source monorepo and edit mirrors through it. Do not infer a dedicated package or ranking from a service alias. The official PyPA [metadata guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/) documents summary/keywords/author/source metadata; publish a new version before claiming those edits reached PyPI. UI search evidence and first use need their own dated receipts.
