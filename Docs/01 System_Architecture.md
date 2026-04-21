# System Architecture (Source of Truth)

Version: 2.5  
Date: 2026-03-24  
Based on: `Docs/00 requirements.md`

## 1. Purpose and Scope

This document defines the backend architecture for `dlild.com`: a category-wide ingestion engine for Amazon.sa and Noon that normalizes all discovered products, automatically classifies deal status from price signals, applies affiliate automation, and serves catalog data through Django APIs.

This architecture replaces a deal-page-limited scraper model with a scalable plugin-based ingestion system and a strict zero-proxy anti-ban strategy.

## 2. Architecture Principles

1. Category-wide ingestion first, deal classification second.
2. Modular monolith in Django, with clear app boundaries and plugin interfaces.
3. Zero-proxy policy with stealth hardening and conservative pacing.
4. Idempotent, async ingestion tasks with append-only price history.
5. Strict static Arabic taxonomy mapping for all products.
6. Deal lifecycle is stateful: deals can expire without deleting products.
7. AI Shopping Assistant in Phase 8 — grounded in product catalog via PostgreSQL FTS + Gemini 2.0 Flash (with OpenRouter fallback).

## 3. High-Level Architecture

### 3.1 Core Components

1. Django App (`DRF APIs`, `Admin`, domain services).
2. PostgreSQL (primary data store).
3. Redis (Celery broker/result backend + cache).
4. Celery Beat + Celery Workers.
5. Plugin-based scraper engine in `apps/scraper/`.
6. Stealth and pacing layer (zero-proxy anti-ban controls).
7. Normalization and static taxonomy mapper.
8. Deal Lifecycle Manager.
9. Affiliate engine (URL transformation + click tracking).

### 3.2 Plugin Contracts

`apps/scraper` is store-agnostic and exposes abstract contracts:

1. `BaseCollector`: discovery and retrieval of category/listing/product payloads.
2. `BaseParser`: extraction of normalized raw fields from source payloads.

Store support is added by plugin modules that implement these interfaces:

1. `AmazonCollector`, `AmazonParser` — HTTP-only via Scrapy + curl_cffi (Chrome TLS impersonation).
2. `NoonCollector`, `NoonParser` — Browser-based via Patchright (headful Chromium, required by Akamai Bot Manager).
3. Future stores follow the same contracts and are registered without changing core ingestion orchestration.

> **Note:** Although both plugins implement the same `BaseCollector`/`BaseParser` interfaces and produce identical `ScrapedProductPayload` output, their transport layers differ fundamentally. Amazon uses HTTP-only requests with TLS impersonation; Noon requires a full browser engine because Akamai Bot Manager performs JS sensor telemetry, TLS fingerprinting, and DOM-level bot detection that reject non-browser clients.

### 3.3 High-Level Data Flow (Mermaid)

```mermaid
flowchart LR
    U[Visitor or Admin] -->|HTTPS| DJ[Django APIs and Admin]

    DJ -->|ORM| PG[(PostgreSQL)]
    DJ -->|Queue and Cache| RD[(Redis)]

    CB[Celery Beat] -->|schedule| RD
    CW[Celery Workers] -->|consume tasks| RD

    AMZ[Amazon.sa Categories] --> PC[Plugin Collector]
    NOON[Noon Categories] --> PC

    PC --> ST[Stealth and Pacing Layer
    Zero Proxy Policy]
    ST --> PP[Plugin Parser]
    PP --> NM[Normalizer]
    NM --> TM[Static Taxonomy Mapper
    12 Arabic Categories]
    TM --> VD[Validator and Deduplicator]
    VD --> DL[Deal Lifecycle Manager]
    DL -->|upsert products + history| PG

    DJ --> AF[Affiliate Engine]
    AF -->|final outbound URL| DJ
```

### 3.4 Dual-Engine Execution Model

The ingestion engine runs two parallel pipelines with different extraction technologies, both managed by Celery and converging on the same normalization-to-persistence stages.

#### Why Two Engines

