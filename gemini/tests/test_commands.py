"""Tests for Gemini CLI commands."""

import json

import pytest
import respx
from click.testing import CliRunner
from httpx import ReadTimeout, Response

from gemini_cli.core.config import Settings, settings
from gemini_cli.core.output import GEMINI_CHAT_MODELS, GEMINI_IMAGE_MODELS, GEMINI_NATIVE_MODELS
from gemini_cli.main import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


class TestGlobalCommands:
    """Tests for global CLI options."""

    def test_version(self, runner):
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "gemini-cli" in result.output

    def test_help(self, runner):
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "chat" in result.output
        assert "generate" in result.output
        assert "task" in result.output
        assert "wait" in result.output
        assert "video-to-video" in result.output

    def test_help_chat(self, runner):
        result = runner.invoke(cli, ["chat", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output

    def test_help_generate(self, runner):
        result = runner.invoke(cli, ["generate", "--help"])
        assert result.exit_code == 0
        assert "PROMPT" in result.output
        assert "--model" in result.output
        assert "--aspect-ratio" in result.output
        assert "--resolution" in result.output
        assert "--accept" in result.output

    def test_help_image_to_video(self, runner):
        result = runner.invoke(cli, ["image-to-video", "--help"])
        assert result.exit_code == 0
        assert "--image-url" in result.output
        assert "--resolution" in result.output
        assert "--accept" in result.output

    def test_help_video_to_video(self, runner):
        result = runner.invoke(cli, ["video-to-video", "--help"])
        assert result.exit_code == 0
        assert "--video-url" in result.output
        assert "--resolution" in result.output
        assert "--accept" in result.output

    def test_help_generate_content(self, runner):
        result = runner.invoke(cli, ["generate-content", "--help"])
        assert result.exit_code == 0
        assert "--contents" in result.output
        assert "audio parts" in result.output
        help_text = " ".join(result.output.split())
        assert "thinkingConfig.includeThoughts to true" in help_text
        assert "API default: false" in help_text
        assert "--generation-config" in result.output
        assert "--cached-content" not in result.output

    def test_help_stream_generate_content(self, runner):
        result = runner.invoke(cli, ["stream-generate-content", "--help"])
        assert result.exit_code == 0
        assert "--contents" in result.output
        assert "audio parts" in result.output
        help_text = " ".join(result.output.split())
        assert "thinkingConfig.includeThoughts to true" in help_text
        assert "API default: false" in help_text
        assert "--cached-content" not in result.output

    def test_chat_model_inventory_includes_current_public_model(self):
        assert "gemini-4-argon" in GEMINI_CHAT_MODELS
        assert "gemini-3.8-flash" in GEMINI_CHAT_MODELS
        assert len(GEMINI_CHAT_MODELS) == len(set(GEMINI_CHAT_MODELS))

    def test_native_model_inventory_matches_api(self):
        assert GEMINI_NATIVE_MODELS == [
            "gemini-3.8-flash",
            "gemini-4-carbon",
            "gemini-4-argon",
            "gemini-4-neon",
            "gemini-4-hydrogen",
            "gemini-3.7-flash",
            "gemini-3.6-flash",
            "gemini-3.5-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
            "gemini-3.1-pro-preview",
            "gemini-3-flash-preview",
            "gemini-2.5-pro",
            "gemini-2.5-flash",
            "gemini-2.5-flash-lite",
            "gemini-3.1-flash-image",
            "gemini-2.5-flash-image",
            "gemini-3-pro-image",
            "gemini-3.1-flash-lite-image",
            "gemini-nano-banana-2.1",
            "gemini-nano-banana-3",
        ]


class TestChatCommand:
    """Tests for chat commands."""

    @respx.mock
    def test_chat_json(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "What is the capital of France?", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["choices"][0]["message"]["content"] == "The capital of France is Paris."

    @respx.mock
    def test_chat_rich_output(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "chat", "Hello"])
        assert result.exit_code == 0
        assert "Paris" in result.output

    @respx.mock
    def test_chat_with_model(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "-m", "gemini-2.5-pro", "--json"]
        )
        assert result.exit_code == 0

    @respx.mock
    def test_chat_with_new_models(self, runner, mock_chat_response):
        for model in [
            "gemini-4-carbon",
            "gemini-4-argon",
            "gemini-4-neon",
            "gemini-4-hydrogen",
            "gemini-2.5-flash-lite",
            "gemini-3.6-flash",
            "gemini-3.7-flash",
            "gemini-3.1-flash-lite",
        ]:
            respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
                return_value=Response(200, json=mock_chat_response)
            )
            result = runner.invoke(
                cli, ["--token", "test-token", "chat", "Hello", "-m", model, "--json"]
            )
            assert result.exit_code == 0, f"Model {model} failed: {result.output}"

    @respx.mock
    def test_helium_uses_chat_completions_not_generate_content(self, runner, mock_chat_response):
        model = "gemini-helium"
        route = respx.post("https://api.acedata.cloud/gemini/chat/completions").respond(
            200, json={**mock_chat_response, "model": model}
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "-m", model, "--json"]
        )
        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content)["model"] == model
        assert json.loads(result.output)["model"] == model

        for command in ("generate-content", "stream-generate-content"):
            rejected = runner.invoke(
                cli, [command, "-m", model, "--contents", '[{"parts":[{"text":"Hello"}]}]']
            )
            assert rejected.exit_code == 2
        assert len(respx.calls) == 1

    @pytest.mark.parametrize("model", GEMINI_IMAGE_MODELS)
    @respx.mock
    def test_chat_rejects_image_models(self, runner, model):
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "-m", model, "--json"]
        )
        assert result.exit_code == 2
        assert not respx.calls

    @pytest.mark.parametrize("model", ["gemini-3.6-flash", "gemini-4-argon"])
    @respx.mock
    def test_generate_content_accepts_new_native_models(self, runner, mock_chat_response, model):
        route = respx.post(f"https://api.acedata.cloud/v1/models/{model}:generateContent").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate-content",
                "--model",
                model,
                "--contents",
                '[{"parts":[{"text":"Hello"}]}]',
                "--generation-config",
                '{"maxOutputTokens":32768}',
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert json.loads(route.calls.last.request.content) == {
            "contents": [{"parts": [{"text": "Hello"}]}],
            "generationConfig": {"maxOutputTokens": 32768},
        }

    @respx.mock
    def test_chat_with_max_completion_tokens(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--max-completion-tokens", "512", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_chat_with_service_tier(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            ["--token", "test-token", "chat", "Hello", "--service-tier", "flex", "--json"],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_chat_with_system_prompt(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "-s",
                "You are a helpful assistant",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_chat_with_temperature(self, runner, mock_chat_response):
        respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "--temperature", "0.5", "--json"]
        )
        assert result.exit_code == 0

    def test_chat_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "chat", "Hello"])
        assert result.exit_code != 0

    def test_chat_stop_limit(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "--stop",
                "1",
                "--stop",
                "2",
                "--stop",
                "3",
                "--stop",
                "4",
                "--stop",
                "5",
            ],
        )
        assert result.exit_code != 0
        assert "at most 4 values are allowed" in result.output

    @pytest.mark.parametrize("model", ["gemini-2.5-flash", "gemini-4-argon"])
    @respx.mock
    def test_chat_streams_server_sent_events(self, runner, model):
        route = respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(
                200,
                content='data: {"choices":[{"delta":{"content":"Hello"}}]}\n\ndata: [DONE]\n\n',
                headers={"content-type": "text/event-stream"},
            )
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "chat", "Hello", "-m", model, "--stream"]
        )
        assert result.exit_code == 0
        assert 'data: {"choices":[{"delta":{"content":"Hello"}}]}' in result.output
        assert "data: [DONE]" in result.output
        body = json.loads(route.calls.last.request.content)
        assert body["stream"] is True
        assert body["model"] == model
        assert route.calls.last.request.headers["accept"] == "text/event-stream"

    @respx.mock
    def test_chat_with_extended_openapi_options(self, runner, mock_chat_response):
        route = respx.post("https://api.acedata.cloud/gemini/chat/completions").mock(
            return_value=Response(200, json=mock_chat_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "chat",
                "Hello",
                "--stream",
                "--response-format",
                '{"type":"json_object"}',
                "--tools",
                '[{"type":"function","function":{"name":"lookup"}}]',
                "--tool-choice",
                '{"type":"function","function":{"name":"lookup"}}',
                "--stream-options",
                '{"include_usage":true}',
                "--metadata",
                '{"source":"cli"}',
                "--modalities",
                '["text"]',
                "--web-search-options",
                '{"search_context_size":"medium"}',
                "--store",
                "--logprobs",
                "--top-logprobs",
                "3",
                "--no-parallel-tool-calls",
                "--json",
            ],
        )
        assert result.exit_code == 0
        body = json.loads(route.calls.last.request.content)
        assert body["stream"] is True
        assert body["response_format"] == {"type": "json_object"}
        assert body["tools"][0]["function"]["name"] == "lookup"
        assert body["tool_choice"]["function"]["name"] == "lookup"
        assert body["stream_options"] == {"include_usage": True}
        assert body["metadata"] == {"source": "cli"}
        assert body["modalities"] == ["text"]
        assert body["web_search_options"] == {"search_context_size": "medium"}
        assert body["store"] is True
        assert body["logprobs"] is True
        assert body["top_logprobs"] == 3
        assert body["parallel_tool_calls"] is False


