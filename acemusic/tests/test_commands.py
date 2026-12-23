"""Offline CLI contract checks."""

import json
import re
import shlex
from pathlib import Path
from unittest.mock import Mock, call, patch

import httpx
import pytest
import respx
from click.testing import CliRunner

from acemusic_cli.commands.task import task_state
from acemusic_cli.core.client import AceMusicClient
from acemusic_cli.core.exceptions import AceMusicTimeoutError
from acemusic_cli.main import cli


def test_idea_and_custom_wire_payload(tmp_path):
    runner = CliRunner()
    client = Mock()
    client.generate_audio.return_value = {"task_id": "one"}
    with patch("acemusic_cli.commands.music.get_client", return_value=client):
        result = runner.invoke(cli, ["generate", "warm folk"])
        assert result.exit_code == 0, result.output
        assert client.generate_audio.call_args.kwargs == {
            "action": "generate",
            "model": "acemusic-v1.1",
            "custom": False,
            "async": True,
            "prompt": "warm folk",
        }
        p = tmp_path / "lyrics.txt"
        p.write_text("[Verse] Home")
        result = runner.invoke(
            cli, ["generate", "--lyric-file", str(p), "--style", "folk", "--title", "Home"]
        )
        assert result.exit_code == 0, result.output
        assert client.generate_audio.call_args.kwargs["lyric"] == "[Verse] Home"
        assert "lyrics" not in client.generate_audio.call_args.kwargs
        assert runner.invoke(cli, ["generate", "--lyric-file", str(p)]).exit_code != 0


@respx.mock
def test_paid_timeout_is_not_retried():
    route = respx.post("https://api.acedata.cloud/acemusic/audios").mock(
        side_effect=httpx.ReadTimeout("lost")
    )
    with pytest.raises(AceMusicTimeoutError):
        AceMusicClient(api_token="token").generate_audio(prompt="folk")
    assert route.call_count == 1
    assert json.loads(route.calls[0].request.content)["async"] is True


def test_wait_partial_failure_terminates_without_generation():
    client = Mock()
    client.query_task.return_value = {
        "id": "one",
        "state": "partial_failed",
        "response": {
            "success": False,
            "data": [{"audio_url": "https://cdn.acedata.cloud/one.mp3"}],
        },
    }
    with patch("acemusic_cli.commands.task.get_client", return_value=client):
        result = CliRunner().invoke(cli, ["wait", "one"])
        assert result.exit_code == 1
        client.query_task.assert_called_once_with(action="retrieve", id="one")
        client.generate_audio.assert_not_called()
    assert (
        task_state({"state": "processing", "response": {"data": [{"audio_url": "preview"}]}})
        == "processing"
    )


def test_models_is_free():
    result = CliRunner().invoke(cli, ["models"])
    assert result.exit_code == 0 and "acemusic-v1.1" in result.output


def test_readme_quickstart_submits_once_and_queries_the_same_task():
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    quickstart = readme.split("## Quickstart\n", 1)[1].split("## More examples", 1)[0]
    commands = re.findall(r"```bash\n(.*?)\n```", quickstart, re.DOTALL)
    responses = [
        json.loads(block) for block in re.findall(r"```json\n(.*?)\n```", quickstart, re.DOTALL)
    ]
    submitted, pending, completed = responses
    task_id = submitted["task_id"]
    assert completed["id"] == task_id
    assert pending["state"] == "processing"
    assert pending["response"]["success"] is False
    assert completed["state"] == "succeeded"
    assert len(completed["response"]["data"]) == 2
    assert all(track["audio_url"].startswith("https://") for track in completed["response"]["data"])
    assert shlex.split(commands[1].splitlines()[0]) == [f"TASK_ID={task_id}"]

    client = Mock()
    client.generate_audio.return_value = submitted
    client.query_task.side_effect = [pending, completed]
    runner = CliRunner()
    with (
        patch("acemusic_cli.commands.music.get_client", return_value=client),
        patch("acemusic_cli.commands.task.get_client", return_value=client),
    ):
        for command, response in zip(commands, responses, strict=True):
            args = shlex.split(command.splitlines()[-1].replace("$TASK_ID", task_id))
            assert args[0] == "acemusic"
            result = runner.invoke(cli, args[1:])
            assert result.exit_code == 0, result.output
            assert json.loads(result.output) == response

    client.generate_audio.assert_called_once_with(
        action="generate",
        model="acemusic-v1.1",
        custom=False,
        prompt="一首关于坐末班车回家的中文民谣，木吉他伴奏，温暖而充满希望",
        **{"async": True},
    )
    assert client.query_task.call_args_list == [
        call(action="retrieve", id=task_id),
        call(action="retrieve", id=task_id),
    ]


@pytest.mark.parametrize("title_args", [[], ["--title", ""], ["--title", "   "]])
def test_custom_requires_title_before_contacting_api(tmp_path, title_args):
    lyric_file = tmp_path / "lyrics.txt"
    lyric_file.write_text("[Verse] Home")
    with patch("acemusic_cli.commands.music.get_client") as get_client:
        result = CliRunner().invoke(
            cli, ["generate", "--lyric-file", str(lyric_file), "--style", "folk", *title_args]
        )
    assert result.exit_code == 2
    assert "--title" in result.output
    get_client.assert_not_called()


