# 3arodi.com Forensic Technical Analysis (Reverse Engineering Notes)

Date: 2026-03-16

Scope: This report is based on static analysis of publicly accessible resources from `https://3arodi.com/` (HTML, sitemap, JS/CSS bundles, and HTTP headers). It does **not** include credentialed access, privileged admin actions, or any attempt to bypass protections.

Important legal/ethical note:
- I can describe what the site exposes and how to build a similar comparison/deals platform.
- I will **not** provide instructions to bypass Amazon.sa anti-bot controls or to scrape Amazon in a way that violates their Terms of Service. Where the original site appears to ingest Amazon data, I provide compliant alternatives (e.g., Amazon Product Advertising API) and architectural guidance.

---

## Executive Summary

`3arodi.com` is a Saudi-focused deals + price-comparison web app that surfaces discounted products sourced from (at least) Amazon.sa and AliExpress, organized into category pages and individual product detail pages.

Key observed characteristics:
- Frontend is a **React SPA** (single-page app) built as a static bundle (Vite-style `assets/index-*.js`), using **Wouter** for routing, **Tailwind CSS** for styling, and **TanStack Query** for client data fetching/caching.
- The site publishes a large `sitemap.xml` containing `/category/:slug` and `/product/:id` routes, indicating content is intended to be indexable even though initial server HTML is largely generic.
- There is an admin/dashboard UX that can trigger product synchronization jobs like `syncAmazon`, `syncAliExpress`, and `syncAll` (frontend references). This strongly suggests **server-side ingestion + caching/database**, not pure real-time scraping from the browser.
- Monetization is consistent with affiliate marketing, but the JS bundle does not expose a direct Amazon/AliExpress affiliate URL template. Instead, product structured data references a separate domain `affiliate-price-comparison.manus.space` as the product URL, suggesting either an older deployment artifact or a redirector/landing domain.

Evidence highlights:
- SPA tech + router: `Docs/analysis/3arodi-index.js:452` (Wouter v3), `Docs/analysis/3arodi-index.js:17` (React prod build)
- Styling: `Docs/analysis/3arodi-index.css:1` (Tailwind CSS v4.1.14)
- Routes: `Docs/analysis/3arodi-sitemap.xml` (thousands of product URLs)
- Admin ingestion procedures: `Docs/analysis/3arodi-index.js:511` (`syncAmazon`, `syncAliExpress`, `syncAll`)

---

## 1) Structural & UI Analysis

### 1.1 Site Architecture (Pages)

From `sitemap.xml` (publicly indexable routes):
- Home: `/` (`Docs/analysis/3arodi-sitemap.xml:4`)
- Favorites: `/favorites` (`Docs/analysis/3arodi-sitemap.xml:11`)
- Profile: `/profile` (`Docs/analysis/3arodi-sitemap.xml:17`)
- Login: `/login` (`Docs/analysis/3arodi-sitemap.xml:23`)
- Categories: `/category/:slug` (e.g., `/category/electronics`, `/category/grocery`, `/category/ali-electronics`) (`Docs/analysis/3arodi-sitemap.xml:30` onward)
- Product details: `/product/:id` (numeric IDs, thousands listed) (`Docs/analysis/3arodi-sitemap.xml:193` onward)

From bundled navigation links (not necessarily in sitemap):
- Dashboard/admin: `/dashboard` (`Docs/analysis/3arodi-index.js:507`)
- Terms: `/terms` (`Docs/analysis/3arodi-index.js:507`)

Additional UX features (from bundle references):
- AI chat assistant (localStorage keys): `ai_chat_conversations`, `ai_chat_active_conversation` (`Docs/analysis/3arodi-index.js:527`)
- Telegram promo popup + tracking: `telegram_popup_dismissed` (sessionStorage) + click tracking mutation (`Docs/analysis/3arodi-index.js:546`)
- Telegram publishing workflow page/components exist in bundle (e.g., `client/src/pages/TelegramPublish.tsx` referenced in compiled output): `Docs/analysis/3arodi-index.js:557`

### 1.2 URL Structure

Confirmed patterns:
- Category: `https://3arodi.com/category/<slug>` (slug strings, including AliExpress-prefixed slugs) (`Docs/analysis/3arodi-sitemap.xml:30`, `:36`, `:60`)
- Product: `https://3arodi.com/product/<id>` (numeric IDs) (`Docs/analysis/3arodi-sitemap.xml:193`)

