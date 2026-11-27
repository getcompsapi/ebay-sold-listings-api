/**
 * compsapi: eBay sold listings API client for Node and TypeScript.
 * Real sold prices, comps and live listings from https://api.compsapi.com. Zero dependencies (uses fetch).
 * Docs: https://compsapi.com/docs
 */

export const VERSION = "0.1.0";
export const DEFAULT_BASE_URL = "https://api.compsapi.com";

// ---------------------------------------------------------------------------------------------- params

export type Source =
  | "ebay" | "reverb" | "stockx" | "goat" | "grailed" | "poshmark" | "mercari" | "vinted"
  | "goldin" | "fanatics" | "myslabs" | "pristine" | "tcgplayer" | "psa" | "all";
export type Site = "US" | "UK" | "DE" | "FR" | "IT" | "ES" | "CA" | "AU";
export type EbayCondition = "new" | "open_box" | "refurbished" | "used" | "parts";
export type Match = "strict" | "check" | "off";
export type ActiveSort = "best_match" | "newly_listed" | "ending_soonest" | "price_asc" | "price_desc";

type List<T = string> = T | readonly T[];
type DateLike = string | Date;

/** Parameters shared by /v1/sold and /v1/comps. Names match the API reference exactly. */
export interface SoldFilters {
  /** Search terms, max 300 characters. Every word must appear in the title. Optional only with product_id. */
  q?: string;
  /** ebay (default) or a marketplace: reverb, stockx, goat, grailed, poshmark, mercari, vinted, goldin, fanatics, myslabs, pristine, tcgplayer, psa, all. */
  source?: Source;
  /** Lookback in days. eBay 1 to 1095 (3 years). Default 90. */
  days?: number;
  /** First day of a fixed window, YYYY-MM-DD (or a Date). Inclusive. */
  start?: DateLike;
  /** Last day of a fixed window, YYYY-MM-DD (or a Date). Inclusive. */
  end?: DateLike;
  /** Results per page, 10 to 240. Default 200. */
  size?: number;
  /** eBay: new, open_box, refurbished, used, parts. Marketplaces: their own label. */
  condition?: List<EbayCondition | string>;
  /** true or "1" adds best_offer to each row; "only" returns accepted offers only; "verify" also adds best_offer_confidence, asking_price, asking_gap_pct. */
  best_offer?: boolean | "1" | "only" | "verify";
  grader?: List;
  grade?: List<string | number>;
  /** true: slabs only. false: raw cards only. */
  graded?: boolean;
  lang?: List;
  first_edition?: boolean;
  /** Raw card condition claimed in the title: nm, lp, mp, hp, dmg. */
  card_condition?: List;
  /** junk, ai_junk, single flags such as lot,sealed, or none. /v1/comps defaults to junk. */
  exclude?: List;
  /** true adds the ai label object to every row. */
  ai?: boolean;
  /** Keep only titles holding every one of these words or phrases (up to 6). */
  require?: List;
  match?: Match;
  /** A number (e.g. 125 for /125), "numbered" or "any". */
  print_run?: number | string;
  min_price?: number;
  max_price?: number;
  /** true adds native_price and native_currency to every item. */
  native_price?: boolean;
  /** Marketplace sources: us, uk, eu, pl, cz, hu, ro, se, dk, ca, au or all. */
  market?: List;
  /** StockX / GOAT product ids, slugs or URLs (10 at most). */
  product_id?: List;
  style_id?: string;
  /** StockX / GOAT sizes as the marketplace writes them (10, 10.5, 8W, M). */
  item_size?: List<string | number>;
  kids?: "auto" | "1" | "0" | "only" | boolean;
}

export interface SoldParams extends SoldFilters {
  page?: number;
  /** true adds the card object to every item without filtering. */
  cards?: boolean;
  /** true adds price stats for the filtered results. */
  stats?: boolean;
  /** Pin one eBay site. */
  site?: Site;
  /** eBay category id(s). */
  category?: List<string | number>;
  /** source=tcgplayer: "summaries" adds weekly summary rows. */
  include?: "summaries";
}

export interface CompsParams extends SoldFilters {}

