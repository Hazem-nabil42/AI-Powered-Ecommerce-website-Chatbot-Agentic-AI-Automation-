# Implementation Plan (dlild.com)

Version: 1.3
Date: 2026-03-24
Based on: All docs (`00–04`), Constitution v1.0.0

## 1. Summary

Build a data-driven affiliate deals platform that ingests products from Amazon.sa
and Noon (via platform-specific plugins with different extraction technologies),
detects deals from pricing signals, serves SEO-optimized pages
via Next.js, and notifies users of price drops.

**Delivery strategy:** Scraper-first. Prove the scraper works before building
the database, APIs, or frontend.

## 2. Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript (frontend)
**Primary Dependencies**: Django 5.x, DRF, Celery, Scrapy, curl_cffi, Patchright (Noon browser-based extraction), numpy, google-genai v1.68.0, httpx (OpenRouter), Next.js
**Storage**: PostgreSQL (14 tables), Redis (broker/cache)
**Testing**: pytest (backend), Jest/Playwright (frontend)
**Target Platform**: Ubuntu VPS (headless, no GUI)
**Project Type**: Web application (monolith backend + SSR frontend)
**Performance Goals**: API < 500ms, scraper safety over speed
**Constraints**: Zero proxies, 10–20s delay between requests, memory-stable
**Scale/Scope**: 12 categories, 3–5 pages per category, ~2000–5000 products

## 3. Constitution Check

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Cached Data Platform | ✅ PASS | All user data from DB, scraping is async |
| II. Separation of Concerns | ✅ PASS | 5 layers: Ingestion → Processing → Storage → Application → Presentation |
| III. Async-First | ✅ PASS | Celery for scraping, price updates, notifications |
| IV. Anti-Ban Safety | ✅ PASS | 10–20s delays, no proxies, TLS/JA3, kinematics |
| V. Data Integrity | ✅ PASS | UPSERT by (platform, source_product_id), integer halalas, append-only history |
| VI. Incremental Processing | ✅ PASS | Streaming/generators, persist immediately after parse |
| VII. Observability | ✅ PASS | scraper_logs, ingestion_runs, admin_audit_logs |

## 4. Project Structure

```text
project_root/
├── manage.py
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   └── prod.py
│   ├── urls.py
│   └── celery.py
├── apps/
│   ├── core/                    # shared utilities, base models
│   ├── products/                # Product, Category, PriceHistory models + APIs
│   ├── affiliate_engine/        # affiliate settings, click tracking, redirect
│   ├── users/                   # custom User, favorites, alerts
│   ├── automation/              # Celery tasks, deal lifecycle, notifications
│   └── scraper/
│       ├── interfaces/
│       │   ├── base_collector.py
│       │   └── base_parser.py
│       ├── plugins/
│       │   ├── amazon/
│       │   │   ├── collector.py
│       │   │   └── parser.py
│       │   └── noon/
│       │       ├── collector.py
│       │       └── parser.py
│       ├── orchestration/
│       │   ├── registry.py
│       │   ├── pipeline.py
│       │   ├── normalizer.py
│       │   ├── validator.py
│       │   ├── taxonomy_mapper.py
│       │   └── deduplicator.py
│       ├── stealth/
│       │   ├── pacing.py
│       │   ├── tls_fingerprint.py
│       │   ├── user_agent_policy.py
│       │   └── playwright_kinematics.py
│       ├── services/
│       │   └── deal_lifecycle_manager.py
│       └── tasks.py
├── frontend/                    # Next.js SSR app
│   ├── src/
│   │   ├── app/                 # App Router pages
│   │   ├── components/
│   │   ├── lib/                 # API client, utilities
│   │   └── styles/
│   └── next.config.js
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
└── Docs/
```

---

## 5. Phase Breakdown

### Phase 1: Core Scraper Engine (Amazon.sa MVP)

**Goal:** Prove we can scrape Amazon.sa categories reliably without proxies,
output normalized JSON matching the `ScrapedProductPayload` contract.

**Gate:** Scraper outputs valid JSON for at least 1 category before Phase 2.

#### Sprint 1.1: Django Project Setup & Scraper Skeleton

| Task | File(s) | Description |
|------|---------|-------------|
| T001 | `config/` | Initialize Django project with settings split (base/dev/prod) |
| T002 | `apps/scraper/` | Create scraper app with folder structure |
| T003 | `apps/scraper/interfaces/base_collector.py` | Abstract `BaseCollector` with `collect(category_seed)` method |
| T004 | `apps/scraper/interfaces/base_parser.py` | Abstract `BaseParser` with `parse(raw_page)` method |
| T005 | `requirements.txt` | Pin dependencies: Django, Scrapy, curl_cffi, numpy, etc. |

#### Sprint 1.2: Zero-Proxy Stealth Layer

> **⚠️ SUPERSEDED BY PHASE 6** — These tasks originally used Scrapling + Playwright.
> They have been replaced by the Scrapy + curl_cffi engine described in
> `Docs/Amazon_Scraper_Architecture.md`. The tasks below are kept for historical
> reference; see Phase 6 for the actual implementation.

| Task | File(s) | Description |
|------|---------|-------------|
| T006 | `apps/scraper/stealth/pacing.py` | ~~Delay manager: 10–20s random delay~~ → Replaced by Gaussian delays (`behavioral.py`) |
| T007 | `apps/scraper/stealth/tls_fingerprint.py` | ~~JA3/JA4 profile selection~~ → Replaced by curl_cffi Chrome impersonation (`handler.py`) |
| T008 | `apps/scraper/stealth/user_agent_policy.py` | ~~Curated UA rotation~~ → Replaced by scrapy-curl-cffi `UserAgentMiddleware` |
| T009 | `apps/scraper/stealth/playwright_kinematics.py` | ~~Mouse movement, scrolling~~ → Eliminated (HTTP-only, no browser engine) |
| T010 | Integration | ~~StealthContext hardening~~ → Replaced by `settings.py` header fidelity + `CurlCffiMiddleware` |

#### Sprint 1.3: Amazon Collector & Parser

| Task | File(s) | Description |
|------|---------|-------------|
| T011 | `apps/scraper/plugins/amazon/collector.py` | `AmazonCollector`: category-wide pagination (3–5 pages per category) |
| T012 | `apps/scraper/plugins/amazon/parser.py` | `AmazonParser`: extract product fields from DOM with adaptive fallback |
| T013 | `apps/scraper/orchestration/registry.py` | Plugin registry: resolve (platform) → (Collector, Parser) pair |

#### Sprint 1.4: Normalization & JSON Contract

