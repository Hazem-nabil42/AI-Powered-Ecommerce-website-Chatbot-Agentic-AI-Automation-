from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.models import (
    Category,
    Favorite,
    PriceHistory,
    Product,
    ProductImage,
    UserProductAlert,
)

User = get_user_model()


def issue_user_tokens(user):
    refresh = RefreshToken.for_user(user)
    refresh["email"] = user.email
    refresh["username"] = user.username
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = ["id", "slug", "name_ar", "product_count"]


class ProductListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "slug",
            "title_ar",
            "category",
            "platform",
            "price_current",
            "price_original",
            "discount_percentage",
            "deal_status",
            "image_url",
            "image_alt_text",
            "currency",
            "updated_at",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if data.get("deal_status") != "active_deal":
            data["discount_percentage"] = 0
        return data


class PriceHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceHistory
        fields = [
            "price_current",
            "price_original",
            "discount_percentage",
            "deal_status",
            "captured_at",
        ]


class ProductImageSerializer(serializers.ModelSerializer):
    image_url = serializers.CharField(source="url", read_only=True)

    class Meta:
        model = ProductImage
        fields = ["image_url", "alt_text", "sort_order"]


class ProductDetailSerializer(ProductListSerializer):
    price_history = PriceHistorySerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            "title_en",
            "description_ar",
            "brand",
            "source_url",
            "affiliate_url",
            "deal_expires_at",
            "rating_value",
            "rating_count",
            "price_history",
            "images",
        ]


# --- Auth Serializers (US3) ---


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ["id", "email", "username", "password"]

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        return user

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["tokens"] = issue_user_tokens(instance)
        return data


class EmailTokenObtainSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()


# --- Product Summary (for favorites/alerts nested views) ---


class ProductSummarySerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "slug",
            "title_ar",
            "category",
            "price_current",
            "price_original",
            "discount_percentage",
            "deal_status",
            "image_url",
            "updated_at",
        ]


# --- Favorites Serializers (US4) ---


class FavoriteSerializer(serializers.ModelSerializer):
    product = ProductSummarySerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ["id", "product", "created_at"]


class FavoriteCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()


# --- Alert Serializers (US4) ---


class AlertSerializer(serializers.ModelSerializer):
    product = ProductSummarySerializer(read_only=True)

    class Meta:
        model = UserProductAlert
        fields = ["id", "product", "target_price", "is_active", "created_at"]


class AlertCreateSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    target_price = serializers.IntegerField(min_value=1)
