from __future__ import annotations

from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector
from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    name_ar = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self) -> str:
        return self.name_ar


class Product(models.Model):
    DEAL_STANDARD = "standard"
    DEAL_ACTIVE = "active_deal"
    DEAL_EXPIRED = "expired_deal"
    DEAL_CHOICES = (
        (DEAL_STANDARD, "Standard"),
        (DEAL_ACTIVE, "Active Deal"),
        (DEAL_EXPIRED, "Expired Deal"),
    )

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    platform = models.CharField(max_length=16)
    source_product_id = models.CharField(max_length=64)
    source_url = models.URLField(max_length=1000)
    affiliate_url = models.URLField(max_length=1000, null=True, blank=True)
    title_ar = models.CharField(max_length=512)
    title_en = models.CharField(max_length=512, null=True, blank=True)
    description_ar = models.TextField(null=True, blank=True)
    brand = models.CharField(max_length=255, null=True, blank=True)
    currency = models.CharField(max_length=8, default="SAR")
    price_current = models.BigIntegerField(validators=[MinValueValidator(0)])
    price_original = models.BigIntegerField(null=True, blank=True, validators=[MinValueValidator(0)])
    discount_percentage = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    deal_status = models.CharField(max_length=16, choices=DEAL_CHOICES, default=DEAL_STANDARD)
    deal_expires_at = models.DateTimeField(null=True, blank=True)
    rating_value = models.FloatField(null=True, blank=True)
    rating_count = models.IntegerField(null=True, blank=True)
    image_url = models.URLField(max_length=1000)
    image_alt_text = models.CharField(max_length=255, null=True, blank=True)
    slug = models.SlugField(max_length=180, null=True, blank=True)
    extraction_meta = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_price_check_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["platform", "source_product_id"], name="uniq_product_platform_source"),
            models.CheckConstraint(check=models.Q(price_current__gte=0), name="product_price_current_gte_0"),
        ]
        indexes = [
            models.Index(fields=["platform", "source_product_id"]),
            models.Index(fields=["deal_status"]),
            models.Index(fields=["updated_at"]),
            GinIndex(
                SearchVector("title_ar", "title_en", config="simple"),
                name="idx_product_search",
            ),
            GinIndex(
                SearchVector("title_ar", "title_en", "brand", "description_ar", config="simple"),
                name="idx_product_search_full",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.platform}:{self.source_product_id}"


class PriceHistory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="price_history")
    ingestion_run = models.ForeignKey("scraper.IngestionRun", on_delete=models.SET_NULL, null=True, blank=True)
    price_current = models.BigIntegerField(validators=[MinValueValidator(0)])
    price_original = models.BigIntegerField(null=True, blank=True, validators=[MinValueValidator(0)])
    discount_percentage = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    deal_status = models.CharField(max_length=16, choices=Product.DEAL_CHOICES, default=Product.DEAL_STANDARD)
    deal_expires_at = models.DateTimeField(null=True, blank=True)
    captured_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["product", "captured_at"]),
        ]


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    url = models.URLField(max_length=1000)
    alt_text = models.CharField(max_length=255, null=True, blank=True)
    sort_order = models.IntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["product", "url"], name="uniq_product_image_url"),
        ]


class User(AbstractUser):
    email = models.EmailField(unique=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]


class Favorite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="favorites")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="uniq_user_favorite_product"),
        ]


class UserProductAlert(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="alerts")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="alerts")
    target_price = models.BigIntegerField(validators=[MinValueValidator(1)])
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="uniq_user_alert_product"),
        ]


class AdminAuditLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=255)
    target_type = models.CharField(max_length=120)
    target_id = models.CharField(max_length=64)
    before_state = models.JSONField(null=True, blank=True)
    after_state = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
