from click.testing import CliRunner

from magi_cli import main


def test_generation_and_wait_use_original_task(monkeypatch):
    calls = []
    replies = iter(
        [
            {"task_id": "abc"},
            {"id": "abc"},
            {
                "id": "abc",
                "response": {
                    "success": True,
                    "data": {"video_url": "https://example.com/v.mp4"},
                },
            },
        ]
    )

    def post(token, endpoint, payload):
        calls.append((endpoint, payload))
        return next(replies)

    monkeypatch.setattr(main, "post", post)
    monkeypatch.setattr(main.time, "sleep", lambda delay: None)
    runner = CliRunner()
    assert (
        runner.invoke(
            main.cli, ["generate", "--prompt", "A pond", "--no-audio"]
        ).exit_code
        == 0
    )
    result = runner.invoke(main.cli, ["wait", "abc"])
    assert (
        result.exit_code == 0 and result.output.strip() == "https://example.com/v.mp4"
    )
    assert calls[0][1]["generate_audio"] is False
    assert calls[1:] == [("tasks", {"action": "retrieve", "id": "abc"})] * 2


def test_terminal_failure_and_invalid_mode(monkeypatch):
    monkeypatch.setattr(
        main,
        "post",
        lambda *args: {"response": {"success": False, "error": {"message": "failed"}}},
    )
    runner = CliRunner()
    assert runner.invoke(main.cli, ["wait", "abc"]).exit_code == 1
    assert (
        runner.invoke(
            main.cli, ["generate", "--last-frame-url", "https://example.com/end.jpg"]
        ).exit_code
        == 2
    )
