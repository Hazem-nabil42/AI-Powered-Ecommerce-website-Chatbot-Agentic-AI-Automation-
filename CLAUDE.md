# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**dlild.com** — Category-wide product ingestion engine for Amazon.sa and Noon with automated deal classification, affiliate automation, and AI shopping assistant.

**Platform:** Django 5.0 + DRF, Next.js 15, PostgreSQL, Redis, Celery  
**Deployment:** Docker Compose (9 containers: db, redis, backend, celery_worker, worker_browser, celery_beat, frontend, neo4j, n8n)

## Quick Commands

```bash
# Start all services
docker compose up -d

# Stop and clean
docker compose down

# View logs
docker compose logs --tail=50 <service_name>  # backend, celery_worker, worker_browser, celery_beat

# Run tests
docker compose exec backend pytest tests/
docker compose exec backend pytest tests/unit/test_pacing.py -v  # Single test

# Django management
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser

# Celery task inspection
docker compose logs celery_worker | grep -i "task received"
```

## Architecture Overview

### Dual-Engine Scraping

| Engine | Queue | Technology | Stealth Approach |
|--------|-------|------------|------------------|
| Amazon | `ingest_amazon` | Scrapy + curl_cffi | Chrome TLS impersonation (JA3/JA4), HTTP-only |
| Noon | `ingest_noon` | Patchright (headful Chromium) | Xvfb virtual display, binary patches, JS sensor evasion |

Both engines converge on the same normalization pipeline:
```
Collector → Parser → Normalizer → Taxonomy Mapper (12 Arabic categories) → Validator → Deal Lifecycle Manager → PostgreSQL
```

### Key Design Decisions

1. **Zero-proxy policy** — Anti-ban via Gaussian delays (μ=5s inter-page, μ=60s inter-category), TLS fingerprint rotation, conservative concurrency
2. **Deal classification from price signals** — `discount_percentage = 0` and `deal_status = 'standard'` for non-discounted products
3. **Deal expiration deactivates state, not product** — `deal_expires_at <= now()` → `deal_status = 'expired_deal'`, product row preserved
4. **Static Arabic taxonomy** — Exactly 12 categories enforced via unique constraints on `categories.name_ar`
5. **Dual-path AI** — Gemini 2.0 Flash (synchronous) with OpenRouter fallback (async Celery task, frontend polls `AssistantMessage.status`)

## Codebase Structure

```
apps/
├── ai_assistant/     # Chat bot: FTS search, Gemini/OpenRouter, rate limiting (50/day user, 20/day IP)
├── core/             # Product, Category, User models + FTS indexing
├── scraper/
│   ├── engine/       # Scrapy spider, behavioral pacing, extractors
│   ├── plugins/      # amazon/, noon/ (BaseCollector/BaseParser implementations)
│   ├── orchestration/# Normalizer, validator, taxonomy_mapper, deduplicator
│   ├── services/     # deal_lifecycle.py, notifications/ (Telegram, N8N)
│   └── stealth/      # TLS profiles, user agent policy, behavioral delays
└── analytics/        # Notification dispatch, alert lifecycle

config/
├── settings/         # base.py, dev.py, prod.py
├── celery.py         # Task scheduling (see CELERY_WORKFLOW_GUIDE.md)
└── urls.py

frontend/             # Next.js 15 SSR (port 3000)
tests/
├── unit/             # Isolated component tests
├── integration/      # Celery tasks, notification flows
└── contract/         # API endpoint tests
```

## Celery Tasks (Schedule in config/celery.py)

| Task | Queue | Schedule | Description |
|------|-------|----------|-------------|
| `run_scrapy_cycle` | `ingest_amazon` | Every 2h | Amazon category ingestion |
| `ingest_noon_category` | `ingest_noon` | Every 3h | Noon category (browser worker) |
| `deactivate_expired_deals` | `lifecycle_maintenance` | Every 15m | Expire deals where `deal_expires_at <= now()` |
| `check_price_alerts` | `notifications` | Hourly | Evaluate `UserProductAlert` records |
| `post_telegram_deals` | `notifications` | Hourly (:15) | Publish new deals (staggered 5s intervals) |
| `cleanup_conversations` | `ops_low_priority` | Daily 3AM | Delete old AI chat sessions |

