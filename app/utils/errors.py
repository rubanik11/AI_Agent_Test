"""Custom error classes and helpers for API responses."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class AgentError(Exception):
    """Base error for the agent."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.details = details or {}


class UnsupportedFileTypeError(AgentError):
    def __init__(self, mime: str) -> None:
        super().__init__("UNSUPPORTED_FILE_TYPE", f"File type not supported: {mime}")


class FileTooLargeError(AgentError):
    def __init__(self, max_size: int) -> None:
        super().__init__("FILE_TOO_LARGE", f"File exceeds maximum size of {max_size} MB")


class ParseError(AgentError):
    def __init__(self, filename: str, reason: str) -> None:
        super().__init__("PARSE_ERROR", f"Failed to parse {filename}: {reason}")


class EmbeddingError(AgentError):
    def __init__(self, reason: str) -> None:
        super().__init__("EMBEDDING_ERROR", reason)


class RetrievalError(AgentError):
    def __init__(self, reason: str) -> None:
        super().__init__("RETRIEVAL_ERROR", reason)


class PolicyBlockedError(AgentError):
    def __init__(self, rule_id: str, message: str) -> None:
        super().__init__("POLICY_BLOCKED", message, {"ruleId": rule_id})


@dataclass
class ErrorResponse:
    code: str
    message: str
    correlation_id: str
    details: dict[str, Any] | None = None
