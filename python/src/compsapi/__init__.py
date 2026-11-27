"""eBay sold listings API client for Python: sold prices, comps and live listings from CompsAPI.

Docs: https://compsapi.com/docs
"""

from ._client import DEFAULT_BASE_URL, CompsAPI, RateLimitInfo, to_dataframe
from ._errors import (
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    CompsAPIError,
    NotFoundError,
    PermissionDeniedError,
    QuotaExceededError,
    RateLimitError,
    ServerError,
)
from ._version import __version__

Client = CompsAPI

__all__ = [
    "CompsAPI",
    "Client",
    "DEFAULT_BASE_URL",
    "RateLimitInfo",
    "to_dataframe",
    "CompsAPIError",
    "APIConnectionError",
    "AuthenticationError",
    "BadRequestError",
    "NotFoundError",
    "PermissionDeniedError",
    "QuotaExceededError",
    "RateLimitError",
    "ServerError",
    "__version__",
]
