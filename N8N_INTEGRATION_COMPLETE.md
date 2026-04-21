# N8N Integration Complete Guide

## 🎯 Overview

Your N8N integration is fully configured and operational. This guide covers setup verification, testing, and troubleshooting.

---

## ✅ STEP 1: Verify N8N is Running

### Check Status
```bash
# Start all containers
docker compose up -d

# Verify N8N is running
docker compose ps | grep n8n

# Check N8N logs
docker compose logs n8n --tail=20
```

### Access N8N Dashboard
- **URL**: http://localhost:5678
- **Default**: No authentication required (first time setup)

---

## 🔑 STEP 2: Verify Configuration

### Check `.env` File
Your `.env` should contain:

```bash
# N8N Webhook Configuration
N8N_WEBHOOK_URL=http://localhost:5678/webhook-test/post-tweet
N8N_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Or use the simple endpoint
N8N_WEBHOOK_URL=http://n8n:5678/webhook/deals
```

### Find Your N8N API Key

**Method 1: Generate from N8N UI**
1. Open http://localhost:5678
2. Click **Settings** (⚙️) in the bottom-left
3. Go to **API Keys** tab
4. Click **Create API Key**
5. Copy the generated key
6. Add to `.env`:
   ```bash
   N8N_API_KEY=your_generated_key_here
   ```

**Method 2: Check Existing Key**
```bash
# If you already have a key, it should be set in .env
echo $N8N_API_KEY
```

---

## 🧪 STEP 3: Test the Integration

### Quick Test
```bash
# Run the comprehensive test suite
python test_n8n_integration.py
```

### Expected Output
```
✅ Webhook Connectivity: N8N service is reachable
✅ Webhook Payload Delivery: Webhook received payload (Status: 200)
✅ Multiple Price Scenarios: High Discount Deal, etc.
✅ Error Handling & Validation: Handled correctly
✅ N8N REST API Connectivity: N8N API accessible
✅ Webhook Latency & Performance: Average latency: 45.2ms

📊 TEST SUMMARY
✅ Passed:  6
❌ Failed:  0
📈 Success Rate: 100.0%
```

### Manual Test via cURL
```bash
# Test webhook with sample product
curl -X POST http://localhost:5678/webhook/deals \
  -H "Content-Type: application/json" \
  -d '{
    "id": 12345,
    "title": "منتج اختبار",
    "price": 199.99,
    "original_price": 299.99,
    "discount": 33,
    "link": "https://dlild.com/go/12345/",
    "image": "https://example.com/image.jpg",
    "platform": "amazon"
  }'
```

---

## 📡 STEP 4: Create Your First Workflow

### Example 1: Twitter Auto-Post Workflow

1. **Open N8N**: http://localhost:5678
2. **Create New Workflow**: Click "+ New" → "New Workflow"
3. **Add Webhook Trigger**:
   - Click "+" to add a node
   - Search and select "Webhook"
   - Method: POST
   - Path: `/webhook/deals`
   - Click "Listen" to activate

4. **Add Twitter/X Node**:
   - Click "+" after Webhook
   - Search "Twitter" or "X"
   - Authenticate with your Twitter/X credentials
   - Set up post template:
     ```
     🔥 عرض حصري: {{$json.title}}
     💰 السعر الآن: {{$json.price}} ر.س
     📉 خصم {{$json.discount}}%
     🔗 {{$json.link}}
     
     #عروض #shopping #السعودية
     ```

5. **Save & Activate**:
   - Click "Save"
   - Toggle "Active" switch (should be enabled)
   - Test by sending a webhook payload

### Example 2: Telegram Notification Workflow

1. **Add Webhook** (same as above)
2. **Add Telegram Node**:
   - Search "Telegram"
   - Add your Telegram Bot Token
   - Parse the payload and format message:
     ```
     🎁 منتج جديد متوفر!
     
     {{$json.title}}
     
     💵 السعر: {{$json.price}} ر.س
     📉 الخصم: {{$json.discount}}%
     
     👇 اشتري الآن
     {{$json.link}}
     ```

3. **Save & Test**

### Example 3: Send to Google Sheets

1. **Add Webhook**
2. **Add Google Sheets Node**:
   - Connect your Google account
   - Create/select spreadsheet
   - Add columns: Title, Price, Discount, Link, Platform, Date
   - Map webhook data to sheet columns

### Example 4: Email Digest

1. **Add Webhook**
2. **Add Email Node** (Gmail/SMTP):
   - To: your@email.com
   - Subject: `عرض جديد: {{$json.title}}`
   - Body: HTML formatted deal details

---

## 🔗 Backend Integration

### How N8N Receives Products

Your backend sends products to N8N automatically:

```python
# In apps/scraper/services/notifications/n8n_webhook.py
from apps.scraper.services.notifications.n8n_webhook import N8nNotifier

notifier = N8nNotifier()
notifier.send_deal(product)  # Automatically posts to N8N
```

### Trigger Points in Pipeline

Products are sent to N8N after:
1. ✅ Successfully scraped from Amazon/Noon
2. ✅ Passed validation (category, price, etc.)
3. ✅ Stored in database
4. ✅ Deal status is "active_deal" or "standard"

