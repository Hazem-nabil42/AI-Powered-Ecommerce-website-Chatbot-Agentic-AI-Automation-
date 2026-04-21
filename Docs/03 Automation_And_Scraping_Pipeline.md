# Automation and Scraping Pipeline (dlild.com)

Version: 2.4  
Date: 2026-03-24  
Based on: `Docs/00 requirements.md`, `Docs/01 System_Architecture.md`, `Docs/02 Database_Schema.md`, `Docs/02 Scraper_JSON_Schema.md`

## 1. Purpose

Define the production pipeline that performs category-wide ingestion from Amazon.sa and Noon, applies strict zero-proxy stealth controls, classifies deals from pricing signals, enforces static taxonomy mapping, and persists data atomically.

## 2. Runtime Stack and Responsibilities

1. `Celery Beat`: schedules orchestration and maintenance tasks.
2. `Celery Workers`: execute ingestion, normalization, persistence, lifecycle, notification, and AI fallback tasks.
3. `Redis`: queue broker and task coordination.
4. `Scrapy + curl_cffi`: extraction with Chrome TLS impersonation (see `Docs/Amazon_Scraper_Architecture.md`).
5. `PostgreSQL`: source-of-truth persistence.
6. `Docker Compose`: 7-container deployment (db, redis, backend, celery_worker, worker_browser, celery_beat, frontend). See `docker-compose.yml` and `Docs/01 System_Architecture.md` §14.2.

## 3. Task and Queue Topology

### 3.1 Core Tasks

1. `run_scheduled_sync`: orchestrates category ingestion schedules.
2. `ingest_amazon_category(platform='amazon', category_seed, run_id)`.
3. `ingest_noon_category(platform='noon', category_seed, run_id)`.
4. `publish_normalized_product(run_id, normalized_payload)`.
5. `deactivate_expired_deals()`: periodic lifecycle enforcement.

### 3.2 Queue Layout

1. `ingest_amazon`.
2. `ingest_noon`.
3. `publish_pipeline`.
4. `lifecycle_maintenance`.
5. `ops_low_priority`.

## 4. Scheduling Model (Celery Beat)

1. `run_scheduled_sync`: every 2-6 hours (per source/category priority matrix).
2. `deactivate_expired_deals`: every 15-30 minutes.
3. `refresh_stale_categories`: every 12-24 hours.
4. Admin-triggered syncs enqueue the same category tasks with high priority.

## 5. End-to-End Operational Flow

## Step 1: Run Initialization

1. Scheduler or admin starts a run.
2. Create `ingestion_runs` row (`status='running'`).
3. Resolve source/category shards and enqueue category ingestion tasks.

## Step 2: Category-Wide Collection

1. Collector plugin loads category listing pages (not deal-only pages).
2. Collector paginates until category coverage criteria are met.
3. For each discovered product URL/id candidate, enqueue detail extraction.

## Step 3: Zero-Proxy Stealth Execution

Every request is executed with no proxies and strict anti-ban controls:

1. Request pacing: random delay in [10s, 20s] before each request.
2. Randomized jitter and bounded concurrency per source/category.
3. TLS fingerprint policy management (`tls_profile`, JA3/JA4 aware profile selection).
4. Strict user-agent rotation with coherent headers.
5. Gaussian-distributed inter-request delays via numpy (`behavioral.py`):
   - inter-page (mean 5s), inter-category (mean 60s), inter-cycle (mean 45 min).

## Step 4: Parse and Normalize

1. Parser plugin extracts raw fields.
2. Normalizer emits canonical payload with required fields:
   - `source_category_label`
   - `mapped_static_category`
   - `price_current`, `price_original`, `discount_percentage`
   - `deal_expires_at`
   - extraction telemetry (`tls_profile`, `user_agent_hash`, `source_latency_ms`, `parser_version`).
3. Schema validator checks Draft 2020-12 contract.

## Step 5: Static Category Mapping Stage

1. Raw source label (`source_category_label`) is mapped to one of 12 static Arabic categories.
2. If mapping is ambiguous or low-confidence, payload is routed to `review_queue`.
3. Valid mapping resolves `products.category_id` via `categories.name_ar` lookup.

## Step 6: Deal Classification and Persistence

Inside `transaction.atomic()`:

1. Upsert product by `(platform, source_product_id)`.
2. Compute deal state:
   - if `price_original > price_current` then deal candidate,
   - otherwise normalize to standard product (`discount_percentage = 0`).
3. Persist `deal_expires_at` as nullable lifecycle field.
4. Append `price_history` row on price/deal-state change.
5. Record run item result and scraper telemetry logs.

## Step 7: Lifecycle Maintenance Task

`deactivate_expired_deals` workflow:

1. Query active deals where `deal_expires_at <= now()`.
2. Transition state from active deal to normal product view state.
3. Keep product row intact (no deletion).
4. Disable deal presentation flags/badges and persist status update.
5. Log lifecycle actions and metrics.

