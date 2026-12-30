# AceDataCloud CLIs

Monorepo for all AceDataCloud command-line interface tools.

## Get your Ace Data Cloud API key

Set `ACEDATACLOUD_API_KEY_ONCE=true` to hide key fragments in CLI status and configuration output. The setting is local and does not change server policy. Existing saved API keys continue to work. If the original key is lost, issue a replacement, update and verify every caller, then revoke the old key. Keep account, browser and MCP session tokens out of `ACEDATACLOUD_API_TOKEN`.

1. Open [Ace Data Cloud → Applications](https://platform.acedata.cloud/console/applications?utm_source=github&utm_medium=referral&utm_campaign=evergreen). Sign in, or register an account first.
2. Open **General application**. If it has not been created, choose **Initialize General Application**.
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Save the raw token in the service CLI's environment variable. Do not include quotes, spaces or `Bearer ` in the value; a `platform-...` account-management token cannot replace an application API key.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen) and [current pricing](https://platform.acedata.cloud/models?utm_source=github&utm_medium=referral&utm_campaign=evergreen). Continue with the service README below for setup and usage.

Save the key in the client's credential store or the environment variable shown below. Never put it in a prompt, shared workflow, screenshot, or Git commit. If authentication fails, check the full copied value, application/service access, expiration, usage limit, and balance before creating another key.

## Optional: create a separate credential

For independent revocation or rotation, open **General application → Keys / Manage Keys → Create**. Name the key and review expiration, usage limits and allowed APIs. Allow generation as well as the task queries you need; task lookup permission alone does not permit generation. Copy the raw token and store it securely. A dedicated application's key is limited to that service. This is optional, not a prerequisite for using the General application key.

If you issue a credential through the management API, `allowed_ips` can restrict it to up to 100 IPv4 or IPv6 addresses or CIDR ranges. An empty list or `null` removes the restriction. Requests from an unlisted or unrecognized source IP return HTTP 403, including task queries.

## Concurrent requests and balance

Trial accounts can submit more than one request at a time. Each request still
has to pass balance, API key quota and endpoint rate-limit checks. For pay-as-you-go
requests that reserve Credits, the hold reduces available balance until settlement;
other requests may be rejected for insufficient balance. See the [application balance guide (English)](https://platform.acedata.cloud/documents/platform-application-consume-global?lang=en&utm_source=github&utm_medium=referral&utm_campaign=evergreen).

An accepted async task can keep running after a disconnect or proxy timeout. Query
the original task ID rather than submitting it again. If it remains unsettled,
retain its `trace_id` and contact support.

## Find a service package

Start with the service name you need: [CLI and MCP service directory](docs/SERVICE_PACKAGES.md). The directory gives the actual Ace-owned package/repository, local checks and published versus source-only state. A package under a similar name may belong to another publisher.

Search the installed directory with `adc packages suno` or `adc packages "gpt image" --json`. The output includes the catalog date. This command does not install tools or submit API requests. [中文](docs/SERVICE_PACKAGES_zh-CN.md)

## CLIs

| Directory | Standalone Repo | Description |
|---|---|---|
| `tripo/` | [TripoCli](https://github.com/AceDataCloud/TripoCli) | 3D generation, model processing, animation and task retrieval |
| `acemusic/` | [AceMusicCli](https://github.com/AceDataCloud/AceMusicCli) | ACE Music songs, lyrics and authenticated task CLI |
| `luma/` | [LumaCli](https://github.com/AceDataCloud/LumaCli) | Luma video generation CLI |
| `suno/` | [SunoCli](https://github.com/AceDataCloud/SunoCli) | Suno music generation CLI |
| `sora/` | [SoraCli](https://github.com/AceDataCloud/SoraCli) | Retired; historical source only |
| `veo/` | [VeoCli](https://github.com/AceDataCloud/VeoCli) | Veo video generation CLI |
| `nanobanana/` | [NanoBananaCli](https://github.com/AceDataCloud/NanoBananaCli) | NanoBanana image generation CLI |
| `seedance/` | [SeedanceCli](https://github.com/AceDataCloud/SeedanceCli) | Seedance video generation CLI |
| `seedream/` | [SeedreamCli](https://github.com/AceDataCloud/SeedreamCli) | Seedream image generation CLI |
| `flux/` | [FluxCli](https://github.com/AceDataCloud/FluxCli) | Flux image generation & editing CLI |
| `serp/` | [SerpCli](https://github.com/AceDataCloud/SerpCli) | Google SERP (Search) CLI |
| `wan/` | [WanCli](https://github.com/AceDataCloud/WanCli) | Tongyi Wansiang video generation CLI |
| `adc/` | [AceDataCloudCli](https://github.com/AceDataCloud/AceDataCloudCli) | Unified AceDataCloud CLI (all services) |
| `aichat/` | [AiChatCli](https://github.com/AceDataCloud/AiChatCli) | AI Dialogue CLI |
| `glm/` | [GLMCli](https://github.com/AceDataCloud/GLMCli) | GLM chat completions CLI |
| `hailuo/` | [HailuoCli](https://github.com/AceDataCloud/HailuoCli) | Hailuo video generation CLI |
| `kling/` | [KlingCli](https://github.com/AceDataCloud/KlingCli) | Kling video generation CLI |
| `openai/` | [OpenAICli](https://github.com/AceDataCloud/OpenAICli) | OpenAI-compatible API CLI |
| `magi/` | [MagiCli](https://github.com/AceDataCloud/MagiCli) | MAGI-2 video generation and same-task retrieval |
| `happyhorse/` | [HappyHorseCli](https://github.com/AceDataCloud/HappyHorseCli) | HappyHorse video CLI; public PyPI package verified |
| `producer/` | [ProducerCli](https://github.com/AceDataCloud/ProducerCli) | Producer music generation CLI |
| `webextrator/` | [WebExtratorCli](https://github.com/AceDataCloud/WebExtratorCli) | Web extraction and rendering CLI |

## How It Works

This is the source-of-truth monorepo. Changes pushed to `main` are automatically synced to the standalone repos via GitHub Actions.

The mapping between subdirectories and standalone repos is defined in [`sync.yaml`](sync.yaml).

**Do not edit standalone repos directly** — all changes should be made here.

## Contract updates

PlatformBackend's daily ecosystem CronJob prepares incremental capability PRs
using a pinned Backend source. Existing CI and human review gate each update.
The previous dispatch/Copilot sync workflows are retired.

## Test discovery

The ADC Docker build runs `pytest`.
Tests requiring real API credentials must use `pytest.mark.integration`;
their filenames do not need to be listed in the Dockerfile. Other CLI packages
continue to use their existing automatic pytest discovery.

## Daily capability updates

PlatformBackend `ecosystem.py` is the only scheduled coordinator.
One daily Kubernetes Job reviews Backend docs and API changes with Claude Code,
updates existing files, and creates or updates one reviewable PR per repository.
It never merges PRs or duplicates the Backend guide tree. Normal CI and review
remain required; publication and sub-repository mirroring run after merge.

## Fish Audio CLI

Use `fish-cli` to generate speech, browse voice models and retrieve existing audio tasks. See the [Fish Audio CLI installation guide](fish/README.md).
