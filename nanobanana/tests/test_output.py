"""Tests for output formatting."""

from nanobanana_cli.core.output import (
    ASPECT_RATIOS,
    DEFAULT_ASPECT_RATIO,
    DEFAULT_MODEL,
    NANOBANANA_MODELS,
    RESOLUTIONS,
    print_error,
    print_image_result,
    print_json,
    print_models,
    print_success,
    print_task_result,
)


class TestConstants:
    """Tests for output constants."""

    def test_models_count(self):
        assert len(NANOBANANA_MODELS) == 10

    def test_default_model_in_models(self):
        assert DEFAULT_MODEL in NANOBANANA_MODELS

    def test_models_include_all(self):
        assert "nano-banana" in NANOBANANA_MODELS
        assert "nano-banana-2-lite" in NANOBANANA_MODELS
        assert "nano-banana-2" in NANOBANANA_MODELS
        assert "nano-banana-2.1" in NANOBANANA_MODELS
        assert "nano-banana-3" in NANOBANANA_MODELS
        assert "nano-banana-3:official" not in NANOBANANA_MODELS
        assert "nano-banana-pro" in NANOBANANA_MODELS
        assert "nano-banana:official" in NANOBANANA_MODELS
        assert "nano-banana-2:official" in NANOBANANA_MODELS
        assert "nano-banana-pro:official" in NANOBANANA_MODELS

    def test_aspect_ratios(self):
        assert ASPECT_RATIOS == [
            "auto",
            "1:1",
            "3:2",
            "2:3",
            "16:9",
            "9:16",
            "4:3",
            "3:4",
            "21:9",
            "5:4",
            "4:5",
            "1:4",
            "4:1",
            "1:8",
            "8:1",
        ]

    def test_default_aspect_ratio(self):
        assert DEFAULT_ASPECT_RATIO == "1:1"

    def test_resolutions(self):
        assert RESOLUTIONS == ["1K", "2K", "4K", "8K"]


class TestPrintJson:
    """Tests for JSON output."""

    def test_print_json_dict(self, capsys):
        print_json({"key": "value"})
        captured = capsys.readouterr()
        assert '"key": "value"' in captured.out

    def test_print_json_unicode(self, capsys):
        print_json({"text": "你好世界"})
        captured = capsys.readouterr()
        assert "你好世界" in captured.out

    def test_print_json_nested(self, capsys):
        print_json({"data": [{"id": "123"}]})
        captured = capsys.readouterr()
        assert '"id": "123"' in captured.out


class TestPrintMessages:
    """Tests for message output."""

    def test_print_error(self, capsys):
        print_error("Something went wrong")
        captured = capsys.readouterr()
        assert "Something went wrong" in captured.out

    def test_print_success(self, capsys):
        print_success("Done!")
        captured = capsys.readouterr()
        assert "Done!" in captured.out


class TestPrintImageResult:
    """Tests for image result formatting."""

    def test_print_image_result(self, capsys):
        data = {
            "task_id": "img-task-123",
            "trace_id": "trace-456",
            "data": [
                {
                    "image_url": "https://cdn.example.com/image.png",
                    "state": "succeeded",
                    "model_name": "nano-banana",
                }
            ],
        }
        print_image_result(data)
        captured = capsys.readouterr()
        assert "img-task-123" in captured.out

    def test_print_image_layers(self, capsys):
        print_image_result(
            {
                "task_id": "layers42",
                "data": [
                    {"image_url": "https://example.com/base.png", "z_index": 0},
                    {"image_url": "https://example.com/subject.png", "z_index": 1},
                ],
            }
        )
        output = capsys.readouterr().out
        assert "Z Index" in output
        assert any("Z Index" in line and "0" in line for line in output.splitlines())
        assert any("Z Index" in line and "1" in line for line in output.splitlines())
        assert output.index("base.png") < output.index("subject.png")

    def test_print_image_result_empty_data(self, capsys):
        data = {"task_id": "t-123", "trace_id": "tr-456", "data": []}
        print_image_result(data)
        captured = capsys.readouterr()
        assert "t-123" in captured.out


class TestPrintTaskResult:
    """Tests for task result formatting."""

    def test_print_task_result(self, capsys):
        data = {
            "data": [
                {
                    "id": "task-123",
                    "status": "completed",
                    "image_url": "https://cdn.example.com/result.png",
                }
            ]
        }
        print_task_result(data)
        captured = capsys.readouterr()
        assert "task-123" in captured.out


class TestPrintModels:
    """Tests for models display."""

    def test_print_models(self, capsys):
        print_models()
        captured = capsys.readouterr()
        assert "nano-banana" in captured.out
        assert "nano-banana-pro" in captured.out
        assert "nano-banana-3" in captured.out
        assert "nano-banana-3:official" not in captured.out
        assert ":official" in captured.out
