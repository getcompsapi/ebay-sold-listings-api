"""Typed shapes of the CompsAPI responses (OpenAPI 1.11.0, https://api.compsapi.com/openapi.json).

Every TypedDict is ``total=False``: fields that only appear with an option (``best_offer``, ``native_price``,
``ai``, card options, marketplace sources) are simply absent otherwise. Responses are plain dicts, so new
fields the API adds later come through untouched.
"""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, TypedDict

Source = Literal[
    "ebay",
    "reverb",
    "stockx",
    "goat",
    "grailed",
    "poshmark",
    "mercari",
    "vinted",
    "goldin",
    "fanatics",
    "myslabs",
    "pristine",
    "tcgplayer",
    "psa",
    "all",
]
Site = Literal["US", "UK", "DE", "FR", "IT", "ES", "CA", "AU"]
EbayCondition = Literal["new", "open_box", "refurbished", "used", "parts"]
BestOffer = Literal["1", "only", "verify"]
Match = Literal["strict", "check", "off"]
ActiveSort = Literal["best_match", "newly_listed", "ending_soonest", "price_asc", "price_desc"]
ActiveFormat = Literal["bin", "auction"]
Kids = Literal["auto", "1", "0", "only"]


class Card(TypedDict, total=False):
    graded: Optional[bool]
    grader: Optional[str]
    grade: Optional[str]
    grade_label: Optional[str]
    card_number: Optional[str]
    year: Optional[int]
    language: Optional[str]
    first_edition: Optional[bool]
    flags: List[str]
    condition: Optional[str]
    psa_spec_id: int
    rarity: Optional[str]
    set_code: Optional[str]
    is_rookie: bool
    is_autographed: bool
    is_memorabilia: bool
    serial_number: Optional[int]
    serial_limit: Optional[int]


class Authenticity(TypedDict, total=False):
    basis: Literal["marketplace_verified", "graded", "third_party_coa", "seller_declared"]
    verified: bool
    grader: Optional[str]
    grade: Optional[str]
    cert_number: Optional[str]
    coa_note: str
    cert_note: str


class Signals(TypedDict, total=False):
    days_on_market: float
    discount_pct: float
    listed_date: str
    seller: Dict[str, Any]


class AiLabel(TypedDict, total=False):
    kind: Literal["item", "lot", "mystery", "parts", "accessory", "box_only", "replica", "digital", "other"]
    junk: bool
    confidence: float
    category: str
    model: str


class SoldItem(TypedDict, total=False):
    item_id: str
    title: str
    last_sold: str
    price: Optional[float]
    units_sold: int
    total_sales: float
    format: Literal["FIXED_PRICE", "AUCTION"]
    bids: int
    us_sale: bool
    native_price: Optional[float]
    native_currency: Optional[str]
    native_reason: str
    best_offer: Optional[bool]
    best_offer_confidence: Literal["confirmed", "likely", "unlikely", "unknown"]
    asking_price: Optional[float]
    asking_gap_pct: Optional[float]
    print_run: Optional[int]
    condition: Optional[str]
    shipping_cost: Optional[float]
    free_shipping_pct: float
    url: str
    image: str
    card: Card
    source: str
    authenticity: Authenticity
    raw: Dict[str, Any]
    flags: List[Any]
    signals: Signals
    market: Dict[str, Any]
    ai: AiLabel
    brand: Optional[str]
    category: Optional[str]
    size: Optional[str]
    listing_id: Optional[str]
    seller_country: Optional[str]
    row_type: Literal["weekly_summary"]
    price_is_estimate: bool
    attributes: Dict[str, Any]


class Stats(TypedDict, total=False):
    count: int
    used_for_stats: int
    median: float
    mean: float
    p25: float
    p75: float
    min: float
    max: float
    outliers_removed: int
    junk_removed: int
    newest_sale: str
    oldest_sale: str
    confidence: Dict[str, Any]
    price_trend: Optional[Dict[str, Any]]
    by_condition: Optional[Dict[str, Any]]
    accessories_removed: int
    days_to_sell: Optional[Dict[str, Any]]
    sold_within_days: Optional[List[Dict[str, Any]]]
    products: int
    by_product: List[Dict[str, Any]]


