import secrets
from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import ParcelFilter, TripFilter  # A, сайт үшін API
from .models import City, Delivery, Offer, Parcel, Payment, Trip, TripStop
from .permissions import IsOwnerOrAdmin, ParcelOpenOrAdmin, TripStopOwnerOrAdmin, is_admin
from .serializers import (
    CitySerializer,
    DeliverySerializer,
    LocationPingSerializer,
    OfferSerializer,
    ParcelSerializer,
    PaymentSerializer,
    TripSerializer,
    TripStopSerializer,
)

# 13Б: GET /api/deliveries/<id>/location/ ең көбі осынша соңғы нүктені қайтарады
LOCATION_LIMIT = 20


class ParcelListCreateView(generics.ListCreateAPIView):
    queryset = Parcel.objects.all()
    serializer_class = ParcelSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    # A: 9-апта сүзгілері (қала, күй, өлшем, тапсыру тәсілі, баға және салмақ шектері)
    # Сайт үшін API: sender және mine сүзгілері қосылды
    filterset_class = ParcelFilter
    # 9-АПТА: іздеу (атауы, мазмұны, алу мекенжайы)
    search_fields = ["title", "declared_contents", "pickup_address"]
    # A: 9-апта сұрыптау (күн, баға, мерзімдер, салмақ)
    ordering_fields = ["created_at", "price", "pickup_from", "deliver_by", "weight_kg"]

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)


class ParcelDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Parcel.objects.all()
    serializer_class = ParcelSerializer
    owner_field = "sender"  # 12-АПТА: жолдама иесі
    # 12-АПТА: кіру керек, иесі не әкімші, жолдама open күйінде
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrAdmin, ParcelOpenOrAdmin]


class CityListView(generics.ListAPIView):
    queryset = City.objects.all()
    serializer_class = CitySerializer
    # Сайт үшін API: қалалар бет-бетке бөлінбейді, формада тізім толық шығады
    pagination_class = None


class CityParcelListView(generics.ListAPIView):
    serializer_class = ParcelSerializer

    def get_queryset(self):
        city = get_object_or_404(City, pk=self.kwargs["pk"])
        return Parcel.objects.filter(from_city=city)


class TripListCreateView(generics.ListCreateAPIView):
    queryset = Trip.objects.all()
    serializer_class = TripSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    # 9-АПТА: сапарларға да сүзу мен сұрыптау
    # Сайт үшін API: courier және mine сүзгілері қосылды (TripFilter)
    filterset_class = TripFilter
    ordering_fields = ["departure_at", "free_capacity_kg", "created_at"]

    # 12-АПТА: сапар иесі (курьер) токеннен алынады
    def perform_create(self, serializer):
        serializer.save(courier=self.request.user)


class TripDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Trip.objects.all()
    serializer_class = TripSerializer
    owner_field = "courier"  # 12-АПТА: сапар иесі
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrAdmin]  # 12-АПТА


class TripStopListCreateView(generics.ListCreateAPIView):
    serializer_class = TripStopSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, TripStopOwnerOrAdmin]  # 12-АПТА

    def get_trip(self):
        return get_object_or_404(Trip, pk=self.kwargs["pk"])

    def get_queryset(self):
        return TripStop.objects.filter(trip=self.get_trip())

    def perform_create(self, serializer):
        trip = self.get_trip()
        order = serializer.validated_data["order"]
        city = serializer.validated_data["city"]
        if TripStop.objects.filter(trip=trip, order=order).exists():
            raise ValidationError({"order": "A stop with this order already exists for this trip."})
        if city in (trip.from_city, trip.to_city):
            raise ValidationError({"city": "A stop must differ from the start and end cities of the trip."})
        serializer.save(trip=trip)


# ---------------------------------------------------------------------------
# 12Б: жолдаманы қабылдау, баға ұсыныстары, жеткізу күйлері
# ---------------------------------------------------------------------------


