"""
T228 — AI assistant middleware tests (Redis mocked).

Tests for RateLimitMiddleware:
- Passes non-assistant paths through unchanged
- Allows requests under the limit
- Blocks requests over the limit (429)
- Returns X-RateLimit-* headers on 429
- Redis errors are silently bypassed (fail-open)
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from django.test import RequestFactory, override_settings

from apps.ai_assistant.middleware import RateLimitMiddleware


def _make_middleware(redis_mock=None):
    """Build middleware with a mocked Redis client."""
    get_response = MagicMock(return_value=MagicMock(status_code=200))
    with patch("apps.ai_assistant.middleware.Redis") as MockRedis:
        if redis_mock is not None:
            MockRedis.from_url.return_value = redis_mock
        else:
            MockRedis.from_url.return_value = MagicMock()
        mw = RateLimitMiddleware(get_response)
        mw.redis_client = redis_mock or MagicMock()
    mw.get_response = get_response
    return mw


class TestRateLimitMiddlewarePassThrough:
    def test_non_assistant_path_skips_rate_limit(self):
        rf = RequestFactory()
        request = rf.get("/api/v1/products/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        mw = _make_middleware(redis_mock)
        mw(request)

        # Redis should NOT be called for non-assistant paths
        redis_mock.incr.assert_not_called()

    def test_assistant_path_hits_redis(self):
        rf = RequestFactory()
        request = rf.get("/api/v1/assistant/conversations/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        redis_mock.incr.return_value = 1  # First request
        mw = _make_middleware(redis_mock)
        mw(request)

        redis_mock.incr.assert_called_once()


class TestRateLimitMiddlewareAllows:
    def test_allows_request_under_limit(self):
        rf = RequestFactory()
        request = rf.get("/api/v1/assistant/conversations/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        redis_mock.incr.return_value = 5  # Well under limit of 15
        mw = _make_middleware(redis_mock)
        response = mw(request)

        # Should call get_response (pass through)
        mw.get_response.assert_called_once_with(request)

    def test_allows_request_at_limit(self):
        rf = RequestFactory()
        request = rf.get("/api/v1/assistant/conversations/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        redis_mock.incr.return_value = 15  # Exactly at limit
        mw = _make_middleware(redis_mock)
        mw(request)

        mw.get_response.assert_called_once()


class TestRateLimitMiddlewareBlocks:
    def test_blocks_request_over_limit(self):
        rf = RequestFactory()
        request = rf.get("/api/v1/assistant/conversations/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        redis_mock.incr.return_value = 16  # Over limit of 15
        mw = _make_middleware(redis_mock)
        response = mw(request)

        assert response.status_code == 429
        mw.get_response.assert_not_called()

    def test_429_response_has_rate_limit_headers(self):
        from django.test import RequestFactory as RF

        rf = RF()
        request = rf.get("/api/v1/assistant/conversations/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        redis_mock.incr.return_value = 100  # Way over limit
        mw = _make_middleware(redis_mock)
        response = mw(request)

        assert "X-RateLimit-Limit" in response
        assert "X-RateLimit-Remaining" in response
        assert "X-RateLimit-Reset" in response
        assert response["X-RateLimit-Remaining"] == "0"
        assert response["X-RateLimit-Limit"] == "15"

    def test_429_response_has_correct_error_code(self):
        import json

        rf = RequestFactory()
        request = rf.get("/api/v1/assistant/conversations/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        redis_mock.incr.return_value = 100
        mw = _make_middleware(redis_mock)
        response = mw(request)

        data = json.loads(response.content)
        assert data["error"]["code"] == "RATE_LIMIT_EXCEEDED"


class TestRateLimitMiddlewareRedisFailOpen:
    def test_redis_error_passes_request_through(self):
        rf = RequestFactory()
        request = rf.get("/api/v1/assistant/conversations/")
        request.user = MagicMock(pk=None)
        request.META["REMOTE_ADDR"] = "127.0.0.1"

        redis_mock = MagicMock()
        redis_mock.incr.side_effect = Exception("Redis connection refused")
        mw = _make_middleware(redis_mock)
        response = mw(request)

        # Should fail-open: pass request through
        mw.get_response.assert_called_once_with(request)

    def test_uses_user_pk_as_identifier_for_authenticated(self):
        rf = RequestFactory()
        request = rf.get("/api/v1/assistant/conversations/")
        mock_user = MagicMock()
        mock_user.pk = 42
        request.user = mock_user
        request.META["REMOTE_ADDR"] = "192.168.1.1"

        redis_mock = MagicMock()
        redis_mock.incr.return_value = 1
        mw = _make_middleware(redis_mock)
        mw(request)

        call_key = redis_mock.incr.call_args[0][0]
        assert "42" in call_key