| Task | File(s) | Description |
|------|---------|-------------|
| T014 | `apps/scraper/orchestration/normalizer.py` | `ProductNormalizer`: convert raw fields to canonical `ScrapedProductPayload` |
| T015 | `apps/scraper/orchestration/validator.py` | Schema validator: validate against Draft 2020-12 JSON Schema |
| T016 | `apps/scraper/orchestration/taxonomy_mapper.py` | Map source categories → 12 static Arabic categories |
| T017 | Management command | `scrape_to_json` command: run scraper → output `.json` file for verification |

**Checkpoint:** Run `python manage.py scrape_to_json --category electronics` and verify
valid JSON output matching the `ScrapedProductPayload` schema. Share with user for approval.

---

### Phase 2: Database, Persistence & Deal Lifecycle

**Goal:** Wire the proven scraper to PostgreSQL with atomic writes, append-only
price history, and deal lifecycle management.

**Gate:** Phase 1 scraper must be user-verified before starting.

#### Sprint 2.1: Database Models (14 tables)

| Task | File(s) | Description |
|------|---------|-------------|
| T018 | `apps/products/models/category.py` | `Category` model (12 static rows, unique name_ar, slug) |
| T019 | `apps/products/models/product.py` | `Product` model with all constraints and indexes |
| T020 | `apps/products/models/price_history.py` | `PriceHistory` (append-only, FK to product + ingestion_run) |
| T021 | `apps/products/models/product_image.py` | `ProductImage` gallery table |
| T022 | `apps/automation/models/ingestion_run.py` | `IngestionRun` + `IngestionRunItem` |
| T023 | `apps/automation/models/scraper_log.py` | `ScraperLog` with TLS/UA telemetry fields |
| T024 | `apps/automation/models/review_queue.py` | `ReviewQueue` with reason_code, payload_json |
| T025 | `apps/affiliate_engine/models/` | `AffiliatePlatformSettings` + `AffiliateClickEvent` |
| T026 | `apps/users/models/user.py` | Custom `User` model (email auth, no username) |
| T027 | `apps/users/models/favorite.py` | `Favorite` (user ↔ product M:N) |
| T028 | `apps/users/models/alert.py` | `UserProductAlert` (target_price in halalas) |
| T029 | `apps/automation/models/audit_log.py` | `AdminAuditLog` (immutable) |
| T030 | Data migration | Seed 12 static Arabic categories |
| T031 | Constraints migration | Add check constraints, partial indexes per DB schema doc |

#### Sprint 2.2: Celery Orchestration & Atomic Writes

| Task | File(s) | Description |
|------|---------|-------------|
| T032 | `config/celery.py` | Setup Celery with Redis broker |
| T033 | `apps/scraper/orchestration/pipeline.py` | Full 7-stage pipeline: Collect → Stealth → Parse → Normalize → Map → Validate → Publish |
| T034 | `apps/scraper/orchestration/deduplicator.py` | UPSERT logic by (platform, source_product_id) |
| T035 | `apps/automation/tasks.py` | `run_scheduled_sync`, `ingest_amazon_category` Celery tasks |
| T036 | Ingestion service | Atomic writes: upsert product + append price_history in `transaction.atomic()` |

#### Sprint 2.3: Deal Lifecycle Manager

| Task | File(s) | Description |
|------|---------|-------------|
| T037 | `apps/scraper/services/deal_lifecycle_manager.py` | `DealLifecycleManager`: classify deal state, compute integer discount |
| T038 | `apps/automation/tasks.py` | `deactivate_expired_deals` periodic task (Celery Beat, every 15–30 min) |

**Checkpoint:** Run full scrape → DB pipeline for 1 category. Verify products in DB
with correct deal status, price history rows, and scraper telemetry logs.

---

### Phase 3: Notification System

**Goal:** Build user notification infrastructure.

#### Sprint 3.1: Notification System

| Task | File(s) | Description |
|------|---------|-------------|
| T042 | `apps/automation/services/alert_checker.py` | Check `user_product_alerts`: if `current_price < target_price`, trigger email |
| T043 | `apps/automation/services/email_notifier.py` | Email notification sender (price drop alerts) |
| T044 | `apps/automation/services/telegram_publisher.py` | Telegram channel-only: post new deals (no user-specific messages) |
| T045 | `apps/automation/tasks.py` | Celery tasks: `check_price_alerts` (hourly), `post_telegram_deals` |

---

### Phase 4: APIs & Admin Panel

**Goal:** Expose data to frontend and give admins operational control.

#### Sprint 4.1: Public APIs (Django REST Framework)

| Task | File(s) | Description |
|------|---------|-------------|
| T046 | `apps/products/api/views.py` | `GET /api/products/`, `GET /api/products/{id}/` |
| T047 | `apps/products/api/views.py` | `GET /api/categories/`, `GET /api/categories/{slug}/` |
| T048 | `apps/products/api/views.py` | `GET /api/search/` with query, category filter, pagination |
| T049 | `apps/products/api/serializers.py` | Product and Category serializers (hide expired deal badges) |

#### Sprint 4.2: Affiliate & User APIs

| Task | File(s) | Description |
|------|---------|-------------|
| T050 | `apps/affiliate_engine/views.py` | `GET /go/{product_id}/` — log click → add affiliate tag → redirect |
| T051 | `apps/users/api/views.py` | `POST /api/auth/register/`, `POST /api/auth/login/` (email-based) |
| T052 | `apps/users/api/views.py` | `GET/POST /api/favorites/`, `GET/POST/DELETE /api/alerts/` |

#### Sprint 4.3: Admin Dashboard

| Task | File(s) | Description |
|------|---------|-------------|
| T053 | `apps/automation/admin.py` | Django Admin for ReviewQueue: approve/reject workflow |
| T054 | `apps/automation/admin.py` | IngestionRun monitoring dashboard |
| T055 | Admin audit | All admin actions logged to `AdminAuditLog` |

**Checkpoint:** All APIs return correct data. Affiliate redirect works with tracking.
Admin can approve/reject review queue items.

---

### Phase 5: Frontend (Next.js SSR)

**Goal:** SEO-optimized public-facing interface consuming backend APIs.

#### Sprint 5.1: Project Setup & Layout

| Task | File(s) | Description |
|------|---------|-------------|
| T056 | `frontend/` | Initialize Next.js with App Router, TypeScript, SSR |
| T057 | `frontend/src/components/layout/` | Shell layout: header, footer, category navigation |
| T058 | `frontend/src/lib/api.ts` | API client for Django backend |

#### Sprint 5.2: Core Pages

