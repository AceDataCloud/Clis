"""Tests for CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from serp_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


# ─── Version / Help ────────────────────────────────────────────────────────


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "serp-cli" in result.output

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "search" in result.output
        assert "images" in result.output
        assert "news" in result.output

    def test_help_search(self, runner):
        result = runner.invoke(cli, ["search", "--help"])
        assert result.exit_code == 0
        assert "QUERY" in result.output
        assert "--type" in result.output
        assert "--country" in result.output
        assert "--image-size" in result.output
        assert "--resolve-links" in result.output


# ─── Search Commands ──────────────────────────────────────────────────────


class TestSearchCommands:
    """Tests for search commands."""

    @respx.mock
    def test_search_json(self, runner, mock_search_response):
        respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "search", "artificial intelligence", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "organic" in data

    @pytest.mark.parametrize("command", ["search", "images", "news", "videos", "places", "maps"])
    @pytest.mark.parametrize("resolve_links", [False, True])
    @pytest.mark.parametrize("output_json", [False, True])
    @respx.mock
    def test_resolve_links(self, runner, mock_search_response, command, resolve_links, output_json):
        mock_search_response["organic"][0]["link"] = (
            "https://www.google.com/url?q=https://example.com/ai"
        )
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        args = ["--token", "test-token", command, "test"]
        if resolve_links:
            args.append("--resolve-links")
        if output_json:
            args.append("--json")
        result = runner.invoke(cli, args)

        assert result.exit_code == 0
        assert route.call_count == 1
        assert len(respx.calls) == 1
        body = json.loads(route.calls.last.request.content)
        assert body["query"] == "test"
        assert body["type"] == command
        assert body["resolve_links"] is resolve_links
        if output_json:
            assert json.loads(result.output) == mock_search_response

    @respx.mock
    def test_search_rich_output(self, runner, mock_search_response):
        respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "search", "artificial intelligence"])
        assert result.exit_code == 0
        assert "Artificial Intelligence" in result.output

    @respx.mock
    def test_search_with_type(self, runner, mock_news_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_news_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "search", "tech news", "-t", "news", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "news"

    @respx.mock
    def test_search_with_country(self, runner, mock_search_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "search", "test", "-c", "uk", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["country"] == "uk"

    @respx.mock
    def test_search_with_number(self, runner, mock_search_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "search", "test", "-n", "20", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["number"] == 20

    @respx.mock
    def test_search_with_image_size(self, runner, mock_images_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_images_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "search",
                "mountains",
                "-t",
                "images",
                "--image-size",
                "12mp",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["image_size"] == "12mp"

    def test_search_rejects_whitespace_query(self, runner):
        result = runner.invoke(cli, ["--token", "test-token", "search", "   "])
        assert result.exit_code != 0
        assert "QUERY must contain a non-whitespace character" in result.output

    @pytest.mark.parametrize(
        ("option", "error"),
        [
            ("--country", "--country must not be empty"),
            ("--language", "--language must not be empty"),
        ],
    )
    def test_search_rejects_empty_localization_option(self, runner, option, error):
        result = runner.invoke(cli, ["--token", "test-token", "search", "test", option, "   "])
        assert result.exit_code != 0
        assert error in result.output

    def test_search_rejects_image_size_for_non_image_search(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "search",
                "test",
                "--image-size",
                "large",
            ],
        )
        assert result.exit_code != 0
        assert "--image-size is only valid when --type is images" in result.output

    def test_search_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "search", "test"])
        assert result.exit_code != 0


# ─── Shortcut Commands ────────────────────────────────────────────────────


class TestShortcutCommands:
    """Tests for shortcut search commands."""

    @respx.mock
    def test_images(self, runner, mock_images_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_images_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "images", "sunset", "--json"])
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "images"

    @respx.mock
    def test_images_with_image_size(self, runner, mock_images_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_images_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "images", "sunset", "--image-size", "large", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "images"
        assert body["image_size"] == "large"

    @respx.mock
    def test_news(self, runner, mock_news_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_news_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "news", "AI news", "--json"])
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "news"

    @respx.mock
    def test_news_with_time_range(self, runner, mock_news_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_news_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "news", "AI news", "--time-range", "qdr:y", "--json"],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "news"
        assert body["range"] == "qdr:y"

    def test_news_rejects_invalid_time_range(self, runner):
        result = runner.invoke(
            cli,
            ["--token", "test-token", "news", "AI news", "--time-range", "invalid"],
        )
        assert result.exit_code != 0
        assert "Invalid value for '--time-range'" in result.output

    @respx.mock
    def test_videos(self, runner, mock_search_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "videos", "how to cook", "--json"])
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "videos"

    @respx.mock
    def test_places(self, runner, mock_search_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "places", "coffee shops", "--json"])
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "places"

    @respx.mock
    def test_maps(self, runner, mock_search_response):
        route = respx.post("https://api.acedata.cloud/serp/google").mock(
            return_value=Response(200, json=mock_search_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "maps", "Eiffel Tower", "--json"])
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["type"] == "maps"


# ─── Info Commands ─────────────────────────────────────────────────────────


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_search_types(self, runner):
        result = runner.invoke(cli, ["search-types"])
        assert result.exit_code == 0
        assert "search" in result.output
        assert "images" in result.output
        assert "news" in result.output

    def test_time_ranges(self, runner):
        result = runner.invoke(cli, ["time-ranges"])
        assert result.exit_code == 0
        assert "qdr:h" in result.output
        assert "qdr:d" in result.output
        assert "qdr:y" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output