## 6. Error Handling and Retry Policy (No-Proxy Safe)

### 6.1 Error Classes

1. `NetworkError` (timeout/reset/dns).
2. `BlockedResponseError` (challenge page or access denied signal).
3. `ParserStructureError` (DOM drift).
4. `ValidationError` (schema/business rule violation).

### 6.2 Retry Matrix

1. `NetworkError`: retryable.
2. `BlockedResponseError`: retryable with longer delay and profile rotation.
3. `ParserStructureError`: non-retryable immediate, route to review + alert.
4. `ValidationError`: non-retryable immediate, route to review.

### 6.3 Backoff Formula

Use bounded exponential backoff with jitter:

`delay_seconds = min(base_delay * (2 ** attempt), max_delay) + random(0, jitter_max)`

Recommended defaults:

1. `base_delay = 30`
2. `max_delay = 1800`
3. `jitter_max = 20`
4. `max_retries = 5` for retryable classes.

### 6.4 Dead-Letter and Recovery

1. After max retries, move payload to dead-letter queue.
2. Create `review_queue` item with reason code and payload hash.
3. Mark item in `ingestion_run_items` as `failed`.
4. Emit operational alert.

## 7. Telemetry and Observability

### 7.1 scraper_logs Contract

Required telemetry fields:

1. `platform`
2. `task_name`
3. `target_url`
4. `tls_profile`
5. `user_agent_hash`
6. `status`
7. `http_status`
8. `duration_ms`
9. `error_code`
10. `error_message`
11. `created_at`

### 7.2 Metrics

1. Ingestion coverage per category.
2. Schema compliance rate.
3. Parser drift rate by parser version.
4. Block/error rate in zero-proxy mode.
5. Active->expired transition correctness rate.

## 8. Core Task Contracts (Reference)

```python
@shared_task
def run_scheduled_sync() -> None:
    ...

@shared_task(bind=True, autoretry_for=(NetworkError,), retry_backoff=True)
def ingest_amazon_category(self, run_id: int, category_seed: str) -> None:
    ...

@shared_task(bind=True, autoretry_for=(NetworkError,), retry_backoff=True)
def ingest_noon_category(self, run_id: int, category_seed: str) -> None:
    ...

@shared_task
def publish_normalized_product(run_id: int, normalized_payload: dict) -> None:
    ...

@shared_task
def deactivate_expired_deals() -> None:
    ...
```

## 9. Data Integrity Rules

1. Upsert identity key is `(platform, source_product_id)`.
2. Product write + history append must be atomic.
3. `price_history` is append-only.
4. Expired deals are never deleted.
5. All manual review actions must be logged in `admin_audit_logs`.

## 10. Definition of Done

1. Category-wide ingestion is operational for configured categories.
2. Zero-proxy stealth controls are active and observable.
3. Taxonomy mapping enforces the 12 static Arabic categories.
4. `deactivate_expired_deals` transitions are correct and non-destructive.
5. Pipeline output remains contract-compliant with `Docs/02 Scraper_JSON_Schema.md`.
6. Notification tasks are scheduled and observable.

## 11. Notification System (Phase 3)

### 11.1 Overview

The notification layer consumes persisted product/deal data and delivers:
1. **Price alert emails** (Arabic-only) when `current_price < target_price`.
2. **Telegram channel posts** for newly active deals.

No scraping occurs in notification flows — they operate on cached DB state only.

### 11.2 Notification Tasks

| Task | Schedule | Queue | Description |
|------|----------|-------|-------------|
| `check_price_alerts` | Hourly (`:00`) | `notifications` | Evaluate all active `UserProductAlert` records |
| `send_alert_email` | On-demand (per triggered alert) | `notifications` | Send single alert email with 3-retry backoff |
| `post_telegram_deals` | Hourly (`:15`) | `notifications` | Post newly active deals to Telegram channel |

### 11.3 Alert Lifecycle

1. User creates `UserProductAlert` with `target_price` (in halalas).
2. Hourly `check_price_alerts` evaluates all active alerts.
3. If `product.price_current < alert.target_price` → alert qualifies.
4. Idempotency check: skip if a `sent` dispatch log already exists for this alert.
5. Enqueue `send_alert_email` for each qualifying alert.
6. Email notifier sends Arabic message and persists `NotificationDispatchLog`.
7. One notification per alert lifecycle — no repeat sends.

### 11.4 Telegram Publishing

1. `post_telegram_deals` queries `Product.deal_status='active_deal'` with `discount_percentage > 10%`.
2. Filter out products already posted (via `NotificationDispatchLog` idempotency).
3. For each new deal, dispatch `send_single_telegram_deal` as an individual Celery task with staggered countdown (`countdown=i*5` seconds).
4. Persist post outcome in `NotificationDispatchLog`.

### 11.4.1 Telegram Rate Limiting

The `send_single_telegram_deal` task enforces strict rate controls to avoid Telegram API throttling:

