"""Exceptions raised by the CompsAPI client."""

from __future__ import annotations

from typing import Any, Dict, Optional


class CompsAPIError(Exception):
    """Base error. Every API error body is JSON with ``ok: false`` and an ``error`` message."""

    def __init__(
        self,
        message: str,
        status: Optional[int] = None,
        body: Optional[Dict[str, Any]] = None,
        retry_after: Optional[float] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.body = body or {}
        self.retry_after = retry_after

    def __str__(self) -> str:
        if self.status:
            return f"HTTP {self.status}: {self.message}"
        return self.message


class BadRequestError(CompsAPIError):
    """400: a missing or invalid parameter, a page past your plan's limit, or a search too broad."""


class AuthenticationError(CompsAPIError):
    """401: missing or invalid API key."""


class PermissionDeniedError(CompsAPIError):
    """403: key expired, or the request was refused (for example no User-Agent)."""


class NotFoundError(CompsAPIError):
    """404: unknown endpoint or path."""


class RateLimitError(CompsAPIError):
    """429: too many requests at once. ``retry_after`` holds the seconds to wait when the API sent it."""


class QuotaExceededError(RateLimitError):
    """429 with ``error: quota_reached``: the monthly quota is used up until the UTC month resets."""


class ServerError(CompsAPIError):
    """5xx: a temporary problem on the API side. Safe to retry after a second or two."""


class APIConnectionError(CompsAPIError):
    """The request never got an HTTP answer (DNS, TLS, timeout, connection reset)."""


def error_for_status(
    status: int, body: Dict[str, Any], retry_after: Optional[float]
) -> CompsAPIError:
    message = str(body.get("error") or body.get("message") or f"HTTP {status}")
    if status == 400:
        return BadRequestError(message, status, body)
    if status == 401:
        return AuthenticationError(message, status, body)
    if status == 403:
        return PermissionDeniedError(message, status, body)
    if status == 404:
        return NotFoundError(message, status, body)
    if status == 429:
        if "quota" in message.lower():
            return QuotaExceededError(message, status, body, retry_after)
        return RateLimitError(message, status, body, retry_after)
    if status >= 500:
        return ServerError(message, status, body, retry_after)
    return CompsAPIError(message, status, body, retry_after)
