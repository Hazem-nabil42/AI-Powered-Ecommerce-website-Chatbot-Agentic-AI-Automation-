# Project Execution Roadmap (dlild.com)

Version: 2.6  
Date: 2026-03-24

## 🎯 Delivery Strategy
1. **Scraper-First Approach:** Phase 1 is dedicated ENTIRELY to proving the Amazon.sa scraper works using the "Zero-Proxy Stealth Stack". We will not write database models or APIs until the scraper can successfully output the `ScrapedProductPayload` JSON contract locally.
2. **Strict Phase Gates:** Do not jump to a subsequent phase until the current phase is fully verified by the user.

---

## 🛠️ PHASE 1: The Core Scraper Engine (Amazon.sa MVP)
*Goal: Prove we can scrape Amazon categories reliably without proxies and output strictly normalized JSON.*

- **Sprint 1.1: Django Project Setup & Scraper Skeleton**
  - Initialize Django project (`config`).
  - Create `apps/scraper` app.
  - Set up the folder structure (`collectors/`, `parsers/`, `stealth/`, `interfaces/`).
  - Implement abstract base classes (`BaseCollector`, `BaseParser`).

- **Sprint 1.2: Zero-Proxy Stealth Layer**
  - Implement request pacing (15-30s delay logic with jitter).
  - Integrate curl_cffi Chrome TLS impersonation (JA3/JA4 fingerprint matching).
  - Implement User-Agent rotation and TLS JA3/JA4 fingerprint profile selection.
  - Implement Gaussian-distributed timing via numpy (`behavioral.py`: page/category/cycle delays).

- **Sprint 1.3: Amazon Collector & Parser**
  - Implement `AmazonCollector` to handle Category-wide pagination.
  - Implement `AmazonParser` to extract raw fields safely despite DOM mutations.

- **Sprint 1.4: Normalization & JSON Contract**
  - Implement `ProductNormalizer`.
  - Validate output strictly against `02 Scraper_JSON_Schema.md` (Draft 2020-12).
  - Implement a temporary script/management command to run the scraper and save outputs to a local `.json` file for user verification.

---

## 🗄️ PHASE 2: Persistence & Deal Lifecycle
*Goal: Wire the working scraper to PostgreSQL, Celery, and handle Deal Expirations.*

- **Sprint 2.1: Database Models**
  - Implement the 13 tables defined in `02 Database_Schema.md`.
  - Enforce the 12 static Arabic categories via data migrations.
- **Sprint 2.2: Celery Orchestration & Atomic Writes**
  - Set up Redis and Celery.
  - Wire `ingest_amazon_category` task to the persistence layer (atomic upserts + append `price_history`).
- **Sprint 2.3: Deal Lifecycle Manager**
  - Implement `DealLifecycleManager` logic (active vs. expired vs. standard).
  - Implement `deactivate_expired_deals` periodic Celery Beat task.
## 🔔 PHASE 3: Notification System & Alert Checker
*Goal: Deliver user notification workflows after persistence is stable.*

- **Sprint 3.1: Alert Checker**
  - Implement alert evaluation logic against user target prices.
  - Trigger notifications when `current_price < target_price`.
- **Sprint 3.2: Notification Delivery**
  - Implement email notifier for price-drop alerts.
  - Implement Telegram deals publisher tasks with rate limiting:
    - Staggered dispatch (`countdown=i*5` per deal).
    - Per-task rate limit (`rate_limit="10/m"`).
    - Exponential backoff on transient failures (60s → 120s → 240s).
    - Non-retryable error handling for config errors (400/401/403).

---

## 🌐 PHASE 4: Public APIs & Admin Panel
*Goal: Expose data to the frontend and give admins operational control.*

