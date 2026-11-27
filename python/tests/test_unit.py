"""Offline tests: parameter encoding, paging, errors and retries against a fake session."""

from __future__ import annotations

import datetime as dt
import json
from typing import Any, Dict, List, Optional

import pytest

import compsapi
from compsapi import (
    AuthenticationError,
    BadRequestError,
    CompsAPI,
    QuotaExceededError,
    RateLimitError,
    ServerError,
    to_dataframe,
)


class FakeResponse:
    def __init__(self, status: int, body: Any, headers: Optional[Dict[str, str]] = None) -> None:
        self.status_code = status
        self._body = body
        self.headers = headers or {}
        self.text = json.dumps(body) if not isinstance(body, str) else body

    def json(self) -> Any:
        if isinstance(self._body, str):
            raise ValueError("not json")
        return self._body


class FakeSession:
    def __init__(self, responses: List[FakeResponse]) -> None:
        self.responses = list(responses)
        self.calls: List[Dict[str, Any]] = []

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {})})
        return self.responses.pop(0)

    def close(self) -> None:
        pass


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(compsapi._client.time, "sleep", lambda s: None)


def client_with(*responses: FakeResponse, **kw) -> CompsAPI:
    return CompsAPI("sk_test", session=FakeSession(list(responses)), **kw)


def page(n: int, ids: List[str], next_page: bool, **extra) -> FakeResponse:
    items = [{"item_id": i, "title": f"t{i}", "last_sold": "2026-11-01T10:00:00Z", "price": 10.0} for i in ids]
    body = {"ok": True, "page": n, "count": len(items), "next_page": next_page, "items": items}
    body.update(extra)
    return FakeResponse(200, body)


def test_param_encoding_and_headers():
    c = client_with(page(1, ["a"], False))
    c.sold(
        "charizard 4/102",
        days=365,
        grader=["PSA", "BGS"],
        grade=[9, 10],
        graded=True,
        first_edition=False,
        stats=True,
        best_offer=True,
        condition=("new", "open_box"),
        start=dt.date(2025, 1, 1),
        end=dt.datetime(2025, 6, 30, 12, 0),
        min_price=None,
        some_future_param="x",
    )
    call = c.session.calls[0]
    assert call["url"] == "https://api.compsapi.com/v1/sold"
    assert call["params"] == {
        "q": "charizard 4/102",
        "days": "365",
        "grader": "PSA,BGS",
        "grade": "9,10",
        "graded": "true",
        "first_edition": "false",
        "stats": "1",
        "best_offer": "1",
        "condition": "new,open_box",
        "start": "2025-01-01",
        "end": "2025-06-30",
        "some_future_param": "x",
    }
    assert call["headers"]["X-API-Key"] == "sk_test"
    assert call["headers"]["User-Agent"].startswith("compsapi-python/")


def test_false_switch_is_dropped_and_verify_passes_through():
    c = client_with(page(1, [], False))
    c.sold("omega speedmaster", stats=False, best_offer="verify", kids=False)
    assert c.session.calls[0]["params"] == {"q": "omega speedmaster", "best_offer": "verify", "kids": "0"}


def test_q_or_product_id_required():
    c = client_with()
    with pytest.raises(ValueError):
        c.sold()
    with pytest.raises(ValueError):
        c.comps("")
    with pytest.raises(ValueError):
        c.active(None)


def test_product_id_without_q():
    c = client_with(page(1, [], False))
    c.sold(source="stockx", product_id=["a1", "b2"])
    assert c.session.calls[0]["params"] == {"source": "stockx", "product_id": "a1,b2"}


def test_iter_sold_walks_pages_in_order_and_dedupes():
    c = client_with(page(1, ["a", "b"], True), page(2, ["b", "c"], True), page(3, ["d"], False))
    ids = [i["item_id"] for i in c.iter_sold("lego 75192", days=30)]
    assert ids == ["a", "b", "c", "d"]
    assert [call["params"]["page"] for call in c.session.calls] == ["1", "2", "3"]


def test_iter_sold_respects_max_pages_and_max_items():
    c = client_with(page(1, ["a", "b"], True), page(2, ["c", "d"], True))
    assert len(c.sold_all("x", max_pages=2)) == 4
    assert len(c.session.calls) == 2
    c2 = client_with(page(1, ["a", "b", "c"], True))
    assert [i["item_id"] for i in c2.iter_sold("x", max_items=2)] == ["a", "b"]