class TestVideoCommand:
    """Tests for video generation commands."""

    @respx.mock
    def test_generate_json(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "generate", "A sunset over the ocean", "--json"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["data"]["id"] == "task-video-123"

    @respx.mock
    def test_generate_with_aspect_ratio(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A sunset",
                "--aspect-ratio",
                "9:16",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_generate_with_ndjson_accept(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A sunset over the ocean",
                "--accept",
                "application/x-ndjson",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert route.calls.last.request.headers["accept"] == "application/x-ndjson"

    @respx.mock
    def test_image_to_video(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Animate this",
                "-i",
                "https://example.com/photo.jpg",
                "--json",
            ],
        )
        assert result.exit_code == 0

    def test_generate_no_token(self, runner):
        result = runner.invoke(cli, ["--token", "", "generate", "A sunset"])
        assert result.exit_code != 0

    @respx.mock
    def test_generate_with_resolution(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate",
                "A sunset",
                "--resolution",
                "1080p",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_image_to_video_with_resolution(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "image-to-video",
                "Animate this",
                "-i",
                "https://example.com/photo.jpg",
                "--resolution",
                "1080p",
                "--json",
            ],
        )
        assert result.exit_code == 0

    @respx.mock
    def test_video_to_video(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "video-to-video",
                "Transform this",
                "-v",
                "https://example.com/video.mp4",
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["data"]["id"] == "task-video-123"
        request_body = json.loads(route.calls[0].request.content)
        assert request_body["video_urls"] == ["https://example.com/video.mp4"]

    @respx.mock
    def test_video_to_video_with_ndjson_accept(self, runner, mock_video_response):
        route = respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "video-to-video",
                "Transform this",
                "-v",
                "https://example.com/video.mp4",
                "--accept",
                "application/x-ndjson",
                "--json",
            ],
        )
        assert result.exit_code == 0
        assert route.calls.last.request.headers["accept"] == "application/x-ndjson"

    def test_video_to_video_rejects_multiple_urls(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "video-to-video",
                "Transform this",
                "-v",
                "https://example.com/first.mp4",
                "-v",
                "https://example.com/second.mp4",
            ],
        )
        assert result.exit_code != 0

    @respx.mock
    def test_video_to_video_with_resolution(self, runner, mock_video_response):
        respx.post("https://api.acedata.cloud/gemini/videos").mock(
            return_value=Response(200, json=mock_video_response)
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "video-to-video",
                "Transform this",
                "-v",
                "https://example.com/video.mp4",
                "--resolution",
                "1080p",
                "--json",
            ],
        )
        assert result.exit_code == 0

    def test_video_to_video_no_token(self, runner):
        result = runner.invoke(
            cli,
            [
                "--token",
                "",
                "video-to-video",
                "Transform this",
                "-v",
                "https://example.com/video.mp4",
            ],
        )
        assert result.exit_code != 0


