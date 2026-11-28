import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "taskmanager.settings")
django.setup()

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from delivery.models import City

User = get_user_model()
PASSWORD = "Test12345!"
NAMES = ["tmp_admin", "tmp_owner", "tmp_other"]

results = []


def check(title, expected, response):
    """Жауап кодын күтілген кодпен салыстырады."""
    ok = response.status_code == expected
    results.append(ok)
    mark = "OK  " if ok else "FAIL"
    print(f"{len(results):>2}. {mark} {title:<52} күтілген {expected}, алынған {response.status_code}")


def check_true(title, condition):
    """Шарт орындалғанын тексереді."""
    results.append(bool(condition))
    mark = "OK  " if condition else "FAIL"
    print(f"{len(results):>2}. {mark} {title}")


def make_client(username=None):
    """Токенсіз клиент не берілген пайдаланушының токені бар клиент жасайды."""
    client = APIClient(HTTP_HOST="127.0.0.1")
    if username:
        response = client.post(
            "/api/auth/token/",
            {"username": username, "password": PASSWORD},
            format="json",
        )
        client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    return client


# Бұрынғы іске қосудан қалған тест пайдаланушылар болса, өшіреміз
User.objects.filter(username__in=NAMES).delete()

cities = list(City.objects.order_by("id")[:2])
if len(cities) < 2:
    raise SystemExit("Базада кемінде 2 қала керек.")

User.objects.create_superuser("tmp_admin", "a@example.com", PASSWORD)
User.objects.create_user("tmp_owner", "o@example.com", PASSWORD)
User.objects.create_user("tmp_other", "x@example.com", PASSWORD)

parcel_body = {
    "from_city": cities[0].id,
    "to_city": cities[1].id,
    "title": "Рөл тесті",
    "declared_contents": "Құжаттар",
    "weight_kg": "2.5",
    "size": "S",
    "pickup_from": "2030-12-05T09:00:00Z",
    "deliver_by": "2030-12-08T18:00:00Z",
    "price": "5000",
    "allow_offers": True,
    "handover_method": "courier_pickup",
    "pickup_address": "Ақтау",
    "pickup_fee": "500",
    "is_declaration_confirmed": True,
}
trip_body = {
    "from_city": cities[0].id,
    "to_city": cities[1].id,
    "departure_at": "2030-12-10T08:00:00Z",
    "free_capacity_kg": "15",
    "transport": "car",
}

try:
    anon = make_client()
    admin = make_client("tmp_admin")
    owner = make_client("tmp_owner")
    other = make_client("tmp_other")
    owner_id = User.objects.get(username="tmp_owner").id

    print("Рөлдер:")
    for name in NAMES:
        groups = User.objects.get(username=name).groups.values_list("name", flat=True)
        print(f"   {name} -> {', '.join(groups)}")
    print()

    # Пайдаланушылар тізімі: тек әкімші
    check("Анонимді: GET /api/users/", 401, anon.get("/api/users/"))
    check("user: GET /api/users/", 403, owner.get("/api/users/"))
    check("admin: GET /api/users/", 200, admin.get("/api/users/"))

    # Жолдама
    created = owner.post("/api/parcels/", parcel_body, format="json")
    check("owner: жолдама жасау", 201, created)
    if created.status_code != 201:
        print("Жолдама жасалмады:", created.data)
        raise SystemExit
    check_true("sender токен иесіне тең", created.data.get("sender") == owner_id)

    url = f"/api/parcels/{created.data['id']}/"
    check("Анонимді: жолдаманы PATCH", 401, anon.patch(url, {"title": "X"}, format="json"))
    check("other: бөтен жолдаманы PATCH", 403, other.patch(url, {"title": "X"}, format="json"))
    check("other: бөтен жолдаманы DELETE", 403, other.delete(url))
    check("owner: өз жолдамасын PATCH", 200, owner.patch(url, {"title": "Жаңа атау"}, format="json"))
    check("admin: бөтен жолдаманы PATCH", 200, admin.patch(url, {"title": "Әкімші"}, format="json"))

    # Жолдама open күйінде болмаса, иесі өзгерте алмайды
    from delivery.models import Parcel

    Parcel.objects.filter(pk=created.data["id"]).update(status="assigned")
    check("owner: assigned жолдаманы PATCH", 403, owner.patch(url, {"title": "Y"}, format="json"))
    check("admin: assigned жолдаманы PATCH", 200, admin.patch(url, {"title": "Z"}, format="json"))
    Parcel.objects.filter(pk=created.data["id"]).update(status="open")
    check("owner: өз жолдамасын DELETE", 204, owner.delete(url))

    # Сапар
    trip = owner.post("/api/trips/", trip_body, format="json")
    check("owner: сапар жасау", 201, trip)
    if trip.status_code != 201:
        print("Сапар жасалмады:", trip.data)
        raise SystemExit
    check_true("courier токен иесіне тең", trip.data.get("courier") == owner_id)

    trip_url = f"/api/trips/{trip.data['id']}/"
    check("other: бөтен сапарды PATCH", 403, other.patch(trip_url, {"free_capacity_kg": "5"}, format="json"))
    check("owner: өз сапарын PATCH", 200, owner.patch(trip_url, {"free_capacity_kg": "5"}, format="json"))
    check("other: бөтен сапарды DELETE", 403, other.delete(trip_url))
    check("admin: бөтен сапарды DELETE", 204, admin.delete(trip_url))
finally:
    User.objects.filter(username__in=NAMES).delete()
    print()
    print(f"Нәтиже: {sum(results)} / {len(results)} тексеру сәтті.")
    print("Тест пайдаланушылар өшірілді.")