def test_reference_commands_send_once_with_public_ids(tmp_path):
    lyric_file = tmp_path / "lyrics.txt"
    lyric_file.write_text("[Verse] Original home")
    client = Mock()
    client.generate_audio.return_value = {"task_id": "one"}
    runner = CliRunner()
    with patch("acemusic_cli.commands.music.get_client", return_value=client):
        result = runner.invoke(
            cli, ["upload", "https://example.com/owned.mp3", "--audio-id", "anchor"]
        )
        assert result.exit_code == 0, result.output
        assert client.generate_audio.call_args.kwargs == {
            "action": "upload",
            "audio_url": "https://example.com/owned.mp3",
            "audio_id": "anchor",
            "async": True,
        }
        result = runner.invoke(
            cli, ["cover", "audio-a", "--lyric-file", str(lyric_file), "--style", "folk"]
        )
        assert result.exit_code == 0, result.output
        payload = client.generate_audio.call_args.kwargs
        assert payload["action"] == "cover" and payload["audio_id"] == "audio-a"
        assert payload["audio_influence"] == 60 and payload["model"] == "acemusic-v1.1"
        assert "title" not in payload and "custom" not in payload
        result = runner.invoke(
            cli,
            ["mashup", "audio-a", "audio-b", "--lyric-file", str(lyric_file), "--style", "folk"],
        )
        assert result.exit_code == 0, result.output
        assert client.generate_audio.call_args.kwargs["mashup_audio_ids"] == ["audio-a", "audio-b"]
        triple = runner.invoke(
            cli,
            [
                "mashup",
                "a",
                "b",
                "c",
                "--lyric-file",
                str(lyric_file),
                "--style",
                "folk",
                "--style-influence",
                "47",
            ],
        )
        assert triple.exit_code == 0, triple.output
        assert client.generate_audio.call_args.kwargs["mashup_audio_ids"] == ["a", "b", "c"]
        assert client.generate_audio.call_args.kwargs["style_influence"] == 47
        assert client.generate_audio.call_count == 4


def test_invalid_reference_commands_never_contact_api(tmp_path):
    lyric_file = tmp_path / "lyrics.txt"
    lyric_file.write_text("[Verse] Original home")
    with patch("acemusic_cli.commands.music.get_client") as get_client:
        runner = CliRunner()
        for args in [
            ["upload", "http://example.com/owned.mp3"],
            [
                "cover",
                "a",
                "--lyric-file",
                str(lyric_file),
                "--style",
                "folk",
                "--audio-influence",
                "nan",
            ],
            [
                "cover",
                "a",
                "--lyric-file",
                str(lyric_file),
                "--style",
                "folk",
                "--audio-influence",
                "101",
            ],
            ["mashup", "a", "a", "--lyric-file", str(lyric_file), "--style", "folk"],
        ]:
            assert runner.invoke(cli, args).exit_code == 2
        get_client.assert_not_called()


@respx.mock
@pytest.mark.parametrize("asset_type, filename", [("midi", "owned.mid"), ("image", "owned.webp")])
def test_assets_and_reference_generation(asset_type, filename):
    url = f"https://example.com/{filename}"
    route = respx.post("https://api.acedata.cloud/acemusic/assets").mock(
        side_effect=[
            httpx.Response(202, json={"task_id": "job"}),
            httpx.Response(
                200, json={"success": True, "data": {"id": "asset", "type": asset_type}}
            ),
            httpx.Response(200, json={"items": [], "count": 0}),
        ]
    )
    song = respx.post("https://api.acedata.cloud/acemusic/audios").mock(
        return_value=httpx.Response(202, json={"task_id": "song"})
    )
    runner = CliRunner()
    for args in [
        ["assets", "upload", url, "--type", asset_type],
        ["assets", "get", "asset"],
        ["assets", "list", "--type", "image", "--page", "2"],
        [
            "generate",
            "folk",
            "--asset-id",
            "asset",
            "--asset-type",
            asset_type,
        ],
    ]:
        result = runner.invoke(cli, ["--token", "offline", *args])
        assert result.exit_code == 0, (result.output, result.exception)
    assert [json.loads(c.request.content) for c in route.calls] == [
        {"action": "upload", "type": asset_type, "url": url, "async": True},
        {"action": "retrieve", "id": "asset"},
        {"action": "retrieve", "page": 2, "page_size": 20, "type": "image"},
    ]
    assert "Idempotency-Key" not in route.calls[0].request.headers
    assert "Idempotency-Key" not in song.calls[0].request.headers
    assert json.loads(song.calls[0].request.content) == {
        "action": "generate",
        "model": "acemusic-v1.1",
        "prompt": "folk",
        "custom": False,
        "asset_id": "asset",
        "asset_type": asset_type,
        "async": True,
    }
    assert runner.invoke(cli, ["generate", "folk", "--asset-id", "asset"]).exit_code == 2
    assert (
        runner.invoke(
            cli,
            [
                "generate",
                "folk",
                "--asset-id",
                "asset",
                "--asset-type",
                asset_type,
                "--model",
                "acemusic-v1",
            ],
        ).exit_code
        == 2
    )
    assert song.call_count == 1


