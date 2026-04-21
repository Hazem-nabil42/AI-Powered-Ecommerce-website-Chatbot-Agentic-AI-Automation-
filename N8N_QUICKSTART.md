# N8N Quick Start Checklist

## ✅ Initial Setup (5 minutes)

```bash
# Step 1: Update .env file
echo "N8N_WEBHOOK_URL=http://n8n:5678/webhook/deals" >> .env

# Step 2: Start containers
docker compose up -d

# Step 3: Wait for N8N to start (30-45 seconds)
sleep 45

# Step 4: Verify N8N is running
curl http://localhost:5678

# Step 5: Check N8N logs
docker compose logs n8n --tail=20
```

## 🎯 Build Your First Workflow (10 minutes)

1. **Open N8N**: http://localhost:5678
2. **Click "New Workflow"**
3. **Add Webhook Node**:
   - Search "Webhook"
   - Method: POST
   - Path: `/webhook/deals`
   - Click "Listen" button
   - Save
4. **Add Twitter Node** (or Telegram):
   - Search "Twitter" / "Telegram"
   - Click authenticate
   - Select account
   - In tweet text: `{{$json.title}} - {{$json.price}} ريال - {{$json.link}}`
5. **Connect Webhook to Twitter**:
   - Drag line from Webhook output → Twitter input
6. **Save & Activate**
   - Click "Save" button
   - Toggle "Active" switch ON
7. **Test**:
   - Click "Test Workflow"
   - Or use curl command below

## 🧪 Test Your Workflow

```bash
# Send test data to webhook
curl -X POST http://localhost:5678/webhook/deals \
  -H "Content-Type: application/json" \
  -d '{
    "id": 999,
    "title": "جهاز اختبار رائع",
    "price": 149.99,
    "original_price": 299.99,
    "discount": 50,
    "link": "https://dlild.com/go/999/",
    "image": "https://via.placeholder.com/300",
    "platform": "amazon"
  }'

# Check if it worked:
# - Look at N8N UI "Executions" tab
# - Check Twitter/Telegram for posted message
# - View backend logs: docker compose logs backend | grep -i webhook
```

## 🔄 Common First Workflows

### Option A: Tweet Every Deal
```
Webhook → Filter (discount > 0) → Twitter → Save to DB
```

### Option B: Telegram Notifications
```
Webhook → Telegram → Log → Done
```

### Option C: Email Digest
```
Webhook → Accumulate in DB → Schedule (Daily 9AM) → Email → Done
```

## 📊 Monitor Your Workflow

```bash
# Watch N8N logs
docker compose logs n8n -f

# Watch backend webhook calls
docker compose logs backend | grep -i webhook

# Check execution history in N8N UI:
# Executions tab → View successful/failed runs
```

## ⚠️ Troubleshooting

### Problem: "Connection refused"
```bash
docker compose restart n8n
sleep 10
curl http://localhost:5678
```

### Problem: Webhook not receiving data
```bash
# Check webhook is active (green indicator in N8N)
# Check path matches: /webhook/deals

# Test manually:
curl http://localhost:5678/webhook/deals/test
# Should return: {"message":"Webhook is active"}
```

### Problem: N8N can't connect to Twitter/Telegram
```bash
# Check credentials are entered correctly in N8N UI
# Clear browser cache: Ctrl+Shift+Delete
# Authenticate again
```

### Problem: Workflow keeps failing
```
1. Open workflow in N8N
2. Click on failing node
3. Look at error at bottom
4. Add IF statement to skip invalid data
5. Add error handling node
```

## 🚀 Next Steps After First Workflow

1. **Add another channel** (Twitter + Telegram)
2. **Add filtering** (only deals > 30% discount)
3. **Add formatting** (better emoji, HTML, Arabic)
4. **Add scheduling** (peak hours, daily digest)
5. **Add database tracking** (log what was sent)
6. **Add error alerts** (send Slack if something fails)

## 📚 Files to Reference

- **Setup Guide**: `N8N_SETUP_GUIDE.md` (complete documentation)
- **Templates**: `N8N_TEMPLATES.md` (copy-paste ready workflows)
- **Current Integration**: `apps/scraper/services/notifications/n8n_webhook.py`

## 🎓 Learn More

- **N8N Documentation**: https://docs.n8n.io/
- **This Project's N8N Config**: See docker-compose.yml (n8n service)
- **Example Workflows**: N8N_TEMPLATES.md in this repo

## 💡 Pro Tips

✅ **Reuse workflows**: Save as template in N8N
✅ **Test in small**: Start with one channel, add others
✅ **Monitor execution**: Check "Executions" tab regularly
✅ **Debug mode**: Use Function node to console.log() data
✅ **Backup**: Export workflow JSON regularly

---

**Start now**: Open http://localhost:5678 and click "New Workflow" 🚀