| Task | File(s) | Description |
|------|---------|-------------|
| T059 | `frontend/src/app/category/[slug]/page.tsx` | Category page: product grid, filters, pagination (SSR) |
| T060 | `frontend/src/app/product/[id]/page.tsx` | Product page: price, discount badge, price history chart, affiliate button |
| T061 | `frontend/src/app/page.tsx` | Home page: featured deals, category showcase |

#### Sprint 5.3: SEO & Sitemap

| Task | File(s) | Description |
|------|---------|-------------|
| T062 | Metadata | Dynamic `<title>`, `<meta description>` per page |
| T063 | `frontend/src/app/sitemap.ts` | Dynamic sitemap: all categories + all products |
| T064 | URL structure | Clean URLs: `/category/<slug>`, `/product/<id>` |

#### Sprint 5.4: Auth & User Features

| Task | File(s) | Description |
|------|---------|-------------|
| T065 | `frontend/src/app/auth/` | Login/register pages (email-based) |
| T066 | `frontend/src/app/dashboard/` | User dashboard: favorites, price alerts |
| T067 | UI components | "Notify me" button (set target price), "Go to Amazon" button |

**Checkpoint:** Full user journey: browse categories → view product → set alert →
redirect to Amazon. All pages SSR-rendered and indexable.

---

### Phase 6: Scraper Engine Overhaul (Scrapy + curl_cffi)

**Goal:** Replace the original Scrapling + Playwright stealth layer with the proven
Scrapy + curl_cffi engine (documented in `Docs/Amazon_Scraper_Architecture.md`),
ported from standalone `scripts/` into the Django `apps/scraper/` directory.

> **📌 CRITICAL CONSTRAINT:** The existing Database Schema (`02 Database_Schema.md`,
> 14 tables) and the JSON output contract (`02 Scraper_JSON_Schema.md`, Draft 2020-12)
> **MUST NOT be altered**. The new Scrapy pipeline must format its output to perfectly
> match these existing schemas.

**Gate:** Standalone scraper in `scripts/` must be user-verified (already done) before porting.

#### Sprint 6.1: Port Standalone Scripts into Django App

| Task | File(s) | Description |
|------|---------|-------------|
| T068 | `apps/scraper/engine/spider.py` | Port `AmazonSaSpider` into Django app structure |
| T069 | `apps/scraper/engine/handler.py` | Port `CurlCffiHandler` (Scrapy 2.14 compatible) |
| T070 | `apps/scraper/engine/extractors.py` | Port CSS extractors + Arabic sanitization |
| T071 | `apps/scraper/engine/behavioral.py` | Port Gaussian delay functions (numpy) |
| T072 | `apps/scraper/engine/settings.py` | Port Scrapy settings (middlewares, headers, handler config) |
| T073 | `apps/scraper/engine/items.py` | Port `ProductItem` (21 fields) |
| T074 | `apps/scraper/engine/_crawl_once.py` | Port subprocess runner (fresh Twisted reactor per cycle) |

#### Sprint 6.2: Adapt Pipeline to Django ORM Persistence

| Task | File(s) | Description |
|------|---------|-------------|
| T075 | `apps/scraper/engine/pipeline.py` | Replace `JsonLinesPipeline` with `DjangoORMPipeline`: atomic upsert to `products` + append `price_history`, matching `02 Database_Schema.md` |
| T076 | `apps/scraper/engine/pipeline.py` | Map 21 `ProductItem` fields → DB schema columns (prices in halalas, category FK resolution) |
| T077 | `apps/scraper/engine/pipeline.py` | Route low-confidence / validation failures to `review_queue` |

#### Sprint 6.3: Wire Celery Tasks to Scrapy Subprocess Runner

| Task | File(s) | Description |
|------|---------|-------------|
| T078 | `apps/scraper/tasks.py` | `run_scrapy_cycle` Celery task: spawn `_crawl_once.py` as subprocess |
| T079 | `apps/scraper/tasks.py` | Wire `run_scheduled_sync` to use new Scrapy engine instead of old Scrapling collector |
| T080 | `config/celery.py` | Ensure Celery Beat schedule triggers `run_scrapy_cycle` per the existing schedule |

#### Sprint 6.4: Integration Testing & Validation

| Task | File(s) | Description |
|------|---------|-------------|
| T081 | `tests/integration/` | End-to-end test: Scrapy crawl → Django DB → verify products match DB schema |
| T082 | `tests/integration/` | Validate JSON output against `02 Scraper_JSON_Schema.md` (Draft 2020-12) |
| T083 | `tests/integration/` | Verify `price_history` append-only behavior and deal lifecycle classification |

**Key techniques from `Amazon_Scraper_Architecture.md` that MUST be preserved:**

| Technique | Implementation |
|-----------|---------------|
| TLS impersonation | `CurlCffiHandler` with `impersonate="chrome"` |
| Gaussian timing | `behavioral.py` — 3 layers (page/category/cycle) |
| 503 backoff | `_handle_503()` — exponential with jitter, skip after 5 consecutive |
| Subprocess isolation | `_crawl_once.py` — avoids `ReactorNotRestartable` |
| Arabic sanitization | RTL mark stripping, NFKD normalization, Arabic numeral translation |
| Crash-safe writes | Append-and-flush pattern (adapted to `transaction.atomic()` for DB) |

**Checkpoint:** Run full Scrapy crawl cycle → products persisted in PostgreSQL with
correct deal state, price history rows, and scraper telemetry. Validate output
matches both DB schema and JSON contract.

---

### Phase 7: Multi-Store Expansion (Noon Integration)

**Goal:** Integrate the proven Noon scraper into the Django plugin architecture,
implementing `NoonCollector` and `NoonParser` within `apps/scraper/plugins/noon/`,
and configure Celery workers with Xvfb for browser-based extraction.

> **Reference:** Noon extraction pipeline, anti-bot analysis, and data dictionary
> documented in `Docs/Noon_Scraper_Architecture.md`.

**Gate:** Phase 6 Scrapy engine must be operational. Phase 2 DB models must exist.

#### Sprint 7.0: Standalone Prototype (✅ COMPLETED)

A standalone scraper prototype was built and validated in `scripts/noon_stand_alone_scraper/`.
This is **NOT** the production implementation — it serves as the verified codebase to port.

| Result | Value |
|--------|-------|
| Products extracted | 383 (344 unique SKUs) |
| Brands discovered | 82 |
| Block rate | 0% |
| Categories tested | 2 subcategories × 3 pages |
| Extraction method | RSC flight data, bracket-counting |
| Anti-bot defeated | Akamai Bot Manager (3 layers) |

Reference: `Docs/Noon_Scraper_Architecture.md`