export interface ActiveParams {
  q?: string;
  source?: Source;
  sort?: ActiveSort;
  per_page?: number;
  page?: number;
  min_price?: number;
  max_price?: number;
  condition?: List<EbayCondition | string>;
  format?: "bin" | "auction";
  category?: List<string | number>;
  require?: List;
  match?: Match;
  product_id?: List;
  style_id?: string;
  item_size?: List<string | number>;
  kids?: "auto" | "1" | "0" | "only" | boolean;
  /** Poshmark, Mercari, Vinted, Reverb: next_cursor from the previous answer. */
  cursor?: string;
}

export interface PopulationParams {
  spec?: number | string;
  q?: string;
  set?: number | string;
  page?: number;
  page_size?: number;
}

// ---------------------------------------------------------------------------------------------- responses

export interface Card {
  graded?: boolean | null;
  grader?: string | null;
  grade?: string | null;
  grade_label?: string | null;
  card_number?: string | null;
  year?: number | null;
  language?: string | null;
  first_edition?: boolean | null;
  flags?: string[];
  condition?: string | null;
  psa_spec_id?: number;
  rarity?: string | null;
  set_code?: string | null;
  is_rookie?: boolean;
  is_autographed?: boolean;
  is_memorabilia?: boolean;
  serial_number?: number | null;
  serial_limit?: number | null;
  [key: string]: unknown;
}

export interface Authenticity {
  basis?: "marketplace_verified" | "graded" | "third_party_coa" | "seller_declared";
  verified?: boolean;
  grader?: string | null;
  grade?: string | null;
  cert_number?: string | null;
  coa_note?: string;
  cert_note?: string;
}

export interface AiLabel {
  kind?: "item" | "lot" | "mystery" | "parts" | "accessory" | "box_only" | "replica" | "digital" | "other";
  junk?: boolean;
  confidence?: number;
  category?: string;
  model?: string;
}

export interface SoldItem {
  item_id: string;
  title: string;
  /** Sale time, UTC, YYYY-MM-DDTHH:MM:SSZ. */
  last_sold: string;
  /** Price actually paid, USD. Accepted Best Offers show the offer price. */
  price: number | null;
  units_sold?: number;
  total_sales?: number;
  format?: "FIXED_PRICE" | "AUCTION";
  bids?: number;
  us_sale?: boolean;
  native_price?: number | null;
  native_currency?: string | null;
  native_reason?: string;
  best_offer?: boolean | null;
  best_offer_confidence?: "confirmed" | "likely" | "unlikely" | "unknown";
  asking_price?: number | null;
  asking_gap_pct?: number | null;
  print_run?: number | null;
  condition?: string | null;
  shipping_cost?: number | null;
  free_shipping_pct?: number;
  url?: string;
  image?: string;
  card?: Card;
  source?: string;
  authenticity?: Authenticity;
  raw?: Record<string, unknown>;
  signals?: { days_on_market?: number; discount_pct?: number; listed_date?: string; seller?: Record<string, unknown> };
  market?: Record<string, unknown>;
  ai?: AiLabel;
  [key: string]: unknown;
}

export interface Stats {
  count?: number;
  used_for_stats?: number;
  median?: number;
  mean?: number;
  p25?: number;
  p75?: number;
  min?: number;
  max?: number;
  outliers_removed?: number;
  junk_removed?: number;
  newest_sale?: string;
  oldest_sale?: string;
  confidence?: Record<string, unknown>;
  price_trend?: Record<string, unknown> | null;
  by_condition?: Record<string, unknown> | null;
  [key: string]: unknown;
}

export interface SoldResponse {
  ok: boolean;
  query?: string;
  page?: number;
  ms?: number;
  count?: number;
  no_results?: boolean;
  next_page?: boolean;
  days?: number;
  size?: number;
  cached?: boolean;
  cached_age_s?: number;
  source?: string;
  filters?: Record<string, unknown>;
  count_before_filters?: number;
  stats?: Stats;
  items: SoldItem[];
  window?: { start?: string; end?: string };
  meta?: Record<string, unknown> | null;
  ignored_params?: string[];
  upstream_pages_read?: number;
  deepen?: { pages?: number[]; target_rows?: number; next_page?: number; [key: string]: unknown };
  [key: string]: unknown;
}

