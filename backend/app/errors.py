from __future__ import annotations


class DejaOpsError(Exception):
    """Base exception for all DéjàOps domain errors."""

    def __init__(self, message: str, *, code: str = "dejaops_error", status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class ConfigurationError(DejaOpsError):
    """Raised when required configuration or API keys are missing."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="configuration_error", status_code=500)


class MemoryUnavailableError(DejaOpsError):
    """Raised when Hindsight cannot be reached or times out."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="memory_unavailable", status_code=503)


class MemoryOperationError(DejaOpsError):
    """Raised when a Hindsight retain/recall/reflect/mental-model operation fails."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="memory_operation_error", status_code=502)


class LLMGenerationError(DejaOpsError):
    """Raised when both primary and fallback Groq models fail to produce a valid output."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="llm_generation_error", status_code=502)


class NotFoundError(DejaOpsError):
    """Raised when a requested incident, alert, or runbook cannot be found."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="not_found", status_code=404)
