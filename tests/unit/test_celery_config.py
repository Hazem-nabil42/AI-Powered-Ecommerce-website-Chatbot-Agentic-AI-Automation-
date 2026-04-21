"""
T231 — Celery configuration tests.

Tests that:
- Celery app is properly configured
- CELERY_TASK_ALWAYS_EAGER is True in test settings
- CELERY_TASK_EAGER_PROPAGATES is True in test settings
- Task names are discoverable
- Tasks run synchronously in test mode (no broker needed)
"""

from __future__ import annotations

import pytest
from django.conf import settings


class TestCeleryTestConfiguration:
    def test_task_always_eager_enabled_in_test(self):
        assert getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False) is True

    def test_task_eager_propagates_enabled_in_test(self):
        assert getattr(settings, "CELERY_TASK_EAGER_PROPAGATES", False) is True


class TestCeleryAppDiscovery:
    def test_celery_app_importable(self):
        from config.celery import app as celery_app

        assert celery_app is not None

    def test_deactivate_expired_deals_task_registered(self):
        from config.celery import app as celery_app

        assert "apps.scraper.tasks.deactivate_expired_deals_task" in celery_app.tasks

    def test_check_price_alerts_task_registered(self):
        from config.celery import app as celery_app

        assert "apps.scraper.tasks.check_price_alerts" in celery_app.tasks

    def test_cleanup_assistant_conversations_registered(self):
        from config.celery import app as celery_app

        assert (
            "apps.ai_assistant.tasks.cleanup_assistant_conversations"
            in celery_app.tasks
        )

    def test_generate_ai_response_task_registered(self):
        from config.celery import app as celery_app

        assert "apps.ai_assistant.tasks.generate_ai_response_task" in celery_app.tasks


class TestCeleryTasksRunEagerly:
    @pytest.mark.django_db
    def test_deactivate_expired_deals_runs_synchronously(self):
        from apps.scraper.tasks import deactivate_expired_deals_task
        from unittest.mock import patch

        with patch(
            "apps.scraper.tasks.deactivate_expired_deals_logic", return_value=0
        ) as mock_logic:
            result = deactivate_expired_deals_task.delay()
            # In eager mode, result is immediately available
            assert mock_logic.called

    @pytest.mark.django_db
    def test_cleanup_conversations_runs_synchronously(self):
        from apps.ai_assistant.tasks import cleanup_assistant_conversations

        result = cleanup_assistant_conversations.delay()
        # Verify it ran synchronously (no broker)
        assert result is not None
