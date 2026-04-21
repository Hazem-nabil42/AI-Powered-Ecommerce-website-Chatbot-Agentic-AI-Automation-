# 🚀 N8N Quick Setup - Create Your First Webhook

## Step 1: Open N8N Dashboard
Navigate to: **http://localhost:5678**

## Step 2: Create a New Workflow

1. Click **"Files"** in the left sidebar
2. Click **"New"** → **"New workflow"**
3. You'll see a blank canvas

## Step 3: Add a Webhook Node

1. Click the **"+"** button in the center
2. Search for **"Webhook"**
3. Select the **Webhook** node
4. In the settings panel on the right:
   - **Method**: Select **POST**
   - **Path**: Enter `/webhook/deals`
   - Click the orange **"Listen"** button

The node should now show a blue indicator saying it's listening.

## Step 4: Add an Action Node (Optional)

For testing, you can add a simple logging node:

1. Click **"+"** after the Webhook node
2. Search for **"Item Lists"** or **"No Operation"** (just to capture data)
3. Connect it to the webhook

Or add a real action like:
- **Send Email**: Click "+" → Search "Send Email" → Configure
- **Send to Telegram**: Click "+" → Search "Telegram" → Configure
- **Log to Google Sheets**: Same process

## Step 5: Save the Workflow

1. Press **Ctrl+S** or click the save icon (💾)
2. Give it a name like: **"Product Deal Webhook"**
3. Click **Save**

## Step 6: Activate the Workflow

1. Look for the **toggle switch** in the top-right corner
2. Click to **turn it ON** (should turn green and say "Active")
3. It will now listen for webhooks

## Step 7: Test the Webhook

Now run the test script again:

```bash
python test_n8n_integration.py
```

Or use curl:

```bash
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

## ✅ What You Should See

In N8N:
- Webhook node should show "Execution successful" 
- You'll see incoming data in the "Inputs" panel
- Any connected nodes will process the data

In terminal:
```
✅ Webhook received payload (Status: 200)
```

## 📝 Visual Guide

```
Your Backend App
        ↓
   (sends product)
        ↓
http://localhost:5678/webhook/deals
        ↓
    [Webhook Node] ← Path must match!
        ↓
   [Your Action Node]
        ↓
   (Twitter/Telegram/Email/etc)
```

## 🎯 Real Workflow Template

Here's a complete workflow template you can copy:

### Name: "Auto-Post Deals to Twitter"

**Nodes:**
1. **Webhook**
   - Method: POST
   - Path: `/webhook/deals`

2. **Twitter/X** (optional - if you want to post to Twitter)
   - Tweet text:
   ```
   🔥 عرض جديد متاح الآن!
   {{$json.title}}
   
   💰 السعر: {{$json.price}} ر.س
   📉 الخصم: {{$json.discount}}%
   
   {{$json.link}}
   ```

3. **Google Sheets** (optional - keep a log)
   - Append row with: Title, Price, Discount, Link, Timestamp

4. **Telegram** (optional - send to channel)
   - Message:
   ```
   🎁 منتج جديد!
   {{$json.title}}
   
   السعر: {{$json.price}} ر.س
   الخصم: {{$json.discount}}%
   ```

## 🆘 Troubleshooting

### "Webhook not registered" Error (404)

**Solution**: Make sure the workflow is **ACTIVE**
- Look for green "Active" toggle in top-right
- If it's off, click to turn it on

### "The workflow must be active"

**Same solution** - toggle the workflow active

### Still Getting 404?

1. Check the path matches exactly: `/webhook/deals`
2. Make sure webhook node "Listen" button was clicked
3. Refresh N8N page (F5)
4. Check workflow is saved (Ctrl+S)

### Webhook Receives Data but No Action Happens

- Check that action nodes (Twitter, Email, etc) are properly connected
- Look for red error indicators in the workflow
- Click on the error node to see the error message

## 🎬 Next Steps

1. ✅ Create webhook node with path `/webhook/deals`
2. ✅ Add action node (Twitter/Telegram/Email/Google Sheets)
3. ✅ Activate workflow (green toggle)
4. ✅ Test with `python test_n8n_integration.py`
5. ✅ Your backend will automatically send products!

---

**Your N8N is ready! 🎉 Once you set up the workflow above, the integration is complete.**
