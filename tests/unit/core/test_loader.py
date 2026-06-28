"""Tests for the Extension Loader."""

from __future__ import annotations

import pytest

from libscope.core.errors import ExtensionError
from libscope.core.loader import load_from_dotted_path, validate_protocol
from libscope.core.types import ExtensionProtocol, ObserverProtocol


class TestLoadFromDottedPath:

    def test_load_stdlib_class(self) -> None:
        result = load_from_dotted_path("collections:OrderedDict")
        from collections import OrderedDict
        assert result is OrderedDict

    def test_load_with_dot_separator(self) -> None:
        result = load_from_dotted_path("collections.OrderedDict")
        from collections import OrderedDict
        assert result is OrderedDict

    def test_invalid_path_raises(self) -> None:
        with pytest.raises(ExtensionError):
            load_from_dotted_path("nonexistent.module:Class")

    def test_invalid_format_raises(self) -> None:
        with pytest.raises(ExtensionError):
            load_from_dotted_path("nodotsatall")


class TestValidateProtocol:

    def test_valid_protocol(self) -> None:
        class FakeObserver:
            @property
            def name(self) -> str:
                return "test"
            @property
            def description(self) -> str:
                return "test"
            def observe(self, context: object) -> None:
                pass

        assert validate_protocol(FakeObserver(), ObserverProtocol) is True

    def test_invalid_protocol(self) -> None:
        assert validate_protocol(object(), ObserverProtocol) is False