class TestContentCommands:
    """Tests for native Gemini content commands."""

    @pytest.mark.parametrize(
        ("command", "operation"),
        [
            ("generate-content", "generateContent"),
            ("stream-generate-content", "streamGenerateContent"),
        ],
    )
    @pytest.mark.parametrize(
        ("model", "generation_config"),
        [
            ("gemini-2.5-flash", None),
            ("gemini-2.5-flash-image", None),
            ("gemini-2.5-flash", {"thinkingConfig": {"thinkingBudget": 2048}}),
            (
                "gemini-2.5-flash",
                {"thinkingConfig": {"includeThoughts": True, "thinkingBudget": 2048}},
            ),
            (
                "gemini-3-flash-preview",
                {"thinkingConfig": {"includeThoughts": False, "thinkingLevel": "low"}},
            ),
        ],
    )
    @respx.mock
    def test_thinking_config_passthrough(
        self, runner, command, operation, model, generation_config
    ):
        route = respx.post(f"https://api.acedata.cloud/v1/models/{model}:{operation}").mock(
            return_value=Response(200, json={})
        )
        contents = [{"parts": [{"text": "Hello"}]}]
        args = [
            "--token",
            "test-token",
            command,
            "--model",
            model,
            "--contents",
            json.dumps(contents),
            "--json",
        ]
        expected_payload = {"contents": contents}
        if generation_config is not None:
            args.extend(["--generation-config", json.dumps(generation_config)])
            expected_payload["generationConfig"] = generation_config

        result = runner.invoke(cli, args)

        assert result.exit_code == 0, result.output
        assert json.loads(route.calls.last.request.content) == expected_payload

    @pytest.mark.parametrize(
        ("command", "operation"),
        [
            ("generate-content", "generateContent"),
            ("stream-generate-content", "streamGenerateContent"),
        ],
    )
    @pytest.mark.parametrize(
        "audio_part",
        [
            {"inlineData": {"mimeType": "audio/wav", "data": "dGVzdCBhdWRpbw=="}},
            {
                "fileData": {
                    "mimeType": "audio/mpeg",
                    "fileUri": "https://example.com/audio.mp3?signature=test",
                }
            },
        ],
    )
    @respx.mock
    def test_audio_input_preserves_payload_and_configured_timeout(
        self, runner, monkeypatch, command, operation, audio_part
    ):
        monkeypatch.setenv("GEMINI_REQUEST_TIMEOUT", "300")
        monkeypatch.setattr(settings, "request_timeout", Settings().request_timeout)
        route = respx.post(
            f"https://api.acedata.cloud/v1/models/gemini-2.5-flash:{operation}"
        ).mock(return_value=Response(200, json={}))
        contents = [{"role": "user", "parts": [{"text": "Summarize this recording."}, audio_part]}]

        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                command,
                "--model",
                "gemini-2.5-flash",
                "--contents",
                json.dumps(contents),
                "--json",
            ],
        )

        assert result.exit_code == 0, result.output
        request = route.calls.last.request
        assert json.loads(request.content) == {"contents": contents}
        assert request.extensions["timeout"] == {
            "connect": 300.0,
            "read": 300.0,
            "write": 300.0,
            "pool": 300.0,
        }

    @pytest.mark.parametrize(
        ("command", "operation"),
        [
            ("generate-content", "generateContent"),
            ("stream-generate-content", "streamGenerateContent"),
        ],
    )
    @respx.mock
    def test_audio_input_reports_timeout(self, runner, monkeypatch, command, operation):
        monkeypatch.setattr(settings, "request_timeout", 300.0)
        respx.post(f"https://api.acedata.cloud/v1/models/gemini-2.5-flash:{operation}").mock(
            side_effect=ReadTimeout("Audio analysis timed out")
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                command,
                "--model",
                "gemini-2.5-flash",
                "--contents",
                '[{"parts":[{"fileData":{"mimeType":"audio/mpeg",'
                '"fileUri":"https://example.com/audio.mp3"}}]}]',
            ],
        )

        assert result.exit_code == 1
        assert "timed out after 300.0s" in " ".join(result.output.split())

    @pytest.mark.parametrize("version", [None, "v1beta"])
    @respx.mock
    def test_generate_content_json(self, runner, mock_chat_response, version):
        route = respx.post(
            f"https://api.acedata.cloud/{version or 'v1'}/models/gemini-2.5-flash:generateContent"
        ).mock(return_value=Response(200, json=mock_chat_response))
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "generate-content",
                *(["--api-version", version] if version else []),
                "--model",
                "gemini-2.5-flash",
                "--contents",
                '[{"parts":[{"text":"Hello"}]}]',
                "--generation-config",
                '{"temperature":0.5}',
                "--json",
            ],
        )
        assert result.exit_code == 0
        request_body = json.loads(route.calls[0].request.content)
        assert request_body["contents"] == [{"parts": [{"text": "Hello"}]}]
        assert request_body["generationConfig"] == {"temperature": 0.5}

    @pytest.mark.parametrize(
        ("model", "image_size"),
        [
            ("gemini-3.1-flash-lite-image", "1024px"),
            ("gemini-nano-banana-2.1", "4K"),
            ("gemini-nano-banana-3", "8K"),
        ],
    )
    @pytest.mark.parametrize("version", ["v1", "v1beta"])
    @respx.mock
    def test_native_image_generation_preserves_parts(self, runner, model, image_size, version):
        image = {"inlineData": {"mimeType": "image/png", "data": "dGVzdA=="}}
        contents = [{"role": "user", "parts": [{"text": "Change the color"}, image]}]
        config = {
            "responseModalities": ["IMAGE"],
            "candidateCount": 1,
            "imageConfig": {"imageSize": image_size, "aspectRatio": "1:1"},
        }
        response = {
            "candidates": [
                {
                    "content": {
                        "parts": [{**image, "thought": True}, image, {"thoughtSignature": "state"}]
                    }
                }
            ]
        }
        route = respx.post(
            f"https://api.acedata.cloud/{version}/models/{model}:generateContent"
        ).mock(return_value=Response(200, json=response))
        args = [
            "--token",
            "test-token",
            "generate-content",
            "--api-version",
            version,
            "--model",
            model,
            "--contents",
            json.dumps(contents),
            "--generation-config",
            json.dumps(config),
        ]

        result = runner.invoke(cli, [*args, "--json"])
        assert result.exit_code == 0
        assert json.loads(result.output) == response
        assert json.loads(route.calls.last.request.content) == {
            "contents": contents,
            "generationConfig": config,
        }

        result = runner.invoke(cli, args)
        assert result.exit_code == 0
        assert "Received 1 image part(s)" in result.output
        assert "Use --json" in result.output
        assert "dGVzdA==" not in result.output

    @pytest.mark.parametrize(
        "model", ["gemini-3.1-flash-lite-image", "gemini-nano-banana-2.1", "gemini-nano-banana-3"]
    )
    @respx.mock
    def test_native_image_models_without_streaming_are_rejected(self, runner, model):
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "stream-generate-content",
                "--model",
                model,
                "--contents",
                '[{"parts":[{"text":"Draw a mug"}]}]',
            ],
        )
        assert result.exit_code == 2
        assert "Invalid value for" in result.output
        assert not respx.calls

    @pytest.mark.parametrize("model", ["gemini-3.1-flash-image", "gemini-4-argon"])
    @pytest.mark.parametrize("version", [None, "v1beta"])
    @respx.mock
    def test_stream_generate_content_server_sent_events(self, runner, model, version):
        route = respx.post(
            f"https://api.acedata.cloud/{version or 'v1'}/models/{model}:streamGenerateContent?alt=sse"
        ).mock(
            return_value=Response(
                200,
                content='data: {"candidates":[{"content":{"parts":[{"text":"Hello"}]}}]}\n\ndata: [DONE]\n\n',
                headers={"content-type": "text/event-stream"},
            )
        )
        result = runner.invoke(
            cli,
            [
                "--token",
                "test-token",
                "stream-generate-content",
                *(["--api-version", version] if version else []),
                "--model",
                model,
                "--contents",
                '[{"parts":[{"text":"Hello"}]}]',
                "--alt",
                "sse",
                "--tools",
                '[{"functionDeclarations":[{"name":"lookup"}]}]',
                "--tool-config",
                '{"functionCallingConfig":{"mode":"AUTO"}}',
                "--safety-settings",
                '[{"category":"HARM_CATEGORY_HARASSMENT","threshold":"OFF"}]',
            ],
        )
        assert result.exit_code == 0
        assert 'data: {"candidates":[{"content":{"parts":[{"text":"Hello"}]}}]}' in result.output
        assert "data: [DONE]" in result.output
        request_body = json.loads(route.calls[0].request.content)
        assert request_body["tools"] == [{"functionDeclarations": [{"name": "lookup"}]}]
        assert request_body["toolConfig"] == {"functionCallingConfig": {"mode": "AUTO"}}
        assert request_body["safetySettings"][0]["threshold"] == "OFF"
        assert route.calls[0].request.headers["accept"] == "text/event-stream"


