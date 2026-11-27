"""Live tests against https://api.compsapi.com.

Skipped unless COMPSAPI_TEST_KEY is set. Use an INTERNAL test key only, never a customer's key:
the API log keys usage by key, so a customer key used here looks like that customer using the product.
About 12 requests per run, paced to stay inside any plan's per minute rate.
"""

from __future__ import annotations

import os
import time

import pytest

from compsapi import AuthenticationError, BadRequestError, CompsAPI, to_dataframe

KEY = os.environ.get("COMPSAPI_TEST_KEY")
BASE = os.environ.get("COMPSAPI_TEST_BASE_URL", "https://api.compsapi.com")

pytestmark = [pytest.mark.live, pytest.mark.skipif(not KEY, reason="COMPSAPI_TEST_KEY not set")]


@pytest.fixture(scope="module")
def client():
    c = CompsAPI(KEY, base_url=BASE, user_agent="compsapi-sdk-livetest")
    yield c
    c.close()


@pytest.fixture(autouse=True)
def pace():
    yield
    time.sleep(1.5)


def test_health_and_sources(client):
    assert client.health()["ok"] is True
    src = client.sources()
    assert "ebay" in src["sources"] and "stockx" in src["sources"]


def test_usage(client):
    u = client.usage()
    assert u["ok"] is True and "day_utc" in u


def test_sold_shape(client):
    res = client.sold("nintendo switch oled", days=30, size=10, stats=True)
    assert res["ok"] is True and res["source"] == "ebay"
    assert isinstance(res["next_page"], bool)
    assert res["items"], "expected sales for a busy search"
    item = res["items"][0]
    for field in ("item_id", "title", "last_sold", "price", "url"):
        assert field in item
    assert "median" in res["stats"]


def test_iter_sold_two_pages(client):
    items = client.sold_all("lego millennium falcon 75192", days=90, size=10, max_pages=2)
    assert len(items) >= 10
    assert len({i["item_id"] for i in items}) == len(items)


def test_comps_card(client):
    res = client.comps("umbreon vmax 215/203", grader="PSA", grade=10)
    assert res["ok"] is True
    assert "median" in res["stats"]
    assert all("card" in i for i in res["items"])


def test_active(client):
    res = client.active("kitchenaid mixer", sort="price_asc", condition="used", per_page=10)
    assert res["ok"] is True
    assert "total_active" in res


def test_dataframe(client):
    pytest.importorskip("pandas")
    df = client.sold_df("canon eos r5", days=30, size=10, max_pages=1)
    assert len(df) > 0 and "price" in df.columns


def test_bad_key_raises():
    c = CompsAPI("sk_live_not_a_real_key", base_url=BASE, max_retries=0)
    with pytest.raises(AuthenticationError):
        c.usage()


def test_missing_q_is_400(client):
    with pytest.raises(BadRequestError):
        client._request("/v1/sold", {"days": "30"})
