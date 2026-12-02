from rest_framework import serializers

from .models import City, Delivery, LocationPing, Offer, Parcel, Payment, Trip, TripStop
from .permissions import is_admin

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
            "confirmation_code",  # 13Б: растау коды, тек иесіне және әкімшіге көрінеді
            "created_at",
        ]
        read_only_fields = ["id", "sender", "status", "confirmation_code", "created_at"]
        extra_kwargs = {
            "is_declaration_confirmed": {"required": True},
        }

    # 13Б: растау коды жауаптан алынып тасталады, егер сұраушы жолдама иесі не әкімші болмаса
    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        can_see_code = False
        if user and user.is_authenticated:
            if instance.sender_id == user.id:
                can_see_code = True
            else:
                # әкімшіні тексеру базаға сұраныс жасайды, сондықтан нәтижені бір рет есте сақтаймыз
                if not hasattr(self, "_requester_is_admin"):
                    self._requester_is_admin = is_admin(user)
                can_see_code = self._requester_is_admin
        if not can_see_code:
            data.pop("confirmation_code", None)
        return data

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
    # 13Б: сайт төлем күйін көру үшін (төлем жоқ болса null)
    payment_status = serializers.SerializerMethodField()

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
            "payment_status",
            "accepted_at",
            "picked_up_at",
            "delivered_at",
            "confirmed_at",
            "comment",
        ]
        read_only_fields = fields

    def get_payment_status(self, obj):
        # Төлем жасалмаған болса, getattr None қайтарады
        payment = getattr(obj, "payment", None)
        return payment.status if payment else None


# 13Б: төлем имитациясы, барлық өріс тек оқуға арналған
class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["id", "delivery", "payer", "amount", "status", "created_at", "held_at", "released_at"]
        read_only_fields = fields


# 13Б: курьер орналасуы. Курьер тек latitude және longitude жібереді
class LocationPingSerializer(serializers.ModelSerializer):
    class Meta:
        model = LocationPing
        fields = ["id", "delivery", "latitude", "longitude", "recorded_at"]
        read_only_fields = ["id", "delivery", "recorded_at"]

    def validate_latitude(self, value):
        if value < -90 or value > 90:
            raise serializers.ValidationError("Ендік -90 мен 90 аралығында болуы керек.")
        return value

    def validate_longitude(self, value):
        if value < -180 or value > 180:
            raise serializers.ValidationError("Бойлық -180 мен 180 аралығында болуы керек.")
        return value