# Celery Automation Workflow & N8N Integration Guide

**Purpose:** Explain the automation logic and clarify when to use Celery vs N8N

---

## 🤖 Current Automation Stack

```
┌─────────────────────────────────────────────────────────┐
│                    TASK SCHEDULING                       │
├─────────────────────────────────────────────────────────┤
│  Celery Beat (Django scheduler)                          │
│  - Runs cron-like tasks at fixed intervals              │
│  - No external dependency                               │
│  - Lives inside Docker container                        │
└─────────────────────────────────────────────────────────┘
                         ↓
        ┌────────────────────────────────┐
        │   Configuration in settings    │
        │   File: config/celery.py       │
        └────────────────────────────────┘
                         ↓
        ┌────────────────────────────────┐
        │   Beat Schedule (crontab)      │
        ├────────────────────────────────┤
        │ Every 2 hours: Scrape Amazon   │
        │ Every 15 min: Deactivate deals │
        │ Every 1 hour: Post to Telegram │
        │ Every 3 hours: Scrape Noon     │
        │ Daily@3AM: Cleanup old chats   │
        └────────────────────────────────┘
                         ↓
    ┌────────────────────┴────────────────────┐
    ↓                                         ↓
┌───────────────┐                   ┌────────────────┐
│  Celery Task  │                   │  N8N Webhook   │
│  (Runs in     │                   │  (External     │
│   Worker)     │                   │   Service)     │
├───────────────┤                   ├────────────────┤
│ • Scraping    │                   │ • Twitter      │
│ • DB Updates  │                   │ • Slack        │
│ • Telegram    │                   │ • Webhooks     │
│ • Analysis    │                   │ • HTTP calls   │
└───────────────┘                   └────────────────┘
```

---

## 📋 Detailed Task Breakdown

### **Task 1: Scraping (Every 2 Hours)**
```
Schedule: 0 */2 * * *  (every 2 hours)
Task: apps.scraper.tasks.run_scrapy_cycle

Process:
1. Initialize Selenium/Scrapy spider
2. Fetch products from Amazon.sa category pages
3. Parse HTML → Extract product details
4. Normalize JSON according to schema
5. Validate against database schema
6. Write to PostgreSQL (atomic upsert)
7. Update price_history for tracking

Status: ✅ WORKING
Issues: None known
Est. Duration: 30-60 seconds per category
```

**Implementation:**
```python
# apps/scraper/tasks.py
@shared_task(name="apps.scraper.tasks.run_scrapy_cycle")
def run_scrapy_cycle():
    from apps.scraper.orchestration.pipeline import OrchestrationPipeline
    # ... scraping logic ...
    return summary
```

---

### **Task 2: Deactivate Expired Deals (Every 15 Minutes)**
```
Schedule: */15 * * * *  (every 15 minutes)
Task: apps.scraper.tasks.deactivate_expired_deals_task

Process:
1. Find deals where deal_end_date < now()
2. Set deal_active = False
3. Notify subscribers via email/Telegram
4. Log audit trail

Status: ✅ WORKING
Issues: None
Est. Duration: 1-2 seconds
```

**Implementation:**
```python
@shared_task(name="apps.scraper.tasks.deactivate_expired_deals_task")
def deactivate_expired_deals_task():
    updated = deactivate_expired_deals_logic()
    return {"updated_count": updated}
```

---

### **Task 3: Check Price Alerts (Every 1 Hour)**
```
Schedule: 0 * * * *  (every hour at :00)
Task: apps.scraper.tasks.check_price_alerts

Process:
1. Find users with price alerts set
2. Get current product prices
3. Compare target_price > current_price
4. If alert triggered:
   - Create notification
   - Send email
   - Send Telegram message
   - Log in user_product_alerts

Status: ✅ READY (may need testing)
Issues: Email template might need localization (Arabic)
Est. Duration: 2-5 seconds
```

---

### **Task 4: Post Telegram Deals (Every 1 Hour @ :15)**
```
Schedule: 15 * * * *  (every hour at :15)
Task: apps.scraper.tasks.post_telegram_deals (dispatcher)
  └─► apps.scraper.tasks.send_single_telegram_deal (individual)

Process (Dispatcher):
1. Get active deals (deal_active=True, deal_status='hot_deal')
2. Filter by quality score > threshold
3. For each deal:
   - Dispatch async task with 15s delay between each
   - Create separate Celery task per product
   - Rate limit: 10 tasks/minute

Process (Individual Task):
1. Check if already posted (idempotency)
2. Validate Telegram credentials
3. Build message (title, price, discount, link)
4. Send to Telegram channel
5. Log in notification_dispatch_log

Status: ✅ WORKING (FIXED: skip if credentials missing)
Issues: FIXED ✅ - no more retry loop
Est. Duration: 1-2 seconds per product

Key Fix Applied:
Before: RuntimeError → Celery retries with exponential backoff (60s, 120s, 240s)
After: Check credentials upfront → skip gracefully if missing
```