#### Sprint 7.1: Port Noon Plugin into Django App

| Task | File(s) | Description |
|------|---------|-------------|
| T084 | `apps/scraper/plugins/noon/collector.py` | `NoonCollector` implementing `BaseCollector` — Patchright browser launch, subcategory discovery, listing page pagination |
| T085 | `apps/scraper/plugins/noon/parser.py` | `NoonParser` implementing `BaseParser` — RSC flight data extraction (bracket-counting on `self.__next_f.push()` scripts), product normalization to canonical `ScrapedProductPayload` |
| T086 | `apps/scraper/plugins/noon/browser.py` | Patchright launch config: headful mode (required by Akamai), anti-detect args (`--disable-blink-features=AutomationControlled`), viewport 1920×1080, locale `ar-SA`, timezone `Asia/Riyadh` |
| T087 | `apps/scraper/plugins/noon/stealth.py` | Gaussian delays (inter-page μ=8s, inter-category μ=90s), MicroBreakTracker (pause every 40–60 pages), context recycling every ~200 pages |
| T088 | `apps/scraper/orchestration/registry.py` | Register `NoonCollector`/`NoonParser` pair in plugin registry |

#### Sprint 7.2: Celery Integration & Browser Worker

| Task | File(s) | Description |
|------|---------|-------------|
| T089 | `apps/scraper/tasks.py` | `ingest_noon_category` Celery task — spawns Patchright browser context, runs collector/parser pipeline |
| T090 | `config/celery.py` | Add `ingest_noon` queue routing, Celery Beat schedule for Noon categories (every 2–4 hours) |
| T091 | Deployment config | Configure `worker-browser` systemd service: `xvfb-run --auto-servernum celery -A config worker -Q ingest_noon --concurrency=1` |
| T092 | `apps/scraper/plugins/noon/collector.py` | Field mapping: Noon SKU → `source_product_id`, prices → halalas, relative URL → full `source_url`, source category → `mapped_static_category` |

#### Sprint 7.3: Integration Testing

| Task | File(s) | Description |
|------|---------|-------------|
| T093 | `tests/integration/` | End-to-end: Noon Celery task → Patchright → parse → normalize → DB upsert → verify products match `02 Database_Schema.md` |
| T094 | `tests/integration/` | Validate Noon output against `02 Scraper_JSON_Schema.md` (Draft 2020-12) |
| T095 | `tests/integration/` | Verify parallel Amazon + Noon ingestion: both workers running simultaneously without queue interference or resource contention |

**Key field mappings (Noon Standalone → Canonical Schema):**

| Noon Field | Canonical Field | Transformation |
|------------|----------------|----------------|
| `sku` | `source_product_id` | Direct mapping |
| `name` | `title_ar` | Direct mapping |
| `brand` | `brand` | Direct mapping (nullable) |
| `price` | `price_original` | ×100 to convert SAR → halalas |
| `sale_price` | `price_current` | ×100 to convert SAR → halalas |
| `product_rating_value` | `rating_value` | Direct mapping (nullable) |
| `product_rating_count` | `rating_count` | Direct mapping (nullable) |
| `image_url` | `image_url` | Direct mapping |
| `image_urls` | `gallery_urls[]` | Map to `{url, sort_order}` objects |
| `url` | `source_url` | Prepend `https://www.noon.com` |
| `platform` | `platform` | Constant `'noon'` |
| (source category) | `mapped_static_category` | Taxonomy mapper (12 Arabic categories) |

**Checkpoint:** Run Noon Celery task for 1 category → products in PostgreSQL with
correct deal state, price history rows, and `platform='noon'`. Validate parallel
execution with Amazon worker running simultaneously.

---

### Phase 8: AI Shopping Assistant (Gemini 2.0 Flash + OpenRouter Fallback)

**Goal:** Lightweight Arabic chatbot grounded in PostgreSQL product data,
powered by Gemini 2.0 Flash with automatic OpenRouter fallback. No vector databases.

The assistant uses a dual-path architecture: Gemini is called synchronously.
If Gemini fails, an async Celery task calls OpenRouter and the frontend polls
for the result via `AssistantMessage.status`.

**Gate:** Phase 4 APIs and Phase 2 DB models must exist.

#### Sprint 8.1: Django AI App, Models & FTS Search

| Task | File(s) | Description |
|------|---------|-------------|
| T100 | `apps/ai_assistant/` | Create Django app: models.py, services/, serializers.py, views.py, urls.py |
| T101 | `apps/ai_assistant/models.py` | `AssistantConversation` model: user FK (nullable), session_id, model_used, total_tokens, timestamps |
| T102 | `apps/ai_assistant/models.py` | `AssistantMessage` model: conversation FK, role (user/assistant/system), content, tokens_in, tokens_out, latency_ms, product_ids_context (integer[]), **status** (processing/completed/failed, default completed, indexed) |
| T103 | `apps/ai_assistant/models.py` | `AssistantRateLimit` model: user FK (nullable), ip_address (inet), date, request_count, tokens_used. Unique on (user_id, date) / (ip_address, date) |
| T104 | Migration | Run migrations for 3 new AI tables + indexes |
| T105 | `apps/ai_assistant/services/search.py` | `SearchService`: PostgreSQL FTS via tsvector/tsquery on products (title_ar, title_en, brand, description_ar), ts_rank ordering, top 5, filter is_active=True |

#### Sprint 8.2: Gemini Integration, System Prompt & Conversation API