| Control | Value | Purpose |
|---------|-------|---------|
| `rate_limit` | `10/m` | Celery worker-level rate limit per task |
| `countdown` | `i * 5` seconds | Staggered dispatch: 0s, 5s, 10s, 15s… |
| `max_retries` | 3 | Max retry attempts on transient failure |
| Backoff formula | `60 * (2 ** retries)` | Exponential: 60s → 120s → 240s |
| Non-retryable | HTTP 400/401/403 | Config errors — fail immediately, log to `NotificationDispatchLog` |
| Retryable | HTTP 429, 5xx | Transient errors — retry with exponential backoff |

### 11.5 Observability

- `NotificationRunMetrics`: per-run counts (evaluated, triggered, sent, failed).
- `NotificationDispatchLog`: per-dispatch status, error messages, payload.
- Structured log fields: `run_id`, `product_id`, `processed_count`.

### 11.6 Configuration (Environment Variables)

| Variable | Purpose |
|----------|---------|
| `EMAIL_BACKEND` | Django email backend class |
| `EMAIL_HOST` | SMTP server hostname |
| `EMAIL_PORT` | SMTP port (default 587) |
| `EMAIL_USE_TLS` | Enable TLS (default true) |
| `EMAIL_HOST_USER` | SMTP username |
| `EMAIL_HOST_PASSWORD` | SMTP password |
| `DEFAULT_FROM_EMAIL` | Sender email address |
| `TELEGRAM_BOT_TOKEN` | Telegram Bot API token |
| `TELEGRAM_CHANNEL_ID` | Target Telegram channel ID |

## 12. AI Shopping Assistant Pipeline (Phase 8)

The AI Assistant uses a **dual-path architecture**: Gemini 2.0 Flash is called synchronously in the API request. If Gemini fails (timeout, rate limit, error), the response falls back to an async Celery task (`generate_ai_response_task`) that calls OpenRouter. The frontend polls the `AssistantMessage.status` field until the response is ready.

### 12.1 Query Processing Flow

```text
1. User sends message via POST /api/v1/assistant/conversations/{id}/messages/
2. Input sanitization: strip HTML/script tags, enforce max length (500 chars)
3. PostgreSQL Full-Text Search:
   - Build tsquery from user message keywords
   - Search products table: tsvector(title_ar, title_en, brand, description_ar)
   - Filter: is_active=True
   - Optional: category_id, platform filters from conversation context
   - Rank by ts_rank, return top 5 matches
4. Context Assembly (prompt_builder.py):
   - System prompt (strict Arabic grounding instruction)
   - Product context: serialize top 5 products as JSON (title, price, brand, url, discount)
   - Conversation history: last 10 completed messages for continuity
5a. PRIMARY PATH — Gemini (synchronous):
   - SDK: google-genai v1.68.0
   - Model: gemini-2.0-flash (configurable via GEMINI_MODEL_NAME)
   - Temperature: 0.3, max_output_tokens: 1024
   - Timeout: 30 seconds
   - On success: return HTTP 201 with completed response
5b. FALLBACK PATH — OpenRouter (async Celery task):
   - Triggered when Gemini raises any exception (timeout, rate limit, API error)
   - Creates AssistantMessage with status='processing', empty content
   - Dispatches generate_ai_response_task to Celery
   - Returns HTTP 202 (Accepted) — frontend must poll for result
   - Task calls OpenRouter API (model: stepfun/step-3.5-flash:free by default)
   - On completion: updates message content, status='completed'
   - On failure: sets status='failed' with error message in Arabic
6. Response Storage:
   - Save assistant message to assistant_messages (with status field)
   - Record tokens_in, tokens_out, latency_ms
   - Update conversation total_tokens
   - Update assistant_rate_limits counters
7. Return response to frontend
```

### 12.2 Security Isolation

The AI pipeline is **completely isolated** from the scraping pipeline:
- No shared Celery queues or workers.
- Read-only access to `products`, `categories`, `product_images` only.
- Cannot access `users`, `scraper_logs`, `ingestion_runs`, `admin_audit_logs`, or any scraper internals.
- User input is sanitized before FTS query construction (no raw SQL injection).

### 12.3 Rate Limiting

| Limit | Value | Enforcement |
|-------|-------|-------------|
| Per-user requests/day | 50 | `assistant_rate_limits` table |
| Per-IP requests/day (anonymous) | 20 | `assistant_rate_limits` table |
| Global RPM | 15 | Django middleware (Gemini Free Tier cap) |
| Max message length | 500 chars | Input validation |
| Max conversation context | 10 messages | prompt_builder truncation |

### 12.4 Environment Variables

| Variable | Purpose |
|----------|---------|
| `GEMINI_API_KEY` | Gemini API authentication key |
| `GEMINI_MODEL_NAME` | Model identifier (default: `gemini-2.0-flash`) |
| `OPENROUTER_API_KEY` | OpenRouter API authentication key (fallback provider) |
| `OPENROUTER_MODEL` | OpenRouter model identifier (default: `stepfun/step-3.5-flash:free`) |
