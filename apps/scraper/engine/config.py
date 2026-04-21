from __future__ import annotations

from pathlib import Path

from django.conf import settings


BASE_DIR = Path(settings.BASE_DIR)
# OUTPUT_DIR is not used by DjangoORMPipeline in DB-only mode.
# Keep it for optional debug output during local scraper troubleshooting.
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs" / "scraper-engine"

BASE_SEARCH_URL = "https://www.amazon.sa/s"
LANGUAGE_PARAM = "language=ar_AE"

CATEGORY_SLUG_MAP = {
    "mobiles": "jawwalat",
    "electronics": "electronics",
    "clothing": "clothing",
    "beauty-care": "beauty-care",
    "shoes": "shoes",
    "home-appliances": "home-appliances",
    "watches": "watches",
    "kitchen": "kitchen-tools",
    "mobile-accessories": "phone-accessories",
    "baby-supplies": "baby-supplies",
    "car-supplies": "car-supplies",
    "miscellaneous": "miscellaneous",
}

CATEGORIES = [
    {
        "name_ar": "جوالات",
        "slug": "mobiles",
        "django_slug": CATEGORY_SLUG_MAP["mobiles"],
        "params": "i=electronics&rh=n%3A16966419031&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "إلكترونيات",
        "slug": "electronics",
        "django_slug": CATEGORY_SLUG_MAP["electronics"],
        "params": "i=electronics&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "ملابس",
        "slug": "clothing",
        "django_slug": CATEGORY_SLUG_MAP["clothing"],
        "params": "i=fashion&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "جمال وعناية",
        "slug": "beauty-care",
        "django_slug": CATEGORY_SLUG_MAP["beauty-care"],
        "params": "i=beauty&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "أحذية",
        "slug": "shoes",
        "django_slug": CATEGORY_SLUG_MAP["shoes"],
        "params": "i=fashion&rh=n%3A16667014031&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "أجهزة منزلية",
        "slug": "home-appliances",
        "django_slug": CATEGORY_SLUG_MAP["home-appliances"],
        "params": "i=appliances&rh=n%3A16856130031&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "ساعات",
        "slug": "watches",
        "django_slug": CATEGORY_SLUG_MAP["watches"],
        "params": "i=fashion&k=watches&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "أدوات مطبخ",
        "slug": "kitchen",
        "django_slug": CATEGORY_SLUG_MAP["kitchen"],
        "params": "i=kitchen&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "إكسسوارات الجوالات",
        "slug": "mobile-accessories",
        "django_slug": CATEGORY_SLUG_MAP["mobile-accessories"],
        "params": "i=electronics&rh=n%3A16966568031&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "مستلزمات أطفال",
        "slug": "baby-supplies",
        "django_slug": CATEGORY_SLUG_MAP["baby-supplies"],
        "params": "i=baby&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "مستلزمات سيارات",
        "slug": "car-supplies",
        "django_slug": CATEGORY_SLUG_MAP["car-supplies"],
        "params": "i=automotive&s=popularity-rank&fs=true",
    },
    {
        "name_ar": "منوعات",
        "slug": "miscellaneous",
        "django_slug": CATEGORY_SLUG_MAP["miscellaneous"],
        "params": "i=bazaar&s=popularity-rank&fs=true",
    },
]

PAGES_PER_CATEGORY = 10
IMPERSONATE_TARGET = "chrome"

BACKOFF_BASE_DELAY = 60
BACKOFF_MULTIPLIER = 2.0
BACKOFF_MAX_DELAY = 600
BACKOFF_JITTER = 0.3
CONSECUTIVE_503_SKIP = 5

BLOCKED_DOMAINS = {
    "fls-sa.amazon.sa",
    "unagi.amazon.sa",
    "completion.amazon.sa",
    "aax-sa.amazon.sa",
}