class TestTaskCommands:
    """Tests for task management commands."""

    @respx.mock
    def test_task_json(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/gemini/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-video-123", "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["data"]["id"] == "task-video-123"
        assert data["trace_id"] == "trace-task-123"

    @respx.mock
    def test_task_rich_output_contains_trace_id(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/gemini/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(cli, ["--token", "test-token", "task", "task-video-123"])
        assert result.exit_code == 0
        assert "Trace ID" in result.output
        assert "trace-task-123" in result.output

    @respx.mock
    def test_tasks_batch_json(self, runner, mock_task_response):
        respx.post("https://api.acedata.cloud/gemini/tasks").mock(
            return_value=Response(200, json=mock_task_response)
        )
        result = runner.invoke(
            cli, ["--token", "test-token", "tasks", "task-1", "task-2", "--json"]
        )
        assert result.exit_code == 0


class TestInfoCommands:
    """Tests for info and utility commands."""

    def test_models(self, runner):
        result = runner.invoke(cli, ["models"])
        assert result.exit_code == 0
        assert "gemini-helium" in result.output
        assert "gemini-2.5-flash" in result.output
        assert "gemini-2.5-pro" in result.output

    def test_config(self, runner):
        result = runner.invoke(cli, ["config"])
        assert result.exit_code == 0
        assert "api.acedata.cloud" in result.output

    def test_aspect_ratios(self, runner):
        result = runner.invoke(cli, ["aspect-ratios"])
        assert result.exit_code == 0
        assert "16:9" in result.output
        assert "9:16" in result.output