---

## 🎯 Advanced: Workflow Templates

### Template 1: Multi-Channel Distribution

```
Webhook [Receives Product]
    ↓
Condition [Check Discount > 30%?]
    ├→ YES → Twitter Post
    ├→ YES → Telegram Message
    ├→ YES → Email Digest
    ├→ YES → Google Sheets Log
    └→ NO → Only log to Sheets
```

### Template 2: Smart Category Routing

```
Webhook → Extract Category
    ↓
Switch [Based on Category]
    ├→ Electronics → Tech Telegram Channel
    ├→ Fashion → Fashion Twitter Account
    ├→ Food → Food Blog Post
    └→ Other → General Email
```

### Template 3: Price Alert Aggregation

```
Webhook → 
    ↓
Store in Airtable for tracking
    ↓
Check if price is historic low
    ↓
IF YES → Urgent notification to all channels
IF NO → Simple log entry
```

---

## 🛠️ Troubleshooting

### Issue: Webhook Not Receiving Data

**Solution 1: Check N8N is Running**
```bash
docker compose ps
# Should show n8n container as "Up"

docker compose logs n8n --tail=50
# Look for errors
```

**Solution 2: Verify Webhook URL**
```bash
# Check .env
grep N8N_WEBHOOK_URL .env

# Test connectivity
curl http://localhost:5678
# Should return N8N UI
```

**Solution 3: Check Backend Configuration**
```bash
# The backend sends to this URL automatically
# It's defined in apps/scraper/services/notifications/n8n_webhook.py
```

### Issue: Workflow Not Triggering

1. **Check Webhook is Listening**:
   - In N8N, go to the workflow
   - Webhook node should have "Listening" indicator
   - Path should be `/webhook/deals`

2. **Check Payload Format**:
   - Send test with `python test_n8n_integration.py`
   - In N8N, click "Test" to see latest received payload

3. **Check Node Connections**:
   - Verify all nodes are connected with blue lines
   - No disconnected Or "hanging" nodes

### Issue: API Key Authentication Failed

```bash
# If using API key for workflows
# Make sure it's set in environment
echo $N8N_API_KEY

# Or add to .env and restart containers
docker compose restart backend
```

### Issue: Webhook Returns 500 Error

1. **Check N8N Logs**:
   ```bash
   docker compose logs n8n | grep -i error
   ```

2. **Review Workflow Logic**:
   - Open N8N → Workflow
   - Check for runtime errors in red nodes
   - Fix mapping/conditions

3. **Test Simple Webhook First**:
   - Create minimal workflow: Webhook → No operation
   - Verify basic connectivity works

---

## 📊 Monitoring & Analytics

### View Webhook Execution Logs

1. Go to N8N Dashboard
2. Open any workflow
3. Click **Execution** tab
4. See all webhook triggers and results

### Check Backend Sending Logs

```bash
# View backend logs for N8N sends
docker compose logs backend | grep -i "n8n\|webhook"

# Example output:
# "Sent deal 12345 to n8n webhook"
# "Failed to send deal 12345 to n8n: Connection timeout"
```

### Monitor Workflow Success Rate

1. N8N Dashboard → Executions
2. Filter by workflow
3. Check success/failure ratio

---

## 🚀 Production Deployment

### Update Webhook URL for Production

```bash
# In docker-compose.yml (for Docker)
# or in your server environment

N8N_WEBHOOK_URL=https://your-n8n-domain.com/webhook/deals
```

### Secure Your Webhook

```python
# Optional: Add authentication to webhook
# In N8N workflow, add HTTP Basic Auth or API Key check

# Or use environment-specific URLs:
if ENV == "production":
    N8N_WEBHOOK_URL = "https://n8n.yourdomain.com/webhook/deals"
else:
    N8N_WEBHOOK_URL = "http://localhost:5678/webhook/deals"
```

---

## ✨ Quick Reference

| Task | Command |
|------|---------|
| Start N8N | `docker compose up -d n8n` |
| View N8N Logs | `docker compose logs n8n` |
| Test Webhook | `python test_n8n_integration.py` |
| Access Dashboard | http://localhost:5678 |
| Find API Key | N8N Settings → API Keys |
| Send Test Product | `curl -X POST http://localhost:5678/webhook/deals -d '{"id":1,"title":"Test"...}'` |

---

## 📚 Additional Resources

- **N8N Docs**: https://docs.n8n.io
- **Webhook Triggers**: https://docs.n8n.io/nodes/n8n-nodes-base.webhook/
- **Twitter Integration**: https://docs.n8n.io/nodes/n8n-nodes-base.twitter/
- **Telegram Integration**: https://docs.n8n.io/nodes/n8n-nodes-base.telegram/
- **Google Sheets**: https://docs.n8n.io/nodes/n8n-nodes-base.googlesheets/

---

## 🎯 Next Steps

1. ✅ Verify N8N is running
2. ✅ Run `python test_n8n_integration.py`
3. ✅ Create your first workflow
4. ✅ Test with sample products
5. ✅ Set up production workflows (Twitter, Telegram, Email, etc.)
6. ✅ Monitor execution logs

**Your N8N integration is ready to go! 🚀**
