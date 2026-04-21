import os
import httpx
import logging

logger = logging.getLogger(__name__)

class N8nNotifier:
    def __init__(self):
        self.webhook_url = os.environ.get("N8N_WEBHOOK_URL", "http://n8n:5678/webhook/deals")
        
    def send_deal(self, product):
        """Send deal payload to n8n webhook for Twitter/other automations."""
        try:
            payload = {
                "id": product.id,
                "title": product.title_ar or product.title_en,
                "price": product.price_current / 100 if product.price_current else 0,
                "original_price": product.price_original / 100 if product.price_original else 0,
                "discount": product.discount_percentage,
                "link": f"https://dlild.com/go/{product.id}/",
                "image": product.image_url,
                "platform": product.platform
            }
            response = httpx.post(self.webhook_url, json=payload, timeout=10.0)
            response.raise_for_status()
            logger.info("Sent deal %s to n8n webhook", product.id)
            return True
        except Exception as e:
            logger.warning("Failed to send deal %s to n8n: %s", product.id, str(e))
            return False
