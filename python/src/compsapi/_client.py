"""CompsAPI client: eBay sold listings, comps, live listings and 12 more marketplaces from one key."""

from __future__ import annotations

import datetime as _dt
import os
import time
from typing import Any, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Union

import requests

from ._errors import APIConnectionError, AuthenticationError, CompsAPIError, error_for_status
from ._version import __version__
from .types import (
    ActiveFormat,
    ActiveItem,
    ActiveResponse,
    ActiveSort,
    BestOffer,
    CertResponse,
    Kids,
    LookupResponse,
    Match,
    PopulationResponse,
    Site,
    SoldItem,
    SoldResponse,
    Source,
    SourcesResponse,
    UsageResponse,
)

DEFAULT_BASE_URL = "https://api.compsapi.com"
DEFAULT_TIMEOUT = 90.0
ENV_KEYS = ("COMPSAPI_API_KEY", "COMPSAPI_KEY")

# How Python values become query strings. The API takes "1" for switches, "true"/"false" for a few
# card filters, and comma separated lists everywhere a parameter accepts several values.
_ONE_SWITCHES = {"cards", "stats", "ai", "native_price"}
_TRUE_FALSE = {"graded", "first_edition"}
_RESERVED = {"self", "extra", "q"}

StrList = Union[str, Sequence[str]]
NumList = Union[str, int, float, Sequence[Union[str, int, float]]]
DateLike = Union[str, _dt.date, _dt.datetime]


def _encode(name: str, value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bool):
        if name in _TRUE_FALSE:
            return "true" if value else "false"
        if name == "kids":
            return "1" if value else "0"
        if name in _ONE_SWITCHES or name == "best_offer":
            return "1" if value else None
        return "1" if value else "0"
    if isinstance(value, _dt.datetime):
        return value.date().isoformat()
    if isinstance(value, _dt.date):
        return value.isoformat()
    if isinstance(value, (list, tuple, set, frozenset)):
        parts = [str(v) for v in value if v is not None and str(v) != ""]
        return ",".join(parts) if parts else None
    return str(value)