export interface ActiveItem {
  item_id: string;
  title: string;
  url?: string;
  price: number | null;
  price_max?: number | null;
  currency?: string;
  shipping?: number | null;
  shipping_text?: string | null;
  format?: "BIN" | "AUCTION";
  bids?: number | null;
  ends_at?: string | null;
  buy_it_now_available?: boolean;
  best_offer_enabled?: boolean;
  quantity_available?: number | null;
  condition?: string | null;
  seller?: string | null;
  seller_feedback?: number | null;
  seller_positive_pct?: number | null;
  location?: string | null;
  image?: string | null;
  source?: string;
  authenticity?: Authenticity;
  raw?: Record<string, unknown>;
  [key: string]: unknown;
}

export interface ActiveResponse {
  ok: boolean;
  query?: string;
  page?: number;
  ms?: number;
  sort?: string;
  count?: number;
  next_page?: boolean;
  source?: string;
  total_active?: number;
  total_active_is_minimum?: boolean;
  filtered_total?: number;
  items: ActiveItem[];
  live_status?: Record<string, string>;
  sources_failed?: string[];
  per_page?: number;
  next_cursor?: string | null;
  marketplace_total?: number;
  [key: string]: unknown;
}

export interface UsageResponse {
  ok: boolean;
  plan?: string;
  monthly_used?: number;
  monthly_quota?: number;
  rpm_limit?: number;
  day_utc?: string;
  used?: number;
  daily_cap?: number | null;
  expires?: string | null;
  trial_hours?: number | null;
  trial_started?: string | null;
  [key: string]: unknown;
}

export interface SourcesResponse {
  ok: boolean;
  default?: string;
  sources: string[];
  all?: string;
  all_merges?: string[];
  live_listings?: string[];
  [key: string]: unknown;
}

export interface LookupResponse {
  ok: boolean;
  query?: string;
  count?: number;
  source?: "psa";
  results: Array<{
    spec_id: number;
    subject?: string;
    year?: string;
    set?: string;
    number?: string;
    variety?: string | null;
    category?: string;
    description?: string;
    url?: string;
  }>;
}

export interface PopulationResponse {
  ok: boolean;
  spec_id?: string;
  source?: "psa";
  gem_rate?: number;
  total_graded?: number;
  grades?: Record<string, number>;
  no_results?: boolean;
  psa_spec_url?: string;
  cards?: Array<Record<string, unknown>>;
  page?: number;
  pages?: number;
  [key: string]: unknown;
}

export interface CertResponse {
  ok: boolean;
  cert?: string;
  found?: boolean;
  source?: "psa";
  reason?: string;
  spec_id?: number;
  grade?: string;
  grading_company?: string | null;
  card?: Record<string, unknown>;
  population?: Record<string, unknown> | null;
  recent_sales?: Array<Record<string, unknown>>;
  [key: string]: unknown;
}

export interface RateLimitInfo {
  limit?: number;
  remaining?: number;
  quotaMonthly?: number;
  quotaUsed?: number;
}

// ---------------------------------------------------------------------------------------------- errors

export class CompsAPIError extends Error {
  readonly status?: number;
  readonly body: Record<string, unknown>;
  readonly retryAfter?: number;
  constructor(message: string, status?: number, body?: Record<string, unknown>, retryAfter?: number) {
    super(status ? `HTTP ${status}: ${message}` : message);
    this.name = new.target.name;
    this.status = status;
    this.body = body ?? {};
    this.retryAfter = retryAfter;
  }
}
/** 400: missing or invalid parameter, a page past the plan limit, or a search too broad. */
export class BadRequestError extends CompsAPIError {}
/** 401: missing or invalid API key. */
export class AuthenticationError extends CompsAPIError {}
/** 403: key expired, or the request was refused. */
export class PermissionDeniedError extends CompsAPIError {}
/** 404: unknown endpoint. */
export class NotFoundError extends CompsAPIError {}
/** 429: per minute rate. retryAfter holds the seconds to wait when the API sent it. */
export class RateLimitError extends CompsAPIError {}
/** 429 quota_reached: monthly quota used until the UTC month resets. */
export class QuotaExceededError extends RateLimitError {}
/** 5xx: temporary problem on the API side. */
export class ServerError extends CompsAPIError {}
/** No HTTP answer (network error or timeout). */
export class APIConnectionError extends CompsAPIError {}