## AI Shopping Assistant Flow

```
User message → Sanitize → PostgreSQL FTS (tsvector on title_ar, title_en, brand)
    → Top 5 products → Prompt assembly → Gemini 2.0 Flash (sync, 30s timeout)
    → On failure: Celery task → OpenRouter → Frontend polls status field
```

**Key files:** `apps/ai_assistant/views.py`, `services/gemini_client.py`, `services/openrouter_client.py`, `services/prompt_builder.py`

## Testing

```bash
# All tests
pytest tests/

# Single test file
pytest tests/unit/test_pacing.py -v

# With coverage
pytest tests/ --cov=apps --cov-report=html

# Integration tests (require DB)
pytest tests/integration/ -v
```

## Environment Variables (.env)

```bash
# Required
DATABASE_URL=postgres://postgres:root@db:5432/dlild
CELERY_BROKER_URL=redis://redis:6379/0
GROQ_API_KEY=  # AI assistant primary
GEMINI_API_KEY=  # AI assistant fallback

# Optional (skip gracefully if empty)
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHANNEL_ID=
OPENROUTER_API_KEY=
```

## Documentation

- `Docs/01 System_Architecture.md` — Full architecture with Mermaid diagrams
- `Docs/02 Database_Schema.md` — Table definitions, constraints, indexes
- `Docs/03 Automation_And_Scraping_Pipeline.md` — Celery task flows, error handling
- `CELERY_WORKFLOW_GUIDE.md` — Task scheduling deep dive
- `PROJECT_SUMMARY.md` — Current status, testing results
- `N8N_QUICKSTART.md` — Get started with N8N in 15 minutes
- `N8N_SETUP_GUIDE.md` — Complete N8N integration documentation
- `N8N_TEMPLATES.md` — Pre-built workflow templates and examples
- `MODIFICATIONS_SUMMARY.md` — Recent UI and translation improvements

## N8N Automation (Webhooks & Notifications)

**N8N Service**: Hosted on `localhost:5678` in Docker container  
**Integration Point**: Backend sends deals to N8N via webhook at `http://n8n:5678/webhook/deals`  
**Use Cases**: Twitter/Telegram posting, Email digests, Deal notifications, Custom integrations

**Key Files**:
- `apps/scraper/services/notifications/n8n_webhook.py` — N8nNotifier class sends product deals
- `docker-compose.yml` — N8N container config (line 27-40)

**Quick Start**:
1. Start services: `docker compose up -d`
2. Open N8N: http://localhost:5678
3. Create webhook: Path `/webhook/deals`, Method POST
4. Add action (Twitter, Telegram, Email, etc.)
5. Test with: See N8N_QUICKSTART.md

**Webhook Payload Format**:
```json
{
  "id": 12345,
  "title": "منتج عربي",
  "price": 199.99,
  "original_price": 299.99,
  "discount": 33,
  "link": "https://dlild.com/go/12345/",
  "image": "https://example.com/image.jpg",
  "platform": "amazon"
}
```

**Resources**: Read N8N_QUICKSTART.md (5 min), N8N_SETUP_GUIDE.md (complete), N8N_TEMPLATES.md (examples)

## Known Gotchas

1. **Noon worker requires Xvfb** — `worker_browser` container runs `Xvfb :99` + `--concurrency=1` (browser memory)
2. **Telegram infinite retry loop fixed** — Credential check at task start (`tasks.py:545-551`)
3. **Debug logging removed** — No `print()` statements in `views.py` (security)
4. **Translation Service** — Products automatically translated from English to Arabic using Gemini API in `apps/scraper/services/translation.py`
5. **Static files** — Run `python manage.py collectstatic` before production deploy