- **Amazon.sa** — HTTP-only extraction works because curl_cffi's Chrome TLS impersonation passes Amazon's bot detection. No browser engine needed.
- **Noon.com** — Akamai Bot Manager enforces three detection layers (TLS fingerprinting, JS sensor telemetry via `_abck` cookie, temporal analysis). HTTP-only requests receive `ERR_HTTP2_PROTOCOL_ERROR`. A real browser with full JS execution is required.

#### Celery Worker Specialization

| Worker Pool | Queue | Technology | VPS Requirement |
|-------------|-------|------------|----------------|
| `worker-http` | `ingest_amazon` | Scrapy + curl_cffi subprocess | Standard Python |
| `worker-browser` | `ingest_noon` | Patchright headful Chromium | Xvfb virtual display |

Celery Beat schedules both `ingest_amazon_category` and `ingest_noon_category` tasks. Tasks are routed to dedicated queues consumed by specialized worker pools.

#### Convergence Point

Both engines produce raw product data that enters the shared pipeline:

```
Collector (platform-specific) → Parser (platform-specific) → Normalizer → Taxonomy Mapper → Validator → Deduplicator → Deal Lifecycle Manager → PostgreSQL
```

#### Parallel Execution Flow (Mermaid)

```mermaid
flowchart TB
    CB[Celery Beat] -->|schedule| Q_AMZ[ingest_amazon queue]
    CB -->|schedule| Q_NOON[ingest_noon queue]

    Q_AMZ --> W_HTTP[worker-http]
    Q_NOON --> W_BROWSER[worker-browser with Xvfb]

    W_HTTP --> SCRAPY[Scrapy + curl_cffi]
    W_BROWSER --> PATCH[Patchright Chromium]

    SCRAPY -->|HTTP requests| AMZ[Amazon.sa]
    PATCH -->|headful browser| NOON[Noon.com]

    SCRAPY --> NM[Normalizer]
    PATCH --> NM

    NM --> TM[Taxonomy Mapper]
    TM --> VD[Validator + Deduplicator]
    VD --> DL[Deal Lifecycle Manager]
    DL -->|upsert| PG[(PostgreSQL)]
```

> **Reference:** Amazon extraction details in `Docs/Amazon_Scraper_Architecture.md`. Noon extraction details (RSC flight data, bracket-counting, anti-bot analysis) in `Docs/Noon_Scraper_Architecture.md`.

## 4. Runtime Flows

### 4.1 Scheduled Category-Wide Ingestion Flow

1. Celery Beat triggers `run_scheduled_sync`.
2. `run_scheduled_sync` enqueues platform/category sync tasks (for Amazon and Noon).
3. Worker resolves plugin pair (`BaseCollector` + `BaseParser` implementation).
4. Collector fetches category/listing/product pages through Stealth and Pacing Layer.
5. Parser extracts source fields (`platform`, `source_product_id`, `source_url`, prices, source category).
6. Normalizer maps to canonical schema.
7. Static Taxonomy Mapper maps source category to exactly one allowed Arabic category.
8. Validator checks schema/price constraints.
9. Deduplicator resolves product key `(platform, source_product_id)`.
10. Deal Lifecycle Manager computes discount/deal state and expiry flags.
11. Publisher upserts `products` and appends `price_history` on change.
12. Low-confidence or invalid records go to `review_queue`.

### 4.2 Manual Admin Sync Flow

1. Admin calls source/category sync endpoint.
2. API creates ingestion run and enqueues high-priority sync task.
3. Worker executes the same plugin pipeline as scheduled ingestion.
4. Admin monitors run status and review queue outcomes.

### 4.3 Deal Expiration Enforcement Flow

1. Celery Beat schedules `deactivate_expired_deals` periodically.
2. Task queries products where `deal_expires_at <= now()` and deal state is active.
3. For each match, Deal Lifecycle Manager deactivates deal attributes:
   - set deal visibility/status to inactive,
   - ensure discount presentation is disabled,
   - preserve product row (no deletion).
4. Product remains available as a normal product in catalog APIs.
5. Audit and run metrics are logged.

### 4.4 Affiliate Redirect + Tracking Flow

