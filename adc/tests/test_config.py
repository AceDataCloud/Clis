"""Tests for configuration."""

import os
from unittest.mock import patch

from adc_cli.core.config import (
    Settings,
    load_token_from_config,
    save_token_to_config,
)


class TestSettings:
    """Tests for Settings."""

    def test_default_values(self):
        with patch.dict(os.environ, {}, clear=True):
            s = Settings()
            assert s.api_base_url == "https://api.acedata.cloud"
            assert s.api_token == ""
            assert s.request_timeout == 1800.0

    def test_from_env(self):
        with patch.dict(
            os.environ,
            {
                "ACEDATACLOUD_API_BASE_URL": "https://custom.api",
                "ACEDATACLOUD_API_TOKEN": "env-token",
                "ADC_REQUEST_TIMEOUT": "60",
            },
        ):
            s = Settings()
            assert s.api_base_url == "https://custom.api"
            assert s.api_token == "env-token"
            assert s.request_timeout == 60.0

    def test_is_configured(self):
        s = Settings()
        s.api_token = ""
        assert not s.is_configured
        s.api_token = "some-token"
        assert s.is_configured

    def test_validate_raises_without_token(self):
        s = Settings()
        s.api_token = ""
        import pytest

        with pytest.raises(ValueError, match="API token not configured"):
            s.validate()

    def test_validate_passes_with_token(self):
        s = Settings()
        s.api_token = "valid-token"
        s.validate()  # Should not raise


class TestConfigFile:
    """Tests for config file operations."""

    def test_save_and_load_token(self, tmp_path):
        config_file = tmp_path / "config"
        with (
            patch("adc_cli.core.config.CONFIG_DIR", tmp_path),
            patch("adc_cli.core.config.CONFIG_FILE", config_file),
        ):
            save_token_to_config("my-secret-token")
            assert config_file.exists()
            token = load_token_from_config()
            assert token == "my-secret-token"

    def test_load_token_missing_file(self, tmp_path):
        config_file = tmp_path / "nonexistent" / "config"
        with patch("adc_cli.core.config.CONFIG_FILE", config_file):
            token = load_token_from_config()
            assert token == ""

    def test_save_creates_directory(self, tmp_path):
        nested = tmp_path / "nested" / "dir"
        config_file = nested / "config"
        with (
            patch("adc_cli.core.config.CONFIG_DIR", nested),
            patch("adc_cli.core.config.CONFIG_FILE", config_file),
        ):
            save_token_to_config("token-abc")
            assert nested.exists()
            assert config_file.read_text() == "token=token-abc\n"


def test_once_mode_replaces_config_privately_and_rejects_non_keys(tmp_path, monkeypatch):
    import click
    import pytest

    from adc_cli.core import config

    path = tmp_path / "config"
    path.write_text("token=original\n")
    path.chmod(0o644)
    monkeypatch.setenv("ACEDATACLOUD_API_KEY_ONCE", "true")
    monkeypatch.setattr(config, "CONFIG_FILE", path)
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    for invalid in (
        "ab****cd",
        "header.payload.signature",
        "eyJ0eXAiOiJhdCtqd3QifQ.e30.fixture",
        "platform-example",
        "a\nb",
    ):
        with pytest.raises(click.ClickException):
            save_token_to_config(invalid)
        assert load_token_from_config() == "original"
    save_token_to_config("replacement")
    assert load_token_from_config() == "replacement"
    if os.name == "posix":
        assert path.stat().st_mode & 0o077 == 0
    assert list(tmp_path.iterdir()) == [path]


def test_disabled_mode_keeps_original_input_contract(tmp_path, monkeypatch):
    from adc_cli.core import config

    monkeypatch.setattr(config, "CONFIG_FILE", tmp_path / "config")
    monkeypatch.setattr(config, "CONFIG_DIR", tmp_path)
    monkeypatch.setenv("ACEDATACLOUD_API_KEY_ONCE", "false")
    save_token_to_config("legacy.with.dots")
    assert load_token_from_config() == "legacy.with.dots"
