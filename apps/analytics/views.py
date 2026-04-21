import os
from urllib.parse import quote_plus, urlencode, urlparse, urlunparse, parse_qs

from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.models import AffiliateClickEvent, AffiliatePlatformSettings
from apps.core.models import Product


class AffiliateRedirectView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id)
        affiliate_tag = ""

        if product.platform == "noon":
            redirect_url = product.source_url
            template = os.environ.get("NOON_AFFILIATE_TEMPLATE", "").strip()
            if template and "{url}" in template:
                redirect_url = template.replace("{url}", quote_plus(product.source_url))
        else:
            redirect_url = product.affiliate_url or product.source_url
            try:
                settings = AffiliatePlatformSettings.objects.get(
                    platform=product.platform, is_active=True
                )
                affiliate_tag = settings.affiliate_tag
                parsed = urlparse(redirect_url)
                params = parse_qs(parsed.query)
                params["tag"] = [affiliate_tag]
                new_query = urlencode(params, doseq=True)
                redirect_url = urlunparse(parsed._replace(query=new_query))
            except AffiliatePlatformSettings.DoesNotExist:
                pass

        AffiliateClickEvent.objects.create(
            platform=product.platform,
            source_product_id=product.source_product_id,
            affiliate_tag=affiliate_tag,
            referrer=request.META.get("HTTP_REFERER", "")[:1000] if request.META.get("HTTP_REFERER") else "",
        )

        return HttpResponseRedirect(redirect_url)