| Task | File(s) | Description |
|------|---------|-------------|
| T106 | `apps/ai_assistant/services/gemini_client.py` | `GeminiClient`: `google-genai` v1.68.0 SDK wrapper (model: `gemini-2.0-flash`) — send prompt, receive response, track tokens, 30s timeout, synchronous call path |
| T106b | `apps/ai_assistant/services/openrouter_client.py` | `OpenRouterClient`: `httpx`-based REST wrapper for OpenRouter API (model: `stepfun/step-3.5-flash:free`) — same `GeminiResult` return type for interface compatibility |
| T106c | `apps/ai_assistant/tasks.py` | `generate_ai_response_task` Celery task: async OpenRouter fallback — called when Gemini fails, updates AssistantMessage status from `processing` to `completed`/`failed` |
| T107 | `apps/ai_assistant/services/prompt_builder.py` | `PromptBuilder`: Arabic grounding system prompt, product context injection (top 5 as JSON), conversation history truncation (last 10 messages) |
| T108 | `apps/ai_assistant/serializers.py` | DRF serializers: ConversationSerializer, MessageSerializer, CreateMessageSerializer (input validation, max 500 chars) |
| T109 | `apps/ai_assistant/views.py` | `POST /api/v1/assistant/conversations/` — create conversation |
| T110 | `apps/ai_assistant/views.py` | `POST /api/v1/assistant/conversations/{id}/messages/` — send message: sync Gemini path (HTTP 201) with automatic async OpenRouter fallback (HTTP 202 + polling) |
| T111 | `apps/ai_assistant/views.py` | `GET /api/v1/assistant/conversations/{id}/` — retrieve conversation history (includes message `status` for polling async responses) |
| T112 | `apps/ai_assistant/views.py` | Rate limiting middleware: 50 req/day per user, 20 req/day per IP (anonymous), 15 RPM global (Free Tier cap) |
| T113 | `config/settings/base.py` | Add `GEMINI_API_KEY`, `GEMINI_MODEL_NAME`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` env vars; register `ai_assistant` in INSTALLED_APPS |
| T114 | `config/urls.py` | Include `apps.ai_assistant.urls` under `/api/v1/assistant/` |

#### Sprint 8.3: Next.js Chat UI & Testing

| Task | File(s) | Description |
|------|---------|-------------|
| T115 | `frontend/src/components/chat/` | Chat widget: floating button → slide-out panel, message bubbles (user/assistant), typing indicator |
| T116 | `frontend/src/components/chat/` | Product card display within chat responses, "Go to store" affiliate button |
| T117 | `frontend/src/lib/assistant-api.ts` | API client: createConversation, sendMessage, getHistory, **pollMessageStatus** |
| T118 | `frontend/src/components/chat/` | Rate limit warnings when daily quota approaching. Polling logic for async responses (status field). |
| T119 | `tests/unit/test_search_service.py` | Unit tests: FTS query construction, ranking, empty results |
| T120 | `tests/unit/test_prompt_builder.py` | Unit tests: system prompt assembly, product context formatting, history truncation |
| T121 | `tests/unit/test_gemini_client.py` | Unit tests: Gemini client with mocked API responses, token tracking, error handling |
| T121b | `tests/unit/test_openrouter_client.py` | Unit tests: OpenRouter client with mocked responses, fallback behavior, error scenarios |
| T122 | `tests/integration/test_conversation_flow.py` | Integration test: full conversation flow — sync Gemini path (HTTP 201) and async OpenRouter fallback path (HTTP 202 → poll → completed) |
| T123 | `tests/integration/test_rate_limiting.py` | Integration test: verify rate limits enforced (per-user, per-IP, global RPM) |

**Checkpoint:** Send a message via API → FTS returns products → Gemini generates Arabic
response grounded in product data (or falls back to OpenRouter async) → response stored with token counts and status →
frontend polls until completed → chat UI renders correctly with RTL layout.

---

### Phase 9: Visual Cloning & Stitch Blueprint Generation (3arodi.com)

**Goal:** Reverse-engineer and clone the exact UI/UX of `3arodi.com` into Google Stitch
so the stakeholder can visually edit the design before generating production code.
This is a documentation + design tool phase — no code is written in the local repository.

**Gate:** Firecrawl scraping data and Chrome DevTools computed styles must be captured
for all 3 target pages before Stitch generation begins.

#### Sprint 9.1: Site Reconnaissance & Data Extraction

| Task | File(s) | Description |
|------|---------|-------------|
| T130 | `clonning frontend/last scraped/` | Firecrawl scrape of Home page (`/`) — branding, markdown, HTML |
| T131 | `clonning frontend/last scraped/` | Firecrawl scrape of Category page (`/category/electronics`) — branding, markdown, HTML |
| T132 | `clonning frontend/last scraped/` | Firecrawl scrape of Product Detail page (`/product/{id}`) — branding, markdown, HTML |
| T133 | `clonning frontend/last scraped/` | Chrome DevTools deep visual inspection: computed styles, gradients, exact CSS values for all 3 pages |
| T134 | `clonning frontend/last scraped/branding-report.json` | Consolidated branding data (colors, fonts, spacing, components) |
| T135 | `clonning frontend/last scraped/visual-inspection-report.md` | Updated visual inspection report with all findings |

#### Sprint 9.2: Design System Blueprinting

| Task | File(s) | Description |
|------|---------|-------------|
| T136 | `clonning frontend/Design_System.md` | Finalized design system with Cairo font, exact color palette, gradients, spacing, component styles |
| T137 | Google Stitch | Create Design System in Stitch with: Primary `#0071DF`, Background `#F8F8F8`, Text `#050C13`, Cairo font, 12px corners |

#### Sprint 9.3: Google Stitch Project & Screen Generation

| Task | File(s) | Description |
|------|---------|-------------|
| T138 | Google Stitch | Create Stitch project `3arodi-clone` |
| T139 | Google Stitch | Generate **Home Page** screen: sticky navbar, hero gradient (blue→purple→pink), category navigation, product card grid, product cards with discount badges + pricing boxes + orange buy CTAs, footer (slate gradient) |
| T140 | Google Stitch | Generate **Category Page** screen: sidebar (256px, filter groups for platform/discount/rating), product grid (2-col, 12px gap), sorting dropdown, pagination UI, same product cards |
| T141 | Google Stitch | Generate **Product Detail Page** screen: 2-col layout, image gallery with discount overlay, trust signals row, pricing hierarchy (green gradient box), blue-purple-pink primary CTA, orange secondary CTA, tabs (الوصف/المواصفات/التقييمات), related products carousel |

#### Sprint 9.4: Design System Application & Handoff

| Task | File(s) | Description |
|------|---------|-------------|
| T142 | Google Stitch | Apply the design system to all 3 screens for visual consistency |
| T143 | Documentation | Record Stitch Project ID, confirm stakeholder access for visual review |

**Key Design Values (for Stitch):**

| Property | Value |
|----------|-------|
| Font | Cairo (Google Fonts) |
| Primary Color | `#0071DF` (vibrant blue) |
| Background | `#F8F8F8` (off-white) |
| Text Color | `#050C13` (dark blue/black) |
| Card Border Radius | `14.4px` (rounded-xl) |
| Button Border Radius | `8.4px` |
| Hero Gradient | `from-blue-600 via-purple-600 to-pink-600` |
| Buy CTA Gradient | `from-orange-500 to-orange-600` |
| Price Box Gradient | `from-green-50 via-emerald-50 to-teal-50` |
| Footer Gradient | `from-slate-900 via-slate-800 to-slate-900` |
| Direction | RTL (Arabic content) |
| Color Scheme | Light |

**Checkpoint:** All 3 Stitch screens visually replicate `3arodi.com`. Stakeholder can
log into Google Stitch, review the clone, and provide feedback for iteration.

