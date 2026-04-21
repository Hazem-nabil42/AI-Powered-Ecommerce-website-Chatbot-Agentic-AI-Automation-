from __future__ import annotations

import logging

import httpx
from django.conf import settings

from apps.analytics.models import NotificationDispatchLog
from apps.core.models import Product
from apps.scraper.services.notifications.templates import render_telegram_deal_message

logger = logging.getLogger(__name__)


class TelegramPublisher:
    """Sends a single deal to a Telegram channel."""

    def send_deal(self, product: Product) -> None:
        """Build and send a single deal to Telegram, log success.

        Creates a NotificationDispatchLog(STATUS_POSTED) on success.
        Raises on failure so the caller (Celery task) handles retries and failure logging.
        """
        if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHANNEL_ID:
            raise RuntimeError("Telegram credentials not configured")

        message = render_telegram_deal_message(
            product_title=product.title_ar,
            current_price_halala=product.price_current,
            original_price_halala=product.price_original,
            discount_percentage=product.discount_percentage,
            product_url=product.affiliate_url or product.source_url,
        )

        self._send_telegram_message(message)

        NotificationDispatchLog.objects.create(
            channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
            product_id=product.id,
            status=NotificationDispatchLog.STATUS_POSTED,
            payload_json={
                "product_id": product.id,
                "deal_status": product.deal_status,
                "price_current_halala": product.price_current,
                "price_original_halala": product.price_original,
                "discount_percentage": product.discount_percentage,
            },
        )

    def _send_telegram_message(self, text: str) -> bool:
        """Send a message to the configured Telegram channel.

        Uses the Telegram Bot API sendMessage endpoint.
        Credentials are loaded from environment variables via Django settings.
        """
        bot_token = settings.TELEGRAM_BOT_TOKEN
        channel_id = settings.TELEGRAM_CHANNEL_ID

        if not bot_token or not channel_id:
            return False

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

        with httpx.Client(timeout=10) as client:
            response = client.post(
                url,
                json={
                    "chat_id": channel_id,
                    "text": text,
                    "parse_mode": "HTML",
                    "disable_web_page_preview": False,
                },
            )
            response.raise_for_status()

        return True