function errorFor(status: number, body: Record<string, unknown>, retryAfter?: number): CompsAPIError {
  const msg = String(body.error ?? body.message ?? `HTTP ${status}`);
  if (status === 400) return new BadRequestError(msg, status, body);
  if (status === 401) return new AuthenticationError(msg, status, body);
  if (status === 403) return new PermissionDeniedError(msg, status, body);
  if (status === 404) return new NotFoundError(msg, status, body);
  if (status === 429) {
    return msg.toLowerCase().includes("quota")
      ? new QuotaExceededError(msg, status, body, retryAfter)
      : new RateLimitError(msg, status, body, retryAfter);
  }
  if (status >= 500) return new ServerError(msg, status, body, retryAfter);
  return new CompsAPIError(msg, status, body, retryAfter);
}

// ---------------------------------------------------------------------------------------------- encoding

const ONE_SWITCHES = new Set(["cards", "stats", "ai", "native_price", "best_offer"]);
const TRUE_FALSE = new Set(["graded", "first_edition"]);

function encode(name: string, value: unknown): string | undefined {
  if (value === undefined || value === null) return undefined;
  if (typeof value === "boolean") {
    if (TRUE_FALSE.has(name)) return value ? "true" : "false";
    if (name === "kids") return value ? "1" : "0";
    if (ONE_SWITCHES.has(name)) return value ? "1" : undefined;
    return value ? "1" : "0";
  }
  if (value instanceof Date) return value.toISOString().slice(0, 10);
  if (Array.isArray(value)) {
    const parts = value.filter((v) => v !== undefined && v !== null && String(v) !== "").map(String);
    return parts.length ? parts.join(",") : undefined;
  }
  return String(value);
}

/** Turn a params object into a query string the API understands. Exported for testing. */
export function toQuery(params: Record<string, unknown>): URLSearchParams {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    const enc = encode(k, v);
    if (enc !== undefined) qs.set(k, enc);
  }
  return qs;
}

// ---------------------------------------------------------------------------------------------- client

export interface ClientOptions {
  /** Defaults to process.env.COMPSAPI_API_KEY. Keep keys on your server, never in a browser bundle. */
  apiKey?: string;
  baseUrl?: string;
  /** Per request timeout. Default 90000 ms. */
  timeoutMs?: number;
  /** Retries on 429 (not quota), 5xx and network errors. Default 2. */
  maxRetries?: number;
  /** Custom fetch (tests, logging, older runtimes). Defaults to globalThis.fetch. */
  fetch?: typeof fetch;
  /** Prepended to the User-Agent header. */
  userAgent?: string;
}

export interface PageOptions {
  /** Stop after this many requests. Each page is one request against your quota. */
  maxPages?: number;
  /** Stop after this many items. */
  maxItems?: number;
  /** Skip rows already yielded (same source, item_id and last_sold). Default true. */
  dedupe?: boolean;
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

function envKey(): string | undefined {
  const env = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env;
  const v = env?.COMPSAPI_API_KEY ?? env?.COMPSAPI_KEY;
  return v ? v.trim() : undefined;
}

export class CompsAPI {
  readonly baseUrl: string;
  readonly timeoutMs: number;
  readonly maxRetries: number;
  lastRateLimit: RateLimitInfo = {};
  private readonly apiKey?: string;
  private readonly fetchImpl: typeof fetch;
  private readonly userAgent: string;

