# dlild.com Requirements (Python + Django + Scrapy)

Version: 2.3  
Date: 2026-03-23

## 1. Project Summary

### 1.1 Platform Identity

1. Official platform name: `dlild.com`.
2. Platform purpose: category-wide product ingestion from Amazon.sa and Noon, then automated deal classification and affiliate publishing.

### 1.2 Strategic Goals

1. Build a reliable, automation-first catalog and deals engine.
2. Ingest all products in selected categories, not only deal pages.
3. Detect deal status from pricing data automatically.
4. Enforce static Arabic category taxonomy for consistency and SEO.
5. Support dynamic deal expiration with automatic discount deactivation.
6. Operate with zero proxies while prioritizing anti-ban resilience.
7. Keep scraper architecture modular and scalable.
8. AI Shopping Assistant powered by Gemini 1.5 Flash, grounded exclusively in database product data.
9. telegram bot to notify the telegram channel about new products and deals.

### 1.3 Out of Scope (MVP)

1. Multi-country rollout.

## 2. Scope

### 2.1 In Scope

1. Category-wide ingestion for Amazon.sa and Noon.
2. Product normalization and deduplication.
3. Deal classification and expiry management.
4. Affiliate link automation and click tracking.
5. Admin review queue and audit logging.

### 2.2 Out of Scope (Phase 1)

1. ~~Public AI chat assistant~~ — Implemented in Phase 8.
2. Advanced multi-language expansion beyond Arabic-first priority.

## 3. Functional Requirements

### 3.1 Public Product Experience

1. Product and category endpoints must expose consistent normalized catalog data.
2. Discount badges are shown only for active deals.

### 3.2 Admin Workflow

1. Admin can approve/reject/edit low-confidence items in review queue.
2. Every manual action must be logged in `admin_audit_logs`.

### 3.3 Scraping and Ingestion (using Scrapy + curl_cffi — see `Docs/Amazon_Scraper_Architecture.md`)

1. Scraping is **category-wide**, not deal-page-limited.
2. The scraper ingests all products discovered in source categories.
3. System extracts `price_current` and `price_original` (when available) for every product.
4. System computes `discount_percentage` automatically (get the nearest value not the exact fraction).
5. **No Proxy Policy:** no proxies, no proxy pools, no proxy rotation.
6. **Anti-Ban Priority:**
   - Gaussian-distributed delays between requests (mean 5s page, 60s category, 45min cycle) via numpy
   - TLS/JA3/JA4 fingerprint impersonation via curl_cffi (`impersonate="chrome"`)
   - Browser-grade request headers (Sec-Fetch-*, Accept-Language: ar-SA)
   - Exponential 503 backoff with jitter (skip category after 5 consecutive 503s)
   - HTTP-only (no browser engine) — lightweight enough for headless Ubuntu VPS
   - the scraper must be able to work in the ubuntu server (without gui) without any issues.
7. Scraper must be modular and plugin-based using abstract interfaces (`BaseCollector`, `BaseParser`) for easy addition of new stores.

### 3.4 Affiliate Automation

1. Product links must be transformed into affiliate-ready URLs.
2. Outbound clicks must be tracked for analytics.

### 3.5 Validation and Review

1. Invalid or low-confidence records must be routed to `review_queue`.
2. Review actions must be fully auditable.

### 3.6 Expiration Tasking

1. the prices and offers must be up-to-date .

### 3.7 Deal Logic

1. Product is considered a deal when `price_original > price_current`.
2. If no valid discount exists, product is saved as normal product with `discount_percentage = 0`.
3. `deal_expires_at` must be supported and may be nullable.
4. When `deal_expires_at <= now()`, product is **not deleted**.
5. On expiry, discount/deal status is automatically hidden or deactivated, and product returns to normal state.

## 4. Non-Functional Requirements

1. Reliability: idempotent tasks and append-only price history.
2. Observability: structured logs, ingestion metrics, parser drift tracking.
3. Security: server-side authorization and secured secrets.
4. Scalability: plugin-ready scraper architecture.
5. anti-ban must be very strong.

## 5. Data Requirements

### 5.1 Core Product Fields

1. `platform`
2. `source_product_id`
3. `source_url`
4. `category_id`
5. `price_current`
6. `price_original`
7. `discount_percentage`
8. `deal_expires_at` (nullable)
9. `affiliate_url`
10. `last_price_check_at`

### 5.2 Audit Requirements

1. Manual admin operations in review workflow must be logged in `admin_audit_logs`.

## 6. Technical and Domain Constraints

### 6.1 Backend Stack

1. Python 3.11+
2. Django + DRF
3. Celery + Celery Beat
4. Redis
5. PostgreSQL
6. Scrapy + curl_cffi (see `Docs/Amazon_Scraper_Architecture.md`)

### 6.2 Storage Rules

1. All prices are stored in minor units (halalas) as integers.
2. Price changes are recorded in append-only history.

### 6.3 Compliance Rules

1. Respect platform terms and legal constraints.
2. Operate with conservative crawl behavior.

### 6.4 Static Arabic Taxonomy (Strict)

Allowed categories are exactly:

1. جوالات
2. إلكترونيات
3. ملابس
4. جمال وعناية
5. أحذية
6. أجهزة منزلية
7. ساعات
8. أدوات مطبخ
9. إكسسوارات الجوالات
10. مستلزمات أطفال
11. مستلزمات سيارات
12. منوعات

Rules:

1. Source categories must map to exactly one category in this list.
2. Uncertain mapping goes to review queue.

## 7. API Requirements (High-Level)

1. Category and product retrieval APIs.
2. Search and filtering APIs.
3. Admin sync and review APIs.
4. Affiliate settings and tracking APIs.

## 8. Acceptance Criteria

1. Category-wide ingestion is operational.
2. Non-discounted products persist with `discount_percentage = 0`.
3. Dynamic expiry deactivates deal status without deleting products.
4. Static Arabic taxonomy is strictly enforced.
5. No proxy dependency exists.
6. Manual review actions are auditable.

## 9. Risks and Mitigation

1. Source layout changes -> parser fallback and drift alerts.
2. Blocking risk without proxies -> strict pacing and stealth hardening.
3. Mapping errors -> review queue + audit trail.

## 10. Success Metrics

1. Ingestion coverage per category.
2. Schema compliance rate.
3. Active vs expired deal transition correctness.
4. Review queue throughput and audit completeness.

## 11. Delivery Phases

### Phase 1

1. Scraper engine only (category-wide ingestion for Amazon.sa).
2. Zero-proxy anti-ban reliability hardening.

### Phase 8: AI Shopping Assistant

1. Lightweight AI chatbot using Gemini 1.5 Flash API (Free Tier).
2. Grounded exclusively in PostgreSQL product data — no general LLM knowledge.
3. Every user query triggers a Full-Text Search (FTS) on the `products` table.
4. Top 3–5 matching products are sent to Gemini as context with a strict system prompt.
5. Responses are in Arabic, recommending only from provided products.
6. No vector databases, no embedding models — native PostgreSQL FTS only.
7. API keys and model name stored in `.env` (constitution-compliant).
8. Read-only product access — chatbot cannot access user, admin, or scraper data.
9. Per-user rate limiting to stay within Gemini Free Tier quotas (15 RPM, 1M TPM).