def create_delivery(parcel, courier, agreed_price, offer=None):
    """Жеткізу жасайды және жолдама күйін assigned қылады."""
    if parcel.handover_method == Parcel.HandoverMethod.COURIER_PICKUP:
        pickup_fee = parcel.pickup_fee
    else:
        pickup_fee = Decimal("0")
    delivery = Delivery.objects.create(
        parcel=parcel,
        courier=courier,
        offer=offer,
        agreed_price=agreed_price,
        pickup_fee=pickup_fee,
        total_price=agreed_price + pickup_fee,
    )
    parcel.status = Parcel.Status.ASSIGNED
    parcel.save(update_fields=["status"])
    return delivery


def visible_deliveries(user):
    """Әкімші бәрін, қалғандар тек өз жеткізулерін көреді (курьер не жіберуші ретінде)."""
    # 13Б: payment қосылды, сериализатор төлем күйін қосымша сұраныссыз алады
    queryset = Delivery.objects.select_related("parcel", "payment").order_by("-accepted_at")
    if is_admin(user):
        return queryset
    return queryset.filter(Q(courier=user) | Q(parcel__sender=user))


class ParcelAcceptView(APIView):
    """Жолдаманы тізімдегі бағамен бірден қабылдау."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            parcel = get_object_or_404(Parcel.objects.select_for_update(), pk=pk)
            if parcel.sender_id == request.user.id:
                raise ValidationError({"detail": "Өз жолдамаңызды қабылдай алмайсыз."})
            if parcel.status != Parcel.Status.OPEN:
                raise ValidationError({"detail": "Жолдама бос емес: ол бұрын қабылданған."})
            delivery = create_delivery(parcel, request.user, parcel.price)
        return Response(DeliverySerializer(delivery).data, status=status.HTTP_201_CREATED)


class ParcelOfferListCreateView(generics.ListCreateAPIView):
    """GET: ұсыныстар тізімі. POST: курьер баға ұсынады."""

    serializer_class = OfferSerializer
    permission_classes = [IsAuthenticated]

    def get_parcel(self):
        return get_object_or_404(Parcel, pk=self.kwargs["pk"])

    def get_queryset(self):
        parcel = self.get_parcel()
        user = self.request.user
        queryset = Offer.objects.filter(parcel=parcel).order_by("-created_at")
        if is_admin(user) or parcel.sender_id == user.id:
            return queryset
        return queryset.filter(courier=user)  # курьер тек өз ұсынысын көреді

    def perform_create(self, serializer):
        parcel = self.get_parcel()
        user = self.request.user
        if parcel.sender_id == user.id:
            raise ValidationError({"detail": "Өз жолдамаңызға ұсыныс жасай алмайсыз."})
        if parcel.status != Parcel.Status.OPEN:
            raise ValidationError({"detail": "Жолдама бос емес, ұсыныс жасауға болмайды."})
        if not parcel.allow_offers:
            raise ValidationError({"detail": "Бұл жолдамада баға ұсынысына рұқсат жоқ."})
        if Offer.objects.filter(parcel=parcel, courier=user, status=Offer.Status.PENDING).exists():
            raise ValidationError({"detail": "Бұл жолдамаға сіздің күтіп тұрған ұсынысыңыз бар."})
        serializer.save(parcel=parcel, courier=user)


class OfferListView(generics.ListAPIView):
    """Сайт үшін API: курьер өзінің барлық ұсыныстарын көреді (әкімші бәрін)."""

    serializer_class = OfferSerializer
    permission_classes = [IsAuthenticated]
    # ?status=pending, ?parcel=5 сүзгілері және ?ordering=-created_at сұрыптауы
    filterset_fields = ["status", "parcel"]
    ordering_fields = ["created_at", "price"]

    def get_queryset(self):
        user = self.request.user
        queryset = Offer.objects.select_related("parcel", "courier").order_by("-created_at")
        if is_admin(user):
            return queryset
        return queryset.filter(courier=user)


class OfferAcceptView(APIView):
    """Жолдама иесі ұсынысты қабылдайды, жеткізу жасалады."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            offer = get_object_or_404(Offer, pk=pk)
            parcel = Parcel.objects.select_for_update().get(pk=offer.parcel_id)
            if not (is_admin(request.user) or parcel.sender_id == request.user.id):
                raise PermissionDenied("Ұсынысты тек жолдама иесі немесе әкімші қабылдай алады.")
            if offer.status != Offer.Status.PENDING:
                raise ValidationError({"detail": "Тек күтіп тұрған (pending) ұсынысты қабылдауға болады."})
            if parcel.status != Parcel.Status.OPEN:
                raise ValidationError({"detail": "Жолдама бос емес."})
            now = timezone.now()
            offer.status = Offer.Status.ACCEPTED
            offer.responded_at = now
            offer.save(update_fields=["status", "responded_at"])
            Offer.objects.filter(parcel=parcel, status=Offer.Status.PENDING).exclude(pk=offer.pk).update(
                status=Offer.Status.REJECTED, responded_at=now
            )
            delivery = create_delivery(parcel, offer.courier, offer.price, offer)
        return Response(DeliverySerializer(delivery).data, status=status.HTTP_201_CREATED)