Query-string filters:
- The router subscribes to `location.search` (query string) changes, meaning filters via `?key=value` are technically supported, but **no concrete parameter names** (e.g., `minPrice`, `discountMin`) were found as literal strings in the analyzed JS bundle (`Docs/analysis/3arodi-index.js:452`).

### 1.3 Frontend Tech Stack Identification

Confirmed from downloaded bundles:
- React + ReactDOM (production bundles included): `Docs/analysis/3arodi-index.js:17`, `:27`
- Router: Wouter v3: `Docs/analysis/3arodi-index.js:452` (contains `Symbol.for("wouter_v3")`, history listeners)
- Data fetching/caching: TanStack Query (query core logic present): `Docs/analysis/3arodi-index.js:9`
- Styling: Tailwind CSS v4.1.14: `Docs/analysis/3arodi-index.css:1`
- UI primitives: Radix UI (shadcn-like wrappers under `client/src/components/ui/*`): `Docs/analysis/3arodi-index.js:496`
- Icons: lucide-react: `Docs/analysis/3arodi-index.js:50`
- Drag & drop: dnd-kit: `Docs/analysis/3arodi-index.js:525`

Deployment / edge:
- Served behind Cloudflare (`Server: cloudflare`), with aggressive no-store headers on HTML (`Cache-Control: no-cache, no-store, must-revalidate`): captured via `curl -I`.

---

## 2) Data Source & Scraping/Ingestion Logic (Core)

### 2.1 What We Can Prove vs What We Infer

Proven from frontend bundle:
- There are backend-triggered ingestion/sync operations labeled:
  - `products.syncAmazon`
  - `products.syncAliExpress`
  - `products.syncAll`
  These are invoked via `useMutation(...)` hooks, suggesting a server API/RPC layer behind the SPA.
  Evidence: `Docs/analysis/3arodi-index.js:511`.

Strong inference:
- Because ingestion is triggered via dedicated "sync" procedures and product pages are stable `/product/:id` resources in sitemap, the site likely uses a **cached database** of products and periodic refresh jobs (rather than scraping Amazon.sa on every end-user request).

### 2.2 How "Deals" Are Identified

What the UI consumes:
- Product objects include a precomputed `discountPercentage` field (`Docs/analysis/3arodi-index.js:516`).

Discount tiering (UI badge logic):
- `discountPercentage >= 50` => top/highlight tier
- `30 <= discountPercentage < 50` => mid tier
Evidence: `Docs/analysis/3arodi-index.js:516`.

What is *not* visible in the JS bundle:
- A concrete formula for computing `discountPercentage` from `priceCurrent` and `priceOriginal` is not present as a literal.

How this is typically computed (recommended, matches their fields):
```text
discountPercentage = round(((priceOriginal - priceCurrent) / priceOriginal) * 100)
savingsAmount = priceOriginal - priceCurrent
```

For Amazon specifically, if you are using compliant data sources (e.g., PA-API), you typically derive:
- `priceCurrent` from the current offer/price.
- `priceOriginal` from list price / "was" price when available.
- A deal is considered valid if `priceOriginal > priceCurrent` and both are recent.

### 2.3 Extracted Product Data Points (Confirmed)

The frontend references these product fields:
- Identity & content: `id`, `titleAr`, `descriptionAr`, `imageUrl` (`Docs/analysis/3arodi-index.js:516`)
- Commerce: `platform`, `discountPercentage` (`Docs/analysis/3arodi-index.js:516`)
- Price fields:
  - In Telegram publishing UI: `price` or fallback `priceCurrent` (stored in minor units; divided by 100) (`Docs/analysis/3arodi-index.js:557`)
- Optional alternate name: `name` (fallback to `titleAr`) (`Docs/analysis/3arodi-index.js:557`)
- Optional discount alias: `discount` (fallback to `discountPercentage`) (`Docs/analysis/3arodi-index.js:557`)

SEO/structured data indicates rating exists (exact field name not visible):
- JSON-LD emits `aggregateRating` when an internal rating value `T > 0`, emitting `ratingValue: T.toFixed(1)` (`Docs/analysis/3arodi-index.js:516`).

### 2.4 Pagination

No direct evidence of Amazon pagination logic appears in the frontend bundle.