def _params(values: Mapping[str, Any], extra: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
    out: Dict[str, str] = {}
    q = values.get("q")
    if q is not None:
        out["q"] = str(q)
    for name, value in values.items():
        if name in _RESERVED:
            continue
        enc = _encode(name, value)
        if enc is not None:
            out[name] = enc
    for name, value in (extra or {}).items():
        enc = _encode(name, value)
        if enc is not None:
            out[name] = enc
    return out


def _retry_after(resp: requests.Response) -> Optional[float]:
    raw = resp.headers.get("Retry-After")
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        return None


class RateLimitInfo(dict):
    """The X-RateLimit-* and X-Quota-* headers of the last response (console keys send them)."""

    @property
    def limit(self) -> Optional[int]:
        return self.get("limit")

    @property
    def remaining(self) -> Optional[int]:
        return self.get("remaining")

    @property
    def quota_monthly(self) -> Optional[int]:
        return self.get("quota_monthly")

    @property
    def quota_used(self) -> Optional[int]:
        return self.get("quota_used")


class CompsAPI:
    """Client for https://api.compsapi.com.

    >>> from compsapi import CompsAPI
    >>> client = CompsAPI()  # reads COMPSAPI_API_KEY
    >>> res = client.sold("nintendo switch oled", days=30, condition="used")
    >>> res["stats"]  # only with stats=True on /v1/sold; /v1/comps always has it
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 2,
        session: Optional[requests.Session] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        if api_key is None:
            for env in ENV_KEYS:
                if os.environ.get(env):
                    api_key = os.environ[env].strip()
                    break
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max(0, int(max_retries))
        self.session = session or requests.Session()
        ua = f"compsapi-python/{__version__} (+https://compsapi.com/docs) requests/{requests.__version__}"
        self.user_agent = f"{user_agent} {ua}" if user_agent else ua
        self.last_rate_limit: RateLimitInfo = RateLimitInfo()

    # ------------------------------------------------------------------ transport

    def _request(self, path: str, params: Optional[Dict[str, str]] = None, *, auth: bool = True) -> Dict[str, Any]:
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        if auth:
            if not self.api_key:
                raise AuthenticationError(
                    "No API key. Pass CompsAPI(api_key=...) or set COMPSAPI_API_KEY. "
                    "Free keys: https://compsapi.com"
                )
            headers["X-API-Key"] = self.api_key
        url = self.base_url + path
        attempt = 0
        while True:
            try:
                resp = self.session.get(url, params=params or None, headers=headers, timeout=self.timeout)
            except requests.RequestException as exc:
                if attempt < self.max_retries:
                    attempt += 1
                    time.sleep(min(2.0 ** attempt, 8.0))
                    continue
                raise APIConnectionError(f"{type(exc).__name__}: {exc}") from exc

            self._read_rate_headers(resp)
            try:
                body = resp.json()
            except ValueError:
                body = {"ok": False, "error": (resp.text or "")[:300] or f"HTTP {resp.status_code}"}
            if not isinstance(body, dict):
                body = {"ok": True, "data": body}

            if resp.status_code < 400:
                if body.get("ok") is False:
                    raise CompsAPIError(str(body.get("error") or "request failed"), resp.status_code, body)
                return body

            err = error_for_status(resp.status_code, body, _retry_after(resp))
            retryable = resp.status_code in (500, 502, 503, 504) or (
                resp.status_code == 429 and "quota" not in err.message.lower()
            )
            if retryable and attempt < self.max_retries:
                attempt += 1
                wait = err.retry_after if err.retry_after is not None else min(2.0 ** attempt, 8.0)
                time.sleep(min(wait, 60.0))
                continue
            raise err

    def _read_rate_headers(self, resp: requests.Response) -> None:
        info = RateLimitInfo()
        for header, key in (
            ("X-RateLimit-Limit", "limit"),
            ("X-RateLimit-Remaining", "remaining"),
            ("X-Quota-Monthly", "quota_monthly"),
            ("X-Quota-Used", "quota_used"),
        ):
            val = resp.headers.get(header)
            if val is not None:
                try:
                    info[key] = int(val)
                except ValueError:
                    info[key] = val
        self.last_rate_limit = info

    # ------------------------------------------------------------------ sold

    def sold(
        self,
        q: Optional[str] = None,
        *,
        source: Optional[Source] = None,
        days: Optional[int] = None,
        start: Optional[DateLike] = None,
        end: Optional[DateLike] = None,
        size: Optional[int] = None,
        page: Optional[int] = None,
        condition: Optional[StrList] = None,
        best_offer: Union[BestOffer, bool, None] = None,
        cards: Optional[bool] = None,
        grader: Optional[StrList] = None,
        grade: Optional[NumList] = None,
        graded: Optional[bool] = None,
        lang: Optional[StrList] = None,
        first_edition: Optional[bool] = None,
        card_condition: Optional[StrList] = None,
        exclude: Optional[StrList] = None,
        ai: Optional[bool] = None,
        require: Optional[StrList] = None,
        match: Optional[Match] = None,
        print_run: Union[int, str, None] = None,
        stats: Optional[bool] = None,
        site: Optional[Site] = None,
        category: Optional[NumList] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        native_price: Optional[bool] = None,
        market: Optional[StrList] = None,
        include: Optional[str] = None,
        product_id: Optional[StrList] = None,
        style_id: Optional[str] = None,
        item_size: Optional[StrList] = None,
        kids: Union[Kids, bool, None] = None,
        **extra: Any,
    ) -> SoldResponse:
        """GET /v1/sold: sold listings for a search, newest sale first.

        ``q`` is required unless ``product_id`` is given (StockX and GOAT). Lists are sent comma separated
        (``condition=["new", "open_box"]``, ``grade=[9, 10]``). Booleans become the API's own switches
        (``stats=True`` sends ``stats=1``, ``graded=False`` sends ``graded=false``). Any parameter the API
        adds later can be passed as a keyword and is sent as is.
        """
        if not q and not product_id:
            raise ValueError("q is required (or product_id for source=stockx / goat)")
        return self._request("/v1/sold", _params(locals(), extra))  # type: ignore[return-value]

    def comps(
        self,
        q: Optional[str] = None,
        *,
        source: Optional[Source] = None,
        days: Optional[int] = None,
        start: Optional[DateLike] = None,
        end: Optional[DateLike] = None,
        size: Optional[int] = None,
        condition: Optional[StrList] = None,
        best_offer: Union[BestOffer, bool, None] = None,
        grader: Optional[StrList] = None,
        grade: Optional[NumList] = None,
        graded: Optional[bool] = None,
        lang: Optional[StrList] = None,
        first_edition: Optional[bool] = None,
        card_condition: Optional[StrList] = None,
        exclude: Optional[StrList] = None,
        ai: Optional[bool] = None,
        require: Optional[StrList] = None,
        match: Optional[Match] = None,
        print_run: Union[int, str, None] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        native_price: Optional[bool] = None,
        market: Optional[StrList] = None,
        product_id: Optional[StrList] = None,
        style_id: Optional[str] = None,
        item_size: Optional[StrList] = None,
        kids: Union[Kids, bool, None] = None,
        **extra: Any,
    ) -> SoldResponse:
        """GET /v1/comps: price stats over every matching sale plus the 10 newest sales.

        Junk listings are dropped by default (``exclude="junk"``); pass ``exclude="none"`` to keep them.
        Not pageable: use :meth:`sold` or :meth:`iter_sold` when you need every sale.
        """
        if not q and not product_id:
            raise ValueError("q is required (or product_id for source=stockx / goat)")
        return self._request("/v1/comps", _params(locals(), extra))  # type: ignore[return-value]

    def iter_sold_pages(
        self,
        q: Optional[str] = None,
        *,
        max_pages: Optional[int] = None,
        start_page: int = 1,
        **params: Any,
    ) -> Iterator[SoldResponse]:
        """Yield one /v1/sold answer per page, oldest last, until ``next_page`` is false.

        Pages are walked in order, as the API expects. With ``match="strict"`` one answer can cover several
        pages; the walk continues from ``deepen.next_page`` so nothing is read twice. Your plan caps the page
        number (free 10, Starter 25, Growth and up 200); for deep history, narrow with ``start``/``end`` windows.
        """
        page = max(1, int(start_page))
        read = 0
        while True:
            res = self.sold(q, page=page, **params)
            yield res
            read += 1
            if not res.get("next_page") or (max_pages is not None and read >= max_pages):
                return
            deepen = res.get("deepen") or {}
            nxt = deepen.get("next_page") if isinstance(deepen, dict) else None
            if isinstance(nxt, int) and nxt > page:
                page = nxt
            else:
                page += max(1, int(res.get("upstream_pages_read") or 1))

    def iter_sold(
        self,
        q: Optional[str] = None,
        *,
        max_pages: Optional[int] = None,
        max_items: Optional[int] = None,
        dedupe: bool = True,
        **params: Any,
    ) -> Iterator[SoldItem]:
        """Yield every sold item across pages, newest first. See :meth:`iter_sold_pages`."""
        seen = set()
        n = 0
        for res in self.iter_sold_pages(q, max_pages=max_pages, **params):
            for item in res.get("items") or []:
                if dedupe:
                    key = (item.get("source"), item.get("item_id"), item.get("last_sold"))
                    if key in seen:
                        continue
                    seen.add(key)
                yield item
                n += 1
                if max_items is not None and n >= max_items:
                    return

    def sold_all(
        self,
        q: Optional[str] = None,
        *,
        max_pages: Optional[int] = None,
        max_items: Optional[int] = None,
        **params: Any,
    ) -> List[SoldItem]:
        """Every sold item across pages as a list. Set ``max_pages`` to bound the number of requests."""
        return list(self.iter_sold(q, max_pages=max_pages, max_items=max_items, **params))

    def sold_df(
        self,
        q: Optional[str] = None,
        *,
        max_pages: Optional[int] = 1,
        max_items: Optional[int] = None,
        **params: Any,
    ) -> "Any":
        """Sold items as a pandas DataFrame (one row per sale, nested fields flattened). Needs pandas."""
        return to_dataframe(self.sold_all(q, max_pages=max_pages, max_items=max_items, **params))

    # ------------------------------------------------------------------ live listings

    def active(
        self,
        q: Optional[str] = None,
        *,
        source: Optional[Source] = None,
        sort: Optional[ActiveSort] = None,
        per_page: Optional[int] = None,
        page: Optional[int] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        condition: Optional[StrList] = None,
        format: Optional[ActiveFormat] = None,
        category: Optional[NumList] = None,
        require: Optional[StrList] = None,
        match: Optional[Match] = None,
        product_id: Optional[StrList] = None,
        style_id: Optional[str] = None,
        item_size: Optional[StrList] = None,
        kids: Union[Kids, bool, None] = None,
        cursor: Optional[str] = None,
        **extra: Any,
    ) -> ActiveResponse:
        """GET /v1/active: listings for sale right now on eBay US or a marketplace."""
        if not q and not product_id:
            raise ValueError("q is required (or product_id for source=stockx / goat)")
        return self._request("/v1/active", _params(locals(), extra))  # type: ignore[return-value]

    def iter_active(
        self,
        q: Optional[str] = None,
        *,
        max_pages: Optional[int] = None,
        max_items: Optional[int] = None,
        **params: Any,
    ) -> Iterator[ActiveItem]:
        """Yield live listings across pages. Follows ``next_cursor`` where a marketplace gives one."""
        page = int(params.pop("page", None) or 1)
        cursor = params.pop("cursor", None)
        read = n = 0
        while True:
            if cursor:
                res = self.active(q, cursor=cursor, **params)
            else:
                res = self.active(q, page=page, **params)
            read += 1
            for item in res.get("items") or []:
                yield item
                n += 1
                if max_items is not None and n >= max_items:
                    return
            if max_pages is not None and read >= max_pages:
                return
            nxt = res.get("next_cursor")
            if nxt:
                cursor = nxt
            elif res.get("next_page"):
                cursor = None
                page += 1
            else:
                return

    # ------------------------------------------------------------------ account and service

    def usage(self) -> UsageResponse:
        """GET /v1/usage: today's usage, caps and plan. Free: does not count against your quota."""
        return self._request("/v1/usage")  # type: ignore[return-value]

    def health(self) -> Dict[str, Any]:
        """GET /v1/health: service status. Needs no key."""
        return self._request("/v1/health", auth=False)

    def sources(self) -> SourcesResponse:
        """GET /v1/sources: the valid ``source`` values."""
        return self._request("/v1/sources", auth=False)  # type: ignore[return-value]

    # ------------------------------------------------------------------ PSA

    def lookup(self, q: str, *, limit: Optional[int] = None) -> LookupResponse:
        """GET /v1/lookup: card keyword to PSA spec ids, best match first."""
        return self._request("/v1/lookup", _params({"q": q, "limit": limit}))  # type: ignore[return-value]

    def population(
        self,
        *,
        spec: Union[int, str, None] = None,
        q: Optional[str] = None,
        set: Union[int, str, None] = None,  # noqa: A002 (the API parameter is called set)
        page: Optional[int] = None,
        page_size: Optional[int] = None,
    ) -> PopulationResponse:
        """GET /v1/population: PSA census for a spec id, the top match of a keyword, or a whole set."""
        if spec is None and not q and set is None:
            raise ValueError("pass one of spec=, q= or set=")
        values = {"q": q, "spec": spec, "set": set, "page": page, "page_size": page_size}
        return self._request("/v1/population", _params(values))  # type: ignore[return-value]

    def cert(self, cert: Union[int, str], *, recent: Optional[int] = None) -> CertResponse:
        """GET /v1/cert: a PSA cert number to the card, grade, population and recent sales."""
        return self._request("/v1/cert", _params({"cert": cert, "recent": recent}))  # type: ignore[return-value]

    # ------------------------------------------------------------------ misc

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "CompsAPI":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def __repr__(self) -> str:
        masked = (self.api_key[:6] + "...") if self.api_key else None
        return f"CompsAPI(base_url={self.base_url!r}, api_key={masked!r})"


def to_dataframe(data: Union[Mapping[str, Any], Iterable[Mapping[str, Any]]], *, sep: str = "_") -> "Any":
    """Turn a response (or a list of items) into a pandas DataFrame.

    Nested objects are flattened (``card.grade`` becomes ``card_grade``), ``last_sold`` and ``ends_at``
    become UTC datetimes. Install pandas with ``pip install "compsapi[pandas]"``.
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover
        raise ImportError('to_dataframe needs pandas: pip install "compsapi[pandas]"') from exc

    if isinstance(data, Mapping):
        rows = list(data.get("items") or [])
    else:
        rows = list(data)
    if not rows:
        return pd.DataFrame()
    df = pd.json_normalize(rows, sep=sep)
    for col in ("last_sold", "ends_at", "ended_at"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], utc=True, errors="coerce")
    return df
