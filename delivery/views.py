from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from .models import City, Parcel, Trip, TripStop
from .permissions import IsOwnerOrAdmin, ParcelOpenOrAdmin, TripStopOwnerOrAdmin  # 12-АПТА
from .serializers import CitySerializer, ParcelSerializer, TripSerializer, TripStopSerializer


class ParcelListCreateView(generics.ListCreateAPIView):
    queryset = Parcel.objects.all()
    serializer_class = ParcelSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    # 9-АПТА: сүзу (қайдан, қайда, күй)
    filterset_fields = ["from_city", "to_city", "status"]
    # 9-АПТА: іздеу (атауы, мазмұны, алу мекенжайы)
    search_fields = ["title", "declared_contents", "pickup_address"]
    # 9-АПТА: сұрыптау (күн, баға, мерзім, салмақ)
    ordering_fields = ["created_at", "price", "deliver_by", "weight_kg"]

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
    filterset_fields = ["from_city", "to_city", "status", "transport"]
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