What we can safely infer for the platform:
- Category pages almost certainly use a paginated backend query (cursor or offset) to render product grids.
- Ingestion jobs (Amazon/AliExpress sync) likely implement pagination at the source (e.g., iterating pages of search results / deal listings) and upsert products into the DB.

### 2.5 Real-Time Scraper vs Cached DB

High-confidence conclusion: **cached DB**.

Reasons:
- Existence of explicit sync procedures: `products.syncAmazon`, `products.syncAliExpress`, `products.syncAll` (`Docs/analysis/3arodi-index.js:511`).
- Stable numeric `/product/:id` detail pages at large scale in `sitemap.xml` (`Docs/analysis/3arodi-sitemap.xml:193` onward).
- Price values are normalized and stored in minor units (divide-by-100 usage), which is typical of persisted commerce data (`Docs/analysis/3arodi-index.js:557`).

---

## 3) Product Selection Logic

### 3.1 Why These Products Appear

Confirmed signals:
- Category maps exist with `categoryId` values, including separate ID spaces for Amazon vs AliExpress:
  - Amazon-like categories have small numeric IDs (e.g., electronics `categoryId: 1`)
  - AliExpress categories use larger IDs (e.g., `240001`, `240002`, ...)
Evidence: `Docs/analysis/3arodi-index.js:521`.

This implies a backend query pattern like:
- `GET deals for categoryId` + sorting (by discount, recency, popularity, etc.)

### 3.2 Deal/Value Algorithm

What’s visible:
- UI uses discount tiers based on `discountPercentage` thresholds (>= 50, 30-49) (`Docs/analysis/3arodi-index.js:516`).

What’s not visible:
- No explicit "value for money" score formula was located in the bundle.

If you want to replicate expected user perception, implement a composite score:
```text
score = w_discount * discountPercentage
      + w_savings  * log1p(savingsAmount)
      + w_rating   * ratingValue
      + w_recent   * recencyBoost
      - w_outlier  * priceAnomalyPenalty
```
Then sort descending by `score` for "Hot Deals" sections.

---

## 4) Business Logic & Monetization

### 4.1 Affiliate Integration

Direct Amazon/AliExpress affiliate URL templates (e.g., `tag=`) were **not** found as literals in the downloaded JS bundle.

However, product structured data embeds URLs pointing to:
- `https://affiliate-price-comparison.manus.space/product/<id>`
Evidence: `Docs/analysis/3arodi-index.js:516`.

Interpretation:
- This domain likely acts as a redirector/landing page that ultimately sends users to Amazon/AliExpress with affiliate parameters.
- Alternatively, it may be a leftover canonical URL from an earlier deployment.

### 4.2 Tracking

Telegram acquisition funnel:
- A Telegram popup opens `https://t.me/arodisa` by default and tracks clicks via a backend mutation:
  - `telegramTracking.trackClick` with payload `{ source: "popup", userAgent }`
Evidence: `Docs/analysis/3arodi-index.js:546`.

This indicates at least one analytics table/endpoint for tracking source attribution.

---

## Site Map (Textual)

