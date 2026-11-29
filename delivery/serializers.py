from rest_framework import serializers

from .models import City, Delivery, Offer, Parcel, Trip, TripStop

MAX_WEIGHT_KG = 30


class CitySerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = ["id", "name", "region"]


class ParcelSerializer(serializers.ModelSerializer):
    sender_username = serializers.CharField(source="sender.username", read_only=True)
    from_city_name = serializers.CharField(source="from_city.name", read_only=True)
    to_city_name = serializers.CharField(source="to_city.name", read_only=True)

    class Meta:
        model = Parcel
        fields = [
            "id",
            "sender",
            "sender_username",
            "from_city",
            "from_city_name",
            "to_city",
            "to_city_name",
            "title",
            "declared_contents",
            "weight_kg",
            "size",
            "pickup_from",
            "deliver_by",
            "price",
            "allow_offers",
            "handover_method",
            "pickup_address",
            "pickup_fee",
            "is_declaration_confirmed",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "sender", "status", "created_at"]
        extra_kwargs = {
            "is_declaration_confirmed": {"required": True},
        }

    # 13: 1-ереже, салмақ 0-ден үлкен және MAX_WEIGHT_KG-дан аспайды
    def validate_weight_kg(self, value):
        if value <= 0 or value > MAX_WEIGHT_KG:
            raise serializers.ValidationError(f"Салмақ 0-ден үлкен және {MAX_WEIGHT_KG} кг-нан аспауы керек.")
        return value

    # 13: 2-ереже, баға 0-ден үлкен
    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Баға 0-ден үлкен болуы керек.")
        return value

    # 13: 3-ереже, тыйым салынған зат жоқ екені расталуы керек
    def validate_is_declaration_confirmed(self, value):
        if not value:
            raise serializers.ValidationError("Тыйым салынған зат жоқ екенін растау керек.")
        return value

    # 13: 4 және 5-ереже, қалалар әртүрлі, жеткізу мерзімі алу уақытынан кеш
    def validate(self, attrs):
        instance = self.instance
        from_city = attrs.get("from_city", getattr(instance, "from_city", None))
        to_city = attrs.get("to_city", getattr(instance, "to_city", None))
        if from_city and to_city and from_city == to_city:
            raise serializers.ValidationError({"to_city": "Жіберу қаласы мен баратын қала әртүрлі болуы керек."})

        pickup_from = attrs.get("pickup_from", getattr(instance, "pickup_from", None))
        deliver_by = attrs.get("deliver_by", getattr(instance, "deliver_by", None))
        if pickup_from and deliver_by and deliver_by <= pickup_from:
            raise serializers.ValidationError({"deliver_by": "Жеткізу мерзімі алу уақытынан кеш болуы керек."})
        return attrs


class TripStopSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)

    class Meta:
        model = TripStop
        fields = ["id", "trip", "city", "city_name", "order", "arrival_at"]
        read_only_fields = ["id", "trip"]

    def validate_order(self, value):
        if value < 1:
            raise serializers.ValidationError("Order must be 1 or greater.")
        return value


class TripSerializer(serializers.ModelSerializer):
    courier_username = serializers.CharField(source="courier.username", read_only=True)
    from_city_name = serializers.CharField(source="from_city.name", read_only=True)
    to_city_name = serializers.CharField(source="to_city.name", read_only=True)
    stops = TripStopSerializer(many=True, read_only=True)

    class Meta:
        model = Trip
        fields = [
            "id",
            "courier",
            "courier_username",
            "from_city",
            "from_city_name",
            "to_city",
            "to_city_name",
            "departure_at",
            "free_capacity_kg",
            "transport",
            "status",
            "created_at",
            "stops",
        ]
        read_only_fields = ["id", "courier", "status", "created_at"]

    def validate_free_capacity_kg(self, value):
        if value <= 0:
            raise serializers.ValidationError("Capacity must be greater than zero.")
        return value

    def validate(self, attrs):
        from_city = attrs.get("from_city", getattr(self.instance, "from_city", None))
        to_city = attrs.get("to_city", getattr(self.instance, "to_city", None))
        if from_city and to_city and from_city == to_city:
            raise serializers.ValidationError("from_city and to_city must be different.")
        return attrs


class OfferSerializer(serializers.ModelSerializer):
    courier_username = serializers.CharField(source="courier.username", read_only=True)

    class Meta:
        model = Offer
        fields = [
            "id",
            "parcel",
            "courier",
            "courier_username",
            "price",
            "message",
            "status",
            "created_at",
            "responded_at",
        ]
        read_only_fields = ["id", "parcel", "courier", "status", "created_at", "responded_at"]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value


class DeliverySerializer(serializers.ModelSerializer):
    parcel_title = serializers.CharField(source="parcel.title", read_only=True)
    courier_username = serializers.CharField(source="courier.username", read_only=True)

    class Meta:
        model = Delivery
        fields = [
            "id",
            "parcel",
            "parcel_title",
            "courier",
            "courier_username",
            "trip",
            "offer",
            "agreed_price",
            "pickup_fee",
            "total_price",
            "status",
            "accepted_at",
            "picked_up_at",
            "delivered_at",
            "confirmed_at",
            "comment",
        ]
        read_only_fields = fields