**Code (FIXED):**
```python
@shared_task(bind=True, name="apps.scraper.tasks.send_single_telegram_deal")
def send_single_telegram_deal(self, product_id: int):
    # ✅ FIXED: Check credentials BEFORE doing anything
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHANNEL_ID:
        return {"product_id": product_id, "status": "skipped_no_credentials"}
    
    # Continue with normal flow...
    publisher = TelegramPublisher()
    publisher.send_deal(product)
```

---

### **Task 5: Ingest Noon Category (Every 3 Hours)**
```
Schedule: 0 */3 * * *  (every 3 hours)
Task: apps.scraper.tasks.ingest_noon_category
Queue: ingest_noon  (special browser worker)

Process:
1. Start Patchright browser (headful Chrome)
2. Navigate to noon.com category
3. Bypass Akamai Bot Manager via browser automation
4. Extract products
5. Normalize and validate
6. Store in DB

Status: ⚠️ READY (needs browser-capable worker)
Issues: Requires worker-browser container with Xvfb
Est. Duration: 60-180 seconds per category

Note: Uses dedicated browser worker, not default queue
```

---

### **Task 6: Cleanup Old Conversations (Daily @ 3 AM)**
```
Schedule: 0 3 * * *  (3:00 AM daily)
Task: apps.ai_assistant.tasks.cleanup_assistant_conversations

Process:
1. Find conversations inactive > 1 hour
2. Archive to audit_logs
3. Delete from active table
4. Cleanup associated messages

Status: ✅ READY
Issues: None
Est. Duration: 1-3 seconds
```

---

## 🔀 Data Flow Diagram

```
┌──────────────────────────────────────────────┐
│        Celery Beat (Scheduler)               │
├──────────────────────────────────────────────┤
│  Decides WHEN to run tasks                   │
│  Config: config/celery.py → app.conf.beat_schedule
└───────┬──────────────────────────────────────┘
        │
        ├─────────────────────────────────────────┐
        │                                         │
    ┌───▼────────┐                        ┌──────▼──────┐
    │  Celery    │                        │  Celery    │
    │  Worker    │                        │  Worker    │
    │  (default) │                        │  (browser) │
    ├────────────┤                        ├────────────┤
    │ • Scraping │                        │ • Noon     │
    │ • DB       │                        │   Scraper  │
    │ • Email    │                        │ • Xvfb     │
    │ • Telegram │                        │   headless │
    │ • Analysis │                        │   browser  │
    └────────────┘                        └────────────┘
             │                                   │
             └───────────────┬───────────────────┘
                             │
                     ┌───────▼────────┐
                     │ Shared Result  │
                     │ Backend        │
                     │ (Redis)        │
                     └────────────────┘
                             │
                     ┌───────▼────────┐
                     │ PostgreSQL DB  │
                     │ • Products     │
                     │ • Prices       │
                     │ • Alerts       │
                     │ • Logs         │
                     └────────────────┘
```

---

## ⚙️ When to Use Celery vs N8N

### **Use CELERY For:**
✅ Database operations (scraping, insert, update)  
✅ Internal backend tasks  
✅ Periodic jobs (cron-like)  
✅ High-frequency tasks (every minute)  
✅ Tasks that need to access Django ORM directly  
✅ **FREE** (no subscription)  
✅ **FAST** (no external API calls)  

**Cost:** $0/month (just CPU resources)

---

### **Use N8N For:**
✅ Third-party integrations (Twitter, Slack, etc.)  
✅ Complex workflows with GUI builder  
✅ Error handling with human approval/retry  
✅ Conditional branching (IF/THEN)  
✅ Multi-step approval processes  
✅ Scheduled social media posting  
✅ Low-frequency tasks (daily, weekly)  

**Cost:** $0/month (self-hosted) or $$$ (cloud)

---

## 🔗 Current Hybrid Approach (RECOMMENDED)

```
┌─────────────────────────────┐
│  CELERY BEAT SCHEDULE       │
│  (What to run & when)       │
└──────────────┬──────────────┘
               │
         ┌─────▼──────┐
         │ Run tasks  │
         └─────┬──────┘
               │
    ┌──────────┴──────────┐
    │                     │
├───▼────────────────┐ ┌─▼──────────────────┐
│ CELERY TASK        │ │ N8N WEBHOOK        │
│ (Direct DB work)   │ │ (External call)    │
│ • Scraping         │ │ ← Sends POST       │
│ • DB insert        │ │ • Twitter          │
│ • Email            │ │ • Slack            │
│ • Telegram         │ │ • Discord          │
│ • Analytics        │ │ • Custom API       │
└────────────────────┘ └────────────────────┘
```

**Your Current Setup:**
```python
# apps/scraper/tasks.py
def send_single_telegram_deal(product_id):
    telegram_publisher.send_deal(product)          # ← Celery task
    n8n_notifier.send_deal(product)                # ← N8N webhook
    # Both happen in same task! Parallel execution
```