```text
/
|-- /category/:slug
|     |-- /category/electronics
|     |-- /category/grocery
|     |-- /category/ali-electronics
|     `-- ... (many)
|
|-- /product/:id
|     |-- /product/1920006
|     `-- ... (thousands)
|
|-- /favorites
|-- /profile
|-- /login
|
|-- /terms
`-- /dashboard
```

Sources:
- Primary routes: `Docs/analysis/3arodi-sitemap.xml`
- Footer links for `/dashboard` and `/terms`: `Docs/analysis/3arodi-index.js:507`

---

## Data Dictionary (Fields)

This dictionary is split into:
- Confirmed fields (explicitly referenced in the frontend bundle)
- Recommended/expected fields (needed to fully replicate the product and deal logic)

### Confirmed Fields (Observed)

Product
- `id` (number): internal product identifier used in routes `/product/:id` and schema URLs. (`Docs/analysis/3arodi-index.js:516`)
- `platform` (string enum): at least `"amazon"` and `"aliexpress"` (used in UI labels + schema brand). (`Docs/analysis/3arodi-index.js:516`, `:557`)
- `titleAr` (string): Arabic title used for SEO and UI. (`Docs/analysis/3arodi-index.js:516`)
- `descriptionAr` (string|null): Arabic description; fallback to title for SEO. (`Docs/analysis/3arodi-index.js:516`)
- `imageUrl` (string): product main image. (`Docs/analysis/3arodi-index.js:516`, `:557`)
- `discountPercentage` (number): precomputed discount percent used for badges and messaging. (`Docs/analysis/3arodi-index.js:516`)
- `priceCurrent` (integer minor units): used as fallback price, displayed as `(value/100).toFixed(2)` SAR. (`Docs/analysis/3arodi-index.js:557`)
- `price` (integer minor units, alias): sometimes used instead of `priceCurrent` in Telegram publishing UI. (`Docs/analysis/3arodi-index.js:557`)
- `discount` (number, alias): sometimes used instead of `discountPercentage` in Telegram publishing UI. (`Docs/analysis/3arodi-index.js:557`)
- `name` (string, alias): sometimes used instead of `titleAr` in Telegram publishing UI. (`Docs/analysis/3arodi-index.js:557`)

Category mapping (frontend constants)
- `categoryId` (number): present in category option arrays for Amazon-like and AliExpress-like categories. (`Docs/analysis/3arodi-index.js:521`)
- `keywords` (string): used to describe category intent (e.g., "electronics", "grocery food"). (`Docs/analysis/3arodi-index.js:521`)

Tracking
- Telegram click tracking payload includes `source` and `userAgent`. (`Docs/analysis/3arodi-index.js:546`)

### Recommended Fields (To Match Expected Platform Behavior)

To replicate a deals comparison product properly, you will almost certainly want these additional fields (not confirmed in the bundle, but standard for this domain):

Product identity
- `sourceProductId` (string): Amazon ASIN or AliExpress item ID
- `sourceUrl` (string): canonical source URL

Pricing
- `priceOriginal` (integer minor units): previous/list price
- `currency` (string): likely `SAR`
- `savingsAmount` (integer minor units): `priceOriginal - priceCurrent`
- `discountPercentage` (number): store computed value for stable sorting
- `lastPriceCheckAt` (timestamp)

Merchandising
- `categoryId` (number)
- `categorySlug` (string)
- `brand` (string)
- `availability` (enum)

Reputation
- `ratingValue` (float)
- `ratingCount` (int)

Affiliate
- `affiliateUrl` (string): fully composed outbound URL
- `affiliateNetwork` (enum)
- `affiliateTag` (string) (if applicable)

Operational
- `ingestedAt` (timestamp)
- `updatedAt` (timestamp)
- `source` (enum)
- `ingestionRunId` (uuid)

---

## Scraping / Ingestion Strategy (Compliant Replication)

### 1) Preferred: Amazon Product Advertising API (PA-API)

If your goal is to replicate Amazon-facing features legally:
- Use Amazon PA-API to fetch product info, images, and offers.
- Use the API’s pricing fields to compute:
  - `priceCurrent`
  - `priceOriginal` (when provided)
  - `discountPercentage`
- Store results in a DB and serve to frontend via your own API.

### 2) Caching Model (Matches Observed Behavior)

Based on `syncAmazon/syncAliExpress/syncAll` procedures (`Docs/analysis/3arodi-index.js:511`), a close replica should:
- Run ingestion jobs (manual trigger in admin + scheduled jobs)
- Upsert products into DB
- Keep a price history table for trend tracking and discount validation

### 3) Update Cadence

To keep prices reasonably fresh while reducing load/risk:
- High-velocity categories (electronics, smartphones): refresh every 2-6 hours
- Medium categories (fashion, beauty, home): refresh daily
- Long tail / older products: refresh every 3-7 days

### 4) Deal Validation Rules

Recommended rules:
- Only publish a deal if:
  - `priceOriginal` exists and `priceOriginal > priceCurrent`
  - `discountPercentage >= 10` (or your chosen floor)
  - `lastPriceCheckAt` is recent (e.g., < 24h)
- Deduplicate by `(platform, sourceProductId)`
- Use median-of-history checks to avoid transient pricing glitches

### 5) Pagination Handling (Ingestion)

Ingestion jobs should iterate source pages/queries using the source’s supported pagination mechanism (API paging tokens, cursor, or explicit page numbers), then batch-upsert.

---

## Frontend/Backend Architecture for a 1:1 Replica

### Frontend (Match Current Implementation)

To replicate the existing UX most closely:
- React (SPA)
- Wouter v3 router
- TanStack Query for server state
- Tailwind CSS + Radix UI primitives (shadcn-style components)


### Backend (Recommended)

Given the presence of `useMutation` procedure proxies (`Docs/analysis/3arodi-index.js:511`, `:546`), the cleanest replica is:
- Node.js/TypeScript API
- tRPC (or a similar RPC layer) + TanStack Query client integration
- Postgres as the primary DB
- Redis for caching + job queues (BullMQ / pg-boss)
- Scheduler (cron) for periodic refresh

Alternate backend stack:
- Python (FastAPI) + Postgres + Celery/Redis, exposing REST endpoints and using TanStack Query on the frontend.

### Database Schema (Suggested)

Core tables (normalized, scalable):

`products`
- `id` (bigint, PK)
- `platform` (enum: amazon, aliexpress)
- `source_product_id` (text, unique with platform; ASIN for Amazon)
- `title_ar` (text)
- `description_ar` (text)
- `image_url` (text)
- `category_id` (int)
- `currency` (text, default SAR)
- `price_current` (int)  // minor units
- `price_original` (int) // minor units
- `discount_percentage` (int)
- `rating_value` (numeric)
- `rating_count` (int)
- `source_url` (text)
- `affiliate_url` (text)
- `is_active` (bool)
- `last_price_check_at` (timestamptz)
- `created_at`, `updated_at` (timestamptz)

`price_history`
- `id` (bigserial, PK)
- `product_id` (FK -> products.id)
- `price_current` (int)
- `price_original` (int)
- `discount_percentage` (int)
- `captured_at` (timestamptz)

`categories`
- `id` (int, PK)
- `platform` (enum)
- `slug` (text, unique with platform)
- `title_ar` (text)
- `keywords` (text)

`favorites`
- `user_id` (FK)
- `product_id` (FK)
- `created_at`

`telegram_click_events`
- `id`
- `source` (text) // e.g., popup
- `user_agent` (text)
- `created_at`
Evidence the tracking payload exists: `Docs/analysis/3arodi-index.js:546`.

`ingestion_runs`
- `id` (uuid)
- `platform` (enum)
- `started_at`, `finished_at`
- `status` (enum)
- `stats_json` (jsonb)
- `error` (text)

---

## Operational Notes / Risks / Challenges

### Amazon Anti-bot & Compliance

Key challenge: keeping prices fresh without being blocked.

Recommended approach:
- Prefer official APIs (PA-API) and/or authorized data providers.
- Implement caching and refresh cadences.
- Validate price changes using history to avoid one-off anomalies.

### SEO / Rendering

Observed: server HTML for `/product/:id` is generic and does not include product-specific meta tags (SPA hydration adds JSON-LD at runtime).

If you want better SEO than the current implementation:
- Use SSR/SSG (e.g., Next.js) for product pages.
- Pre-render OpenGraph/Twitter/meta tags per product.

### Admin/Auth Security

The JS bundle contains evidence of a client-side dashboard auth mechanism with:
- a storage key name `dashboard_auth`
- a separate hardcoded constant (value redacted)
Evidence: `Docs/analysis/3arodi-index.js:521`.

This design is insecure if used as the only gate. A robust clone should:
- move admin auth entirely server-side
- use real sessions/JWT + RBAC
- restrict ingestion endpoints by server authorization

---

## Conclusion

`3arodi.com` is best understood as a React SPA deals platform backed by a server that ingests/caches product data from Amazon and AliExpress, then serves it to the client via an RPC-like API consumed through TanStack Query. Deal presentation is driven by a precomputed `discountPercentage` field with tier thresholds (>=50%, 30-49%).

What you can replicate 1:1 with high confidence from observed evidence:
- Route structure (`/category/:slug`, `/product/:id`, `/favorites`, `/profile`, `/login`, `/terms`, `/dashboard`)
- Frontend stack (React + Wouter + Tailwind + Radix + TanStack Query)
- Core product fields and price minor-unit convention
- Presence of admin-triggered sync jobs (Amazon/AliExpress)
- Telegram acquisition + tracking

What remains unknown from static bundle analysis:
- Exact internal API transport paths and request/response shapes
- Exact outbound affiliate URL templates (Amazon tag, redirect behavior)
- Exact ingestion (scraping vs official API) implementation and pagination logic

If you want, I can extend this report by capturing the live network calls (request URLs, payloads, response JSON schemas) using a browser DevTools workflow and then update the Data Dictionary and API surface with exact endpoints.
