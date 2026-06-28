"""Error classification and exception hierarchy.

LibScope classifies errors into 7 types (Architecture §27.2):
    - Fatal: Framework cannot continue.
    - Recoverable: Component failed, framework continues.
    - ExtensionError: An extension misbehaved.
    - FrameworkError: Core bug.
    - UserError: Invalid configuration or usage.
    - ConfigurationError: Config validation failure.
    - CompatibilityError: Version mismatch.

Design decision: Flat hierarchy with severity attribute rather than deep
inheritance. This keeps isinstance checks simple and avoids the fragile
base class problem.
"""

from __future__ import annotations

from libscope.core.types import ErrorSeverity


class LibScopeError(Exception):
    """Base exception for all LibScope errors.

    All LibScope exceptions carry a severity classification so that
    error handlers can decide whether to abort, retry, or continue.
    """

    def __init__(self, message: str, severity: ErrorSeverity = ErrorSeverity.RECOVERABLE) -> None:
        super().__init__(message)
        self.severity = severity


class FatalError(LibScopeError):
    """Framework cannot continue — abort immediately.

    Examples: Event Bus initialization failure, core service creation failure.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message, ErrorSeverity.FATAL)


class ExtensionError(LibScopeError):
    """An extension misbehaved.

    The extension is disabled; other extensions continue.
    Carries the extension name for attribution.
    """

    def __init__(self, message: str, extension_name: str = "") -> None:
        super().__init__(message, ErrorSeverity.EXTENSION)
        self.extension_name = extension_name


class FrameworkError(LibScopeError):
    """A core bug was detected — this should never happen.

    Abort with diagnostic information and a bug report link.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message, ErrorSeverity.FRAMEWORK)


class UserError(LibScopeError):
    """Invalid configuration or usage by the user.

    Provides a clear error message with a suggested fix.
    """

    def __init__(self, message: str, suggestion: str = "") -> None:
        super().__init__(message, ErrorSeverity.USER)
        self.suggestion = suggestion


class ConfigurationError(LibScopeError):
    """Configuration validation failure.

    Includes the config key and expected format.
    """

    def __init__(self, message: str, key: str = "") -> None:
        super().__init__(message, ErrorSeverity.CONFIGURATION)
        self.key = key


class CompatibilityError(LibScopeError):
    """Version mismatch between components.

    The incompatible extension is skipped with an explanation.
    """

    def __init__(self, message: str, extension_name: str = "", required: str = "") -> None:
        super().__init__(message, ErrorSeverity.COMPATIBILITY)
        self.extension_name = extension_name
        self.required = required


class LifecycleError(LibScopeError):
    """Invalid lifecycle transition.

    For example, attempting to go backward in the phase state machine.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message, ErrorSeverity.FRAMEWORK)


class EventError(LibScopeError):
    """An error related to event processing.

    For example, an event handler threw an exception.
    """

    def __init__(self, message: str, event_type: str = "") -> None:
        super().__init__(message, ErrorSeverity.RECOVERABLE)
        self.event_type = event_type
