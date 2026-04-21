from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.core.views import (
    AlertViewSet,
    CategoryViewSet,
    EmailTokenObtainView,
    FavoriteViewSet,
    ProductViewSet,
    RegisterView,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")
router.register("me/favorites", FavoriteViewSet, basename="favorite")
router.register("me/alerts", AlertViewSet, basename="alert")

urlpatterns = [
    path("", include(router.urls)),
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/token/", EmailTokenObtainView.as_view(), name="token-obtain"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
]
