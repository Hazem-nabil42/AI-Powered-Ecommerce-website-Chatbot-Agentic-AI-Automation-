from django.urls import path

from apps.analytics.views import AffiliateRedirectView

urlpatterns = [
    path("go/<int:product_id>/", AffiliateRedirectView.as_view(), name="affiliate-redirect"),
]
