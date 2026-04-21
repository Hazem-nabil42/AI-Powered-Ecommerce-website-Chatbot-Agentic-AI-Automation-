from __future__ import annotations

import logging

from apps.analytics.models import NotificationDispatchLog

logger = logging.getLogger(__name__)


def has_been_notified(alert_id: int, channel: str = NotificationDispatchLog.CHANNEL_EMAIL) -> bool:
    """Check if a successful notification has already been sent for this alert.

    Returns True if a 'sent' dispatch log exists, preventing duplicate sends.
    """
    return NotificationDispatchLog.objects.filter(
        alert_id=alert_id,
        channel=channel,
        status=NotificationDispatchLog.STATUS_SENT,
    ).exists()


def has_been_posted(product_id: int) -> bool:
    """Check if a product has already been posted to Telegram in this cycle.

    Returns True if a 'posted' dispatch log exists for this product on the
    telegram channel.
    """
    return NotificationDispatchLog.objects.filter(
        product_id=product_id,
        channel=NotificationDispatchLog.CHANNEL_TELEGRAM,
        status=NotificationDispatchLog.STATUS_POSTED,
    ).exists()
