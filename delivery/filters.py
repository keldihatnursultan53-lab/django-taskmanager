import django_filters

from .models import Parcel, Trip


class ParcelFilter(django_filters.FilterSet):
    """Жолдамаларды сүзу: қала, күй, өлшем, тапсыру тәсілі, баға, салмақ және жіберуші."""

    min_price = django_filters.NumberFilter(field_name="price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price", lookup_expr="lte")
    max_weight = django_filters.NumberFilter(field_name="weight_kg", lookup_expr="lte")
    # mine=true: тек өз жолдамаларым (токен керек, әйтпесе тізім бос)
    mine = django_filters.BooleanFilter(method="filter_mine")

    class Meta:
        model = Parcel
        fields = ["from_city", "to_city", "status", "size", "handover_method", "sender"]

    def filter_mine(self, queryset, name, value):
        if not value:
            return queryset
        user = self.request.user
        if not user.is_authenticated:
            return queryset.none()
        return queryset.filter(sender=user)


class TripFilter(django_filters.FilterSet):
    """Сапарларды сүзу: қала, күй, көлік, курьер."""

    # mine=true: тек өз сапарларым (токен керек, әйтпесе тізім бос)
    mine = django_filters.BooleanFilter(method="filter_mine")

    class Meta:
        model = Trip
        fields = ["from_city", "to_city", "status", "transport", "courier"]

    def filter_mine(self, queryset, name, value):
        if not value:
            return queryset
        user = self.request.user
        if not user.is_authenticated:
            return queryset.none()
        return queryset.filter(courier=user)