# N8N Pre-Built Workflow Templates

## 🚀 Quick Deploy Templates

### Template 1: Twitter Auto-Post Hot Deals

**Steps to Deploy:**
1. In N8N UI, click "New Workflow"
2. Add **Webhook** node → Set path to `/webhook/deals` → Activate
3. Add **Function** node with this code:
```javascript
return {
  ...item,
  tweet_text: `🔥 ${item.discount}% خصم على ${item.title}\n\n💰 ${item.price} ريال\n\n${item.link}`,
  should_post: item.discount >= 30
};
```
4. Add **IF Condition**: `{{$json.should_post}} === true`
5. Add **Twitter** node (if true):
   - Authenticate Twitter account
   - Tweet text: `{{$json.tweet_text}}`
6. **Save & Deploy**

---

### Template 2: Telegram Deals Notification

**For Telegram Bot Setup:**
```bash
# 1. Create bot with @BotFather on Telegram
# 2. Get bot token and channel ID
# 3. Add to .env:
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHANNEL_ID=@your_channel_name_here
```

**N8N Workflow:**
1. Add **Webhook** node
2. Add **Telegram** node:
   - Token: `{{env.TELEGRAM_BOT_TOKEN}}`
   - Channel: `{{env.TELEGRAM_CHANNEL_ID}}`
   - Message:
```
🛍️ <b>عرض جديد!</b>

{{$json.title}}

💰 السعر الحالي: <b>{{$json.price}} ريال</b>
🔴 السعر الأصلي: ~~{{$json.original_price}} ريال~~
📉 الخصم: <b>{{$json.discount}}%</b>

📱 المنصة: {{$json.platform}}

<a href="{{$json.link}}">🛒 اشتري الآن</a>
```

---

### Template 3: Email Digest (Daily/Weekly)

**N8N Workflow:**
1. Add **Schedule** node: "Every day at 9 AM"
2. Add **PostgreSQL** node:
```sql
SELECT * FROM core_product 
WHERE deal_status = 'active_deal' 
  AND created_at >= NOW() - INTERVAL '1 day'
ORDER BY discount_percentage DESC 
LIMIT 10;
```
3. Add **SendGrid** node or **SMTP**:
   - Template: Use HTML email template
   - Personalize for each subscriber

---

### Template 4: Filter & Route by Category

**Use Case:** Send different content to different channels

```
Webhook
   ↓
Function: Extract category
   ↓
Switch Node:
├─ Mobiles → Twitter (tech audience)
├─ Fashion → Instagram (style audience)  
├─ Home → Email (homeowners)
└─ Other → Telegram (general channel)
```

---

## 📊 Database Operations

### Save Deal to Custom Table

**PostgreSQL Node:**
```sql
INSERT INTO deal_notifications (
  product_id, 
  title, 
  discount, 
  sent_at, 
  platform
) VALUES (
  {{$json.id}},
  {{$json.title}},
  {{$json.discount}},
  NOW(),
  {{$json.platform}}
);
```

### Query High-Discount Deals

```sql
SELECT 
  id,
  title_ar,
  price_current,
  discount_percentage,
  created_at
FROM core_product
WHERE discount_percentage >= 50
  AND deal_status = 'active_deal'
ORDER BY discount_percentage DESC;
```

---

## 🔄 Advanced Patterns

### Error Handling Template

```
Main Flow
   ↓
[If Error] → Try Again (1st attempt)
   ├─ [Still Error] → Try Again (2nd attempt)
   │   └─ [Still Error] → Send Alert to Admin
   └─ [Success] → Continue
```

### Rate Limiting

```
Webhook
   ↓
Delay Node: {{Math.random() * 30000}} ms
   ↓
[Continue Processing]
```

---

## 🔌 API Integration Examples

### Call Backend API

**HTTP Request Node:**
- Method: `POST`
- URL: `http://backend:8000/api/deals/notify/`
- Headers: `Authorization: Bearer {{env.API_TOKEN}}`
- Body:
```json
{
  "product_id": "{{$json.id}}",
  "status": "promoted",
  "sent_to": ["twitter", "telegram"]
}
```

### Send to N8N Webhook from Backend

**Python Code (in your Celery task):**
```python
import httpx

def send_hot_deal_to_n8n(product):
    n8n_webhook = os.getenv("N8N_WEBHOOK_URL")
    
    payload = {
        "id": product.id,
        "title": product.title_ar,
        "price": product.price_current / 100,
        "original_price": product.price_original / 100 if product.price_original else None,
        "discount": product.discount_percentage,
        "link": f"https://dlild.com/go/{product.id}/",
        "image": product.image_url,
        "platform": product.platform
    }
    
    try:
        response = httpx.post(n8n_webhook, json=payload, timeout=10)
        response.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"N8N webhook failed: {e}")
        return False
```

