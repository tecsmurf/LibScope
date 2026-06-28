"""Tests for the Configuration system."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from libscope.core.config import Config, _deep_merge, _env_to_dict


class TestDeepMerge:

    def test_simple_override(self) -> None:
        result = _deep_merge({"a": 1}, {"a": 2})
        assert result == {"a": 2}

    def test_nested_merge(self) -> None:
        base = {"debug": {"trace": False, "level": "info"}}
        override = {"debug": {"trace": True}}
        result = _deep_merge(base, override)
        assert result == {"debug": {"trace": True, "level": "info"}}

    def test_new_keys(self) -> None:
        result = _deep_merge({"a": 1}, {"b": 2})
        assert result == {"a": 1, "b": 2}


class TestEnvToDict:

    def test_simple_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LIBSCOPE_LOG_LEVEL", "debug")
        result = _env_to_dict()
        assert result["log_level"] == "debug"

    def test_nested_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LIBSCOPE_DEBUG__TRACE_EVENTS", "true")
        result = _env_to_dict()
        assert result["debug"]["trace_events"] is True

    def test_bool_parsing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LIBSCOPE_ENABLED", "false")
        result = _env_to_dict()
        assert result["enabled"] is False

    def test_int_parsing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("LIBSCOPE_TIMEOUT", "30")
        result = _env_to_dict()
        assert result["timeout"] == 30


class TestConfig:

    def test_from_dict(self) -> None:
        config = Config.from_dict({"log_level": "debug"})
        assert config.get("log_level") == "debug"

    def test_defaults(self) -> None:
        config = Config.from_dict({})
        assert config.get("log_level") == "warning"

    def test_get_with_default(self) -> None:
        config = Config.from_dict({})
        assert config.get("nonexistent", "fallback") == "fallback"

    def test_dot_separated_key(self) -> None:
        config = Config.from_dict({"debug": {"trace_events": True}})
        assert config.get("debug.trace_events") is True

    def test_get_section(self) -> None:
        config = Config.from_dict({"debug": {"a": 1, "b": 2}})
        section = config.get_section("debug")
        # Defaults merge trace_events into debug section
        assert section["a"] == 1
        assert section["b"] == 2

    def test_get_section_missing(self) -> None:
        config = Config.from_dict({})
        assert config.get_section("nonexistent") == {}

    def test_get_extension_config(self) -> None:
        config = Config.from_dict({"extension": {"pandas": {"track": True}}})
        pandas_cfg = config.get_extension_config("pandas")
        assert pandas_cfg == {"track": True}

    def test_get_extension_config_missing(self) -> None:
        config = Config.from_dict({})
        assert config.get_extension_config("pandas") == {}

    def test_as_dict(self) -> None:
        config = Config.from_dict({"custom": "value"})
        d = config.as_dict()
        assert "custom" in d
        assert "log_level" in d  # defaults merged

    def test_load_with_cli_overrides(self, tmp_path: Path) -> None:
        config = Config.load(
            project_path=tmp_path,
            cli_overrides={"log_level": "debug"},
        )
        assert config.get("log_level") == "debug"
