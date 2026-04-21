import os
from pathlib import Path

import pytest
from rest_framework.test import APIClient

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.test")


@pytest.fixture
def sample_raw_product() -> dict:
    return {
        "asin": "B012345678",
        "title": "منتج تجريبي",
        "price_current": "199.99",
        "price_original": "249.99",
        "image": "https://example.com/image.jpg",
        "source_url": "https://amazon.sa/dp/B012345678",
        "category_label": "إلكترونيات",
        "brand": "BrandX",
        "rating": "4.6",
        "rating_count": "1234",
        "latency_ms": 200,
    }


@pytest.fixture
def output_dir(tmp_path: Path) -> Path:
    return tmp_path / "output"


# ---------------------------------------------------------------------------
# Factory fixtures — imported from tests/factories.py
# ---------------------------------------------------------------------------

from tests.factories import (  # noqa: E402
    AdminAuditLogFactory,
    AdminUserFactory,
    AffiliateClickEventFactory,
    AffiliatePlatformSettingsFactory,
    AnonymousRateLimitFactory,
    CategoryFactory,
    ConversationFactory,
    FavoriteFactory,
    IngestionRunFactory,
    IngestionRunItemFactory,
    MessageFactory,
    NotificationDispatchLogFactory,
    NotificationRunMetricsFactory,
    PriceAlertFactory,
    PriceHistoryFactory,
    ProductFactory,
    ProductImageFactory,
    RateLimitFactory,
    ReviewQueueFactory,
    UserFactory,
)


@pytest.fixture
def category(db):
    return CategoryFactory()


@pytest.fixture
def product(db, category):
    return ProductFactory(category=category)


@pytest.fixture
def standard_product(db, category):
    return ProductFactory(
        category=category,
        deal_status="standard",
        price_original=None,
        discount_percentage=0,
    )


@pytest.fixture
def user(db):
    return UserFactory()


@pytest.fixture
def admin_user(db):
    return AdminUserFactory()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def authenticated_client(db, user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def admin_client(db, admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    return client


@pytest.fixture
def conversation(db, user):
    return ConversationFactory(user=user)


@pytest.fixture
def ai_message(db, conversation):
    return MessageFactory(conversation=conversation, role="assistant")


@pytest.fixture
def ingestion_run(db):
    return IngestionRunFactory()


@pytest.fixture
def price_alert(db, user, product):
    return PriceAlertFactory(user=user, product=product)


@pytest.fixture
def favorite(db, user, product):
    return FavoriteFactory(user=user, product=product)
