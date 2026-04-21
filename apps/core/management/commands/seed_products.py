from __future__ import annotations

from django.core.management.base import BaseCommand
from apps.core.models import Category, Product
from django.utils.text import slugify


class Command(BaseCommand):
    help = "Seed test products"

    def handle(self, *args, **options):
        try:
            electronics = Category.objects.get(slug='electronics')
        except:
            electronics, _ = Category.objects.get_or_create(
                slug="electronics", defaults={"name_ar": "الإلكترونيات"}
            )
        
        try:
            fashion = Category.objects.get(slug='fashion')
        except:
            fashion, _ = Category.objects.get_or_create(
                slug="fashion", defaults={"name_ar": "الموضة"}
            )
        
        try:
            home = Category.objects.get(slug='home')
        except:
            home, _ = Category.objects.get_or_create(
                slug="home", defaults={"name_ar": "المنزل"}
            )

        products = [
            ("iPhone 15 Pro Max", "iphone-15-001", 350000, electronics),
            ("Sony Headphones", "sony-001", 120000, electronics),
            ("Cotton T-Shirt", "tshirt-001", 4000, fashion),
            ("Blue Jeans", "jeans-001", 8900, fashion),
            ("Office Chair", "chair-001", 85000, home),
            ("LED Lamp", "lamp-001", 3500, home),
            ("ASUS Laptop", "laptop-001", 280000, electronics),
            ("Apple Watch", "watch-001", 180000, electronics),
            ("Leather Bag", "bag-001", 45000, fashion),
            ("Kitchen Tools", "tools-001", 15000, home),
        ]

        count = 0
        for title, src_id, price, cat in products:
            _, created = Product.objects.get_or_create(
                platform="amazon", source_product_id=src_id,
                defaults={
                    "title_ar": title, "title_en": title,
                    "price_current": price, "price_original": price + 50000,
                    "brand": "Brand", "category": cat,
                    "source_url": "https://example.com",
                    "image_url": "https://via.placeholder.com/300",
                    "slug": slugify(title), "currency": "SAR",
                }
            )
            if created: count += 1

        self.stdout.write(f"✓ Created={count}, Total={Product.objects.count()}")