  constructor(options: ClientOptions = {}) {
    this.apiKey = options.apiKey ?? envKey();
    this.baseUrl = (options.baseUrl ?? DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.timeoutMs = options.timeoutMs ?? 90_000;
    this.maxRetries = Math.max(0, options.maxRetries ?? 2);
    const f = options.fetch ?? (globalThis.fetch as typeof fetch | undefined);
    if (!f) throw new Error("compsapi needs fetch (Node 18+), or pass options.fetch");
    this.fetchImpl = f;
    const ua = `compsapi-node/${VERSION} (+https://compsapi.com/docs)`;
    this.userAgent = options.userAgent ? `${options.userAgent} ${ua}` : ua;
  }

  /**
   * Low level GET. Returns the parsed JSON body or throws a CompsAPIError subclass.
   * Use it for any parameter or endpoint newer than this package: client.request("/v1/sold", { q, new_param: 1 }).
   */
  async request<T = Record<string, unknown>>(
    path: string,
    params: Record<string, unknown> = {},
    opts: { auth?: boolean } = {},
  ): Promise<T> {
    const auth = opts.auth ?? true;
    const headers: Record<string, string> = { Accept: "application/json", "User-Agent": this.userAgent };
    if (auth) {
      if (!this.apiKey) {
        throw new AuthenticationError("No API key. Pass new CompsAPI({ apiKey }) or set COMPSAPI_API_KEY. Free keys: https://compsapi.com");
      }
      headers["X-API-Key"] = this.apiKey;
    }
    const qs = toQuery(params).toString();
    const url = `${this.baseUrl}${path}${qs ? `?${qs}` : ""}`;

    for (let attempt = 0; ; attempt++) {
      let res: Response;
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), this.timeoutMs);
      try {
        res = await this.fetchImpl(url, { method: "GET", headers, signal: ctrl.signal });
      } catch (err) {
        clearTimeout(timer);
        if (attempt < this.maxRetries) {
          await sleep(Math.min(1000 * 2 ** (attempt + 1), 8000));
          continue;
        }
        const e = err as Error;
        throw new APIConnectionError(`${e?.name ?? "Error"}: ${e?.message ?? String(err)}`);
      }
      clearTimeout(timer);
      this.readRateHeaders(res.headers);

      const text = await res.text();
      let body: Record<string, unknown>;
      try {
        const parsed: unknown = text ? JSON.parse(text) : {};
        body = parsed && typeof parsed === "object" && !Array.isArray(parsed)
          ? (parsed as Record<string, unknown>)
          : { ok: true, data: parsed };
      } catch {
        body = { ok: false, error: text.slice(0, 300) || `HTTP ${res.status}` };
      }

      if (res.status < 400) {
        if (body.ok === false) throw new CompsAPIError(String(body.error ?? "request failed"), res.status, body);
        return body as T;
      }

      const ra = res.headers.get("Retry-After");
      const retryAfter = ra !== null && ra !== "" && !Number.isNaN(Number(ra)) ? Math.max(0, Number(ra)) : undefined;
      const err = errorFor(res.status, body, retryAfter);
      const retryable = [500, 502, 503, 504].includes(res.status) || (res.status === 429 && !(err instanceof QuotaExceededError));
      if (retryable && attempt < this.maxRetries) {
        const waitMs = retryAfter !== undefined ? retryAfter * 1000 : Math.min(1000 * 2 ** (attempt + 1), 8000);
        await sleep(Math.min(waitMs, 60_000));
        continue;
      }
      throw err;
    }
  }

  private readRateHeaders(h: Headers): void {
    const num = (name: string) => {
      const v = h.get(name);
      return v === null || v === "" || Number.isNaN(Number(v)) ? undefined : Number(v);
    };
    const info: RateLimitInfo = {};
    const pairs: Array<[keyof RateLimitInfo, string]> = [
      ["limit", "X-RateLimit-Limit"],
      ["remaining", "X-RateLimit-Remaining"],
      ["quotaMonthly", "X-Quota-Monthly"],
      ["quotaUsed", "X-Quota-Used"],
    ];
    for (const [key, header] of pairs) {
      const v = num(header);
      if (v !== undefined) info[key] = v;
    }
    this.lastRateLimit = info;
  }

  private static needQ(p: { q?: string; product_id?: unknown }): void {
    if (!p.q && !p.product_id) throw new TypeError("q is required (or product_id for source=stockx / goat)");
  }

  // ------------------------------------------------------------------ sold

  /** GET /v1/sold: sold listings for a search, newest sale first. */
  sold(params: SoldParams): Promise<SoldResponse> {
    CompsAPI.needQ(params);
    return this.request<SoldResponse>("/v1/sold", params as Record<string, unknown>);
  }

  /** GET /v1/comps: price stats over every matching sale plus the 10 newest. Junk is excluded by default. */
  comps(params: CompsParams): Promise<SoldResponse> {
    CompsAPI.needQ(params);
    return this.request<SoldResponse>("/v1/comps", params as Record<string, unknown>);
  }

