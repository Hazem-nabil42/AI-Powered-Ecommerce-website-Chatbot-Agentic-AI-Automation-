from __future__ import annotations


def render_alert_email_subject(product_title: str) -> str:
    """Render Arabic email subject for a price alert notification."""
    return f"🔔 تنبيه سعر: {product_title}"


def render_alert_email_body(
    product_title: str,
    current_price_halala: int,
    target_price_halala: int,
    product_url: str,
) -> str:
    """Render Arabic email body for a price alert notification.

    Prices are converted from halalas to SAR for display.
    """
    current_sar = f"{current_price_halala / 100:.2f}"
    target_sar = f"{target_price_halala / 100:.2f}"

    return (
        f"مرحباً،\n\n"
        f"المنتج الذي تتابعه وصل للسعر المطلوب!\n\n"
        f"📦 المنتج: {product_title}\n"
        f"💰 السعر الحالي: {current_sar} ر.س\n"
        f"🎯 السعر المستهدف: {target_sar} ر.س\n\n"
        f"🔗 رابط المنتج: {product_url}\n\n"
        f"— فريق دليل"
    )


def render_telegram_deal_message(
    product_title: str,
    current_price_halala: int,
    original_price_halala: int | None,
    discount_percentage: int,
    product_url: str,
) -> str:
    """Render Arabic Telegram message for a newly active deal."""
    current_sar = f"{current_price_halala / 100:.2f}"
    lines = [
        f"🔥 عرض جديد!\n",
        f"📦 {product_title}",
        f"💰 السعر: {current_sar} ر.س",
    ]

    if original_price_halala is not None:
        original_sar = f"{original_price_halala / 100:.2f}"
        lines.append(f"💸 السعر الأصلي: {original_sar} ر.س")

    if discount_percentage > 0:
        lines.append(f"🏷️ خصم: {discount_percentage}%")

    lines.append(f"\n🔗 {product_url}")

    return "\n".join(lines)
