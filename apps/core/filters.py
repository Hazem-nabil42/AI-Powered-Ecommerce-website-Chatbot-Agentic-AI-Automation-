import django_filters

from apps.core.models import Product


class ProductFilterSet(django_filters.FilterSet):
    category = django_filters.CharFilter(field_name="category__slug", lookup_expr="exact")
    # alias used by frontend: category__slug=<slug>
    category__slug = django_filters.CharFilter(field_name="category__slug", lookup_expr="exact")
    deal_status = django_filters.CharFilter(field_name="deal_status", lookup_expr="exact")
    price_current__gte = django_filters.NumberFilter(field_name="price_current", lookup_expr="gte")
    price_current__lte = django_filters.NumberFilter(field_name="price_current", lookup_expr="lte")
    discount_percentage__gte = django_filters.NumberFilter(field_name="discount_percentage", lookup_expr="gte")

    class Meta:
        model = Product
        fields = ["category", "deal_status"]
