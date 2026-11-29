import django_filters

from .models import Parcel


class ParcelFilter(django_filters.FilterSet):
    """Жолдамаларды сүзу: қала, күй, өлшем, тапсыру тәсілі, баға және салмақ шектері."""

    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")
    max_weight = django_filters.NumberFilter(field_name="weight_kg", lookup_expr="lte")

    class Meta:
        model = Parcel
        fields = ["from_city", "to_city", "status", "size", "handover_method"]