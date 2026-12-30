# SERP CLI

A command-line tool for Google Search (SERP) via the [AceDataCloud](https://platform.acedata.cloud?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen) platform.

## Get your Ace Data Cloud API key

1. Open [Ace Data Cloud → Applications](https://platform.acedata.cloud/console/applications?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen). Sign in, or register an account first.
2. Find **General application**. If it has not been created, choose **Initialize General Application**. A general key can use the services available to your account; a dedicated application's key is limited to its service. Check the required service/model access and [current pricing](https://platform.acedata.cloud/models?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).
3. Use your saved application key or choose **Manage Keys → Create**. A protected key is shown only once, so save it privately when issued. A masked preview cannot authenticate requests. Use only the raw token, without quotes, spaces or `Bearer `. A `platform-...` account-management token cannot replace it.

![Earlier console layout with the application key controls](https://raw.githubusercontent.com/AceDataCloud/NanoBananaDify/2522b2f57210597af2db866445319334a1677a23/_assets/tutorial/get-api-key-en.png)

See the [detailed key guide (English)](https://platform.acedata.cloud/documents/platform-credential-create?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

Save the key in the client's credential store or the environment variable shown below. Never put it in a prompt, shared workflow, screenshot, or Git commit. If authentication fails, check the full copied value, application/service access, expiration, usage limit, and balance before creating another key.

## Features

- **Web Search** — Search Google and get structured results (organic, knowledge graph, answer box)
- **Image Search** — Find images with `serp images`
- **News Search** — Get news articles with time filtering
- **Video Search** — Find video content from YouTube and more
- **Places Search** — Find local businesses and places
- **Maps Search** — Search Google Maps for locations
- **Rich Output** — Beautiful terminal formatting with `--json` for scripting
- **Localization** — Country and language support for localized results

## Installation

```bash
pip install serp-cli
```

## Quick Start

```bash
# Set your API token
export ACEDATACLOUD_API_TOKEN=your_token_here

serp search "apple inc" --type search --json
```

```json
{
  "organic": [
    {
      "title": "Apple",
      "link": "https://www.apple.com/",
      "snippet": "Discover the innovative world of Apple and shop everything iPhone, iPad, Apple Watch, Mac, and Apple TV, plus explore accessories, entertainment, ...",
      "position": 1
    }
  ]
}
```

This is an excerpt of the documented `apple inc` response; live results vary. Read `organic[].title` and open `organic[].link` for web results. No `model` is required. See the [Google SERP documentation (English)](https://platform.acedata.cloud/documents/serp-google?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen).

## Optional separate key

For independent revocation or rotation, open **General application → Keys / Manage Keys → Create**. Name the key, review expiration, usage limits and allowed APIs, then copy and securely store the raw token. This is optional, not a Quickstart prerequisite.

## Resolve result links

```bash
serp search "apple inc" --resolve-links --json
serp news "tech news" --time-range qdr:d --resolve-links --json
```

`--resolve-links` sends `resolve_links: true`; it is off by default and is available on `search`, `images`, `news`, `videos`, `places` and `maps`. The API resolves Google redirect URLs in result `link` fields in parallel, waiting at most **2 seconds per page**. Entries that time out or cannot be resolved retain their original links. This does not change the response fields or the CLI request timeout; the CLI does not resolve URLs itself.

## More examples

```bash
# Image search
serp images "sunset photography"

# Image search with image-size filter
serp images "sunset photography" --image-size 12mp

# News with time filter
serp news "tech news" --time-range qdr:d

# Places search
serp places "coffee shops near Times Square" -c us

# Search with pagination
serp search "python tutorials" -n 20 -p 2

# Get JSON output
serp search "hello world" --json | jq '.organic[0].title'
```

## Commands

| Command | Description |
|---------|-------------|
| `search` | Google web search (all types via `-t`) |
| `images` | Google Image search |
| `news` | Google News search |
| `videos` | Google Video search |
| `places` | Google Places search |
| `maps` | Google Maps search |
| `search-types` | List available search types |
| `time-ranges` | List time range filters |
| `config` | Show current configuration |

## Search Options

| Option | Description |
|--------|-------------|
| `-t`, `--type` | Search type: search, images, news, maps, places, videos |
| `-c`, `--country` | Country code (e.g. us, cn, uk) |
| `-l`, `--language` | Language code (e.g. en, zh-cn, fr) |
| `--time-range` | Time filter: h, d, w, m, y (or qdr:h, qdr:d, qdr:w, qdr:m, qdr:y) |
| `--image-size` | Image size filter: large, medium, icon, 2mp, 4mp, 6mp, 8mp, 10mp, 12mp, 15mp, 20mp, 40mp, 70mp |
| `-n`, `--number` | Number of results per page (default: 10) |
| `-p`, `--page` | Page number for pagination |
| `--resolve-links` | Resolve Google redirect links; off by default, up to 2 seconds per page, unresolved links retained |
| `--json` | Output raw JSON |

## Configuration

| Environment Variable | Description | Default |
|---------------------|-------------|---------|
| `ACEDATACLOUD_API_TOKEN` | API authentication token | (required) |
| `ACEDATACLOUD_API_BASE_URL` | API base URL | `https://api.acedata.cloud` |
| `SERP_REQUEST_TIMEOUT` | Request timeout in seconds | `30` |

You can also use a `.env` file or pass `--token` directly.

## Docker

```bash
docker compose run serp-cli search "hello world"
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[all]"

# Run tests
pytest

# Run linter
ruff check .
ruff format --check .
```

## License

MIT License - see [LICENSE](https://github.com/AceDataCloud/Clis/blob/main/serp/LICENSE) for details.

## Links

- [AceDataCloud Platform](https://platform.acedata.cloud?utm_source=pypi&utm_medium=referral&utm_campaign=evergreen)
- [Google SERP Documentation (English)](https://platform.acedata.cloud/documents/serp-google?lang=en&utm_source=pypi&utm_medium=referral&utm_campaign=evergreen)