---

## 🧪 Testing Workflows

### Test Webhook Locally

```bash
# Test from your computer
curl -X POST http://localhost:5678/webhook/deals \
  -H "Content-Type: application/json" \
  -d '{
    "id": 123,
    "title": "منتج اختبار لطيف",
    "price": 199.99,
    "original_price": 399.99,
    "discount": 50,
    "link": "https://dlild.com/go/123/",
    "image": "https://via.placeholder.com/300",
    "platform": "amazon"
  }' | jq .
```

### Debug Mode in N8N

1. Click on any node
2. Look for "Debug" or "Test" button
3. Run with test data
4. View execution history

---

## 📱 Platform-Specific Setup

### ✅ Twitter/X Integration
```
Steps:
1. N8N → Credentials → Twitter API v2
2. Create app at https://developer.twitter.com/
3. Get API keys and tokens
4. Add to N8N OAuth
5. In workflow: Select "Post Tweet"
```

### ✅ Telegram Integration
```
Steps:
1. Search @BotFather on Telegram
2. /newbot → Follow prompts → Get token
3. Create channel (or use existing)
4. Add bot as admin to channel
5. Get channel ID: @username → Convert to -100{channel_id}
6. In N8N: Add bot token and channel ID
```

### ✅ Email Integration
```
Option A - SendGrid:
1. Create account at sendgrid.com
2. Create API key
3. Add to N8N credentials

Option B - Gmail:
1. Enable 2FA on Gmail
2. Create App Password
3. Use Gmail SMTP settings in N8N

Option C - Self-hosted SMTP:
1. Use your server's SMTP settings
```

---

## 🎯 Automation Ideas

### Idea 1: Price Drop Alerts
```
Trigger: Product price changed
   ↓
Check: Was it a 20%+ drop?
   ↓
YES: Send urgent alert
NO: Add to daily digest
```

### Idea 2: Peak Hours Posting
```
Trigger: New hot deal available
   ↓
Check: Is it between 7-9 AM or 1-3 PM?
   ↓
YES: Post immediately
NO: Queue for peak hours
```

### Idea 3: Competitor Monitoring
```
Trigger: Hourly schedule
   ↓
Scrape competitor sites
   ↓
Compare prices with our deals
   ↓
Alert if we're not competitive
```

### Idea 4: User Engagement
```
Trigger: Daily
   ↓
Query: Most viewed products
   ↓
Create: Highlights post
   ↓
Send: To all channels
```

---

## 🔐 Security Best Practices

### 1. Webhook Security
```
N8N → Credentials → Add API Authentication
Select: API Key
Use in header: "X-API-Key: your_secret_key"
```

### 2. Secrets Management
```
Instead of hardcoding:
❌ "N8N_WEBHOOK_URL=http://n8n:5678/webhook/deals"

Use:
✅ env variables: {{env.N8N_WEBHOOK_URL}}
✅ N8N Credentials system
✅ Vault integration (for production)
```

### 3. Execution Logs
```
Enable audit logging for:
- All webhook executions
- All external API calls
- All database writes
- All social media posts
```

---

## 📈 Monitoring & Analytics

### Track Workflow Performance
```
Dashboard Node:
- Total webhooks received
- Successful sends to Twitter
- Failed Telegram sends
- Average execution time
- Peak hours
```

### Setup Alerts
```
IF: Error rate > 5%
   THEN: Send Slack message to #alerts
   
IF: Execution time > 30s
   THEN: Log warning
```

---

## 🚢 Production Checklist

- [ ] N8N container configured with persistent volumes
- [ ] Webhook authentication enabled
- [ ] Rate limiting configured
- [ ] Error handling in all workflows
- [ ] Database backups scheduled
- [ ] Monitoring/alerting setup
- [ ] SSL/TLS enabled
- [ ] API credentials stored in .env
- [ ] Workflow versions exported as backup
- [ ] Documentation updated
- [ ] Team trained on workflow management

---

## 📞 Support

**Need Help?**
1. Check N8N logs: `docker compose logs n8n --tail=100`
2. View workflow execution history in N8N UI
3. Test webhook manually with curl
4. Check backend logs: `docker compose logs backend`
5. Verify .env configuration