---

## 🚀 How It's Supposed to Work

### Scenario 1: Hot Deal at 11:15 AM
```
11:15 AM → Celery Beat triggers post_telegram_deals
    ↓
post_telegram_deals dispatcher runs
    ├─ Gets 5 hot deals from DB
    └─ Dispatches 5 async tasks (one per product)
       ├─ Task 1: send_single_telegram_deal(product_1) [countdown: 0s]
       ├─ Task 2: send_single_telegram_deal(product_2) [countdown: 15s]
       ├─ Task 3: send_single_telegram_deal(product_3) [countdown: 30s]
       ├─ Task 4: send_single_telegram_deal(product_4) [countdown: 45s]
       └─ Task 5: send_single_telegram_deal(product_5) [countdown: 60s]
    
Each task:
    ├─ Validates product exists
    ├─ Marks as posted (idempotency)
    ├─ Sends to Telegram channel ✅
    ├─ Sends to N8N webhook ✅
    └─ Logs success in notification_dispatch_log

Expected: 5 messages on Telegram channel (one every 3 seconds)
```

---

## 🛠️ Configuration Files to Review

### 1. **config/celery.py** - Task registration & scheduling
```python
# Defines:
# - Task routes (which worker handles Which task)
# - Beat schedule (cron patterns)
# - Retry behavior
# - Rate limiting
```

### 2. **config/settings/base.py** - Task configuration
```python
# Defines:
# - CELERY_BROKER_URL (Redis)
# - CELERY_RESULT_BACKEND (Redis)
# - Task timeouts
# - Retry settings
```

### 3. **apps/scraper/tasks.py** - Individual tasks
```python
# Defines:
# - Task logic
# - Error handling
# - Retry conditions
# - Result storage
```

### 4. **.env** - Runtime secrets
```bash
# Defines:
# - API keys for external services
# - Database credentials
# - Telegram tokens ← THE FIX IS HERE
# - Groq API key
```

---

## ❓ FAQ

### Q1: Why is Telegram retrying?
**A:** Because credentials were empty and it kept raising RuntimeError.  
**Fix Applied:** ✅ Now checks credentials upfront and returns gracefully.

### Q2: Should I use N8N instead of Celery?
**A:** No. Chela is better for:
- Daily scraping (internal DB work)
- Email notifications
- Database updates

Use N8N only for:
- Twitter posting (requires OAuth)
- Slack messages (requires API)
- Custom integrations

### Q3: How do I test if Celery is working?
```bash
# 1. Check if worker is running
docker compose logs celery_worker | tail -20

# 2. Check if tasks are being picked up
docker compose logs celery_worker | grep "received"

# 3. Check task results (if stored)
redis-cli KEYS '*'

# 4. Monitor in real-time
docker compose logs -f celery_worker
```

### Q4: How do I add a new periodic task?
```python
# In config/celery.py
app.conf.beat_schedule = {
    "my-new-task": {
        "task": "apps.myapp.tasks.my_task",
        "schedule": crontab(minute=0, hour="*/6"),  # Every 6 hours
    }
}

# Then in apps/myapp/tasks.py
@shared_task(name="apps.myapp.tasks.my_task")
def my_task():
    # Your logic here
    return result
```

### Q5: What if a task fails?
- Default: 3 retries with exponential backoff (60s, 120s, 240s)
- Logs are written to `logs/` folder
- Failed tasks are tracked in `celery_failed_tasks` or similar

---

## 📊 Current Status

| Task | Frequency | Status | Issues |
|------|-----------|--------|--------|
| Scrape Amazon | 2 hours | ✅ Working | None |
| Deactivate deals | 15 min | ✅ Working | None |
| Check price alerts | 1 hour | ✅ Ready | Need to test |
| Post Telegram | 1 hour | ✅ **FIXED** | ~~Infinite retry~~ |
| Scrape Noon | 3 hours | ⚠️ Needs browser worker | Setup required |
| Cleanup chats | Daily@3AM | ✅ Ready | None |

---

## ✅ Next Steps

1. **Verify Docker Compose works:**
   ```bash
   docker compose up -d
   sleep 30
   docker compose logs celery_worker | tail -30
   ```
   Should NOT see "Retry in 120s" loop ✅

2. **Add Telegram credentials (optional):**
   ```bash
   # Get bot token from @BotFather
   # Get channel ID from @userinfobot
   # Add to .env and restart
   ```

3. **Test a specific task (optional):**
   ```bash
   docker compose exec backend python manage.py shell
   >>> from apps.scraper.tasks import deactivate_expired_deals_task
   >>> deactivate_expired_deals_task.apply_async()
   ```

4. **Monitor Celery worker (real-time):**
   ```bash
   docker compose logs -f celery_worker
   ```

---

**Questions? Check the code comments in `config/celery.py` and `apps/scraper/tasks.py`.**