- **Sprint 4.1: Public DRF APIs**
  - Build endpoints for categories, products, search, and filtering (hiding expired deals' badges).
- **Sprint 4.2: Admin Dashboard & Audit Logs**
  - Configure Django Admin.
  - Implement `review_queue` workflows and ensure logging to `admin_audit_logs`.

---

## 🌐 PHASE 5: Frontend (Next.js SSR)
*Goal: SEO-optimized public-facing interface consuming backend APIs.*

- **Sprint 5.1: Project Setup & Layout**
  - Initialize Next.js project with SSR support.
  - Build shell layout (header, footer, category navigation).
- **Sprint 5.2: Category & Product Pages**
  - Build `/category/<slug>` page with product grid, filters, pagination.
  - Build `/product/<id>` page with price, discount badge, affiliate redirect button.
- **Sprint 5.3: SEO & Sitemap**
  - Dynamic meta tags per page.
  - Generate `sitemap.xml` (all categories + all products).
  - Clean Arabic-friendly URL slugs.
- **Sprint 5.4: User Auth & Dashboard**
  - Login/register pages (email-based).
  - User dashboard: favorites, price alerts.
  - "Notify me when price drops" feature (connected to `user_product_alerts` API).
- **Sprint 5.5: Home Page & Polish**
  - Featured deals section.
  - Category showcase.
  - "Go to Amazon" affiliate button UX.

---

## ⚙️ PHASE 6: Scraper Engine Overhaul (Scrapy + curl_cffi)
*Goal: Port the proven standalone Scrapy + curl_cffi scripts into `apps/scraper/` and wire to Django ORM.*
*Reference: `Docs/Amazon_Scraper_Architecture.md` (Golden Reference)*

- **Sprint 6.1: Port Scripts into Django App** — spider, handler, extractors, behavioral, settings, items
- **Sprint 6.2: Adapt Pipeline to Django ORM** — replace JSONLines writer with atomic DB upserts (matching `02 Database_Schema.md`)
- **Sprint 6.3: Wire Celery Tasks** — subprocess runner triggered by Celery Beat schedule
- **Sprint 6.4: Integration Testing** — validate DB output against both DB Schema and JSON Schema contracts

> **CRITICAL CONSTRAINT:** `02 Database_Schema.md` and `02 Scraper_JSON_Schema.md` MUST NOT change.

---

## 🧩 PHASE 7: Multi-Store Expansion (Noon Integration)
*Goal: Integrate the proven Noon scraper into Django plugin architecture with browser-capable Celery workers.*
*Reference: `Docs/Noon_Scraper_Architecture.md` (Golden Reference)*

- **Sprint 7.0: Standalone Prototype** ✅ COMPLETED
  - Built and validated in `scripts/noon_stand_alone_scraper/` (383 products, 0% block rate).
  - Defeats Akamai Bot Manager via Patchright headful browser.
  - Serves as verified codebase to port — NOT the production path.

- **Sprint 7.1: Port to Django Plugin**
  - Implement `NoonCollector` and `NoonParser` in `apps/scraper/plugins/noon/`.
  - Port Patchright browser config and Gaussian stealth delays.
  - Register Noon plugin in scraper registry.

- **Sprint 7.2: Celery + Browser Worker**
  - Create `ingest_noon_category` Celery task.
  - Configure `worker-browser` with Xvfb for headful Chromium on VPS.
  - Add `ingest_noon` queue routing and Beat schedule.

- **Sprint 7.3: Integration Testing**
  - Validate Noon DB output against both DB Schema and JSON Schema contracts.
  - Verify parallel Amazon + Noon ingestion without interference.

> **CRITICAL CONSTRAINT:** `02 Database_Schema.md` and `02 Scraper_JSON_Schema.md` MUST NOT change.

---

## 🤖 PHASE 8: AI Shopping Assistant (Gemini 2.0 Flash + OpenRouter Fallback)
*Goal: Lightweight Arabic chatbot grounded in product data — powered by Gemini 2.0 Flash with automatic OpenRouter fallback, zero vector databases.*

- **Sprint 8.1: Django AI App, Models & FTS Search**
  - Create `apps/ai_assistant/` app with models, services, serializers, views, urls.
  - Implement 3 database tables: `assistant_conversations`, `assistant_messages` (with `status` field: processing/completed/failed), `assistant_rate_limits`.
  - Run migrations.
  - Build `SearchService` — PostgreSQL Full-Text Search (tsvector/tsquery) on `products` table (title_ar, title_en, brand, description_ar).
  - Return top 5 results ranked by `ts_rank`, filtered by `is_active=True`.

- **Sprint 8.2: Dual-Provider Integration, System Prompt & Conversation API**
  - Implement `GeminiClient` — `google-genai` v1.68.0 SDK wrapper (model: `gemini-2.0-flash`), synchronous call path.
  - Implement `OpenRouterClient` — `httpx`-based REST client (model: `stepfun/step-3.5-flash:free`), used as async Celery fallback.
  - Implement `generate_ai_response_task` Celery task for async OpenRouter fallback.
  - Implement `PromptBuilder` — strict Arabic grounding system prompt, product context injection (top 5 products as JSON), conversation history truncation (last 10 completed messages).
  - Build DRF endpoints: `POST /api/v1/assistant/conversations/` (create), `POST /api/v1/assistant/conversations/{id}/messages/` (send message — sync Gemini → async OpenRouter on failure), `GET /api/v1/assistant/conversations/{id}/` (history + polling for status).
  - Dual HTTP response codes: 201 (sync Gemini success) vs 202 (async OpenRouter fallback, poll for result).
  - Wire rate limiting: 50 req/day per user, 20 req/day per IP (anonymous), 15 RPM global.
  - Add `GEMINI_API_KEY`, `GEMINI_MODEL_NAME`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` to `.env` configuration.

- **Sprint 8.3: Next.js Chat UI, Rate Limiting & Testing**
  - Build chat widget component in Next.js (floating button → slide-out panel).
  - Implement message bubbles (user/assistant), product card display within chat, typing indicator.
  - Implement polling for async responses (check `status` field until completed/failed).
  - Connect to conversation API endpoints.
  - Display rate limit warnings when daily quota is close.
  - Unit tests: search service, prompt builder, Gemini client (mocked), OpenRouter client (mocked).
  - Integration tests: full conversation flow — sync path and async fallback path.
  - Test Arabic rendering and RTL layout.