import os
import django
import re

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')
django.setup()

from django.db.models import Q
from apps.core.models import Product

test_queries = {
    "هاتف": ["iPhone", "هاتف"],
    "سماعات": ["Sony", "سماعات"],
    "أريد": ["أريد", "wish"],
}

print("=== Debugging Arabic Search ===\n")

for query, keywords in test_queries.items():
    print(f"🔍 Query: '{query}'")
    
    # Test 1: Direct icontains
    result1 = Product.objects.filter(title_ar__icontains=query).count()
    print(f"  icontains title_ar: {result1} results")
    
    # Test 2: icontains on title_en
    result2 = Product.objects.filter(title_en__icontains=query).count()
    print(f"  icontains title_en: {result2} results")
    
    # Test 3: icontains on brand
    result3 = Product.objects.filter(brand__icontains=query).count()
    print(f"  icontains brand: {result3} results")
    
    # Test 4: All fields with Q
    result4 = Product.objects.filter(
        Q(title_ar__icontains=query) |
        Q(title_en__icontains=query) |
        Q(brand__icontains=query) |
        Q(description_ar__icontains=query),
        category__is_active=True
    ).count()
    print(f"  Combined (Q): {result4} results")
    
    print()

# Test 5: Check if products have Arabic titles
print("✓ Products with Arabic titles:")
arabic_products = Product.objects.filter(title_ar__isnull=False).exclude(title_ar="")
print(f"  Total with arabic titles: {arabic_products.count()}")
sample = arabic_products.first()
if sample:
    print(f"  Sample: {sample.title_ar[:60]}")
    print(f"  Contains 'هاتف': {'هاتف' in sample.title_ar}")

print("\n✓ Products with English titles:")
english_products = Product.objects.filter(title_en__isnull=False).exclude(title_en="")
print(f"  Total with english titles: {english_products.count()}")
sample = english_products.first()
if sample:
    print(f"  Sample: {sample.title_en[:60]}")

print("\n✓ All products count", Product.objects.count())

# Test 6: Check specific keywords
print("\n🔎 Test specific Arabic matches:")
ar_keywords = ["جوال", "هاتف", "سماعات", "شاشة", "كاميرا"]
for kw in ar_keywords:
    count = Product.objects.filter(title_ar__icontains=kw).count()
    print(f"  '{kw}': {count}")
