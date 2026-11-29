import os
from decimal import Decimal

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "taskmanager.settings")
django.setup()

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from delivery.models import City, Offer, Parcel

User = get_user_model()
PASSWORD = "Test12345!"
NAMES = ["tmp_admin", "tmp_sender", "tmp_courier", "tmp_other"]

results = []


def check(title, expected, response):
    ok = response.status_code == expected
    results.append(ok)
    mark = "OK  " if ok else "FAIL"
    print(f"{len(results):>2}. {mark} {title:<55} күтілген {expected}, алынған {response.status_code}")
    if not ok:
        print("      жауап:", getattr(response, "data", None))


def check_true(title, condition):
    results.append(bool(condition))
    mark = "OK  " if condition else "FAIL"
    print(f"{len(results):>2}. {mark} {title}")


def make_client(username=None):
    client = APIClient(HTTP_HOST="127.0.0.1")
    if username:
        response = client.post(
            "/api/auth/token/",
            {"username": username, "password": PASSWORD},
            format="json",
        )
        client.credentials(HTTP_AUTHORIZATION="Bearer " + response.data["access"])
    return client


def cleanup():
    Parcel.objects.filter(sender__username__in=NAMES).delete()
    User.objects.filter(username__in=NAMES).delete()


cleanup()

cities = list(City.objects.order_by("id")[:2])
if len(cities) < 2:
    raise SystemExit("Базада кемінде 2 қала керек.")

User.objects.create_superuser("tmp_admin", "a@example.com", PASSWORD)
for name in ["tmp_sender", "tmp_courier", "tmp_other"]:
    User.objects.create_user(name, f"{name}@example.com", PASSWORD)


