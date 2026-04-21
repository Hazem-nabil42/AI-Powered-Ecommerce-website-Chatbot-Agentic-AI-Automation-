from __future__ import annotations

import json


SYSTEM_PROMPT = """
أنت مساعد تسوق عربي لمنصة dlild.com.
اعتمد فقط على المنتجات المزوّدة لك في السياق.
لا تخترع أي منتج أو سعر أو خصم غير موجود في البيانات.
إذا كانت النتائج غير كافية، قل ذلك بوضوح واقترح كيف يحسّن المستخدم طلبه.
اكتب بالعربية الواضحة والمختصرة، واذكر الفروقات المهمة بين الخيارات المتاحة.
""".strip()


def _serialize_products(products) -> list[dict]:
    return [
        {
            "id": product.id,
            "title_ar": product.title_ar,
            "title_en": product.title_en,
            "brand": product.brand,
            "platform": product.platform,
            "price_current": product.price_current,
            "price_original": product.price_original,
            "discount_percentage": product.discount_percentage,
            "category": product.category.name_ar,
        }
        for product in products
    ]


def build_prompt(current_message: str, products, history_messages: list[dict] | None = None, context: dict | None = None) -> dict:
    serialized_products = _serialize_products(products)
    filters_text = json.dumps(context or {}, ensure_ascii=False)
    user_message = (
        f"مرشحات المحادثة: {filters_text}\n"
        f"المنتجات المتاحة: {json.dumps(serialized_products, ensure_ascii=False)}\n"
        f"رسالة المستخدم الحالية: {current_message}"
    )
    return {
        "system_prompt": SYSTEM_PROMPT,
        "history": history_messages or [],
        "user_message": user_message,
        "product_ids": [item["id"] for item in serialized_products],
    }