def test_iter_sold_follows_deepen_next_page():
    c = client_with(
        page(1, ["a"], True, upstream_pages_read=3, deepen={"pages": [1, 2, 3], "next_page": 4}),
        page(4, ["b"], False),
    )
    list(c.iter_sold("iphone 13 pro", match="strict"))
    assert [call["params"]["page"] for call in c.session.calls] == ["1", "4"]


def test_iter_active_uses_cursor_then_stops():
    first = FakeResponse(200, {"ok": True, "items": [{"item_id": "1"}], "next_page": True, "next_cursor": "abc"})
    second = FakeResponse(200, {"ok": True, "items": [{"item_id": "2"}], "next_page": False, "next_cursor": None})
    c = client_with(first, second)
    ids = [i["item_id"] for i in c.iter_active("jordan 1", source="poshmark")]
    assert ids == ["1", "2"]
    assert c.session.calls[0]["params"]["page"] == "1"
    assert c.session.calls[1]["params"]["cursor"] == "abc"
    assert "page" not in c.session.calls[1]["params"]


def test_errors_map_to_classes():
    c = client_with(FakeResponse(401, {"ok": False, "error": "bad key"}))
    with pytest.raises(AuthenticationError) as e:
        c.usage()
    assert e.value.status == 401 and "bad key" in str(e.value)

    c = client_with(FakeResponse(400, {"ok": False, "error": "page past your plan's limit of 10"}))
    with pytest.raises(BadRequestError):
        c.sold("x", page=11)


def test_quota_is_not_retried():
    c = client_with(FakeResponse(429, {"ok": False, "error": "quota_reached"}))
    with pytest.raises(QuotaExceededError):
        c.sold("x")
    assert len(c.session.calls) == 1


def test_rate_limit_is_retried_with_retry_after():
    c = client_with(
        FakeResponse(429, {"ok": False, "error": "too many requests"}, {"Retry-After": "2"}),
        page(1, ["a"], False),
    )
    assert c.sold("x")["items"][0]["item_id"] == "a"
    assert len(c.session.calls) == 2


def test_rate_limit_gives_up_after_max_retries():
    resp = lambda: FakeResponse(429, {"ok": False, "error": "slow down"}, {"Retry-After": "1"})  # noqa: E731
    c = client_with(resp(), resp(), max_retries=1)
    with pytest.raises(RateLimitError) as e:
        c.sold("x")
    assert e.value.retry_after == 1.0


def test_server_error_retried_then_raised():
    c = client_with(FakeResponse(503, {"ok": False, "error": "busy"}), FakeResponse(503, "<html>"), max_retries=1)
    with pytest.raises(ServerError):
        c.sold("x")


def test_missing_key_raises_before_request(monkeypatch):
    for env in ("COMPSAPI_API_KEY", "COMPSAPI_KEY"):
        monkeypatch.delenv(env, raising=False)
    c = CompsAPI(session=FakeSession([FakeResponse(200, {"ok": True})]))
    with pytest.raises(AuthenticationError):
        c.sold("x")
    assert c.health() == {"ok": True}  # health needs no key


def test_key_from_env(monkeypatch):
    monkeypatch.setenv("COMPSAPI_API_KEY", " sk_env ")
    assert CompsAPI().api_key == "sk_env"


def test_rate_limit_headers_are_kept():
    c = client_with(
        FakeResponse(200, {"ok": True}, {"X-RateLimit-Limit": "120", "X-RateLimit-Remaining": "119", "X-Quota-Used": "5"})
    )
    c.usage()
    assert c.last_rate_limit.limit == 120 and c.last_rate_limit.remaining == 119 and c.last_rate_limit.quota_used == 5


def test_population_needs_one_selector():
    c = client_with(FakeResponse(200, {"ok": True}))
    with pytest.raises(ValueError):
        c.population()
    c.population(set=12345, page=2)
    assert c.session.calls[0]["params"] == {"set": "12345", "page": "2"}


def test_to_dataframe_flattens_and_parses_dates():
    pytest.importorskip("pandas")
    res = {
        "items": [
            {"item_id": "1", "price": 10.5, "last_sold": "2026-11-01T10:00:00Z", "card": {"grade": "10", "grader": "PSA"}},
            {"item_id": "2", "price": 12.0, "last_sold": "2026-11-02T11:00:00Z", "card": {"grade": "9", "grader": "PSA"}},
        ]
    }
    df = to_dataframe(res)
    assert list(df["card_grade"]) == ["10", "9"]
    assert str(df["last_sold"].dtype).startswith("datetime64")
    assert to_dataframe([]).empty
