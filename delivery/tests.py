from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import City, Delivery, Offer, Parcel, Trip

User = get_user_model()


class ApiTestBase(APITestCase):
    """Барлық тест кластарына ортақ деректер мен көмекші функциялар."""

    PASSWORD = "Pass12345!"

    @classmethod
    def setUpTestData(cls):
        cls.city_a = City.objects.create(name="Aktau", region="Mangystau")
        cls.city_b = City.objects.create(name="Almaty", region="Almaty")
        cls.city_c = City.objects.create(name="Astana", region="Akmola")
        cls.owner = User.objects.create_user("owner", "owner@example.com", cls.PASSWORD)
        cls.other = User.objects.create_user("other", "other@example.com", cls.PASSWORD)
        cls.courier = User.objects.create_user("courier", "courier@example.com", cls.PASSWORD)
        cls.admin = User.objects.create_superuser("admin_t", "admin@example.com", cls.PASSWORD)

    def parcel_payload(self, **overrides):
        """API арқылы жолдама жасауға арналған дұрыс дене."""
        data = {
            "from_city": self.city_a.id,
            "to_city": self.city_b.id,
            "title": "Test parcel",
            "declared_contents": "Documents",
            "weight_kg": "2.5",
            "size": "S",
            "pickup_from": "2030-12-05T09:00:00Z",
            "deliver_by": "2030-12-08T18:00:00Z",
            "price": "5000",
            "allow_offers": True,
            "handover_method": "courier_pickup",
            "pickup_address": "Aktau",
            "pickup_fee": "500",
            "is_declaration_confirmed": True,
        }
        data.update(overrides)
        return data

    def make_parcel(self, **overrides):
        """Жолдаманы тікелей базада жасайды."""
        data = {
            "sender": self.owner,
            "from_city": self.city_a,
            "to_city": self.city_b,
            "title": "Stored parcel",
            "declared_contents": "Documents",
            "weight_kg": Decimal("2.5"),
            "size": "S",
            "pickup_from": timezone.now() + timedelta(days=1),
            "deliver_by": timezone.now() + timedelta(days=4),
            "price": Decimal("5000"),
            "handover_method": "courier_pickup",
            "pickup_fee": Decimal("500"),
            "is_declaration_confirmed": True,
        }
        data.update(overrides)
        return Parcel.objects.create(**data)

    def make_trip(self, courier=None):
        return Trip.objects.create(
            courier=courier or self.owner,
            from_city=self.city_a,
            to_city=self.city_b,
            departure_at=timezone.now() + timedelta(days=2),
            free_capacity_kg=Decimal("10"),
            transport="car",
        )

    def post_parcel(self, user=None, **overrides):
        """Берілген пайдаланушы атынан жолдама жасайды."""
        self.client.force_authenticate(user=user or self.owner)
        return self.client.post("/api/parcels/", self.parcel_payload(**overrides), format="json")


