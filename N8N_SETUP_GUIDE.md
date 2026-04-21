# N8N Workflow Integration Guide - dlild.com

## 📋 Table of Contents
1. [Quick Start](#quick-start)
2. [Architecture Overview](#architecture-overview)
3. [Building Workflows](#building-workflows)
4. [Connection Setup](#connection-setup)
5. [Example Workflows](#example-workflows)
6. [Troubleshooting](#troubleshooting)

---

## Quick Start

### 1. Start N8N Container
```bash
cd /c/Users/Demo401/Desktop/"Amazon scraping"

# Start all services including n8n
docker compose up -d n8n

# Verify N8N is running
docker compose logs n8n
```

### 2. Access N8N UI
```
http://localhost:5678
```

### 3. Add N8N_WEBHOOK_URL to .env
```bash
# Add to .env file
N8N_WEBHOOK_URL=http://n8n:5678/webhook/deals
```

### 4. Restart Services
```bash
docker compose restart backend celery_worker celery_beat
```

---

## Architecture Overview

### Current Integration Setup
```
Backend/Celery
    ↓ (send_deal)
N8nNotifier (apps/scraper/services/notifications/n8n_webhook.py)
    ↓ (HTTP POST)
N8N Webhook Node (http://n8n:5678/webhook/deals)
    ↓ (Process workflow)
External Services (Twitter, Telegram, Email, etc.)
```

### Payload Format (Sent to N8N)
```json
{
  "id": 12345,
  "title": "منتج اختبار",
  "price": 199.99,
  "original_price": 299.99,
  "discount": 33,
  "link": "https://dlild.com/go/12345/",
  "image": "https://example.com/image.jpg",
  "platform": "amazon"
}
```

---

## Building Workflows

### Step 1: Create Webhook Trigger
1. **In N8N UI**: Click "+ Add Node"
2. **Search**: Find "Webhook"
3. **Configure**:
   - **Method**: POST
   - **Path**: `/webhook/deals`
   - **Leave authentication empty** (or set credentials if needed)
   - **Save & Activate** the node

### Step 2: Add Processing Nodes

#### Option A: Filter by Platform
```
Webhook (Trigger)
    ↓
IF Condition: {{$json.platform}} === "amazon"
    ├─ TRUE → [Process for Amazon]
    └─ FALSE → [Process for Noon]
```

#### Option B: Calculate Discount Display
```
Function Node:
Return item({
  discount_label: `${item.discount}% خصم`,
  deal_status: item.discount > 50 ? 'hot_deal' : 'active_deal',
  formatted_price: `${item.price} ريال`
});
```

#### Option C: Filter by Discount Threshold
```
Set Node:
- Save only deals with discount >= 30%
- Skip if discount < 30%
```

### Step 3: Add Actions/Integrations

#### Twitter Integration
1. **Add Node**: Twitter
2. **Authenticate**: Connect your Twitter account
3. **Configure Tweet**:
   ```
   🔥 {{$json.discount}}% خصم على {{$json.title}}
   
   السعر: {{$json.price}} ريال (كان {{$json.original_price}})
   
   {{$json.link}}
   ```
4. **Set Schedule**: Control tweet frequency

#### Telegram Integration
1. **Add Node**: Telegram
2. **Enter Bot Token** (from `.env` if available)
3. **Configure Message**:
   ```
   <b>🛍️ عرض جديد!</b>
   
   {{$json.title}}
   
   💰 {{$json.price}} ريال
   💹 خصم {{$json.discount}}%
   
   <a href="{{$json.link}}">اشتري الآن</a>
   ```

#### Email Integration
1. **Add Node**: SendGrid / SMTP
2. **Configure**:
   - **From**: noreply@dlild.com
   - **To**: subscribers@dlild.com
   - **Subject**: `عرض جديد: {{$json.title}}`
   - **Body**: Use HTML template

#### Database Logger
1. **Add Node**: PostgreSQL
2. **Insert into deal_notifications table**:
   ```sql
   INSERT INTO deal_notifications 
   (product_id, status, sent_at) 
   VALUES 
   ({{$json.id}}, 'sent', NOW())
   ```

### Step 4: Add Error Handling

```
On Error Execute:
  - Log Error Node: Save to file
  - Send Slack/Email notification of failure
  - Set retry logic
```

### Step 5: Testing the Workflow

1. **In N8N**: Click "Test Workflow" button
2. **Or Send Manual Test**:
```bash
curl -X POST http://localhost:5678/webhook/deals \
  -H "Content-Type: application/json" \
  -d '{
    "id": 999,
    "title": "اختبار منتج",
    "price": 99.99,
    "original_price": 199.99,
    "discount": 50,
    "link": "https://dlild.com/go/999/",
    "image": "https://example.com/test.jpg",
    "platform": "amazon"
  }'
```

---

## Connection Setup

### Configure Backend to Send Deals

**File**: `apps/scraper/services/deal_lifecycle.py`

Add call to N8nNotifier:

```python
from apps.scraper.services.notifications.n8n_webhook import N8nNotifier

def deactivate_expired_deals():
    # ... existing code ...
    
    n8n = N8nNotifier()
    for active_deal in active_deals:
        # Send to N8N if deal matches criteria
        if active_deal.discount_percentage >= 30:
            n8n.send_deal(active_deal)
```

### Configure .env for N8N

```bash
# In .env file
N8N_WEBHOOK_URL=http://n8n:5678/webhook/deals
N8N_ENVIRONMENT=production
N8N_HOST=localhost  # Change to your domain in production
```

### Docker Networking Notes

**Inside Docker**:
- N8N: Use `http://n8n:5678` (internal network)
- Backend: Use `http://backend:8000`
- Database: Use `postgres://db:5432`

**From Outside Docker**:
- N8N: Use `http://localhost:5678`
- Backend: Use `http://localhost:8000`

---

## Example Workflows

### 1️⃣ Twitter Auto-Post Workflow

```
📥 Webhook (Trigger)
   ↓
🔀 IF: discount >= 50%
   ├─ YES:
   │   ❌ Delete Tweet (old high-discount offers)
   │   ↓
   │   📱 Send Tweet:
   │   🔥🔥 عرض مجلة! {{$json.discount}}% خصم
   │   {{$json.title}} - {{$json.price}} ريال
   │   {{$json.link}}
   │
   └─ NO: Skip
```

### 2️⃣ Multi-Channel Notification Workflow

```
📥 Webhook (Trigger)
   ↓
✂️ Split Items (if batch)
   ↓
📝 Logger (N8N log)
   ↓
🔀 Switch by Platform:
   ├─ Amazon:
   │   ├─ 📱 Telegram (Arabic message)
   │   ├─ 🐦 Twitter (with hashtags)
   │   └─ 💾 Save to Database
   │
   └─ Noon:
       ├─ 📧 Email subscribers
       ├─ 📱 Telegram (different formatting)
       └─ 💾 Save to Database
   ↓
✅ Mark as Processed
```

### 3️⃣ Smart Deal Ranking Workflow

```
📥 Webhook (Trigger)
   ↓
🔢 Function: Calculate Deal Score
   - discount_score = discount * 0.5
   - price_score = 100 - (price / max_price * 100)
   - final_score = discount_score + price_score
   ↓
🔀 IF: final_score >= 70
   ├─ YES: Send to "Hot Deals" channel
   └─ NO: Send to "Regular Deals" channel
   ↓
📱 Telegram/Twitter with ranking emoji
```

---

## Troubleshooting

### Issue: "Connection refused" to N8N
**Solution**:
```bash
# Check if N8N container is running
docker compose ps n8n

# View N8N logs
docker compose logs n8n --tail=50

# Restart N8N
docker compose restart n8n
```

### Issue: Webhook not receiving data
**Solution**:
```bash
# Check if backend can reach N8N
docker compose exec backend curl http://n8n:5678/webhook/ping

# Verify N8N webhook is active (should show "Workflow active")
# Check N8N UI: Click on Webhook node, should show "Listening"

# Test manually
curl -X POST http://localhost:5678/webhook/deals -H "Content-Type: application/json" \
  -d '{"id":1,"title":"test","price":10}'
```

### Issue: N8N not seeing database
**Solution**:
```bash
# Verify database connection in N8N
# In N8N UI: Credentials → New → PostgreSQL
# Use: db (hostname), dlild (database), postgres (user), root (password)

# Test from N8N container
docker compose exec n8n psql -h db -U postgres -d dlild
```

### Issue: Workflows keep crashing
**Solution**:
1. Add error handling nodes
2. Check logs: `docker compose logs n8n --tail=100`
3. Verify payload format matches expectations
4. Add condition to skip invalid data

### Issue: Rate limiting on Twitter/Telegram
**Solution**:
```
Add Delay Node between requests:
- Twitter: 60 second delay between tweets
- Telegram: 30 second delay between messages
- Email: Batch processing (max 10 per minute)
```

---

## Advanced Features

### 1. Cron-based Cleanup
```
Schedule Trigger (Every 6 hours)
   ↓
PostgreSQL Query: Delete old deal notifications (older than 30 days)
   ↓
Send notification: "Cleanup completed"
```

### 2. A/B Testing Messages
```
Webhook
   ↓
Function: Generate random variant (A or B)
   ↓
Variable A: "عرض حصري لك"
Variable B: "تنبيه الصفقة الساخنة"
   ↓
Send to 50% Twitter / 50% Telegram
```

### 3. Webhook Security & Rate Limiting
```
Add Authentication:
- Generate API key in N8N UI
- Send header: Authorization: Bearer {API_KEY}
- Add IP whitelist (only Docker network)

Add Rate Limiting:
- Max 100 webhooks per minute
- Queue excessive requests
```

---

## Monitoring & Analytics

### N8N Dashboard
- Workflow executions: `http://localhost:5678` (Executions tab)
- Error logs: View failed runs
- Execution statistics

### Backend Logs
```bash
# Monitor N8N webhook activity
docker compose logs backend --grep "N8n\|webhook" -f

# Check payload delivery
docker compose exec backend tail -f /app/logs/notifications.log
```

### Database Query
```bash
# View sent notifications
docker compose exec backend python manage.py shell
>>> from notification_models import DealNotification
>>> DealNotification.objects.filter(status='sent').count()
```

---

## Production Deployment

### 1. Update N8N Config for Production
```bash
# .env file
N8N_HOST=dlild.com
N8N_PROTOCOL=https
N8N_PORT=443
NODE_ENV=production
WEBHOOK_URL=https://dlild.com/n8n/
```

### 2. Add SSL/TLS
```
Use Nginx reverse proxy with SSL certificate
N8N → localhost:5678 (internal)
External → https://dlild.com/n8n → localhost:5678
```

### 3. Database Persistence
```
Volumes maintained in docker-compose for all N8N workflows
Auto-saved to: /home/node/.n8n (Docker volume)
```

---

## Quick Reference

### Useful Variables in Workflows
```
$json.id          → Product ID
$json.title       → Arabic product title
$json.price       → Current price in SAR
$json.discount    → Discount percentage
$json.link        → Transaction link
$json.platform    → "amazon" or "noon"
$now              → Current timestamp
$nodeExecutionData → Data from previous nodes
```

### Common Node Types
- **Webhook**: Receive incoming requests
- **IF**: Conditional branching
- **Function**: JavaScript code execution
- **PostgreSQL**: Database operations
- **HTTP Request**: Call external APIs
- **Slack/Twitter/Telegram**: Social media posting
- **Email**: Send emails (SendGrid/SMTP)
- **Delay**: Wait between operations
- **Logger**: Debug information

---

## Support & Resources

- **N8N Docs**: https://docs.n8n.io/
- **N8N Community**: https://community.n8n.io/
- **Workflow Templates**: https://n8n.io/workflows/
- **API Reference**: View in N8N UI (Credentials endpoint)