def parcel_body(title):
    return {
        "from_city": cities[0].id,
        "to_city": cities[1].id,
        "title": title,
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


try:
    anon = make_client()
    admin = make_client("tmp_admin")
    sender = make_client("tmp_sender")
    courier = make_client("tmp_courier")
    other = make_client("tmp_other")

    def new_parcel(title):
        response = sender.post("/api/parcels/", parcel_body(title), format="json")
        if response.status_code != 201:
            raise SystemExit(f"Жолдама жасалмады: {response.data}")
        return response.data["id"]

    # --- А: бірден қабылдау ---
    print("А. Жолдаманы бірден қабылдау")
    p1 = new_parcel("Тест 1")
    accept1 = f"/api/parcels/{p1}/accept/"
    check("Анонимді: жолдаманы қабылдау", 401, anon.post(accept1))
    check("Жіберуші: өз жолдамасын қабылдау", 400, sender.post(accept1))
    response = courier.post(accept1)
    check("Курьер: жолдаманы қабылдау", 201, response)
    check_true("Келісілген баға жолдама бағасына тең (5000)", Decimal(response.data["agreed_price"]) == Decimal("5000"))
    check_true("Жалпы баға = баға + алу ақысы (5500)", Decimal(response.data["total_price"]) == Decimal("5500"))
    check_true("Жолдама күйі assigned болды", Parcel.objects.get(pk=p1).status == "assigned")
    check("Курьер: екінші рет қабылдау", 400, courier.post(accept1))
    check("Басқа курьер: қабылданған жолдаманы қабылдау", 400, other.post(accept1))

    # --- Б: баға ұсыныстары ---
    print("\nБ. Баға ұсыныстары")
    p3 = new_parcel("Тест 3")
    offers_url = f"/api/parcels/{p3}/offers/"
    check("Жіберуші: өз жолдамасына ұсыныс", 400, sender.post(offers_url, {"price": "4000"}, format="json"))
    offer1 = courier.post(offers_url, {"price": "4000", "message": "Жолай аламын"}, format="json")
    check("Курьер: ұсыныс жасау", 201, offer1)
    check("Курьер: екінші күтіп тұрған ұсыныс", 400, courier.post(offers_url, {"price": "3900"}, format="json"))
    check("Басқа курьер: баға 0 болатын ұсыныс", 400, other.post(offers_url, {"price": "0"}, format="json"))
    offer2 = other.post(offers_url, {"price": "3500"}, format="json")
    check("Басқа курьер: ұсыныс жасау", 201, offer2)
    response = courier.get(offers_url)
    check("Курьер: ұсыныстар тізімі", 200, response)
    check_true("Курьер тек өз ұсынысын көреді (1)", response.data["count"] == 1)
    response = sender.get(offers_url)
    check("Жіберуші: ұсыныстар тізімі", 200, response)
    check_true("Жіберуші екі ұсынысты да көреді (2)", response.data["count"] == 2)

    offer1_url = f"/api/offers/{offer1.data['id']}/"
    check("Басқа адам: ұсынысты қабылдау", 403, other.post(offer1_url + "accept/"))
    check("Курьер: өз ұсынысын қабылдау", 403, courier.post(offer1_url + "accept/"))
    accepted = sender.post(offer1_url + "accept/")
    check("Жіберуші: ұсынысты қабылдау", 201, accepted)
    check_true("Келісілген баға ұсыныс бағасына тең (4000)", Decimal(accepted.data["agreed_price"]) == Decimal("4000"))
    check_true("Екінші ұсыныс автоматты rejected болды", Offer.objects.get(pk=offer2.data["id"]).status == "rejected")
    check("Жіберуші: қабылданған ұсынысты қайта қабылдау", 400, sender.post(offer1_url + "accept/"))
    check("Курьер: жабық жолдамаға ұсыныс", 400, courier.post(offers_url, {"price": "3000"}, format="json"))

    print("\nВ. Ұсынысты қайтару")
    p4 = new_parcel("Тест 4")
    offer3 = courier.post(f"/api/parcels/{p4}/offers/", {"price": "3000"}, format="json")
    reject_url = f"/api/offers/{offer3.data['id']}/reject/"
    check("Басқа адам: ұсынысты қайтару", 403, other.post(reject_url))
    check("Жіберуші: ұсынысты қайтару", 200, sender.post(reject_url))
    check_true("Ұсыныс күйі rejected болды", Offer.objects.get(pk=offer3.data["id"]).status == "rejected")

    # --- Г: жеткізу күйлері ---
    print("\nГ. Жеткізу күйлері")
    delivery_url = f"/api/deliveries/{accepted.data['id']}/"
    check("Басқа адам: pickup", 403, other.post(delivery_url + "pickup/"))
    check("Жіберуші: pickup", 403, sender.post(delivery_url + "pickup/"))
    check("Курьер: pickup алдында deliver", 400, courier.post(delivery_url + "deliver/"))
    response = courier.post(delivery_url + "pickup/")
    check("Курьер: pickup", 200, response)
    check_true("Жеткізу күйі picked_up", response.data["status"] == "picked_up")
    check_true("Жолдама күйі in_transit", Parcel.objects.get(pk=p3).status == "in_transit")
    check("Курьер: екінші рет pickup", 400, courier.post(delivery_url + "pickup/"))
    response = courier.post(delivery_url + "deliver/")
    check("Курьер: deliver", 200, response)
    check_true("Жеткізу күйі delivered", response.data["status"] == "delivered")
    check_true("Жолдама күйі delivered", Parcel.objects.get(pk=p3).status == "delivered")

    print("\nД. Жеткізулерді көру")
    response = sender.get("/api/deliveries/")
    check("Жіберуші: жеткізулер тізімі", 200, response)
    check_true("Жіберуші 2 жеткізуді көреді", response.data["count"] == 2)
    response = other.get("/api/deliveries/")
    check_true("Бөтен адам 0 жеткізуді көреді", response.data["count"] == 0)
    response = admin.get("/api/deliveries/")
    check_true("Әкімші кемінде 2 жеткізуді көреді", response.data["count"] >= 2)
    check("Бөтен адам: жеткізу бетін ашу", 404, other.get(delivery_url))
    check("Жіберуші: жеткізу бетін ашу", 200, sender.get(delivery_url))
finally:
    cleanup()
    print()
    print(f"Нәтиже: {sum(results)} / {len(results)} тексеру сәтті.")
    print("Тест деректер өшірілді.")