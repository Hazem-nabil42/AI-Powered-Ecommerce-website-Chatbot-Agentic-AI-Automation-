"""
T233 — Affiliate models tests.

Tests for AffiliatePlatformSettings and AffiliateClickEvent models:
- AffiliatePlatformSettings created correctly with defaults
- is_active flag controls visibility
- unique platform constraint
- AffiliateClickEvent stores all required fields
- clicked_at auto-set
- referrer can be null
"""

from __future__ import annotations

import pytest

from apps.analytics.models import AffiliateClickEvent, AffiliatePlatformSettings
from tests.factories import AffiliateClickEventFactory, AffiliatePlatformSettingsFactory


pytestmark = pytest.mark.django_db


class TestAffiliatePlatformSettings:
    def test_creates_with_correct_fields(self):
        settings = AffiliatePlatformSettingsFactory(
            platform="amazon", affiliate_tag="my-tag-20", is_active=True
        )
        assert settings.platform == "amazon"
        assert settings.affiliate_tag == "my-tag-20"
        assert settings.is_active is True

    def test_commission_json_defaults_to_empty_dict(self):
        settings = AffiliatePlatformSettingsFactory()
        assert settings.commission_json == {}

    def test_commission_json_stores_data(self):
        settings = AffiliatePlatformSettingsFactory(
            commission_json={"default": 5.0, "electronics": 8.0}
        )
        settings.refresh_from_db()
        assert settings.commission_json["electronics"] == 8.0

    def test_is_active_defaults_to_true(self):
        settings = AffiliatePlatformSettingsFactory()
        assert settings.is_active is True

    def test_platform_unique_constraint(self):
        from django.db import IntegrityError

        AffiliatePlatformSettingsFactory(platform="noon")
        with pytest.raises(IntegrityError):
            AffiliatePlatformSettings.objects.create(
                platform="noon",
                affiliate_tag="other-tag",
            )

    def test_updated_at_auto_set(self):
        settings = AffiliatePlatformSettingsFactory()
        assert settings.updated_at is not None

    def test_can_deactivate(self):
        settings = AffiliatePlatformSettingsFactory(is_active=True)
        settings.is_active = False
        settings.save(update_fields=["is_active"])
        settings.refresh_from_db()
        assert settings.is_active is False

    def test_active_filter_works(self):
        AffiliatePlatformSettingsFactory(platform="amazon", is_active=True)
        AffiliatePlatformSettingsFactory(platform="noon", is_active=False)
        active = AffiliatePlatformSettings.objects.filter(is_active=True)
        assert active.count() == 1
        assert active.first().platform == "amazon"


class TestAffiliateClickEvent:
    def test_creates_with_required_fields(self):
        event = AffiliateClickEventFactory(
            platform="amazon",
            source_product_id="B001234567",
            affiliate_tag="myshop-20",
        )
        assert event.platform == "amazon"
        assert event.source_product_id == "B001234567"
        assert event.affiliate_tag == "myshop-20"

    def test_clicked_at_auto_set(self):
        event = AffiliateClickEventFactory()
        assert event.clicked_at is not None

    def test_referrer_nullable(self):
        event = AffiliateClickEventFactory(referrer=None)
        event.refresh_from_db()
        assert event.referrer is None

    def test_referrer_blank_allowed(self):
        event = AffiliateClickEventFactory(referrer="")
        event.refresh_from_db()
        assert event.referrer == ""

    def test_referrer_stores_url(self):
        event = AffiliateClickEventFactory(referrer="https://dlild.com/deals/")
        assert event.referrer == "https://dlild.com/deals/"

    def test_multiple_events_same_product(self):
        AffiliateClickEventFactory.create_batch(5, source_product_id="B999999999")
        count = AffiliateClickEvent.objects.filter(
            source_product_id="B999999999"
        ).count()
        assert count == 5

    def test_affiliate_tag_empty_string_allowed(self):
        event = AffiliateClickEventFactory(affiliate_tag="")
        event.refresh_from_db()
        assert event.affiliate_tag == ""