def test_wait_stops_on_unknown_asset_import():
    client = Mock()
    unknown = {
        "id": "job",
        "trace_id": "trace",
        "state": "submission_unknown",
        "response": {"error": {"code": "submission_unknown", "message": "Not confirmed"}},
    }
    client.query_task.return_value = unknown
    with patch("acemusic_cli.commands.task.get_client", return_value=client):
        result = CliRunner().invoke(cli, ["wait", "job"])
    assert result.exit_code == 1
    assert json.loads(result.stdout) == unknown
    assert "Do not resubmit" in result.stderr
    client.query_task.assert_called_once_with(action="retrieve", id="job")


def test_wait_continues_past_pending_response_success_false():
    client = Mock()
    client.query_task.side_effect = [
        {"state": "processing", "response": {"success": False, "status": "processing"}},
        {"state": "succeeded", "response": {"success": True, "data": []}},
    ]
    with (
        patch("acemusic_cli.commands.task.get_client", return_value=client),
        patch("acemusic_cli.commands.task.time.sleep"),
    ):
        result = CliRunner().invoke(cli, ["wait", "job"])
    assert result.exit_code == 0
    assert json.loads(result.output)["state"] == "succeeded"
    assert client.query_task.call_args_list == [call(action="retrieve", id="job")] * 2


@pytest.mark.parametrize(
    "args", [["generate", "--title", "Home"], ["cover", "a"], ["mashup", "a", "b"]]
)
def test_audio_style_limit_counts_trimmed_unicode_code_points(tmp_path, args):
    lyric_file = tmp_path / "lyrics.txt"
    lyric_file.write_text("Home", encoding="utf-8")
    cmd = [*args, "--lyric-file", str(lyric_file)]
    client = Mock()
    client.generate_audio.return_value = {"task_id": "one"}
    with patch("acemusic_cli.commands.music.get_client", return_value=client):
        runner = CliRunner()
        result = runner.invoke(cli, [*cmd, "--style", "  " + "🎵" * 1001 + " "])
        assert result.exit_code == 2
        assert "1000 Unicode code points" in result.output
        client.generate_audio.assert_not_called()
        result = runner.invoke(cli, [*cmd, "--style", "  " + "🎵" * 1000 + " "])
        assert result.exit_code == 0
    assert client.generate_audio.call_args.kwargs["style"] == "🎵" * 1000


@pytest.mark.parametrize(
    "path,args",
    [
        ("audios", ["generate", "folk"]),
        ("lyrics", ["lyrics", "folk"]),
        ("assets", ["assets", "upload", "https://example.com/song.mid", "--type", "midi"]),
    ],
)
@respx.mock
def test_direct_submission_unknown_keeps_ids_and_is_not_retried(path, args):
    unknown = {
        "task_id": "original",
        "trace_id": "trace",
        "status": "submission_unknown",
        "error": {"code": "submission_unknown", "message": "Not confirmed"},
    }
    route = respx.post(f"https://api.acedata.cloud/acemusic/{path}").mock(
        return_value=httpx.Response(202, json=unknown)
    )
    result = CliRunner().invoke(cli, ["--token", "offline", *args])
    assert result.exit_code == 1
    assert json.loads(result.stdout) == unknown
    assert "Contact support" in result.stderr and "Do not resubmit" in result.stderr
    assert route.call_count == 1


@pytest.mark.parametrize(
    "status,code", [(403, "content_rejected"), (413, "media_too_large"), (415, "unsupported_media")]
)
@respx.mock
def test_submission_exposes_structured_api_error(status, code):
    route = respx.post("https://api.acedata.cloud/acemusic/audios").mock(
        return_value=httpx.Response(
            status,
            json={
                "success": False,
                "trace_id": "trace",
                "error": {"code": code, "message": "Check input"},
            },
        )
    )
    result = CliRunner().invoke(cli, ["--token", "offline", "generate", "folk"])
    assert result.exit_code == 1
    assert f"{code}: Check input" in result.output and "trace_id=trace" in result.output
    assert route.call_count == 1


@respx.mock
def test_retired_submission_flags_do_not_submit():
    runner = CliRunner()
    for args in (
        ["generate", "folk"],
        ["assets", "upload", "https://example.com/a.mid", "--type", "midi"],
    ):
        assert (
            runner.invoke(cli, ["--token", "offline", *args, "--idempotency-key", "old"]).exit_code
            == 2
        )
    with pytest.raises(TypeError, match="no longer accepts idempotency_key"):
        AceMusicClient(api_token="offline").generate_audio(prompt="folk", idempotency_key="old")
    assert not respx.calls
