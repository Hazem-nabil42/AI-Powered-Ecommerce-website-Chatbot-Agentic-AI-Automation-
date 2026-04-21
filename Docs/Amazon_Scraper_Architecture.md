# Amazon.sa Scraper — Architecture & Technical Reference

> **Golden Reference Document** — For any AI agent or developer working on this Amazon.sa scraping system.
> Last updated: 2026-03-22

---

## Table of Contents

1. [Introduction & Overview](#1-introduction--overview)
2. [High-Level Architecture & Tech Stack](#2-high-level-architecture--tech-stack)
3. [System Lifecycle Flowchart](#3-system-lifecycle-flowchart)
4. [Anti-Bot Bypass Techniques](#4-anti-bot-bypass-techniques)
5. [Timing & Behavioral Simulation](#5-timing--behavioral-simulation)
6. [Data Extraction & Arabic Localization](#6-data-extraction--arabic-localization)
7. [Data Dictionary & Persistence](#7-data-dictionary--persistence)
8. [Configuration Reference](#8-configuration-reference)
9. [Deployment & Operations](#9-deployment--operations)

---

## 1. Introduction & Overview

This system is a **24/7, proxy-less** Amazon.sa product scraper that continuously harvests product data from 12 Saudi Arabian marketplace categories. It operates on a single IP address without any proxy infrastructure — relying entirely on **mathematical behavioral simulation** and **browser-grade TLS fingerprint impersonation** to appear indistinguishable from a genuine Chrome browser.

### Design Principles

| Principle | Implementation |
|-----------|---------------|
| **Stealth-by-design** | TLS fingerprint impersonation (JA3/JA4) via `curl_cffi` — no detectable automation signatures |
| **Mathematically organic timing** | Gaussian-distributed delays at three granularity levels (page / category / cycle) |
| **Crash resilience** | Append-and-flush JSONLines writer; subprocess isolation per crawl cycle |
| **Zero-proxy** | Single-IP operation — behavioral simulation makes proxy rotation unnecessary |
| **Async-native** | Non-blocking `asyncio.sleep()` coroutines; Twisted reactor remains responsive |

---

## 2. High-Level Architecture & Tech Stack

### 2.1 Technology Stack

| Technology | Version | Role |
|-----------|---------|------|
| **Python** | 3.11+ | Runtime |
| **Scrapy** | 2.14+ | Crawl orchestration, request scheduling, middleware pipeline |
| **curl_cffi** | 0.7+ | HTTP client with Chrome TLS fingerprint impersonation (JA3/JA4) |
| **scrapy-curl-cffi** | 0.2+ | Adapter layer: request/response conversion between Scrapy and curl_cffi |
| **numpy** | 1.26+ | Gaussian (Normal) distribution for statistically organic timing |
| **asyncio** | stdlib | Non-blocking delays via `await asyncio.sleep()` |
| **Twisted** | 25.5+ | Scrapy's underlying event loop (`AsyncioSelectorReactor`) |
| **lxml** | 5.0+ | Fast HTML/CSS selector parsing |

### 2.2 Why This Stack?

**Problem 1: Scrapy's native HTTP client has a detectable TLS fingerprint.**
Scrapy uses Twisted's `TLSMemoryBIOProtocol` which produces a non-browser TLS fingerprint. Amazon's WAF detects this and returns HTTP 503. `curl_cffi` wraps `curl-impersonate`, a fork of libcurl that reproduces Chrome's exact TLS handshake — including cipher suites, extensions order, ALPN protocols, and TLS record sizes.

**Problem 2: Twisted's reactor cannot be restarted.**
Scrapy uses Twisted's event loop, which raises `ReactorNotRestartable` if you try to run a second `CrawlerProcess` in the same Python process. The solution is `run.py` → subprocess `_crawl_once.py`: each crawl cycle runs in a fresh Python process with its own Twisted reactor.

**Problem 3: `scrapy-curl-cffi`'s download handler is incompatible with Scrapy 2.14.**
Scrapy 2.14 changed `BaseDownloadHandler.__init__` from `(settings, crawler)` to `(crawler)`. The `scrapy-curl-cffi` handler was written for the old API. Our custom `handler.py` extends `BaseDownloadHandler` directly with the new signature while reusing `scrapy-curl-cffi`'s adapter utilities.

### 2.3 Module Map

```
scripts/
├── run.py              Entry point — infinite cycle loop, subprocess isolation
├── _crawl_once.py      Single-crawl subprocess (fresh Twisted reactor per cycle)
├── spider.py           AmazonSaSpider — async start/parse, 503 backoff
├── handler.py          CurlCffiHandler — Scrapy 2.14 compatible download handler
├── extractors.py       CSS extraction + Arabic text sanitization
├── pipeline.py         JsonLinesPipeline — crash-safe JSONLines writer
├── items.py            ProductItem (21 Scrapy Fields)
├── config.py           Categories (12), paths, timing constants
├── settings.py         Scrapy settings — middlewares, headers, handler config
├── behavioral.py       Gaussian delay functions (numpy)
├── logger_setup.py     Root-logger config, daily-rotating file + console
├── _test_dry_run.py    Validation test — 2 categories, 2 pages each
├── requirements.txt    Python dependencies
├── README.md           Deployment guide
└── output/             JSONL output files (auto-created)
    └── {slug}/
        └── {slug}_YYYYMMDD.jsonl
```

---

## 3. System Lifecycle Flowchart

```mermaid
flowchart TD
    A["run.py<br/>Infinite cycle loop"] --> B["Subprocess spawn<br/>_crawl_once.py"]
    B --> C["setup_logging()"]
    C --> D["CrawlerProcess(settings)"]
    D --> E["AmazonSaSpider.start()"]

    E --> F{"For each category<br/>(12 total)"}
    F -->|"await asyncio.sleep<br/>(Gaussian ~60s)"| G["Generate Request<br/>page=1"]

    G --> H["CurlCffiMiddleware<br/>inject impersonate=chrome"]
    H --> I["CurlCffiHandler<br/>curl_cffi.AsyncSession"]
    I --> J["Amazon.sa WAF"]

    J -->|"200 OK"| K["parse_listing()"]
    J -->|"503 Throttled"| L["_handle_503()<br/>Exponential backoff"]

    K --> M["extractors.extract_products()<br/>CSS selectors + sanitize"]
    M --> N["Yield ProductItem"]
    N --> O["JsonLinesPipeline<br/>append + flush"]
    O --> P["output/{slug}/{slug}_YYYYMMDD.jsonl"]

    K --> Q{"has_next_page?<br/>page ≤ PAGES_PER_CATEGORY"}
    Q -->|"Yes"| R["await asyncio.sleep<br/>(Gaussian ~5s)"]
    R --> G2["Generate Request<br/>page=N+1"]
    G2 --> H
    Q -->|"No"| F

    L -->|"streak < 5"| S["await asyncio.sleep<br/>(backoff with jitter)"]
    S --> G3["Retry same page"]
    G3 --> H
    L -->|"streak ≥ 5"| T["Skip category"]
    T --> F

    F -->|"All categories done"| U["Spider closes"]
    U --> V["Subprocess exits"]
    V --> W["run.py: await asyncio.sleep<br/>(Gaussian ~45 min)"]
    W --> A

    style A fill:#1a1a2e,color:#fff
    style I fill:#16213e,color:#fff
    style J fill:#e94560,color:#fff
    style O fill:#0f3460,color:#fff
    style P fill:#533483,color:#fff
```

---

## 4. Anti-Bot Bypass Techniques

### 4.1 Zero-Proxy Strategy

Traditional scrapers rotate proxy IPs to avoid rate limiting. This system takes a fundamentally different approach: **a single IP that behaves exactly like a human browser**. The key insight is that Amazon's WAF primarily detects bots through:

1. **TLS fingerprint analysis** (JA3/JA4 hash mismatch)
2. **Behavioral anomalies** (machine-gun request patterns, identical timing intervals)
3. **Missing browser signals** (incorrect headers, no cookies, wrong Sec-Fetch metadata)

By solving all three at the protocol level, proxy rotation becomes unnecessary.

### 4.2 TLS Fingerprint Impersonation

`curl_cffi` wraps [curl-impersonate](https://github.com/lwthiker/curl-impersonate), a modified libcurl that reproduces the exact TLS handshake of real browsers:

| TLS Property | What curl_cffi Reproduces |
|-------------|--------------------------|
| **Cipher suites** | Exact Chrome order and selection |
| **TLS extensions** | Same extensions in same order (SNI, ALPN, etc.) |
| **ALPN protocols** | `h2, http/1.1` (Chrome's negotiation order) |
| **TLS record sizes** | Chrome's exact record fragmentation |
| **JA3 hash** | Matches Chrome's published JA3 fingerprint |
| **JA4 hash** | Matches Chrome's JA4 fingerprint (newer detection) |
| **HTTP/2 settings** | Chrome's SETTINGS frame values (header table size, window size, etc.) |

**Configuration:**

```python
# settings.py
CURL_CFFI_OPTIONS = {"impersonate": "chrome"}
```

The `CurlCffiMiddleware` injects this into every request's `meta["curl_cffi_options"]`. The `CurlCffiHandler` passes it to `curl_cffi.AsyncSession.request()`, which activates full Chrome impersonation.

**Custom Handler Bridge:**

```python
# handler.py — extends Scrapy 2.14's BaseDownloadHandler
class CurlCffiHandler(BaseDownloadHandler):
    def __init__(self, crawler):         # New Scrapy 2.14 signature
        super().__init__(crawler)

    async def download_request(self, request):
        kwargs = to_curl_cffi_request_kwargs(request)  # from scrapy-curl-cffi
        async with curl_cffi.AsyncSession(max_clients=1, verify=False) as session:
            response = await session.request(**kwargs)
        return to_scrapy_response(response, request)
```

### 4.3 Header Fidelity

Every request carries headers indistinguishable from a real Chrome browser on a Saudi network:

```python
DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,...",
    "Accept-Language": "ar-SA,ar;q=0.9,en;q=0.5",   # Saudi Arabic primary
    "Accept-Encoding": "gzip, deflate, br",
    "Cache-Control": "no-cache",
    "Sec-Fetch-Dest": "document",    # Top-level navigation
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",        # Direct URL entry
    "Sec-Fetch-User": "?1",          # User-initiated
    "Upgrade-Insecure-Requests": "1",
}
```

`COOKIES_ENABLED = True` maintains a persistent cookie jar across requests within each crawl cycle, building session reputation just like a real browser.

### 4.4 HTTP 503 Handling Strategy

When Amazon returns a 503 (throttling/anti-bot), the spider implements a multi-layered defense:

**Why 503 is removed from Scrapy's `RETRY_HTTP_CODES`:**
Scrapy's built-in `RetryMiddleware` retries immediately (no backoff). This makes throttling worse. Instead, 503 is handled by the spider's own `_handle_503()` with intelligent backoff.

**The spider declares `handle_httpstatus_list = [503]`** to ensure Scrapy's `HttpErrorMiddleware` passes 503 responses through to the callback instead of silently dropping them.

**Backoff Formula:**

```
raw_delay = min(BASE_DELAY × MULTIPLIER^(streak-1), MAX_DELAY)
jitter    = raw_delay × JITTER × uniform(-1, +1)
delay     = max(raw_delay + jitter, BASE_DELAY)
```

| Parameter | Value | Effect |
|-----------|-------|--------|
| `BACKOFF_BASE_DELAY` | 60 s | First 503 waits 60 seconds |
| `BACKOFF_MULTIPLIER` | 2.0 | Each consecutive 503 doubles the delay |
| `BACKOFF_MAX_DELAY` | 600 s | Cap at 10 minutes |
| `BACKOFF_JITTER` | 0.3 | ±30% randomization to avoid synchronized retries |
| `CONSECUTIVE_503_SKIP` | 5 | Skip the entire category after 5 consecutive 503s |

**Example progression:** 60s → 120s → 240s → 480s → SKIP (each ±30% jitter).

---

## 5. Timing & Behavioral Simulation

### 5.1 Gaussian Distribution Theory

Human browsing timing follows a **Normal (Gaussian) distribution** — most actions cluster around an average speed, with occasional long pauses (reading content) and rare fast clicks (familiar navigation). Machine-generated delays, by contrast, are typically uniform or fixed.

`numpy.random.normal(mean, sigma)` samples from:

$$f(x) = \frac{1}{\sigma\sqrt{2\pi}} e^{-\frac{(x-\mu)^2}{2\sigma^2}}$$

Where $\mu$ is the mean delay and $\sigma$ is the standard deviation. This produces a bell curve: ~68% of delays fall within $\mu \pm \sigma$, ~95% within $\mu \pm 2\sigma$.

Each delay is clamped to a minimum to prevent negative or dangerously short values:

```python
def gaussian_delay(mean: float, sigma: float, minimum: float) -> float:
    delay = float(np.random.normal(mean, sigma))
    return max(delay, minimum)
```

### 5.2 Three Timing Layers

| Layer | Function | Mean (μ) | Std Dev (σ) | Minimum | Purpose |
|-------|----------|----------|-------------|---------|---------|
| **Inter-page** | `get_page_delay()` | 5.0 s | 2.0 s | 2.5 s | Simulates reading a search results page |
| **Inter-category** | `get_category_delay()` | 60.0 s | 20.0 s | 25.0 s | Simulates navigating to a new section |
| **Inter-cycle** | `get_cycle_delay()` | 2700.0 s (45 min) | 600.0 s (10 min) | 1200.0 s (20 min) | Simulates a long break between browsing sessions |

**Statistical properties:**

- Inter-page: 68% of delays between 3.0–7.0 s; 95% between 1.0–9.0 s (clamped to 2.5 s minimum)
- Inter-category: 68% of delays between 40–80 s; 95% between 20–100 s (clamped to 25 s minimum)
- Inter-cycle: 68% of delays between 35–55 min; 95% between 25–65 min (clamped to 20 min minimum)

### 5.3 Non-Blocking Async Implementation

All delays use `await asyncio.sleep()` instead of `time.sleep()`:

```python
# spider.py — async coroutines keep the Twisted reactor responsive
async def start(self):
    for idx, cat in enumerate(CATEGORIES):
        if idx > 0:
            delay = get_category_delay()
            await asyncio.sleep(delay)    # Non-blocking!
        yield scrapy.Request(...)

async def parse_listing(self, response, cat, page):
    # ... extract products ...
    if has_next_page(response):
        delay = get_page_delay()
        await asyncio.sleep(delay)        # Non-blocking!
        yield scrapy.Request(...)
```

`time.sleep()` blocks the Twisted reactor, preventing Scrapy from processing callbacks, logging stats, or handling signals. `asyncio.sleep()` yields control back to the event loop during the wait.

---

## 6. Data Extraction & Arabic Localization

### 6.1 Amazon.sa DOM Challenges

Amazon.sa pages rendered with `language=en` URL parameter have several unique characteristics:

| Challenge | Description |
|-----------|-------------|
| **RTL marks** | Invisible Unicode characters (U+200F, U+200E, U+200B, etc.) embedded in text nodes, causing string comparison failures |
| **Eastern Arabic numerals** | Prices may use ٠١٢٣٤٥٦٧٨٩ instead of 0123456789 |
| **No `<a>` wrapper in `<h2>`** | Unlike Amazon.com, the title `<h2>` has no `<a>` child — the title is in `<h2><span>Title</span></h2>` and links are separate |
| **NFKD normalization needed** | Arabic/Unicode text may use composed forms that need decomposition for consistent matching |
| **Mixed language content** | Some fields appear in Arabic, others in English, within the same card |

### 6.2 Text Sanitization Pipeline

```python
# extractors.py
_RTL_MARKS = re.compile("[\u200f\u200e\u200b\u200c\u200d\u2069\u2068\u2067\u2066]")

def sanitize_text(raw: str | None) -> str | None:
    """Strip RTL/zero-width marks, NFKD-normalize, collapse whitespace."""
    if not raw:
        return None
    text = _RTL_MARKS.sub("", raw)                    # 1. Remove RTL marks
    text = unicodedata.normalize("NFKD", text)        # 2. NFKD normalization
    text = " ".join(text.split()).strip()              # 3. Collapse whitespace
    return text or None
```

| Unicode Point | Name | Why it's stripped |
|--------------|------|-------------------|
| U+200F | Right-to-Left Mark | Invisible direction control |
| U+200E | Left-to-Right Mark | Invisible direction control |
| U+200B | Zero Width Space | Invisible separator |
| U+200C | Zero Width Non-Joiner | Invisible joining control |
| U+200D | Zero Width Joiner | Invisible joining control |
| U+2066–U+2069 | Bidi Isolate/Pop | Invisible bidi formatting |

### 6.3 Arabic Numeral Translation

```python
_ARABIC_DIGIT_TABLE = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

def translate_arabic_numerals(text: str | None) -> str | None:
    if not text:
        return None
    return text.translate(_ARABIC_DIGIT_TABLE)
```

This is applied before price and review count parsing so `"٤٫٣"` becomes `"4.3"` and `"٢٬٥٧٨"` becomes `"2,578"`.

### 6.4 CSS Selector Reference

| Field | CSS Selector | Notes |
|-------|-------------|-------|
| **Card container** | `div[data-component-type=s-search-result]` | Each search result card |
| **ASIN** | `data-asin` attribute on card div | Always present |
| **Title** | `h2 ::text` (all descendant text) | No `<a>` wrapper — use `::text` on `<h2>` directly |
| **Product URL** | `a[href*="/dp/"]::attr(href)` | First link containing `/dp/` in the card |
| **Image** | `img.s-image::attr(src)` | Main product image |
| **Current price** | `.a-price .a-offscreen::text` | Visually hidden accessible price text |
| **List price** | `.a-price.a-text-price .a-offscreen::text` | Strikethrough/original price |
| **Rating** | `[data-cy="reviews-block"] .a-size-small.a-color-base::text` | e.g., "4.3" |
| **Review count** | `[data-cy="reviews-block"] a[class*="a-link-normal"]::attr(aria-label)` | Parsed from aria-label |
| **Bought past month** | `.a-size-base.a-color-secondary::text` (contains "شراء" or "bought") | Multiple text nodes scanned |
| **Badge label** | `.a-badge-label-inner::text` | e.g., "Best Seller" |
| **Badge text** | `.a-badge-text::text` | e.g., "#1" |
| **Stock status** | `.a-color-price::text` | e.g., "Only 1 left in stock" |
| **Coupon** | `[data-component-type="s-coupon-component"]::text` | Coupon text if present |
| **Sponsored** | `.puis-sponsored-label-text` (presence check) | Boolean flag |
| **Delivery info** | `[data-cy="delivery-recipe"] ::text` (all text joined) | Free delivery, date etc. |
| **Next page** | `.s-pagination-next` (absence of `.s-pagination-disabled` class) | Pagination control |

### 6.5 Price & Discount Computation

```python
def parse_price(text: str | None) -> str | None:
    text = translate_arabic_numerals(sanitize_text(text))
    match = re.search(r"[\d,]+(?:\.\d+)?", text)
    return match.group(0).replace(",", "") if match else None

def compute_discount(current: str | None, original: str | None) -> dict:
    if orig > cur > 0:
        amount = round(orig - cur, 2)
        pct = round((amount / orig) * 100, 1)
        return {"discount_amount": str(amount), "discount_percentage": str(pct)}
```

---

## 7. Data Dictionary & Persistence

### 7.1 Product Data Schema (21 Fields)

| # | Field | Type | Example | Source |
|---|-------|------|---------|--------|
| 1 | `asin` | string | `"B0DZHP3Q8M"` | Card `data-asin` attribute |
| 2 | `title` | string\|null | `"Samsung Galaxy A56 5G..."` | `h2 ::text` |
| 3 | `product_url` | string\|null | `"https://www.amazon.sa/-/en/.../dp/B0DZHP3Q8M/..."` | `a[href*="/dp/"]` |
| 4 | `image_url` | string\|null | `"https://m.media-amazon.com/images/I/..."` | `img.s-image` |
| 5 | `current_price` | string\|null | `"1298.00"` | `.a-price .a-offscreen` |
| 6 | `currency` | string | `"SAR"` | Hardcoded (Saudi Riyal) |
| 7 | `list_price` | string\|null | `"1699.00"` | `.a-price.a-text-price .a-offscreen` |
| 8 | `discount_amount` | string\|null | `"401.0"` | Computed: `list_price - current_price` |
| 9 | `discount_percentage` | string\|null | `"23.6"` | Computed: `(discount / list_price) × 100` |
| 10 | `rating` | string\|null | `"4.3"` | Reviews block text |
| 11 | `review_count` | string\|null | `"2578"` | Reviews block aria-label |
| 12 | `bought_past_month` | string\|null | `"500+ bought in past month"` | Secondary text scan |
| 13 | `badge_label` | string\|null | `"Best Seller"` | Badge label inner text |
| 14 | `badge_text` | string\|null | `"#1 Best Seller"` | Badge text |
| 15 | `stock_status` | string\|null | `"Only 1 left in stock - order soon."` | Price-colored text |
| 16 | `coupon_text` | string\|null | `"Save 10% with coupon"` | Coupon component |
| 17 | `is_sponsored` | boolean | `false` | Sponsored label presence |
| 18 | `delivery_info` | string\|null | `"FREE delivery Wed, 25 Mar..."` | Delivery recipe text |
| 19 | `category` | string | `"mobiles"` | Category slug from config |
| 20 | `page_number` | integer | `1` | Page number in search results |
| 21 | `scraped_at` | string (ISO 8601) | `"2026-03-22T06:44:42.736760+00:00"` | UTC timestamp |

### 7.2 JsonLinesPipeline Design

The `JsonLinesPipeline` writes one JSON object per line (JSONLines format), providing crash-safe persistence:

```
scripts/output/mobiles/mobiles_20260322.jsonl
scripts/output/beauty-care/beauty-care_20260322.jsonl
```

**Key design decisions:**

| Property | Implementation | Why |
|---------|---------------|-----|
| **Append mode** | `open(path, "a", encoding="utf-8")` | Safe for crashes — previously written data survives |
| **Immediate flush** | `fh.flush()` after every item | No buffered data lost on unexpected termination |
| **File segmentation** | Keyed by `{slug}_{YYYYMMDD}` | One file per category per day; easy to process, archive, or diff |
| **Auto-create directories** | `folder.mkdir(parents=True, exist_ok=True)` | No manual folder setup required |

### 7.3 Output Directory Structure

```
scripts/output/
├── mobiles/
│   ├── mobiles_20260322.jsonl
│   └── mobiles_20260323.jsonl
├── electronics/
│   └── electronics_20260322.jsonl
├── beauty-care/
│   └── beauty-care_20260322.jsonl
└── ... (12 category folders)
```

---

## 8. Configuration Reference

### `config.py` — Application Constants

| Constant | Value | Description |
|----------|-------|-------------|
| `OUTPUT_DIR` | `scripts/output` | JSONLines output root directory |
| `LOG_DIR` | `scripts/Logs` | Daily-rotating log file directory |
| `BASE_SEARCH_URL` | `https://www.amazon.sa/s` | Amazon.sa search endpoint |
| `LANGUAGE_PARAM` | `language=en` | Forces English DOM for consistent CSS selectors |
| `PAGES_PER_CATEGORY` | `10` | Maximum pagination depth per category |
| `IMPERSONATE_TARGET` | `"chrome"` | curl_cffi browser impersonation target |
| `BACKOFF_BASE_DELAY` | `60` | Seconds — initial 503 backoff |
| `BACKOFF_MULTIPLIER` | `2.0` | Exponential backoff factor |
| `BACKOFF_MAX_DELAY` | `600` | Seconds — maximum backoff cap |
| `BACKOFF_JITTER` | `0.3` | ±30% random jitter on backoff |
| `CONSECUTIVE_503_SKIP` | `5` | Skip category after N consecutive 503s |
| `CATEGORIES` | 12 entries | Category name (Arabic), slug, URL params |

### `settings.py` — Scrapy Settings

| Setting | Value | Description |
|---------|-------|-------------|
| `DOWNLOAD_HANDLERS` | `handler.CurlCffiHandler` | Custom handler for both http/https |
| `TWISTED_REACTOR` | `AsyncioSelectorReactor` | Required for curl_cffi async operations |
| `CURL_CFFI_OPTIONS` | `{"impersonate": "chrome"}` | Injected into every request's meta |
| `CONCURRENT_REQUESTS` | `1` | Single request at a time (stealth mode) |
| `DOWNLOAD_DELAY` | `0` | Handled by Gaussian delays in spider |
| `DOWNLOAD_TIMEOUT` | `30` | Seconds per request |
| `COOKIES_ENABLED` | `True` | Maintain session cookie jar |
| `RETRY_TIMES` | `4` | Retry count for non-503 HTTP errors |
| `RETRY_HTTP_CODES` | `[500, 502, 504, 408, 429]` | 503 excluded (spider handles it) |
| `LOG_ENABLED` | `False` | Prevents Scrapy adding its own StreamHandler |
| `ROBOTSTXT_OBEY` | `False` | Required — Amazon's robots.txt blocks all scrapers |
| `TELNETCONSOLE_ENABLED` | `False` | Disabled for security |

### Target Categories (12)

| # | Arabic Name | Slug | Department |
|---|------------|------|------------|
| 1 | جوالات | `mobiles` | Electronics (node 16966419031) |
| 2 | إلكترونيات | `electronics` | Electronics (all) |
| 3 | ملابس | `clothing` | Fashion (all) |
| 4 | جمال وعناية | `beauty-care` | Beauty |
| 5 | أحذية | `shoes` | Fashion (node 16667014031) |
| 6 | أجهزة منزلية | `home-appliances` | Appliances (node 16856130031) |
| 7 | ساعات | `watches` | Fashion (keyword: watches) |
| 8 | أدوات مطبخ | `kitchen` | Kitchen |
| 9 | إكسسوارات الجوالات | `mobile-accessories` | Electronics (node 16966568031) |
| 10 | مستلزمات أطفال | `baby-supplies` | Baby |
| 11 | مستلزمات سيارات | `car-supplies` | Automotive |
| 12 | منوعات | `miscellaneous` | Bazaar |

---

## 9. Deployment & Operations

### 9.1 Installation

```bash
# 1. Create virtual environment
python -m venv ENV_scraping
source ENV_scraping/bin/activate   # Linux/Mac
# or: ENV_scraping\Scripts\activate  # Windows

# 2. Install dependencies
cd scripts
pip install -r requirements.txt
```

**`requirements.txt` contents:**
```
scrapy>=2.12
scrapy-curl-cffi>=0.1
curl-cffi>=0.7
numpy>=1.26
lxml>=5.0
```

### 9.2 Running the Scraper

```bash
cd scripts
python run.py
```

The scraper will:
1. Start cycle 1 immediately
2. Crawl all 12 categories with Gaussian delays between each
3. Write products to `scripts/output/{slug}/{slug}_YYYYMMDD.jsonl`
4. Rest for ~45 minutes (Gaussian) between cycles
5. Repeat indefinitely until `SIGINT` (Ctrl+C) or `SIGTERM`

### 9.3 Validation Test

```bash
cd scripts
python _test_dry_run.py
```

Runs a limited crawl on **2 categories** (`mobiles`, `beauty-care`), max **2 pages each**. Validates:
- HTTP requests succeed (no infinite recursion, no handler errors)
- `.jsonl` files are created with valid JSON
- Products have `asin`, `title`, `category`, `scraped_at` fields
- Reports PASS/WARN/FAIL per category

### 9.4 Log Files

| File | Location | Content |
|------|----------|---------|
| `scraper.log` | `scripts/Logs/` | All log messages (DEBUG level, daily rotation, 30-day retention) |
| Console output | stdout | INFO-level messages (spider progress, stats) |

Log format: `2026-03-22 08:44:42 [INFO] scraper.spider — ✔ mobiles page 1 — 27 products extracted`

Scrapy's own internal loggers (`scrapy.core.engine`, `scrapy.middleware`, etc.) are also captured in the log file since handlers are attached to the Python root logger.

### 9.5 System Requirements

| Resource | Minimum | Notes |
|----------|---------|-------|
| **Python** | 3.11+ | Type hints, `asyncio` features |
| **RAM** | ~512 MB | No browser engine — lightweight HTTP-only |
| **Disk** | ~100 MB/month | JSONLines output, rotated logs |
| **Network** | Single IP | No proxy required |
| **OS** | Linux, macOS, Windows | Tested on Windows 11 and Ubuntu |
