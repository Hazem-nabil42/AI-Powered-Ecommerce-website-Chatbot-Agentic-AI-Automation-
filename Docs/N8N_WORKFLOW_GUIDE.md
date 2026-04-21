# N8N Integration Guide - Step-by-Step

## 🎯 Overview

Your Amazon Scraping project has 3 main N8N integration points:

1. **Telegram Deal Broadcasting** - Post deals to Telegram channel
2. **Social Media Posting** - Tweet/Instagram deals automatically
3. **Product Scraping Trigger** - Run scraper on schedule

---

## 📍 N8N Access

N8N is already running at: **http://localhost:5678**

Default credentials (if not set):
- Username: `admin@example.com`
- Password: `admin`

---

## 🔧 Step 1: Set Up API Credentials

### In N8N:

1. **Create HTTP Auth Credential**
   - Go to: **Credentials** (bottom left) → **New** → **HTTP Auth**
   - Name: `Backend API`
   - Username: (leave empty or use API key if implemented)
   - Password: (leave empty or use token from backend)
   - Base URL: `http://backend:8000` (if N8N running in Docker)
   - OR: `http://localhost:8000` (if running locally)

### In Backend (if needed):

```bash
docker exec dlild_backend python manage.py create_webhook_token --name n8n
# This creates a token to paste into N8N credentials
```

---

## 🔄 Workflow 1: Daily Telegram Deal Broadcaster

### Create New Workflow:

1. **Click "New Workflow"** and name it: `"Daily Telegram Deals"`

2. **Add Trigger - Schedule Node**
   - Node Type: **Schedule**
   - Settings:
     - Mode: `Cron`
     - Expression: `0 8 * * *` (8 AM daily)
   - Click **Add** to add this node