class ParcelCrudTests(ApiTestBase):
    def test_list_parcels_is_public(self):
        self.make_parcel(title="One")
        self.make_parcel(title="Two")
        response = self.client.get("/api/parcels/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)

    def test_create_parcel_sets_sender_from_token(self):
        response = self.post_parcel()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["sender"], self.owner.id)
        self.assertEqual(Parcel.objects.count(), 1)

    def test_create_parcel_ignores_sender_in_body(self):
        response = self.post_parcel(sender=self.other.id)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["sender"], self.owner.id)

    def test_create_parcel_without_token_returns_401(self):
        response = self.client.post("/api/parcels/", self.parcel_payload(), format="json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["status"], 401)

    def test_retrieve_parcel(self):
        parcel = self.make_parcel(title="Find me")
        response = self.client.get(f"/api/parcels/{parcel.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Find me")

    def test_retrieve_missing_parcel_returns_404(self):
        response = self.client.get("/api/parcels/9999/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["status"], 404)

    def test_owner_can_update_parcel(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.owner)
        response = self.client.patch(f"/api/parcels/{parcel.id}/", {"title": "New title"}, format="json")
        self.assertEqual(response.status_code, 200)
        parcel.refresh_from_db()
        self.assertEqual(parcel.title, "New title")

    def test_owner_can_delete_parcel(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.owner)
        response = self.client.delete(f"/api/parcels/{parcel.id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Parcel.objects.filter(pk=parcel.id).exists())


class ParcelValidationTests(ApiTestBase):
    def assert_rejected(self, response, field):
        """400 қайтқанын, өріс қателер ішінде барын және жолдама жасалмағанын тексереді."""
        self.assertEqual(response.status_code, 400)
        self.assertIn(field, response.data["errors"])
        self.assertEqual(Parcel.objects.count(), 0)

    def test_zero_weight_is_rejected(self):
        self.assert_rejected(self.post_parcel(weight_kg="0"), "weight_kg")

    def test_too_heavy_parcel_is_rejected(self):
        self.assert_rejected(self.post_parcel(weight_kg="31"), "weight_kg")

    def test_negative_price_is_rejected(self):
        self.assert_rejected(self.post_parcel(price="-5"), "price")

    def test_deliver_by_before_pickup_is_rejected(self):
        self.assert_rejected(self.post_parcel(deliver_by="2030-12-01T09:00:00Z"), "deliver_by")

    def test_same_cities_are_rejected(self):
        self.assert_rejected(self.post_parcel(to_city=self.city_a.id), "to_city")

    def test_unconfirmed_declaration_is_rejected(self):
        self.assert_rejected(self.post_parcel(is_declaration_confirmed=False), "is_declaration_confirmed")

    def test_error_response_has_uniform_format(self):
        response = self.post_parcel(weight_kg="0")
        self.assertEqual(set(response.data.keys()), {"status", "message", "errors"})
        self.assertEqual(response.data["status"], 400)


class PermissionTests(ApiTestBase):
    def test_other_user_cannot_update_parcel(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.other)
        response = self.client.patch(f"/api/parcels/{parcel.id}/", {"title": "Hacked"}, format="json")
        self.assertEqual(response.status_code, 403)
        parcel.refresh_from_db()
        self.assertEqual(parcel.title, "Stored parcel")

    def test_other_user_cannot_delete_parcel(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.other)
        response = self.client.delete(f"/api/parcels/{parcel.id}/")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Parcel.objects.filter(pk=parcel.id).exists())

    def test_admin_can_update_any_parcel(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(f"/api/parcels/{parcel.id}/", {"title": "By admin"}, format="json")
        self.assertEqual(response.status_code, 200)

    def test_owner_cannot_update_assigned_parcel(self):
        parcel = self.make_parcel(status=Parcel.Status.ASSIGNED)
        self.client.force_authenticate(user=self.owner)
        response = self.client.patch(f"/api/parcels/{parcel.id}/", {"title": "Late"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_other_user_cannot_update_trip(self):
        trip = self.make_trip(courier=self.owner)
        self.client.force_authenticate(user=self.other)
        response = self.client.patch(f"/api/trips/{trip.id}/", {"free_capacity_kg": "5"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_users_list_requires_login(self):
        self.assertEqual(self.client.get("/api/users/").status_code, 401)

    def test_users_list_forbidden_for_regular_user(self):
        self.client.force_authenticate(user=self.owner)
        self.assertEqual(self.client.get("/api/users/").status_code, 403)

    def test_users_list_allowed_for_admin(self):
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.client.get("/api/users/").status_code, 200)


class WorkflowTests(ApiTestBase):
    def test_cannot_accept_own_parcel(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.owner)
        response = self.client.post(f"/api/parcels/{parcel.id}/accept/")
        self.assertEqual(response.status_code, 400)

    def test_courier_accepts_parcel(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.courier)
        response = self.client.post(f"/api/parcels/{parcel.id}/accept/")
        self.assertEqual(response.status_code, 201)
        parcel.refresh_from_db()
        self.assertEqual(parcel.status, Parcel.Status.ASSIGNED)
        self.assertEqual(Delivery.objects.filter(parcel=parcel, courier=self.courier).count(), 1)

    def test_parcel_cannot_be_accepted_twice(self):
        parcel = self.make_parcel()
        url = f"/api/parcels/{parcel.id}/accept/"
        self.client.force_authenticate(user=self.courier)
        self.assertEqual(self.client.post(url).status_code, 201)
        self.client.force_authenticate(user=self.other)
        self.assertEqual(self.client.post(url).status_code, 400)
        self.assertEqual(Delivery.objects.filter(parcel=parcel).count(), 1)

    def test_accepting_offer_rejects_other_offers(self):
        parcel = self.make_parcel()
        offers_url = f"/api/parcels/{parcel.id}/offers/"
        self.client.force_authenticate(user=self.courier)
        first = self.client.post(offers_url, {"price": "4000"}, format="json")
        self.assertEqual(first.status_code, 201)
        self.client.force_authenticate(user=self.other)
        second = self.client.post(offers_url, {"price": "3500"}, format="json")
        self.assertEqual(second.status_code, 201)
        self.client.force_authenticate(user=self.owner)
        accepted = self.client.post(f"/api/offers/{first.data['id']}/accept/")
        self.assertEqual(accepted.status_code, 201)
        self.assertEqual(Offer.objects.get(pk=second.data["id"]).status, Offer.Status.REJECTED)

    def test_only_parcel_owner_can_accept_offer(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.courier)
        offer = self.client.post(f"/api/parcels/{parcel.id}/offers/", {"price": "4000"}, format="json")
        self.client.force_authenticate(user=self.other)
        response = self.client.post(f"/api/offers/{offer.data['id']}/accept/")
        self.assertEqual(response.status_code, 403)

    def test_delivery_status_follows_order(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.courier)
        delivery_id = self.client.post(f"/api/parcels/{parcel.id}/accept/").data["id"]
        base = f"/api/deliveries/{delivery_id}/"
        self.assertEqual(self.client.post(base + "deliver/").status_code, 400)
        self.assertEqual(self.client.post(base + "pickup/").status_code, 200)
        self.assertEqual(self.client.post(base + "deliver/").status_code, 200)
        parcel.refresh_from_db()
        self.assertEqual(parcel.status, Parcel.Status.DELIVERED)

    def test_stranger_cannot_change_delivery_status(self):
        parcel = self.make_parcel()
        self.client.force_authenticate(user=self.courier)
        delivery_id = self.client.post(f"/api/parcels/{parcel.id}/accept/").data["id"]
        self.client.force_authenticate(user=self.other)
        response = self.client.post(f"/api/deliveries/{delivery_id}/pickup/")
        self.assertEqual(response.status_code, 403)


class FilterTests(ApiTestBase):
    def setUp(self):
        self.cheap = self.make_parcel(
            title="Laptop bag",
            from_city=self.city_a,
            to_city=self.city_b,
            price=Decimal("3000"),
        )
        self.expensive = self.make_parcel(
            title="Winter coat",
            from_city=self.city_b,
            to_city=self.city_a,
            price=Decimal("9000"),
        )

    def test_filter_by_from_city(self):
        response = self.client.get(f"/api/parcels/?from_city={self.city_a.id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.cheap.id)

    def test_filter_by_min_price(self):
        response = self.client.get("/api/parcels/?min_price=5000")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.expensive.id)

    def test_search_by_title(self):
        response = self.client.get("/api/parcels/?search=Laptop")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], self.cheap.id)

    def test_ordering_by_price_descending(self):
        response = self.client.get("/api/parcels/?ordering=-price")
        self.assertEqual(response.data["results"][0]["id"], self.expensive.id)


class AuthTests(ApiTestBase):
    def test_token_login_and_me(self):
        response = self.client.post(
            "/api/auth/token/",
            {"username": "owner", "password": self.PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)

    def test_wrong_password_returns_401(self):
        response = self.client.post(
            "/api/auth/token/",
            {"username": "owner", "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["status"], 401)

    def test_register_creates_user_with_user_role(self):
        response = self.client.post(
            "/api/auth/register/",
            {"username": "newuser", "email": "new@example.com", "password": "Newuser12345!"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="newuser")
        self.assertTrue(user.groups.filter(name="user").exists())

    def test_register_duplicate_username_returns_400(self):
        response = self.client.post(
            "/api/auth/register/",
            {"username": "owner", "email": "dup@example.com", "password": "Newuser12345!"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)