1. User clicks outbound link (`GET /go/{product_id}`).
2. Backend logs event in `affiliate_click_events`.
3. Affiliate engine returns platform-specific affiliate URL.
4. Backend issues redirect response.

## 5. Zero-Proxy Stealth and Pacing Layer

The architecture enforces a strict no-proxy policy. No proxy pool, no rotation, no proxy fallback.

### 5.1 Controls

1. Request throttling with randomized delay window of 10 to 20 seconds per request stream.
2. Jitter and pacing controls to avoid fixed traffic signatures.
3. TLS fingerprint policy awareness and rotation strategy boundaries (JA3/JA4 management).
4. Strict user-agent rotation from curated, policy-safe set.
5. Gaussian-distributed timing simulation via numpy (see `Docs/Amazon_Scraper_Architecture.md`):
   - inter-page delays (mean 5s),
   - inter-category delays (mean 60s),
   - inter-cycle delays (mean 45 min).
6. Stealth context hardening (browser-grade headers, cookie jar, Sec-Fetch-* metadata).

### 5.2 Anti-Ban Behavior

1. Conservative concurrency by source/category.
2. Exponential backoff on transient failures.
3. Drift and block-signal logging for adaptive tuning.

### 5.3 Noon-Specific Stealth (Patchright)

Noon.com is protected by Akamai Bot Manager, which requires browser-level countermeasures:

1. **Patchright binary patches**: Chromium is patched at the binary level to eliminate `navigator.webdriver`, `Runtime.Enable` leak, and other automation signals.
2. **Headful mode only**: `headless=False` always. Akamai detects headless mode via rendering and timing heuristics.
3. **Xvfb virtual display**: On headless VPS, `xvfb-run --auto-servernum` provides a virtual X11 display for headful Chromium.
4. **Gaussian delays**: `MicroBreakTracker` injects human-like pauses every 40–60 pages. Inter-page delays follow a Gaussian distribution (μ=8s, σ=2s).
5. **RSC flight data extraction**: Noon uses Next.js App Router with React Server Components. Product data is embedded in `self.__next_f.push()` script tags as double-escaped JSON. Extraction uses bracket-counting on `\"hits\":[` marker.
6. **Context recycling**: Browser context is recycled every ~200 pages to prevent session fingerprint accumulation.

> **Reference:** Full anti-bot analysis and extraction pipeline in `Docs/Noon_Scraper_Architecture.md`.

## 6. Service Layer Logic for Deal Detection

Deal classification is derived from normalized pricing fields.

### 6.1 Rule Set

1. If `price_original > price_current`, product is a deal candidate.
2. `discount_percentage` is computed from price delta.
3. If discount is invalid or missing, set `discount_percentage = 0`.
4. Non-deal products are still persisted as standard catalog items.
5. `deal_expires_at` is nullable and only controls deal state visibility, not product existence.

### 6.2 Algorithm (Reference)

```python
def classify_deal(price_original: int | None, price_current: int) -> dict:
    if price_original is None or price_original <= price_current:
        return {
            "is_deal_active": False,
            "discount_percentage": 0,
        }

    discount = round(((price_original - price_current) / price_original) * 100)
    return {
        "is_deal_active": discount > 0,
        "discount_percentage": max(discount, 0),
    }
```

## 7. Deal Lifecycle Manager

`DealLifecycleManager` is the single service that owns deal-state transitions.

### 7.1 Responsibilities

1. Evaluate active deal state during ingestion.
2. Apply expiry transitions using `deal_expires_at`.
3. Keep product records intact when deals expire.
4. Ensure API-facing deal badges are only shown for active deals.

### 7.2 State Semantics

1. Active Deal:
   - `price_original > price_current`
   - and (`deal_expires_at is null` or `deal_expires_at > now()`).
2. Expired Deal:
   - `deal_expires_at <= now()`.
   - product remains in catalog, deal state deactivated.
3. Normal Product:
   - no valid discount (`discount_percentage = 0`).

## 8. Static Taxonomy Mapping Layer