  /** Yield one /v1/sold answer per page, walking pages in order until next_page is false. */
  async *iterSoldPages(params: SoldParams, options: PageOptions = {}): AsyncGenerator<SoldResponse> {
    let page = Math.max(1, Number(params.page ?? 1));
    let read = 0;
    for (;;) {
      const res = await this.sold({ ...params, page });
      yield res;
      read++;
      if (!res.next_page || (options.maxPages !== undefined && read >= options.maxPages)) return;
      const nxt = res.deepen?.next_page;
      page = typeof nxt === "number" && nxt > page ? nxt : page + Math.max(1, Number(res.upstream_pages_read ?? 1));
    }
  }

  /** Yield every sold item across pages, newest first. */
  async *iterSold(params: SoldParams, options: PageOptions = {}): AsyncGenerator<SoldItem> {
    const seen = new Set<string>();
    const dedupe = options.dedupe ?? true;
    let n = 0;
    for await (const res of this.iterSoldPages(params, options)) {
      for (const item of res.items ?? []) {
        if (dedupe) {
          const key = `${item.source ?? ""}|${item.item_id}|${item.last_sold}`;
          if (seen.has(key)) continue;
          seen.add(key);
        }
        yield item;
        n++;
        if (options.maxItems !== undefined && n >= options.maxItems) return;
      }
    }
  }

  /** Every sold item across pages as an array. Set maxPages to bound the requests. */
  async soldAll(params: SoldParams, options: PageOptions = {}): Promise<SoldItem[]> {
    const out: SoldItem[] = [];
    for await (const item of this.iterSold(params, options)) out.push(item);
    return out;
  }

  // ------------------------------------------------------------------ live listings

  /** GET /v1/active: listings for sale right now on eBay US or a marketplace. */
  active(params: ActiveParams): Promise<ActiveResponse> {
    CompsAPI.needQ(params);
    return this.request<ActiveResponse>("/v1/active", params as Record<string, unknown>);
  }

  /** Yield live listings across pages, following next_cursor where a marketplace gives one. */
  async *iterActive(params: ActiveParams, options: Omit<PageOptions, "dedupe"> = {}): AsyncGenerator<ActiveItem> {
    const { cursor: startCursor, page: startPage, ...rest } = params;
    let page = Number(startPage ?? 1);
    let cursor = startCursor;
    let read = 0;
    let n = 0;
    for (;;) {
      const res = await this.active(cursor ? { ...rest, cursor } : { ...rest, page });
      read++;
      for (const item of res.items ?? []) {
        yield item;
        n++;
        if (options.maxItems !== undefined && n >= options.maxItems) return;
      }
      if (options.maxPages !== undefined && read >= options.maxPages) return;
      if (res.next_cursor) cursor = res.next_cursor;
      else if (res.next_page) {
        cursor = undefined;
        page++;
      } else return;
    }
  }

  // ------------------------------------------------------------------ account, service, PSA

  /** GET /v1/usage: today's usage and caps. Does not count against your quota. */
  usage(): Promise<UsageResponse> {
    return this.request<UsageResponse>("/v1/usage");
  }

  /** GET /v1/health: service status. No key needed. */
  health(): Promise<{ ok: boolean; [key: string]: unknown }> {
    return this.request("/v1/health", {}, { auth: false });
  }

  /** GET /v1/sources: valid source values. */
  sources(): Promise<SourcesResponse> {
    return this.request<SourcesResponse>("/v1/sources", {}, { auth: false });
  }

  /** GET /v1/lookup: card keyword to PSA spec ids, best match first. */
  lookup(params: { q: string; limit?: number }): Promise<LookupResponse> {
    return this.request<LookupResponse>("/v1/lookup", params as Record<string, unknown>);
  }

  /** GET /v1/population: PSA census for a spec id, a keyword's top match, or a whole set. */
  population(params: PopulationParams): Promise<PopulationResponse> {
    if (params.spec === undefined && !params.q && params.set === undefined) {
      throw new TypeError("pass one of spec, q or set");
    }
    return this.request<PopulationResponse>("/v1/population", params as Record<string, unknown>);
  }

  /** GET /v1/cert: a PSA cert number to the card, grade, population and recent sales. */
  cert(params: { cert: string | number; recent?: number }): Promise<CertResponse> {
    return this.request<CertResponse>("/v1/cert", params as Record<string, unknown>);
  }
}

export default CompsAPI;