class OfferRejectView(APIView):
    """Жолдама иесі ұсынысты қайтарады."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            offer = get_object_or_404(Offer.objects.select_related("parcel"), pk=pk)
            if not (is_admin(request.user) or offer.parcel.sender_id == request.user.id):
                raise PermissionDenied("Ұсынысты тек жолдама иесі немесе әкімші қайтара алады.")
            if offer.status != Offer.Status.PENDING:
                raise ValidationError({"detail": "Тек күтіп тұрған (pending) ұсынысты қайтаруға болады."})
            offer.status = Offer.Status.REJECTED
            offer.responded_at = timezone.now()
            offer.save(update_fields=["status", "responded_at"])
        return Response(OfferSerializer(offer).data)


class DeliveryListView(generics.ListAPIView):
    serializer_class = DeliverySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return visible_deliveries(self.request.user)


class DeliveryDetailView(generics.RetrieveAPIView):
    serializer_class = DeliverySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return visible_deliveries(self.request.user)


class DeliveryStatusView(APIView):
    """Жеткізу күйін өзгертетін әрекеттердің ортақ негізі."""

    permission_classes = [IsAuthenticated]
    required_status = None
    new_status = None
    new_parcel_status = None
    time_field = None

    def post(self, request, pk):
        with transaction.atomic():
            delivery = get_object_or_404(Delivery.objects.select_related("parcel"), pk=pk)
            if not (is_admin(request.user) or delivery.courier_id == request.user.id):
                raise PermissionDenied("Жеткізу күйін тек сол курьер немесе әкімші өзгерте алады.")
            if delivery.status != self.required_status:
                raise ValidationError(
                    {"detail": f"Бұл әрекет үшін жеткізу күйі '{self.required_status}' болуы керек."}
                )
            setattr(delivery, self.time_field, timezone.now())
            delivery.status = self.new_status
            delivery.save()
            parcel = delivery.parcel
            parcel.status = self.new_parcel_status
            parcel.save(update_fields=["status"])
        return Response(DeliverySerializer(delivery).data)


class DeliveryPickupView(DeliveryStatusView):
    required_status = Delivery.Status.ACCEPTED
    new_status = Delivery.Status.PICKED_UP
    new_parcel_status = Parcel.Status.IN_TRANSIT
    time_field = "picked_up_at"


class DeliveryDeliverView(DeliveryStatusView):
    required_status = Delivery.Status.PICKED_UP
    new_status = Delivery.Status.DELIVERED
    new_parcel_status = Parcel.Status.DELIVERED
    time_field = "delivered_at"


# ---------------------------------------------------------------------------
# 13Б: төлем имитациясы (кепілдік төлем) және курьер орналасуы
# ---------------------------------------------------------------------------


def generate_confirmation_code():
    """6 таңбалы кездейсоқ код (secrets: болжау қиын), мысалы '048215'."""
    return f"{secrets.randbelow(1_000_000):06d}"


class DeliveryPayView(APIView):
    """Жіберуші (не әкімші) төлейді: ақша платформада ұсталады (held), код жасалады."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            # select_for_update: екі адам бір мезгілде төлемесін деп жолды құлыптайды
            delivery = get_object_or_404(Delivery.objects.select_for_update(), pk=pk)
            parcel = delivery.parcel
            if not (is_admin(request.user) or parcel.sender_id == request.user.id):
                raise PermissionDenied("Төлемді тек жолдама иесі немесе әкімші жасай алады.")
            if delivery.status != Delivery.Status.ACCEPTED:
                raise ValidationError({"detail": "Төлем тек жеткізу accepted күйінде болғанда жасалады."})
            if Payment.objects.filter(delivery=delivery).exists():
                raise ValidationError({"detail": "Бұл жеткізу бұрын төленген."})
            payment = Payment.objects.create(
                delivery=delivery,
                payer_id=parcel.sender_id,
                amount=delivery.total_price,
                status=Payment.Status.HELD,
                held_at=timezone.now(),
            )
            parcel.confirmation_code = generate_confirmation_code()
            parcel.save(update_fields=["confirmation_code"])
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class DeliveryConfirmView(APIView):
    """Курьер алушының айтқан кодын жібереді: жеткізу confirmed, төлем released болады."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        data = request.data if hasattr(request.data, "get") else {}
        code = str(data.get("code", "")).strip()
        with transaction.atomic():
            delivery = get_object_or_404(Delivery.objects.select_for_update(), pk=pk)
            if not (is_admin(request.user) or delivery.courier_id == request.user.id):
                raise PermissionDenied("Жеткізуді тек сол курьер немесе әкімші растай алады.")
            if delivery.status != Delivery.Status.DELIVERED:
                raise ValidationError({"detail": "Растау үшін жеткізу күйі 'delivered' болуы керек."})
            payment = Payment.objects.select_for_update().filter(delivery=delivery).first()
            if payment is None or payment.status != Payment.Status.HELD:
                raise ValidationError({"detail": "Төлем ұсталмаған (held емес), растауға болмайды."})
            expected = delivery.parcel.confirmation_code
            # compare_digest: кодты салыстыру уақыты бірдей болу үшін (байтқа айналдырамыз)
            if not code or not secrets.compare_digest(code.encode(), expected.encode()):
                raise ValidationError({"detail": "Растау коды дұрыс емес."})
            now = timezone.now()
            delivery.status = Delivery.Status.CONFIRMED
            delivery.confirmed_at = now
            delivery.save(update_fields=["status", "confirmed_at"])
            payment.status = Payment.Status.RELEASED
            payment.released_at = now
            payment.save(update_fields=["status", "released_at"])
        return Response(DeliverySerializer(delivery).data)


class DeliveryLocationView(APIView):
    """GET: қатысушылар соңғы нүктелерді көреді. POST: курьер өз орнын жібереді."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        # visible_deliveries бөтен адамға жеткізуді көрсетпейді, сондықтан 404 шығады
        delivery = get_object_or_404(visible_deliveries(request.user), pk=pk)
        pings = delivery.pings.all()[:LOCATION_LIMIT]  # ең жаңасы бірінші (-recorded_at)
        return Response(LocationPingSerializer(pings, many=True).data)

    def post(self, request, pk):
        delivery = get_object_or_404(Delivery, pk=pk)
        if not (is_admin(request.user) or delivery.courier_id == request.user.id):
            raise PermissionDenied("Орналасуды тек сол курьер немесе әкімші жібере алады.")
        if delivery.status != Delivery.Status.PICKED_UP:
            raise ValidationError({"detail": "Орналасуды тек жеткізу 'picked_up' күйінде жіберуге болады."})
        serializer = LocationPingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ping = serializer.save(delivery=delivery)
        return Response(LocationPingSerializer(ping).data, status=status.HTTP_201_CREATED)