A dedicated taxonomy mapper enforces strict mapping to the allowed Arabic categories.

### 8.1 Allowed Categories (Exact 12)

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

### 8.2 Mapping Rules

1. Every source category maps to exactly one of the 12 categories.
2. If confidence is low or ambiguous, route item to `review_queue`.
3. No free-form category persistence is allowed.

## 9. Project Directory Structure (Plugin-Ready)

```text
project_root/
|- manage.py
|- config/
|  |- settings/
|  |  |- base.py
|  |  |- dev.py
|  |  `- prod.py
|  |- urls.py
|  `- celery.py
|- apps/
|  |- core/
|  |- products/
|  |- affiliate_engine/
|  |- automation/
|  |- ai_assistant/              # Phase 8: AI Shopping Assistant
|  |  |- models.py               # assistant_conversations, assistant_messages (with status field)
|  |  |- tasks.py                # generate_ai_response_task (async OpenRouter fallback)
|  |  |- services/
|  |  |  |- search.py             # PostgreSQL FTS product search
|  |  |  |- gemini_client.py      # Gemini 2.0 Flash API client (google-genai SDK)
|  |  |  |- openrouter_client.py  # OpenRouter fallback client (httpx)
|  |  |  `- prompt_builder.py     # System prompt + context assembly
|  |  |- serializers.py
|  |  |- views.py                 # Conversation + message API endpoints (sync Gemini → async OpenRouter)
|  |  `- urls.py
|  `- scraper/
|     |- interfaces/
|     |  |- base_collector.py
|     |  `- base_parser.py
|     |- plugins/
|     |  |- amazon/
|     |  |  |- collector.py
|     |  |  `- parser.py
|     |  `- noon/
|     |     |- collector.py        # NoonCollector: Patchright browser, subcategory discovery, pagination
|     |     |- parser.py           # NoonParser: RSC flight data extraction, bracket-counting
|     |     |- stealth.py          # Gaussian delays, MicroBreakTracker, context recycling
|     |     `- browser.py          # Patchright launch config (headful, anti-detect args, locale ar-SA)
|     |- orchestration/
|     |  |- registry.py
|     |  |- pipeline.py
|     |  |- normalizer.py
|     |  |- validator.py
|     |  |- taxonomy_mapper.py
|     |  `- deduplicator.py
|     |- stealth/
|     |  |- pacing.py              (superseded by behavioral.py — Gaussian delays)
|     |  |- tls_fingerprint.py     (superseded by curl_cffi Chrome impersonation)
|     |  |- user_agent_policy.py   (superseded by scrapy-curl-cffi middleware)
|     |  `- behavioral.py          (Gaussian timing — new)
|     |- services/
|     |  `- deal_lifecycle_manager.py
|     `- tasks.py
|- tests/
|  |- unit/
|  |- integration/
|  `- e2e/
`- Docs/
   |- 00 requirements.md
   `- 01 System_Architecture.md
```

## 10. Data Model and Constraints

### 10.1 Required Product Fields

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

### 10.2 Key Constraints

1. Unique key on `(platform, source_product_id)`.
2. Price fields are integers in minor units (halalas).
3. `price_history` is append-only.
4. Indexes support active/expired deal queries and category filters.

## 11. Task Topology and Scheduling

1. `run_scheduled_sync`: periodic orchestrator for source/category ingestion.
2. `sync_platform_category`: plugin-driven ingestion task per source/category shard.
3. `deactivate_expired_deals`: periodic expiry enforcement independent of fresh scraping.
4. Optional maintenance tasks: taxonomy backfill and parser drift checks.

## 12. Observability and Operations

### 12.1 Metrics

1. Ingestion coverage by source/category.
2. Parse success rate and schema compliance.
3. Active-to-expired transition accuracy.
4. Review queue throughput and aging.
5. Block-signal rate under zero-proxy policy.

### 12.2 Logs and Audit

1. Structured logs with `run_id`, `platform`, `category`, `product_id`, `task_name`.
2. Review workflow actions logged in `admin_audit_logs`.
3. Expiration task actions logged for traceability.

