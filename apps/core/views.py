from django.contrib.auth import authenticate, get_user_model
from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
from django.db import IntegrityError
from django.db.models import Count, QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.filters import ProductFilterSet
from apps.core.models import Category, Favorite, Product, UserProductAlert
from apps.core.permissions import IsOwnerPermission
from apps.core.serializers import (
    AlertCreateSerializer,
    AlertSerializer,
    CategorySerializer,
    EmailTokenObtainSerializer,
    FavoriteCreateSerializer,
    FavoriteSerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    UserRegistrationSerializer,
    issue_user_tokens,
)

User = get_user_model()


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_active=True).annotate(product_count=Count("products")).order_by("name_ar")
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.select_related("category").order_by("-updated_at")
    permission_classes = [AllowAny]
    filterset_class = ProductFilterSet
    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
        DjangoFilterBackend,
    ]
    search_fields = ["title_ar", "title_en", "brand"]
    ordering_fields = [
        "price_current",
        "discount_percentage",
        "updated_at",
        "rating_value",
    ]
    ordering = ["-updated_at"]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer

    def get_queryset(self) -> QuerySet:
        qs = super().get_queryset()
        if self.action == "retrieve":
            qs = qs.prefetch_related("price_history", "images")
        return qs

    @action(detail=False, methods=["get"], url_path="search")
    def search(self, request: Request) -> Response:
        q = request.query_params.get("q", "").strip()
        if not q:
            return Response(
                {"count": 0, "next": None, "previous": None, "results": []},
                status=status.HTTP_200_OK,
            )

        vector = SearchVector("title_ar", "title_en", config="simple")
        query = SearchQuery(q, config="simple")
        qs = (
            self.get_queryset()
            .annotate(search=vector, rank=SearchRank(vector, query))
            .filter(search=query)
            .order_by("-rank")
        )

        # Apply category filter if present
        category_slug = request.query_params.get("category")
        if category_slug:
            qs = qs.filter(category__slug=category_slug)

        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = ProductListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ProductListSerializer(qs, many=True)
        return Response(serializer.data)


# --- Auth Views (US3) ---


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EmailTokenObtainView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = EmailTokenObtainSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]
        user = authenticate(request, username=email, password=password)
        if user is None:
            return Response(
                {"detail": "No active account found with the given credentials"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response(issue_user_tokens(user))


# --- Favorites Views (US4) ---


class FavoriteViewSet(viewsets.ModelViewSet):
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated, IsOwnerPermission]
    http_method_names = ["get", "post", "delete", "head", "options"]
    pagination_class = None

    def get_queryset(self):
        return Favorite.objects.filter(user=self.request.user).select_related("product").order_by("-created_at")

    def create(self, request, *args, **kwargs):
        serializer = FavoriteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = Product.objects.filter(pk=serializer.validated_data["product_id"]).first()
        if not product:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            favorite = Favorite.objects.create(user=request.user, product=product)
        except IntegrityError:
            return Response(
                {"detail": "Product already in favorites."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(FavoriteSerializer(favorite).data, status=status.HTTP_201_CREATED)


# --- Alerts Views (US4) ---


class AlertViewSet(viewsets.ModelViewSet):
    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated, IsOwnerPermission]
    http_method_names = ["get", "post", "delete", "head", "options"]
    pagination_class = None

    def get_queryset(self):
        return UserProductAlert.objects.filter(user=self.request.user).select_related("product").order_by("-created_at")

    def create(self, request, *args, **kwargs):
        serializer = AlertCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = Product.objects.filter(pk=serializer.validated_data["product_id"]).first()
        if not product:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            alert = UserProductAlert.objects.create(
                user=request.user,
                product=product,
                target_price=serializer.validated_data["target_price"],
            )
        except IntegrityError:
            return Response(
                {"detail": "Alert already exists for this product."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(AlertSerializer(alert).data, status=status.HTTP_201_CREATED)
