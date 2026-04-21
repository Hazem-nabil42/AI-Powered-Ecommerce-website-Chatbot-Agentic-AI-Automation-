"""
Factory classes for all 17 models used across the test suite.

All factories use DjangoModelFactory with sensible defaults.
Prices are stored in halalas (integer, ×100) — e.g. 19999 = 199.99 SAR.
"""

from __future__ import annotations

import factory
from django.utils import timezone

from apps.ai_assistant.models import (
    AssistantConversation,
    AssistantMessage,
    AssistantRateLimit,
)
from apps.analytics.models import (
    AffiliateClickEvent,
    AffiliatePlatformSettings,
    NotificationDispatchLog,
    NotificationRunMetrics,
)
from apps.core.models import (
    AdminAuditLog,
    Category,
    Favorite,
    PriceHistory,
    Product,
    ProductImage,
    User,
    UserProductAlert,
)
from apps.scraper.models import IngestionRun, IngestionRunItem, ReviewQueue


# ---------------------------------------------------------------------------
# Core factories
# ---------------------------------------------------------------------------


class CategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Category
        django_get_or_create = ("slug",)

    name_ar = factory.Sequence(lambda n: f"فئة {n}")
    slug = factory.Sequence(lambda n: f"category-{n}")
    is_active = True


class ProductFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Product

    category = factory.SubFactory(CategoryFactory)
    platform = "amazon"
    source_product_id = factory.Sequence(lambda n: f"B{n:09d}")
    source_url = factory.LazyAttribute(
        lambda o: f"https://amazon.sa/dp/{o.source_product_id}"
    )
    affiliate_url = None
    title_ar = factory.Sequence(lambda n: f"منتج تجريبي {n}")
    title_en = factory.Sequence(lambda n: f"Test Product {n}")
    description_ar = None
    brand = "BrandX"
    currency = "SAR"
    price_current = 19999  # 199.99 SAR
    price_original = 24999  # 249.99 SAR
    discount_percentage = 20
    deal_status = Product.DEAL_ACTIVE
    deal_expires_at = None
    rating_value = 4.5
    rating_count = 1234
    image_url = "https://example.com/img.jpg"
    image_alt_text = None
    slug = factory.Sequence(lambda n: f"product-{n}")
    extraction_meta = factory.LazyFunction(dict)


class PriceHistoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PriceHistory

    product = factory.SubFactory(ProductFactory)
    ingestion_run = None
    price_current = 19999
    price_original = 24999
    discount_percentage = 20
    deal_status = Product.DEAL_ACTIVE
    deal_expires_at = None


class ProductImageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ProductImage

    product = factory.SubFactory(ProductFactory)
    url = factory.Sequence(lambda n: f"https://example.com/img-{n}.jpg")
    alt_text = None
    sort_order = 0


# ---------------------------------------------------------------------------
# User factories
# ---------------------------------------------------------------------------


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.Sequence(lambda n: f"user{n}@example.com")
    is_active = True
    is_staff = False

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        password = kwargs.pop("password", "testpass123!")
        obj = model_class.objects.create_user(*args, password=password, **kwargs)
        return obj


class AdminUserFactory(UserFactory):
    is_staff = True
    is_superuser = True
    username = factory.Sequence(lambda n: f"admin{n}")
    email = factory.Sequence(lambda n: f"admin{n}@example.com")


class FavoriteFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Favorite

    user = factory.SubFactory(UserFactory)
    product = factory.SubFactory(ProductFactory)


class PriceAlertFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = UserProductAlert

    user = factory.SubFactory(UserFactory)
    product = factory.SubFactory(ProductFactory)
    target_price = 15000  # 150.00 SAR
    is_active = True


# ---------------------------------------------------------------------------
# AI Assistant factories
# ---------------------------------------------------------------------------


class ConversationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AssistantConversation

    user = factory.SubFactory(UserFactory)
    session_id = None
    title = factory.Sequence(lambda n: f"Conversation {n}")
    context_json = factory.LazyFunction(dict)
    model_used = "gemini-2.0-flash"
    total_tokens = 0
    is_closed = False


class MessageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AssistantMessage

    conversation = factory.SubFactory(ConversationFactory)
    role = AssistantMessage.ROLE_USER
    content = "مرحبا"
    product_ids_context = factory.LazyFunction(list)
    tokens_in = None
    tokens_out = None
    latency_ms = None
    status = AssistantMessage.STATUS_COMPLETED


class RateLimitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AssistantRateLimit

    user = factory.SubFactory(UserFactory)
    ip_address = None
    date = factory.LazyFunction(lambda: timezone.now().date())
    request_count = 0
    tokens_used = 0


class AnonymousRateLimitFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AssistantRateLimit

    user = None
    ip_address = "127.0.0.1"
    date = factory.LazyFunction(lambda: timezone.now().date())
    request_count = 0
    tokens_used = 0


# ---------------------------------------------------------------------------
# Scraper factories
# ---------------------------------------------------------------------------


class IngestionRunFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = IngestionRun

    source = "amazon"
    category_slug = "electronics"
    status = IngestionRun.STATUS_RUNNING
    stats_json = factory.LazyFunction(dict)


class IngestionRunItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = IngestionRunItem

    run = factory.SubFactory(IngestionRunFactory)
    platform = "amazon"
    source_product_id = factory.Sequence(lambda n: f"B{n:09d}")
    outcome = IngestionRunItem.OUTCOME_CREATED
    error_details = factory.LazyFunction(dict)


class ReviewQueueFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ReviewQueue

    run = factory.SubFactory(IngestionRunFactory)
    platform = "amazon"
    source_product_id = factory.Sequence(lambda n: f"B{n:09d}")
    reason_code = "unknown_category"
    reason_detail = "Source category could not be mapped"
    payload_json = factory.LazyFunction(dict)
    status = ReviewQueue.STATUS_PENDING


# ---------------------------------------------------------------------------
# Analytics factories
# ---------------------------------------------------------------------------


class AffiliatePlatformSettingsFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AffiliatePlatformSettings
        django_get_or_create = ("platform",)

    platform = "amazon"
    affiliate_tag = "test-affiliate-20"
    commission_json = factory.LazyFunction(dict)
    is_active = True


class AffiliateClickEventFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AffiliateClickEvent

    platform = "amazon"
    source_product_id = factory.Sequence(lambda n: f"B{n:09d}")
    affiliate_tag = "test-affiliate-20"
    referrer = "https://example.com"


class NotificationDispatchLogFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = NotificationDispatchLog

    channel = NotificationDispatchLog.CHANNEL_EMAIL
    alert_id = factory.Sequence(lambda n: n)
    product_id = factory.Sequence(lambda n: n)
    user_id = factory.Sequence(lambda n: n)
    status = NotificationDispatchLog.STATUS_SENT
    retry_count = 0
    error_message = None
    payload_json = factory.LazyFunction(dict)


class NotificationRunMetricsFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = NotificationRunMetrics

    run_type = "alert_check"
    started_at = factory.LazyFunction(timezone.now)
    completed_at = None
    alerts_evaluated = 100
    alerts_triggered = 10
    emails_sent = 10
    emails_failed = 0
    telegram_posts_sent = 0
    telegram_posts_failed = 0


# ---------------------------------------------------------------------------
# Admin / Audit factories
# ---------------------------------------------------------------------------


class AdminAuditLogFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = AdminAuditLog

    actor = factory.SubFactory(AdminUserFactory)
    action = "approve"
    target_type = "ReviewQueue"
    target_id = factory.Sequence(lambda n: str(n))
    before_state = factory.LazyFunction(dict)
    after_state = factory.LazyFunction(dict)