## 13. Security and Compliance

1. Server-side authorization for admin actions.
2. Secrets from environment/secret manager only.
3. Conservative crawl behavior aligned with platform terms.
4. No hidden automation channels outside defined tasks/services.

## 14. Deployment Topology

1. `web`: Django ASGI/WSGI process (gunicorn/uvicorn).
2. `worker-http`: Celery worker pool for Amazon ingestion (Scrapy subprocess). Standard Python, no display.
3. `worker-browser`: Celery worker pool for Noon ingestion (Patchright). Requires Xvfb virtual display.
4. `beat`: Celery Beat scheduler.
5. `db`: PostgreSQL.
6. `redis`: broker/cache.

### 14.1 VPS Service Configuration

```bash
# Start all services (systemd)
systemctl restart dlild-web dlild-worker-http dlild-worker-browser dlild-beat

# Worker commands
# Amazon (HTTP-only):
celery -A config worker -Q ingest_amazon,publish_pipeline,lifecycle_maintenance -n worker-http@%h

# Noon (browser-based, requires Xvfb):
xvfb-run --auto-servernum celery -A config worker -Q ingest_noon -n worker-browser@%h --concurrency=1

# Scheduler:
celery -A config beat --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

> **Note:** `worker-browser` must run with `--concurrency=1` because Patchright runs a full Chromium instance. Multiple concurrent browser instances would exhaust VPS memory.

### 14.2 Docker Compose Deployment

The project includes a `docker-compose.yml` with 7 containers for local development and staging:

| Container | Image | Purpose |
|-----------|-------|---------|
| `dlild_db` | `postgres:15-alpine` | PostgreSQL database |
| `dlild_redis` | `redis:7-alpine` | Celery broker/cache |
| `dlild_backend` | `amazonscraping-app` | Django API server (`runserver 0.0.0.0:8000`) |
| `dlild_celery_worker` | `amazonscraping-app` | General Celery worker (Amazon, notifications, AI) |
| `dlild_worker_browser` | `amazonscraping-app` | Browser worker (Xvfb + `--concurrency=1`, queue `ingest_noon`) |
| `dlild_celery_beat` | `amazonscraping-app` | Celery Beat scheduler |
| `dlild_frontend` | `frontend/Dockerfile` | Next.js SSR app (port 3000) |

```bash
# Start all services
docker compose up -d

# Rebuild and push updates (Windows)
push_updates_to_docker.bat
```

> **Note:** `push_updates_to_docker.bat` automates image rebuild and container restart for deployment.

## 15. AI Shopping Assistant (Phase 8)

### 15.1 Overview

The AI Shopping Assistant is a lightweight chatbot that helps users discover products from the platform catalog. It uses PostgreSQL Full-Text Search to find relevant products and Gemini 2.0 Flash to generate friendly Arabic recommendations, with OpenRouter as an automatic fallback when Gemini fails. The assistant is **strictly grounded** — it can only recommend products that exist in the database.

The assistant uses a **dual-path architecture**: Gemini is called synchronously in the API request. If Gemini fails (timeout, rate limit, error), the response falls back to an async Celery task that calls OpenRouter. The frontend polls the `AssistantMessage.status` field until the response is ready.

### 15.2 Architecture

```text
User (Next.js Chat UI)
    │
    ▼
