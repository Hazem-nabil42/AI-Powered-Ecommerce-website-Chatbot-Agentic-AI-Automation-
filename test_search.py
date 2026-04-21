import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
django.setup()

from apps.ai_assistant.services.search import search_products
from apps.core.models import Product

print("=== Testing Product Search ===\n")

# Test 1: Direct database count
total = Product.objects.count()
print(f"✓ Total products in DB: {total}\n")

# Test 2: Search for various terms
search_terms = ["هاتف", "iPhone", "Sony", "سماعات", "تي شيرت"]
for term in search_terms:
    results = search_products(term, limit=3)
    print(f"🔍 Search: '{term}' → {len(results)} results")
    for p in results:
        print(f"   - {p.title_ar} ({p.category.name_ar})")
    print()

# Test 3: Check category filtering
print("🔍 All products with active categories:")
from django.db.models import Q
from apps.core.models import Product
active_products = Product.objects.filter(category__is_active=True).exclude(deal_status=Product.DEAL_EXPIRED)
print(f"   Total active: {active_products.count()}\n")

# Test 4: Full-text search capability
print("🔍 Test icontains filter:")
icontains_results = Product.objects.filter(title_ar__icontains="هاتف")
print(f"   title_ar__icontains='هاتف' → {icontains_results.count()}")
for p in icontains_results:
    print(f"   - {p.title_ar}")
