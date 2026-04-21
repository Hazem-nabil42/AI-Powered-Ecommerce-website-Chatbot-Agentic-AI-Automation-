from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from redis import Redis


class RateLimitMiddleware:
    limit = 15
    ttl_seconds = 60

    def __init__(self, get_response):
        self.get_response = get_response
        self.redis_client = Redis.from_url(settings.CELERY_BROKER_URL)

    def __call__(self, request):
        if not request.path.startswith("/api/v1/assistant/"):
            return self.get_response(request)

        # Exclude status checks from rate limiting - they're lightweight and don't consume resources
        if "/status/" in request.path and request.method == "GET":
            return self.get_response(request)

        identifier = str(getattr(request.user, "pk", "") or request.META.get("REMOTE_ADDR", "anon"))
        bucket = int(timezone.now().timestamp() // self.ttl_seconds)
        key = f"assistant:rpm:{identifier}:{bucket}"
        try:
            current = self.redis_client.incr(key)
            if current == 1:
                self.redis_client.expire(key, self.ttl_seconds)
        except Exception:
            return self.get_response(request)

        if current > self.limit:
            response = JsonResponse(
                {
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "تم تجاوز الحد المسموح للطلبات في الدقيقة. حاول بعد قليل.",
                    }
                },
                status=429,
            )
            response["X-RateLimit-Limit"] = str(self.limit)
            response["X-RateLimit-Remaining"] = "0"
            response["X-RateLimit-Reset"] = (timezone.now() + timedelta(seconds=self.ttl_seconds)).isoformat()
            return response

        return self.get_response(request)