3. **Add Step 2 - HTTP Request (Get Active Deals)**
   - Node Type: **HTTP Request**
   - Method: `GET`
   - URL: `http://backend:8000/api/v1/products/?deal_status=active_deal&ordering=-discount_percentage&page_size=5`
   - Send Headers: No
   - Response Format: `JSON`
   - Copy Headers: No
   - Authentication: **None** (or add if you've set up auth)

4. **Add Step 3 - Item Lists (Loop Through Products)**
   - Node Type: **Item Lists**
   - Input: `{{ $json.results }}`
   - Split Into Items: YES
   - This creates a loop for each product

5. **Add Step 4 - Format Message (For Each Product)**
   - Node Type: **Set** or **Function**
   - Select: **Set** (Variable mode)
   - Add Variables:
     ```
     telegram_message = "🎉 {{ $json.title_ar || $json.title_en }}\n💰 {{ $json.price_current }} SR (was {{ $json.price_original }})\n💯 {{ $json.discount_percentage }}% OFF\n🏪 {{ $json.platform }}\n🔗 {{ $json.affiliate_url }}"
     ```

6. **Add Step 5 - Send to Telegram**
   - Node Type: **HTTP Request**
   - Method: `POST`
   - URL: `http://backend:8000/api/v1/scraper/webhook/telegram/`
   - Body (JSON):
     ```json
     {
       "title": "{{ $json.title_en }}",
       "price": {{ $json.price_current }},
       "discount": {{ $json.discount_percentage }},
       "image_url": "{{ $json.image_url }}",
       "affiliate_url": "{{ $json.affiliate_url }}"
     }
     ```
   - Headers (Add):
     - `Content-Type: application/json`
     - `Authorization: Bearer YOUR_WEBHOOK_TOKEN` (if implemented)

7. **Click Save & Activate**

### Testing:
- Click **Manual Trigger** to run immediately
- Check Telegram channel for message
- Check backend logs: `docker compose logs backend --tail=50`

---

## 🐦 Workflow 2: Twitter Deal Announcements

### Create New Workflow: `"Twitter Deal Poster"`

1. **Add Trigger - Schedule Node**
   - Expression: `0 10,14,18 * * *` (10 AM, 2 PM, 6 PM daily)

2. **Add Step 2 - HTTP Get Deals**
   - Same as Workflow 1, Step 3
   - URL: `http://backend:8000/api/v1/products/?deal_status=active_deal&page_size=1`
   - Take the first (best) deal

3. **Add Step 3 - Format Tweet**
   - Node Type: **Set**
   - Variables:
     ```
     tweet = "🔥 Hot Deal Alert! 🔥\n{{ $json.title_en }}\n💰 {{ $json.price_current }} SR (-{{ $json.discount_percentage }}%)\n{{ $json.affiliate_url }}\n\n#Shopping #Deals #AmazonSA"
     ```

4. **Add Step 4 - Post to Twitter**
   - Node Type: **Twitter**
   - Configure: Use existing Twitter credential or add new one
   - Tweet Text: `{{ $json.tweet }}`

### Alternative (if you don't have Twitter node):
   - Use **HTTP Request** to post via Twitter API
   - Requires: Twitter API credentials

---

## 📦 Workflow 3: Scheduled Product Scraping

### Create New Workflow: `"Hourly Product Scrape"`

1. **Add Trigger - Schedule Node**
   - Expression: `0 */4 * * *` (Every 4 hours)

2. **Add Step 2 - Trigger Backend Scraper**
   - Node Type: **HTTP Request**
   - Method: `POST`
   - URL: `http://backend:8000/api/v1/scraper/webhook/scrape/`
   - Body (JSON):
     ```json
     {
       "platform": "amazon",
       "category": "electronics",
       "min_discount": 20,
       "page_size": 50
     }
     ```

3. **Add Step 3 - Wait for Task (Optional)**
   - Node Type: **Wait**
   - Wait: `2 seconds`
   - (Backend processes async, but initial response comes fast)

4. **Add Step 4 - Log Result**
   - Node Type: **Function**
   - JavaScript:
     ```javascript
     return [
       {
         status: "success",
         timestamp: new Date().toISOString(),
         message: `Scrape triggered at ${new Date().toLocaleTimeString()}`
       }
     ];
     ```

5. **Add Step 5 - Slack Notification (Optional)**
   - Node Type: **Slack**
   - Select Channel: `#scraping-logs`
   - Message: `Scraper activated. New deals incoming! 🤖`

---

## 🔗 Webhook: Accept N8N Requests at Backend

To allow N8N to send data TO your backend chat:

### Create Workflow: `"Chat Webhook Receiver"`

1. **Add Trigger - Webhook**
   - Node Type: **Webhook**
   - HTTP Method: `POST`
   - Path: `/n8n-deals`
   - Authentication: **None** (or add Basic Auth)
   - Copy URL (you'll need this in backend)

2. **Add Step 2 - Send to Chat API**
   - Node Type: **HTTP Request**
   - Method: `POST`
   - URL: `http://backend:8000/api/v1/assistant/conversations/{{ $json.conversation_id }}/messages/`
   - Body (JSON):
     ```json
     {
       "content": "N8N Alert: {{ $json.deal_title }} is now available at {{ $json.price }} SR with {{ $json.discount }}% discount!"
     }
     ```

3. **Add Step 3 - Return Success**
   - Node Type: **Respond to Webhook**
   - Status Code: `200`
   - Response Body:
     ```json
     {
       "status": "message_sent",
       "message_id": "{{ $json.id }}"
     }
     ```

---

## 📊 Monitoring N8N Workflows

### View Execution History:
1. Click on workflow name
2. Click **Executions** tab (top right)
3. See all past runs with status

### Debugging Errors:
1. Click on failed execution
2. Expand the node to see error
3. Common issues:
   - **ECONNREFUSED**: Backend not running
   - **401 Unauthorized**: Wrong authentication
   - **Invalid URL**: Check Docker vs localhost URLs

### Health Checks:
```bash
# Check N8N is running
curl http://localhost:5678/health

# Check backend can reach N8N
docker exec dlild_backend curl http://n8n:5678/health
```

---

## 🚨 Error Recovery

### If Workflow Fails:

1. **Check N8N Logs**
   ```bash
   docker compose logs n8n --tail=100
   ```

2. **Check Backend Logs**
   ```bash
   docker compose logs backend --tail=100
   ```

3. **Test Endpoints Manually**
   ```bash
   # Test if backend is reachable
   curl http://localhost:8000/api/v1/products/?page_size=1
   
   # Test if webhook is running
   curl http://localhost:5678/health
   ```

4. **Reset N8N (if stuck)**
   ```bash
   docker compose restart n8n
   # Wait 30 seconds for it to start
   sleep 30
   curl http://localhost:5678/health
   ```

---

## 💾 Backup & Export Workflows

### Export Workflow:
1. In workflow editor → **Menu** (3 dots) → **Download**
2. Saves as `.json` file

### Import Workflow:
1. Click **New Workflow** → **Menu** → **Upload**
2. Select the `.json` file
3. Edit URLs to match your environment

### Backup All Workflows:
```bash
# In N8N UI, export key workflows to JSON
# Store in version control (e.g., /config/n8n-workflows/)
```

---

## 📝 Production Checklist

Before going live:

- [ ] Test each workflow manually
- [ ] Verify Telegram/Twitter credentials are correct
- [ ] Set up proper error handling (Slack alerts)
- [ ] Configure retry logic for failed tasks
- [ ] Set up monitoring/logging
- [ ] Backup N8N database
- [ ] Document all custom mappings
- [ ] Set up rate limiting to avoid API abuse

---

## 🎓 Example: Complete Deal Flow

```
N8N Workflow Trigger
    ↓
Get Products from Backend (HTTP GET)
    ↓
Filter by discount > 30%
    ↓
Loop Each Product
    ├─ Format Message
    ├─ Post to Telegram (HTTP POST)
    ├─ Post to Twitter (Twitter API)
    └─ Send to Chat (HTTP POST)
    ↓
Log Success/Error
    ↓
Send Slack Alert to Dev Team
```

---

## 📞 Troubleshooting

| Problem | Solution |
|---------|----------|
| Webhook timeout | Increase timeout in HTTP node to 30s |
| "Cannot reach backend" | Use service name `http://backend:8000` in Docker |
| Rate limit exceeded | Add wait nodes between requests (2-5 sec) |
| Telegram not receiving | Check `TELEGRAM_BOT_TOKEN` in Django settings |
| Workflow stuck | Click **Stop Execution** then **Retry** |
| Data looks wrong | Check date/timezone format matches backend |

---

## 🔐 Security Notes

1. **Never store tokens in N8N UI** - Use N8N's Credential system
2. **Webhook authentication** - Add validation header to prevent unauthorized access
3. **API rate limiting** - Add delay nodes to avoid overwhelming backend
4. **Data privacy** - Don't log sensitive API keys to console
5. **HTTPS in production** - Use `https://` URLs when deployed

---

## ✅ You're Ready!

Your N8N is connected and ready to automate:
✅ Daily deal broadcasting to Telegram
✅ Social media posting
✅ Product scraping on schedule
✅ Chat bot integration

Start with the **Daily Telegram Deals** workflow first, then expand to other integrations!

