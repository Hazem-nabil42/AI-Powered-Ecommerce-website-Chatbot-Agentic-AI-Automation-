from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import send_mail

from apps.analytics.models import NotificationDispatchLog
from apps.core.models import UserProductAlert
from apps.scraper.services.notifications.templates import (
    render_alert_email_body,
    render_alert_email_subject,
)

logger = logging.getLogger(__name__)


class EmailNotifier:
    """Sends Arabic-only email notifications for triggered price alerts."""

    def send_alert_notification(self, alert_id: int) -> dict:
        """Send an email notification for a triggered alert.

        Returns a dict with status ('sent' or 'failed') and metadata.
        """
        try:
            alert = (
                UserProductAlert.objects
                .select_related("user", "product")
                .get(id=alert_id)
            )
        except UserProductAlert.DoesNotExist:
            logger.warning("email_notifier.alert_not_found", extra={"product_id": str(alert_id)})
            return {"alert_id": alert_id, "status": "failed", "error": "Alert not found"}

        product = alert.product
        user = alert.user

        subject = render_alert_email_subject(product.title_ar)
        body = render_alert_email_body(
            product_title=product.title_ar,
            current_price_halala=product.price_current,
            target_price_halala=alert.target_price,
            product_url=product.affiliate_url or product.source_url,
        )

        payload = {
            "alert_id": alert_id,
            "user_id": user.id,
            "product_id": product.id,
            "current_price_halala": product.price_current,
            "target_price_halala": alert.target_price,
            "language_code": "ar",
            "channel": "email",
        }

        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@dlild.com"),
                recipient_list=[user.email],
                fail_silently=False,
            )

            NotificationDispatchLog.objects.create(
                channel=NotificationDispatchLog.CHANNEL_EMAIL,
                alert_id=alert_id,
                product_id=product.id,
                user_id=user.id,
                status=NotificationDispatchLog.STATUS_SENT,
                payload_json=payload,
            )

            logger.info(
                "email_notifier.sent",
                extra={"product_id": str(product.id), "run_id": "-"},
            )
            return {"alert_id": alert_id, "status": "sent"}

        except Exception as exc:
            error_msg = str(exc)[:1000]
            NotificationDispatchLog.objects.create(
                channel=NotificationDispatchLog.CHANNEL_EMAIL,
                alert_id=alert_id,
                product_id=product.id,
                user_id=user.id,
                status=NotificationDispatchLog.STATUS_FAILED,
                error_message=error_msg,
                payload_json=payload,
            )

            logger.error(
                "email_notifier.failed",
                extra={"product_id": str(product.id), "run_id": "-"},
            )
            return {"alert_id": alert_id, "status": "failed", "error": error_msg}