Django API (POST /api/v1/assistant/conversations/{id}/messages/)
    │
    ├─▶ 1. PostgreSQL Full-Text Search on `products` table
    │      - tsvector on title_ar, title_en, brand, description_ar
    │      - Filter: is_active=True, optional category/platform filters
    │      - Return top 5 matches ranked by ts_rank
    │
    ├─▶ 2. Context Assembly (prompt_builder.py)
    │      - System prompt: strict grounding instruction (Arabic)
    │      - Serialize top 5 products as structured JSON context
    │      - Include conversation history (last 10 completed messages)
    │
    ├─▶ 3a. PRIMARY: Gemini 2.0 Flash (gemini_client.py) — synchronous
    │      - SDK: google-genai v1.68.0 (new unified SDK)
    │      - Model: configurable via GEMINI_MODEL_NAME (default: gemini-2.0-flash)
    │      - API key: GEMINI_API_KEY env var
    │      - Temperature: 0.3, max_output_tokens: 1024
    │      - Returns HTTP 201 with completed response
    │
    ├─▶ 3b. FALLBACK: OpenRouter (openrouter_client.py) — async Celery task
    │      - Triggered when Gemini fails (timeout/error/rate limit)
    │      - Celery task: generate_ai_response_task
    │      - Model: configurable via OPENROUTER_MODEL (default: stepfun/step-3.5-flash:free)
    │      - API key: OPENROUTER_API_KEY env var
    │      - Returns HTTP 202 with status='processing'
    │      - Frontend polls until status='completed' or 'failed'
    │
    └─▶ 4. Response Storage + Return
           - Store assistant message in assistant_messages
           - Track tokens_in, tokens_out, latency_ms, status
           - AssistantMessage.status: 'processing' → 'completed' | 'failed'
           - Return response to frontend
```

### 15.3 System Prompt Strategy

The system prompt enforces strict grounding:

```text
أنت مساعد تسوق ذكي لمنصة دليل.  
مهمتك الوحيدة هي مساعدة المستخدمين في اختيار المنتجات من القائمة المقدمة فقط.
إذا لم تجد منتجات مناسبة، قل للمستخدم أنك لم تجد نتائج مطابقة.
لا تخترع منتجات أو معلومات غير موجودة في السياق.
أجب باللغة العربية دائماً.
```

### 15.4 Security Model

1. **Read-only product access**: The assistant service queries only the `products` table (and related `categories`, `product_images`). No access to `users`, `admin_audit_logs`, `scraper_logs`, or any other tables.
2. **No SQL injection**: All queries use Django ORM with parameterized queries.
3. **Input sanitization**: User messages are stripped of HTML/script tags before processing.
4. **API key isolation**: Gemini API key stored in `.env`, never exposed to frontend.
5. **Rate limiting**: Per-user request limits to stay within Gemini Free Tier (15 RPM, 1M TPM daily).
6. **No prompt leaking**: System prompt is never returned to the user.
7. **Token budget**: Max conversation context = last 10 messages to prevent token overflow.

### 15.5 LLM Provider Configuration

| Provider | Model | SDK | Env Vars | Role |
|----------|-------|-----|----------|------|
| Gemini | `gemini-2.0-flash` | `google-genai` v1.68.0 | `GEMINI_API_KEY`, `GEMINI_MODEL_NAME` | Primary (synchronous) |
| OpenRouter | `stepfun/step-3.5-flash:free` | `httpx` (REST API) | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | Fallback (async Celery task) |

### 15.6 Free Tier Budget Management

| Gemini Free Tier Limit | Value | Mitigation |
|------------------------|-------|------------|
| Requests per minute | 15 RPM | Django rate limiting middleware |
| Tokens per minute | 1M TPM | Max 1024 output tokens per request |
| Context window | 1M tokens | Top 5 products + 10 messages ≈ ~2000 tokens |

## 16. Previous Deferred Scope

1. ~~AI Assistant (`apps/ai_assistant`) is deferred to final phase~~ — Implemented in Phase 8 (§15).
2. Conversational recommendation APIs are now part of Phase 8.
3. Any AI feature work must not affect the ingestion core contracts.
4. A standalone Noon scraper prototype exists in `scripts/noon_stand_alone_scraper/` for testing and validation. The production path is the integrated Django plugin in `apps/scraper/plugins/noon/`.

## 17. Definition of Done

1. Category-wide ingestion runs for Amazon.sa and Noon via plugins.
2. New stores can be added by implementing `BaseCollector` and `BaseParser` only.
3. No proxy components exist in code or architecture.
4. Deal classification and `deactivate_expired_deals` transitions are correct.
5. Expired deals remain products; only deal state is deactivated.
6. Static Arabic taxonomy enforcement is active and auditable.
7. Document remains aligned with `Docs/00 requirements.md` v2.2.