class SoldResponse(TypedDict, total=False):
    ok: bool
    query: str
    page: int
    ms: int
    count: int
    no_results: bool
    next_page: bool
    days: int
    size: int
    cached: bool
    cached_age_s: int
    source: str
    site: str
    filters: Dict[str, Any]
    count_before_filters: int
    price_filter: Dict[str, Any]
    title_filter: Dict[str, Any]
    match_filter: Dict[str, Any]
    note: str
    stats: Stats
    items: List[SoldItem]
    window: Dict[str, Any]
    meta: Optional[Dict[str, Any]]
    ignored_params: List[str]
    summaries_included: bool
    upstream_pages_read: int
    deepen: Dict[str, Any]
    native_price_info: Dict[str, Any]
    plan_limit: Dict[str, Any]


class ActiveItem(TypedDict, total=False):
    item_id: str
    title: str
    url: str
    price: Optional[float]
    price_max: Optional[float]
    currency: str
    shipping: Optional[float]
    shipping_text: Optional[str]
    format: Literal["BIN", "AUCTION"]
    bids: Optional[int]
    ends_at: Optional[str]
    buy_it_now_available: bool
    best_offer_enabled: bool
    quantity_available: Optional[int]
    condition: Optional[str]
    seller: Optional[str]
    seller_feedback: Optional[int]
    seller_positive_pct: Optional[float]
    location: Optional[str]
    image: Optional[str]
    source: str
    authenticity: Authenticity
    raw: Dict[str, Any]


class ActiveResponse(TypedDict, total=False):
    ok: bool
    query: str
    page: int
    ms: int
    sort: str
    count: int
    next_page: bool
    source: str
    total_active: int
    total_active_is_minimum: bool
    filtered_total: int
    title_filter: Dict[str, Any]
    match_filter: Dict[str, Any]
    cached: bool
    cached_age_s: int
    items: List[ActiveItem]
    live_status: Dict[str, str]
    sources_failed: List[str]
    per_page: int
    next_cursor: Optional[str]
    marketplace_total: int
    price_points: List[Dict[str, Any]]


class UsageResponse(TypedDict, total=False):
    ok: bool
    plan: str
    monthly_used: int
    monthly_quota: int
    rpm_limit: int
    day_utc: str
    used: int
    daily_cap: Optional[int]
    expires: Optional[str]
    trial_hours: Optional[int]
    trial_started: Optional[str]


class SourcesResponse(TypedDict, total=False):
    ok: bool
    default: str
    sources: List[str]
    all: str
    all_merges: List[str]
    not_in_all: Dict[str, str]
    live_listings: List[str]


class LookupResult(TypedDict, total=False):
    spec_id: int
    subject: str
    year: str
    set: str
    number: str
    variety: Optional[str]
    category: str
    description: str
    url: str


class LookupResponse(TypedDict, total=False):
    ok: bool
    query: str
    count: int
    source: Literal["psa"]
    results: List[LookupResult]


class PopulationResponse(TypedDict, total=False):
    ok: bool
    spec_id: str
    source: Literal["psa"]
    gem_rate: float
    total_graded: int
    grades: Dict[str, int]
    resolved_from: Dict[str, Any]
    no_results: bool
    has_dual_graded: bool
    psa_spec_url: str
    # set=... answers (SetPopulationResponse)
    set_id: int
    total_items: int
    page: int
    page_size: int
    pages: int
    total_sales: Optional[float]
    total_value: Optional[float]
    cards: List[Dict[str, Any]]


class CertResponse(TypedDict, total=False):
    ok: bool
    cert: str
    found: bool
    source: Literal["psa"]
    reason: str
    spec_id: int
    grade: str
    grading_company: Optional[str]
    card: Dict[str, Any]
    population: Optional[Dict[str, Any]]
    recent_sales: List[Dict[str, Any]]


__all__ = [
    "Source",
    "Site",
    "EbayCondition",
    "BestOffer",
    "Match",
    "ActiveSort",
    "ActiveFormat",
    "Kids",
    "Card",
    "Authenticity",
    "Signals",
    "AiLabel",
    "SoldItem",
    "Stats",
    "SoldResponse",
    "ActiveItem",
    "ActiveResponse",
    "UsageResponse",
    "SourcesResponse",
    "LookupResult",
    "LookupResponse",
    "PopulationResponse",
    "CertResponse",
]
