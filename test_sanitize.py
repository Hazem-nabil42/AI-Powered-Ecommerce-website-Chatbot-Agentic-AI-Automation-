import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
django.setup()

from apps.ai_assistant.views import _sanitize_message_content
from apps.ai_assistant.services.search import search_products

test_messages = [
    "أريد هاتف ذكي",
    "عرض لي الهواتف",
    "بحثي عن سماعات",
    "show me iphone products",
    "Sony headphones",
]

print("=== Testing Message Sanitization and Search ===\n")

for msg in test_messages:
    sanitized = _sanitize_message_content(msg)
    results = search_products(sanitized, limit=3)
    print(f"📝 Original: {msg}")
    print(f"🧹 Sanitized: {sanitized}")
    print(f"🔍 Products found: {len(results)}")
    if results:
        for p in results[:2]:
            print(f"   - {p.title_ar[:50]}...")
    print()