---

### Phase 10: Frontend Reconstruction (1:1 Stitch Clone)

**Goal:** Build the production Next.js frontend from scratch, faithfully reproducing
the approved Stitch designs (Project `990385137016610130`) and wiring every component
to the existing, immutable Django REST APIs. Also design Login/Register pages and
the AI Assistant chat widget to match the established aesthetic.

> **📌 CRITICAL CONSTRAINT:** The Django backend is **frozen**. No models, views,
> serializers, or URLs may be added or altered. The frontend must consume the
> existing API surface exactly as documented.

**Gate:** Phase 9 Stitch designs must be stakeholder-approved. Phase 4 APIs must be
operational. Phase 8 AI Assistant APIs must be deployed for Sprint 10.3.

#### Sprint 10.1: Core Pages Overhaul (Next.js Setup + 3 Pages)

| Task | File(s) | Description |
|------|---------|-------------|
| T144 | `frontend/` | Initialize Next.js 14+ with App Router, TypeScript, Tailwind CSS 3.x, `postcss`, `autoprefixer` |
| T145 | `frontend/tailwind.config.ts` | Extend Tailwind theme: Cairo font, colors (`primary: #0071DF`, `bg: #F8F8F8`, `text: #050C13`), border-radius `xl: 14px`, gradients (hero, buy-cta, price-box, footer) |
| T146 | `frontend/src/app/layout.tsx` | Root layout: `<html lang="ar" dir="rtl">`, Cairo via `next/font/google`, global Tailwind imports, `<body className="bg-[#F8F8F8]">` |
| T147 | `frontend/src/components/layout/Navbar.tsx` | Sticky navbar: white bg, logo "عروضي", search input, heart/user/cart icons. Mobile hamburger menu. Matches Stitch Home screen header exactly |
| T148 | `frontend/src/components/layout/Footer.tsx` | Dark slate gradient footer: 3-col links (روابط سريعة, عن عروضي, تواصل معنا), newsletter email input + CTA, social icons, payment method logos, copyright |
| T149 | `frontend/src/components/cards/ProductCard.tsx` | Reusable product card: image with discount badge overlay + wishlist heart, brand logo chip, Arabic title, original price (strikethrough) + savings label, current price, orange gradient "اشتري الآن" CTA → `/go/{id}/`, "تفاصيل" link → `/product/{id}/` |
| T150 | `frontend/src/components/home/CategoryBar.tsx` | Horizontal icon strip: 8 category links with Material Icons (smartphone, laptop_mac, watch_off, etc.), scroll on mobile. Each links to `/category/{slug}/` |
| T151 | `frontend/src/components/home/HeroSection.tsx` | Full-width gradient hero (blue→purple→pink): headline "أقوى العروض والتخفيضات في مكان واحد", subtitle, centered search bar, trust badges row (عروض موثوقة, تحديث يومي, +500 متجر) |
| T152 | `frontend/src/components/home/ProductCarousel.tsx` | Horizontal product carousel "أقوى عروض اليوم": left/right chevron buttons, auto-scroll, responsive card count (4 desktop, 2 tablet, 1 mobile) |
| T153 | `frontend/src/components/home/NewsletterSection.tsx` | CTA section "لا تفوت أي عرض بعد الآن!": email input + gradient subscribe button |
| T154 | `frontend/src/app/page.tsx` | **Home Page**: SSR — fetch `GET /api/v1/products/` for featured deals, `GET /api/v1/categories/` for category bar. Compose HeroSection + CategoryBar + ProductCarousel + NewsletterSection |
| T155 | `frontend/src/components/category/Sidebar.tsx` | Category sidebar (256px): collapsible filter groups — Categories (with product counts), Price Range (min/max inputs), Status (جديد/مستعمل/مجدد checkboxes), Discount % (50%+/25%+/10%+ radio) |
| T156 | `frontend/src/app/category/[slug]/page.tsx` | **Category Page**: SSR — fetch `GET /api/v1/products/?category={slug}` + `GET /api/v1/categories/`. Title + result count, sort dropdown (الأحدث/السعر/الخصم), Sidebar + 2-col ProductCard grid, pagination. URL query params for filters |
| T157 | `frontend/src/components/product/ImageGallery.tsx` | Product image gallery: main image with discount badge overlay, thumbnail strip below, zoom on hover |
| T158 | `frontend/src/components/product/PricingBox.tsx` | Green gradient pricing box: original price (strikethrough), current price (large bold), savings amount, "أفضل سعر مسجل" badge, "تسوق الآن من المتجر" blue CTA → `/go/{id}/` |
| T159 | `frontend/src/components/product/TrustSignals.tsx` | Trust signals row: 4 icon+label pairs (شحن سريع, إرجاع سهل, ضمان أصلي, دفع آمن) |
| T160 | `frontend/src/components/product/ProductTabs.tsx` | 3-tab component (الوصف / المواصفات / التقييمات): tab headers with active underline, content panels. Reviews tab shows count from API |
| T161 | `frontend/src/app/product/[id]/page.tsx` | **Product Detail Page**: SSR — fetch `GET /api/v1/products/{id}/`. ImageGallery + TrustSignals + Rating stars + Title + PricingBox + Action buttons (shop/alert/share/wishlist) + ProductTabs + Related products carousel |
| T162 | `frontend/src/lib/api.ts` | API client: `fetchProducts()`, `fetchProduct(id)`, `fetchCategories()`, `searchProducts(q)`. Base URL from `NEXT_PUBLIC_API_URL` env var. Handles pagination, error states |
| T163 | `frontend/next.config.js` | API proxy rewrites: `/api/v1/*` → Django backend URL. Image domains whitelist for product images |
| T164 | `frontend/src/app/sitemap.ts` | Dynamic sitemap: all categories + all products for SEO |
| T165 | Metadata | Dynamic `<title>`, `<meta description>`, Open Graph tags per page (Home, Category, Product) |

#### Sprint 10.2: Authentication UI Refactor

