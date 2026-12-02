from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import City, Offer, Parcel, Trip

User = get_user_model()


class SiteApiGapsTests(APITestCase):
    """Сайт үшін шағын API кемшіліктерін жабу (6.5) тесттері."""

    def setUp(self):
        self.user1 = User.objects.create_user(username="gap_user1", password="Gap12345!")
        self.user2 = User.objects.create_user(username="gap_user2", password="Gap12345!")
        self.cities = [City.objects.create(name=f"Тест қала {i}") for i in range(7)]
        self.parcel1 = self.make_parcel(self.user1, "Жолдама 1")
        self.parcel2 = self.make_parcel(self.user2, "Жолдама 2")
        self.trip1 = self.make_trip(self.user1)
        self.trip2 = self.make_trip(self.user2)

    def make_parcel(self, sender, title):
        now = timezone.now()
        return Parcel.objects.create(
            sender=sender,
            from_city=self.cities[0],
            to_city=self.cities[1],
            title=title,
            declared_contents="Құжаттар",
            weight_kg="1.5",
            pickup_from=now + timedelta(days=1),
            deliver_by=now + timedelta(days=3),
            price="5000",
            is_declaration_confirmed=True,
        )

    def make_trip(self, courier):
        return Trip.objects.create(
            courier=courier,
            from_city=self.cities[0],
            to_city=self.cities[1],
            departure_at=timezone.now() + timedelta(days=2),
            free_capacity_kg="10",
        )

    # 1. Қалалар бет-бетке бөлінбейді
    def test_cities_not_paginated(self):
        response = self.client.get("/api/cities/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 7)

    # 2. Жолдамалар: mine=true және sender
    def test_parcels_mine_filter(self):
        self.client.force_authenticate(self.user1)
        response = self.client.get("/api/parcels/?mine=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["sender"], self.user1.id)

    def test_parcels_mine_anonymous_is_empty(self):
        response = self.client.get("/api/parcels/?mine=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_parcels_sender_filter(self):
        response = self.client.get(f"/api/parcels/?sender={self.user2.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["sender"], self.user2.id)

    # 3. Сапарлар: mine=true және courier
    def test_trips_mine_filter(self):
        self.client.force_authenticate(self.user2)
        response = self.client.get("/api/trips/?mine=true")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["courier"], self.user2.id)

    def test_trips_courier_filter(self):
        response = self.client.get(f"/api/trips/?courier={self.user1.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["courier"], self.user1.id)

    # 4. GET /api/offers/
    def test_offers_list_requires_login(self):
        response = self.client.get("/api/offers/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_offers_list_shows_only_own_offers(self):
        Offer.objects.create(parcel=self.parcel1, courier=self.user2, price="4000")
        Offer.objects.create(parcel=self.parcel2, courier=self.user1, price="4500")
        self.client.force_authenticate(self.user2)
        response = self.client.get("/api/offers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["courier"], self.user2.id)

    def test_offers_list_status_filter(self):
        Offer.objects.create(parcel=self.parcel1, courier=self.user2, price="4000")
        self.client.force_authenticate(self.user2)
        response = self.client.get("/api/offers/?status=rejected")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    # 5. GET /api/auth/me/ ішінде is_admin
    def test_me_has_site_fields(self):
        self.client.force_authenticate(self.user1)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in ("id", "username", "email", "is_admin"):
            self.assertIn(key, response.data)
        self.assertFalse(response.data["is_admin"])

    def test_me_is_admin_true_for_superuser(self):
        admin = User.objects.create_superuser(username="gap_admin", email="a@a.kz", password="Admin12345!")
        self.client.force_authenticate(admin)
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_admin"])