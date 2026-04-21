# Project Folder Structure

```
Amazon scraping/
├── .dockerignore
├── .env
├── .env.example
├── .gitignore
├── Amazon scraping.code-workspace
├── celerybeat-schedule
├── create_admin.py
├── debug_arabic.py
├── docker-compose.prod.yml
├── docker-compose.yml
├── Dockerfile
├── entrypoint.sh
├── manage.py
├── requirements.txt
├── test_sanitize.py
├── test_search.py
├── SUMMARY.md
├── README_FIXES.md
├── QUICK_START.md
├── IMPLEMENTATION_NOTES.md
├── CELERY_WORKFLOW_GUIDE.md
├── REQUIREMENTS_AR.md
│
├── apps/
│   ├── __init__.py
│   ├── ai_assistant/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── middleware.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── tasks.py
│   │   ├── urls.py
│   │   ├── views.py (FIXED: debug logging removed ✅)
│   │   ├── migrations/
│   │   ├── services/
│   │   │   ├── gemini_client.py
│   │   │   ├── groq_client.py
│   │   │   ├── openrouter_client.py
│   │   │   ├── prompt_builder.py
│   │   │   ├── rag_service.py (unused, marked for deprecation)
│   │   │   └── search.py
│   │   └── templates/
│   │
│   ├── analytics/
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── urls.py
│   │   ├── views.py
│   │   └── migrations/
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── constants.py
│   │   ├── exceptions.py
│   │   ├── filters.py
│   │   ├── logging.py
│   │   ├── models.py
│   │   ├── pagination.py
│   │   ├── permissions.py
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   ├── views.py
│   │   ├── management/
│   │   └── migrations/
│   │
│   └── scraper/
│       ├── __init__.py
│       ├── admin.py
│       ├── apps.py
│       ├── models.py
│       ├── tasks.py (FIXED: Telegram credential check ✅)
│       ├── engine/
│       │   ├── __init__.py
│       │   ├── _crawl_once.py
│       │   ├── behavioral.py
│       │   ├── config.py
│       │   ├── extractors.py
│       │   ├── handler.py
│       │   ├── items.py
│       │   ├── logger_setup.py
│       │   ├── pipeline.py
│       │   ├── settings.py
│       │   └── spider.py
│       ├── interfaces/
│       │   ├── __init__.py
│       │   ├── base_collector.py
│       │   └── base_parser.py
│       ├── management/
│       ├── migrations/
│       ├── orchestration/
│       ├── plugins/
│       ├── schemas/
│       ├── services/
│       │   ├── deal_lifecycle.py
│       │   └── notifications/
│       │       ├── telegram_publisher.py
│       │       ├── n8n_webhook.py
│       │       └── ...
│       └── stealth/
│
├── config/
│   ├── __init__.py
│   ├── celery.py
│   ├── urls.py
│   ├── wsgi.py
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── dev.py
│       ├── prod.py
│       └── test.py
│
├── Docs/
│   ├── 00 requirements.md
│   ├── 01 System_Architecture.md
│   ├── 02 Database_Schema.md
│   ├── 02 Scraper_JSON_Schema.md
│   ├── 03 Automation_And_Scraping_Pipeline.md
│   ├── 04 Roadmap.md
│   ├── 05 Implementation_Plan.md
│   ├── Amazon_Scraper_Architecture.md
│   ├── Noon_Scraper_Architecture.md
│   ├── analysis/
│   └── scraping reports/
│
├── frontend/ (Next.js)
│   ├── Dockerfile
│   ├── next.config.js
│   ├── package.json
│   ├── postcss.config.mjs
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── public/
│   │   ├── robots.txt
│   │   └── images/
│   ├── src/
│   │   ├── actions/
│   │   ├── app/
│   │   ├── components/
│   │   ├── contexts/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── styles/
│   │   └── types/
│   └── tests/
│       └── e2e/
│
├── logs/
│   └── scraper-engine/
│
├── staticfiles/
│   ├── staticfiles.json
│   ├── admin/
│   └── rest_framework/
│
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── factories.py
    ├── contract/
    ├── integration/
    └── unit/
```

## Key Directories Explained

| Directory | Purpose | Status |
|-----------|---------|--------|
| `apps/ai_assistant/` | Chat bot & AI integration | ✅ Working & Fixed |
| `apps/scraper/` | Product scrapers (Amazon, Noon) | ✅ Working |
| `apps/core/` | Core models (Product, Category) | ✅ Working |
| `apps/analytics/` | Notifications & logging | ✅ Working |
| `config/` | Django settings & Celery | ✅ Working |
| `frontend/` | Next.js React app | ✅ Running |
| `Docs/` | Architecture & requirements | ✅ Complete |
| `tests/` | Unit & integration tests | ✅ Available |

## Large Folders (Contents Abbreviated)

- `node_modules/` - Skip (JavaScript dependencies)
- `.git/` - Skip (version control)
- `venv/` - Skip (Python virtual environment)
- `staticfiles/` - Skip (built static files)
- `.next/` - Skip (Next.js build cache)