| Task | File(s) | Description |
|------|---------|-------------|
| T166 | `frontend/src/app/auth/login/page.tsx` | **Login Page**: centered card with glassmorphism (white/80 bg, backdrop-blur-lg, rounded-2xl shadow-xl). Cairo heading "تسجيل الدخول", email + password inputs (rounded-xl, border-gray-200, focus:ring-[#0071DF]), blue gradient submit button, "نسيت كلمة المرور؟" link, "إنشاء حساب جديد" link → `/auth/register` |
| T167 | `frontend/src/app/auth/register/page.tsx` | **Register Page**: same glassmorphism card. Cairo heading "إنشاء حساب", email + username + password + confirm password inputs, blue gradient submit button, "لديك حساب؟ تسجيل الدخول" link → `/auth/login` |
| T168 | `frontend/src/lib/auth.ts` | Auth utilities: `login(email, password)` → `POST /api/v1/auth/token/`, `register(data)` → `POST /api/v1/auth/register/`, `refreshToken()` → `POST /api/v1/auth/token/refresh/`, token storage (httpOnly cookies via Next.js API route or secure localStorage) |
| T169 | `frontend/src/contexts/AuthContext.tsx` | React Context provider: `user`, `isAuthenticated`, `login()`, `logout()`, `register()`. Wraps app in `layout.tsx`. Auto-refresh on 401 via axios/fetch interceptor |
| T170 | `frontend/src/components/auth/ProtectedRoute.tsx` | HOC/wrapper: redirects to `/auth/login` if not authenticated. Used for `/dashboard` and authenticated-only actions |
| T171 | `frontend/src/app/dashboard/page.tsx` | **User Dashboard**: 2-section layout — "المفضلة" (favorites grid via `GET /api/v1/me/favorites/`) + "تنبيهات الأسعار" (alerts list via `GET /api/v1/me/alerts/`). Delete buttons for both. Consistent ProductCard styling |
| T172 | `frontend/src/lib/user-api.ts` | User API client: `getFavorites()`, `addFavorite(productId)`, `removeFavorite(id)`, `getAlerts()`, `createAlert(productId, targetPrice)`, `deleteAlert(id)`. All require JWT Authorization header |

#### Sprint 10.3: AI Assistant Integration

| Task | File(s) | Description |
|------|---------|-------------|
| T173 | `frontend/src/components/chat/ChatFAB.tsx` | Floating action button (bottom-right, 56px): blue gradient circle with chat icon, pulse animation when new message, click toggles chat panel |
| T174 | `frontend/src/components/chat/ChatPanel.tsx` | Slide-out panel (400px width, right edge): header "المساعد الذكي" with close button, scrollable message area, input field + send button. Glassmorphism background |
| T175 | `frontend/src/components/chat/MessageBubble.tsx` | Chat bubbles: user messages (right-aligned, blue bg, white text), assistant messages (left-aligned, gray-100 bg, dark text). Supports RTL text. Timestamp below each |
| T176 | `frontend/src/components/chat/ChatProductCard.tsx` | Inline product card within assistant responses: compact card (image, title, price, "اذهب للمتجر" button → `/go/{id}/`). Clickable → `/product/{id}/` |
| T177 | `frontend/src/components/chat/TypingIndicator.tsx` | Animated typing dots (3 bouncing circles) shown while `status === 'processing'` |
| T178 | `frontend/src/lib/assistant-api.ts` | AI API client: `createConversation(context?)` → POST, `sendMessage(convId, content)` → POST, `pollMessageStatus(convId, msgId)` → GET (poll every 2s until completed/failed), `getHistory(convId)` → GET. Handles rate limit headers (`X-RateLimit-Remaining`) |
| T179 | `frontend/src/components/chat/ChatContainer.tsx` | Orchestrator component: manages conversation state, sends messages, polls for async responses, renders message list with product cards, shows rate limit warnings (e.g., "متبقي لك 5 رسائل اليوم"), persists `conversationId` in `sessionStorage` |

#### Sprint 10.4: Backend Wiring & Integration Testing

| Task | File(s) | Description |
|------|---------|-------------|
| T180 | Dynamic routing | Verify all Next.js routes map correctly to API: `/` → featured products, `/category/[slug]` → filtered products, `/product/[id]` → product detail, `/auth/*` → JWT endpoints |
| T181 | Affiliate wiring | All "اشتري الآن" / "تسوق الآن" buttons → `<a href="/go/{product_id}/" target="_blank">`. The existing Django `GET /go/{product_id}/` handles affiliate tag injection + click event logging + 302 redirect. **No new backend code** |
| T182 | JWT auth flow | Full cycle: Register → tokens stored → authenticated requests include `Authorization: Bearer {access}` → 401 triggers auto-refresh via `/api/v1/auth/token/refresh/` → expired refresh → redirect to login |
| T183 | Conditional UI | Navbar shows "تسجيل الدخول" when anonymous, shows user icon dropdown (Dashboard / Logout) when authenticated. Heart icons on ProductCard optimistically toggle favorite via API |
| T184 | Search wiring | Navbar search input + Hero search bar → `GET /api/v1/products/search/?q={query}` → results displayed in `/search?q={query}` page (reuses Category page grid layout) |
| T185 | Favorites wiring | ProductCard heart icon → `POST /api/v1/me/favorites/` (add) / `DELETE /api/v1/me/favorites/{id}/` (remove). Requires auth — prompt login modal if anonymous |
| T186 | Alerts wiring | Product detail "تنبيه عند انخفاض السعر" button → modal with target price input → `POST /api/v1/me/alerts/`. Dashboard shows active alerts with delete |
| T187 | `tests/e2e/` | Playwright E2E smoke tests: Home page loads with API products, Category page filters/pagination work, Product detail shows price history, Login/Register flow, AI chat round-trip, Affiliate redirect works |
| T188 | `frontend/Dockerfile` | Update Dockerfile for Next.js production build: multi-stage (install deps → build → standalone runner), expose port 3000 |
| T189 | `docker-compose.yml` | Add/update `frontend` service: build from `frontend/Dockerfile`, depends_on `web`, environment `NEXT_PUBLIC_API_URL` |

**Key API → Component Mapping:**

| Component | API Endpoint | Method |
|-----------|-------------|--------|
| HeroSection search | `/api/v1/products/search/?q=` | GET |
| CategoryBar | `/api/v1/categories/` | GET |
| ProductCarousel (home) | `/api/v1/products/` | GET |
| ProductCard grid (category) | `/api/v1/products/?category={slug}` | GET |
| Product detail | `/api/v1/products/{id}/` | GET |
| ProductCard "اشتري الآن" | `/go/{product_id}/` | GET (redirect) |
| ProductCard heart | `/api/v1/me/favorites/` | POST/DELETE |
| Price alert button | `/api/v1/me/alerts/` | POST |
| Login form | `/api/v1/auth/token/` | POST |
| Register form | `/api/v1/auth/register/` | POST |
| Token refresh | `/api/v1/auth/token/refresh/` | POST |
| Dashboard favorites | `/api/v1/me/favorites/` | GET |
| Dashboard alerts | `/api/v1/me/alerts/` | GET |
| Chat create | `/api/v1/assistant/conversations/` | POST |
| Chat send message | `/api/v1/assistant/conversations/{id}/messages/` | POST |
| Chat poll status | `/api/v1/assistant/conversations/{id}/messages/{mid}/status/` | GET |
| Chat history | `/api/v1/assistant/conversations/{id}/` | GET |

**Checkpoint:** Complete user journey verified end-to-end: browse home → click category →
filter products → view product detail → add to favorites → set price alert → chat with
AI assistant → click "buy now" → affiliate redirect. All pages SSR-rendered, RTL, Cairo font,
matching Stitch designs pixel-for-pixel. Login/Register pages match the established aesthetic.

---

## 6. Dependency Graph

```text
Phase 1 (Scraper MVP) ──── GATE: user verifies JSON output
    │
    ▼
Phase 2 (DB + Pipeline) ── GATE: products in DB with correct deal state
    │
    ├──▶ Phase 3 (Notifications)
    │
    ├──▶ Phase 6 (Scrapy Engine Overhaul) ── GATE: Scrapy → DB pipeline verified
    │
    └──▶ Phase 4 (APIs + Admin) ─── GATE: APIs return correct data
              │
              ▼
        Phase 5 (Frontend)

Phase 7 (Noon Integration):
    Sprint 7.0 (Standalone Prototype) ✅ COMPLETED
        │
        ▼
    Sprint 7.1 (Port to Django Plugin) ── requires Phase 2 DB models
        │
        ▼
    Sprint 7.2 (Celery + Browser Worker) ── requires Phase 6 Scrapy engine operational
        │
        ▼
    Sprint 7.3 (Integration Testing)

Phase 8 (AI Shopping Assistant):
    Sprint 8.1 (Django AI App + FTS) ── requires Phase 2 DB models (products table)
        │
        ▼
    Sprint 8.2 (Gemini + Conversation API) ── requires Phase 4 APIs (DRF infrastructure)
        │
        ▼
    Sprint 8.3 (Next.js Chat UI + Testing) ── requires Phase 5 Frontend

Phase 9 (Visual Cloning & Stitch Blueprint):
    Sprint 9.1 (Site Reconnaissance) ── independent, can run anytime
        │
        ▼
    Sprint 9.2 (Design System Blueprinting)
        │
        ▼
    Sprint 9.3 (Stitch Screen Generation) ── requires Sprint 9.1 + 9.2
        │
        ▼
    Sprint 9.4 (Design System Application & Handoff)

Phase 10 (Frontend Reconstruction — 1:1 Stitch Clone):
    Sprint 10.1 (Core Pages Overhaul) ── requires Phase 4 APIs + Phase 9 Stitch designs approved
        │
        ▼
    Sprint 10.2 (Auth UI Refactor) ── requires Sprint 10.1 layout + Phase 4 Auth APIs
        │
        ▼
    Sprint 10.3 (AI Assistant UI) ── requires Sprint 10.1 + Phase 8 AI APIs
        │
        ▼
    Sprint 10.4 (Backend Wiring + E2E) ── requires all Sprint 10.1–10.3

Phase 11 (Comprehensive Backend Tests):
    Sprint 11.1–11.8 (Unit Tests) ── requires all Phases 1–8 features implemented
        │
        ▼
    Sprint 11.9 (Integration Tests) ── requires unit test infrastructure
```

Phases 3, 4, and 6 can be done in parallel after Phase 2.
Phase 5 requires Phase 4 APIs.
Phase 6 (Scrapy Overhaul) requires Phase 2 DB models and the verified standalone scraper.
Phase 7 Sprint 7.1 can start after Phase 2 DB models exist.
Phase 7 Sprint 7.2 requires Phase 6 engine and Celery infrastructure.
Phase 8 requires Phase 2 (products table for FTS), Phase 4 (DRF infrastructure), and Phase 5 (Next.js for chat UI).
Phase 9 (Visual Cloning) can run independently at any time — no dependencies on other phases.
Phase 10 requires Phase 4 APIs (immutable backend), Phase 8 AI APIs, and Phase 9 Stitch designs.
Phase 11 requires all backend features from Phases 1–8 to be implemented.

## 7. Scheduling (Celery Beat Configuration)

| Task | Interval | Queue |
|------|----------|-------|
| `run_scheduled_sync` | Every 2–6 hours (night-weighted) | `ingest_amazon` |
| `ingest_noon_category` | Every 2–4 hours | `ingest_noon` |
| `deactivate_expired_deals` | Every 15–30 minutes | `lifecycle_maintenance` |
| `check_price_alerts` | Every 1 hour | `notifications` |
| `post_telegram_deals` | Hourly (`:15`) | `notifications` |
| `send_single_telegram_deal` | On-demand (staggered `countdown=i*5`) | `notifications` |
| `generate_ai_response_task` | On-demand (Gemini fallback) | `default` |
| `refresh_stale_categories` | Every 12–24 hours | `ops_low_priority` |

## 8. Error Handling Reference

| Error Class | Retryable | Action |
|---|---|---|
| `NetworkError` (timeout/dns) | Yes | Exponential backoff: base=30s, max=1800s, jitter=20s |
| `BlockedResponseError` (CAPTCHA/503) | Yes | Stop immediately, longer backoff, profile rotation |
| `ParserStructureError` (DOM drift) | No | Route to review queue + alert admin |
| `ValidationError` (schema violation) | No | Route to review queue |
| `GeminiAPIError` (rate limit/quota) | Yes | Return HTTP 202, fall back to OpenRouter async task |
| `GeminiAPIError` (content filter) | No | Return safe fallback message in Arabic |
| `GeminiTimeout` (>30s) | Yes | Fall back to OpenRouter async task |
| `OpenRouterError` (API error) | Yes (1 retry) | Set AssistantMessage status='failed', return error in Arabic |
| `OpenRouterTimeoutError` (>60s) | Yes (1 retry) | Set AssistantMessage status='failed', return error in Arabic |
| `EmptySearchResults` (no FTS hits) | No | Gemini responds with general guidance (no product context) |

Max retries: 5. After exhaustion → dead-letter queue → `review_queue` item.

## 9. Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| Scraper blocking (highest risk) | Go slow, test 1 category first, 10–20s delays |
| Overbuilding early | Scraper-first: prove pipeline before DB/APIs |
| DOM changes on Amazon | Adaptive selector fallback, parser drift alerts |
| Memory pressure during scraping | Streaming/generators, persist immediately |
| Category mapping errors | Review queue + admin audit trail |
| Noon blocks headless browser | Patchright headful mode + Xvfb virtual display on VPS |
| Dual-engine complexity | Same normalization pipeline for both; only collector/parser differ per platform |
