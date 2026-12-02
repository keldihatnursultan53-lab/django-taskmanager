# Intercity Delivery (Django)

Қалааралық жолдама жеткізу платформасының backend жүйесі (Django, Django REST Framework, JWT). Жіберуші жолдаманы жариялайды, сол бағытпен баратын курьер оны алып, жеткізіп, ақы алады. Жоба 1–4 апталарда жасалған Task Manager жобасының үстіне құрылған: `tasks` қосымшасы оқу бөлігі ретінде сақталған, негізгі код `delivery` және `accounts` қосымшаларында.

## Іске қосу

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python setup_roles.py
python seed_parcels.py
python manage.py runserver
```

- `setup_roles.py` `admin` және `user` топтарын жасап, бар пайдаланушыларға рөл береді.
- `seed_parcels.py` қалаларды және 20 тест жолдаманы қосады (қайталап іске қосуға болады).
- Админ панель: http://127.0.0.1:8000/admin/

Автоматты тексеру скрипттері (уақытша деректер жасап, өшіреді):
```bash
python check_roles.py
python check_flow.py
```

## Қосымшалар

| Қосымша | Мақсаты |
| --- | --- |
| `tasks` | 1–4 апта: Task Manager (оқу бөлігі) |
| `delivery` | Жолдамалар, сапарлар, қалалар, баға ұсыныстары, жеткізулер, рұқсаттар |
| `accounts` | Тіркелу, `me`, пайдаланушылар тізімі |

## API маршруттары (қысқаша)

| Әдіс | Маршрут | Сипаттама |
| --- | --- | --- |
| POST | `/api/auth/register/` | Тіркелу |
| POST | `/api/auth/token/` | Кіру, `access` және `refresh` токендері |
| POST | `/api/auth/token/refresh/` | Жаңа `access` алу |
| GET | `/api/auth/me/` | Өз деректері (токен керек) |
| GET | `/api/users/` | Пайдаланушылар тізімі (тек әкімші) |
| GET | `/api/cities/` | Қалалар |
| GET | `/api/cities/<id>/parcels/` | Қаладан шығатын жолдамалар |
| GET, POST | `/api/parcels/` | Жолдамалар тізімі (сүзу, іздеу, сұрыптау), жолдама жасау |
| GET, PUT, PATCH, DELETE | `/api/parcels/<id>/` | Бір жолдама |
| POST | `/api/parcels/<id>/accept/` | Жолдаманы бірден қабылдау |
| GET, POST | `/api/parcels/<id>/offers/` | Баға ұсыныстары |
| POST | `/api/offers/<id>/accept/`, `/api/offers/<id>/reject/` | Ұсынысты қабылдау, қайтару |
| GET, POST | `/api/trips/` | Сапарлар |
| GET, PUT, PATCH, DELETE | `/api/trips/<id>/` | Бір сапар |
| GET, POST | `/api/trips/<id>/stops/` | Сапардың аялдамалары |
| GET | `/api/deliveries/`, `/api/deliveries/<id>/` | Жеткізулер |
| POST | `/api/deliveries/<id>/pickup/`, `/api/deliveries/<id>/deliver/` | Жеткізу күйін өзгерту |

Қателер: `400` (қате деректер), `401` (токен жоқ), `403` (рұқсат жоқ), `404` (табылмады).

## Практикалық жұмыс 1

Маршруттар:
- GET /health/ → {"status": "ok"}

## Практикалық жұмыс 2: URL, View, HTTP

Маршруттар:
- GET / → басты бет
- GET /about/ → жоба туралы
- GET /tasks/ → тапсырмалар тізімі
- GET /tasks/<id>/ → бір тапсырма (табылмаса 404)
- POST /echo/ → жіберілген JSON-ды қайтарады (қате JSON → 400)

POST тексеру (Windows PowerShell):
```powershell
Set-Content -Path "$env:TEMP\good.json" -Value '{"name": "Aibek", "age": 19}'
curl.exe -i -X POST http://127.0.0.1:8000/echo/ -H "Content-Type: application/json" --data "@$env:TEMP\good.json"
```

## Практикалық жұмыс 3: Модельдер және SQLite

Модель Task: title, description, status (todo / in_progress / done), created_at.

Командалар:
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py shell
```

ORM мысалдары:
```python
Task.objects.create(title="...", status="todo")
Task.objects.filter(status="done")
Task.objects.order_by("created_at")
```

## Практикалық жұмыс 4: Django Admin

Командалар:
```bash
python manage.py createsuperuser
python manage.py runserver
```

Админ панель: http://127.0.0.1:8000/admin/

Task моделінде бағандар: title, status, created_at. Сүзгі: status. Іздеу: title.

## Практикалық жұмыс 5: Intercity Delivery жобасын жобалау

Жоба 1–4 апталарда жасалған Task Manager жобасының үстіне құрылады. `tasks` қосымшасы оқу бөлігі ретінде сақталады және жұмыс істей береді, ал негізгі жоба `delivery` қосымшасында.

### Мақсаты
Қалааралық жолдама жеткізу платформасының backend жүйесі. Жіберуші жолдаманы жариялайды, сол бағытпен баратын курьер оны алып, жеткізіп, ақы алады. Жүйе жолдама күйін, бағаны және жеткізу барысын бақылайды.

### Негізгі функциялар
1. Тіркелу және пайдаланушы профилі.
2. Жолдама жасау (қайдан, қайда, мазмұны, салмағы, мерзімі, бағасы, тапсыру тәсілі).
3. Курьердің сапарын жариялау.
4. Жолдамаларды қала, күн және баға бойынша іздеу және сүзу.
5. Жолдаманы бірден қабылдау немесе өз бағасын ұсыну.
6. Жеткізу күйін бақылау (қабылданды, алынды, жеткізілді, расталды).
7. Кепілдік төлем және қабылдаушының растауы.
8. Курьердің орналасуын бақылау.

### Сущностьтер
- **City**: name, region.
- **Profile**: user (OneToOne), phone, home_city (FK), is_verified.
- **Parcel**: sender (FK), from_city, to_city (FK), title, declared_contents, weight_kg, size, pickup_from, deliver_by, price, handover_method, pickup_fee, status.
- **Trip**: courier (FK), from_city, to_city (FK), departure_at, free_capacity_kg, transport, status.
- **TripStop**: trip (FK), city (FK), order, arrival_at.
- **Offer**: parcel (FK), courier (FK), price, status.
- **Delivery**: parcel (OneToOne), courier (FK), trip (FK), agreed_price, total_price, status.
- **Payment**: delivery (OneToOne), payer (FK), amount, status.
- **LocationPing**: delivery (FK), latitude, longitude, recorded_at.

### ER-диаграмма
```mermaid
erDiagram
    USER ||--|| PROFILE : "has"
    CITY ||--o{ PROFILE : "home city"
    USER ||--o{ PARCEL : "sends"
    CITY ||--o{ PARCEL : "from city"
    CITY ||--o{ PARCEL : "to city"
    USER ||--o{ TRIP : "makes"
    CITY ||--o{ TRIP : "from city"
    CITY ||--o{ TRIP : "to city"
    TRIP ||--o{ TRIP_STOP : "has stops"
    CITY ||--o{ TRIP_STOP : "stop city"
    PARCEL ||--o{ OFFER : "receives"
    USER ||--o{ OFFER : "proposes"
    PARCEL ||--o| DELIVERY : "has"
    USER ||--o{ DELIVERY : "carries"
    TRIP |o--o{ DELIVERY : "used in"
    OFFER |o--o{ DELIVERY : "leads to"
    DELIVERY ||--o| PAYMENT : "paid by"
    DELIVERY ||--o{ LOCATION_PING : "tracks"
```

### Командалар
```bash
python manage.py makemigrations delivery
python manage.py migrate
python manage.py runserver
```
Админ панель: http://127.0.0.1:8000/admin/

## Практикалық жұмыс 6: REST API және CRUD

`Parcel` (жолдама) сущносы үшін Django view арқылы CRUD API жасалды (`JsonResponse`, DRF 7-аптада қосылады).

| Әдіс | Маршрут | Сипаттама | Сәтті жауап | Қате |
| --- | --- | --- | --- | --- |
| GET | `/api/parcels/` | жолдамалар тізімі | 200 | |
| POST | `/api/parcels/` | жолдама жасау | 201 | 400 |
| GET | `/api/parcels/<id>/` | бір жолдама | 200 | 404 |
| PUT | `/api/parcels/<id>/` | толық жаңарту | 200 | 400, 404 |
| DELETE | `/api/parcels/<id>/` | өшіру | 204 | 404 |

Міндетті өрістер: `sender`, `from_city`, `to_city`, `title`, `declared_contents`, `weight_kg`, `pickup_from`, `deliver_by`, `price`, `is_declaration_confirmed`. Қосымша: `size`, `allow_offers`, `handover_method`, `pickup_address`, `pickup_fee`.

`sender` әзірге денеде беріледі, аутентификация қосылғанда (11-апта) ол токеннен алынады.

POST денесінің мысалы:
```json
{
  "sender": 2, "from_city": 1, "to_city": 2,
  "title": "Gift box", "declared_contents": "A small gift",
  "weight_kg": 1.5, "pickup_from": "2026-12-01T10:00:00+05:00",
  "deliver_by": "2026-12-04T18:00:00+05:00",
  "price": 4000, "is_declaration_confirmed": true
}
```

HTTP статустары: 200 (сәтті), 201 (жасалды), 204 (өшірілді), 400 (қате деректер), 404 (табылмады), 405 (әдіске рұқсат жоқ).

CSRF: API маршруттары `@csrf_exempt` арқылы босатылған, себебі кейін аутентификация токенмен (JWT) жүреді, ал CSRF қорғанысы cookie негізіндегі сеанстарға керек. Жобаның қалған бөліктерінде (Admin) `CsrfViewMiddleware` қосулы тұр.

## Практикалық жұмыс 7: Django REST Framework

API Django REST Framework-ке көшірілді. Маршруттар өзгерген жоқ, бірақ `JsonResponse` орнына сериализатор мен DRF generic view қолданылады.

- `ParcelSerializer` (`delivery/serializers.py`): `ModelSerializer`, `Parcel` үшін. Өрістер типі мен міндеттілігі модельден алынады.
- `ParcelListCreateView`: `GET` және `POST` `/api/parcels/`.
- `ParcelDetailView`: `GET`, `PUT`, `PATCH`, `DELETE` `/api/parcels/<id>/`.

| Әдіс | Маршрут | Сипаттама | Сәтті жауап | Қате |
| --- | --- | --- | --- | --- |
| GET | `/api/parcels/` | жолдамалар тізімі | 200 | |
| POST | `/api/parcels/` | жолдама жасау | 201 | 400 |
| GET | `/api/parcels/<id>/` | бір жолдама | 200 | 404 |
| PUT | `/api/parcels/<id>/` | толық жаңарту | 200 | 400, 404 |
| PATCH | `/api/parcels/<id>/` | жартылай жаңарту | 200 | 400, 404 |
| DELETE | `/api/parcels/<id>/` | өшіру | 204 | 404 |

Тексерулер: міндетті өрістер, `weight_kg > 0`, `price > 0`, `size` және `handover_method` мәндері, ондық сандардың өлшемі. `status` пен `created_at` тек оқуға арналған (клиент өзгерте алмайды).

Қателер форматы: `{"өріс": ["хабарлама"]}`. Табылмаса: `404`, `{"detail": "..."}`.

DRF Browsable API: серверді қосып, браузерде `http://127.0.0.1:8000/api/parcels/` ашыңыз.

Орнату:
```bash
pip install -r requirements.txt
python manage.py runserver
```

## Практикалық жұмыс 8: Байланысты модельдер және API кеңейту

Жобада 9 модель бар, олар `ForeignKey` және `OneToOne` арқылы байланысқан (ER-диаграмма жоғарыда). Бұл аптада `City`, `Trip` және жаңа `TripStop` (курьер маршрутындағы жол бойы қалалар) үшін API жасалды.

| Әдіс | Маршрут | Сипаттама | Сәтті жауап | Қате |
| --- | --- | --- | --- | --- |
| GET | `/api/cities/` | қалалар тізімі | 200 | |
| GET | `/api/cities/<id>/parcels/` | қаладан шығатын сәлемдемелер | 200 | 404 |
| GET, POST | `/api/trips/` | сапарлар тізімі, сапар жасау | 200, 201 | 400 |
| GET, PUT, PATCH, DELETE | `/api/trips/<id>/` | бір сапар | 200, 204 | 400, 404 |
| GET, POST | `/api/trips/<id>/stops/` | сапардың жол бойы қалалары | 200, 201 | 400, 404 |

Байланысты деректер жауапта көрінеді: сәлемдемеде `sender_username`, `from_city_name`, `to_city_name`; сапарда `courier_username`, қала аттары және ішкі `stops` тізімі.

Жоқ id берілсе (мысалы, `"from_city": 999`), жауап `400` және `Invalid pk "999" - object does not exist.` Жоқ сапар немесе қала адресінде `404` қайтарылады.

Тексерулер: `free_capacity_kg > 0`, сапардың бастапқы және соңғы қалалары әртүрлі, аялдама нөмірі сапар ішінде бірегей, аялдама бастапқы немесе соңғы қала болмайды.

## Практикалық жұмыс 9: Сүзу, іздеу, сұрыптау және пагинация

`GET /api/parcels/` тізімі query-параметрлерді қабылдайды. Барлық тізімдер бетіне 5 жазбамен беріледі (`PAGE_SIZE = 5`). Сүзгілер `delivery/filters.py` ішіндегі `ParcelFilter` класында жазылған.

| Параметр | Мысал | Сипаттама |
| --- | --- | --- |
| `from_city` | `?from_city=1` | қала id бойынша шығу қаласы |
| `to_city` | `?to_city=3` | қала id бойынша баратын қала |
| `status` | `?status=open` | күй: `open`, `assigned`, `in_transit`, `delivered`, `cancelled` |
| `size` | `?size=M` | өлшем: `S`, `M`, `L` |
| `handover_method` | `?handover_method=courier_pickup` | тапсыру тәсілі |
| `min_price`, `max_price` | `?min_price=3000&max_price=8000` | баға диапазоны |
| `max_weight` | `?max_weight=3` | салмақ шегі (кг) |
| `search` | `?search=gift` | `title`, `declared_contents`, `pickup_address` өрістерінде мәтін бойынша іздеу |
| `ordering` | `?ordering=-price` | сұрыптау: `created_at`, `price`, `pickup_from`, `deliver_by`, `weight_kg`; `-` белгісі кему ретін береді |
| `page` | `?page=2` | бет нөмірі (бетіне 5 жазба) |

Параметрлерді біріктіруге болады:
```
/api/parcels/?from_city=1&min_price=5000&ordering=-price&page=1
```

Жауап пішімі:
```json
{
  "count": 23,
  "next": "http://127.0.0.1:8000/api/parcels/?page=2",
  "previous": null,
  "results": [ ... 5 сәлемдеме ... ]
}
```

Қателер: жоқ бет `?page=99` → `404`; жоқ қала `?from_city=999` → `400`.

`GET /api/trips/` тізімі де сүзуді (`from_city`, `to_city`, `status`, `transport`) және сұрыптауды (`departure_at`, `free_capacity_kg`, `created_at`) қолдайды.

Тест деректер: `python seed_parcels.py` (қалаларды және 20 сәлемдемені қосады, қайталап іске қосуға болады).

Орнату: `pip install -r requirements.txt` (django-filter қосылды).

## Практикалық жұмыс 10 (work-10): Тіркелу және пайдаланушы деректері

- Іске асырылған endpoint-тер:
  - `POST /api/auth/register/`: жаңа пайдаланушыны тіркеу (`create_user` арқылы құпиясөзді хэштеу, `username` бірегейлігін тексеру).
  - `GET /api/auth/me/`: пайдаланушы деректерін алу.
- Postman арқылы тіркелу (`201`), қайталанған `username` қатесі (`400`), `/api/auth/me/` (`200`) және алдыңғы апталардың маршруттары тексерілді.

## Практикалық жұмыс 11 (work-11): JWT авторизация және жазу операцияларын қорғау

- SimpleJWT қосылды: `POST /api/auth/token/` және `POST /api/auth/token/refresh/`.
- Жазу операциялары (`POST`, `PUT`, `PATCH`, `DELETE`) тек токені бар пайдаланушыға рұқсат, `GET` бәріне ашық.
- Жолдама жасағанда `Parcel.sender = request.user`, `sender` өрісі денеден қабылданбайды.
- `GET /api/auth/me/` токен иесінің деректерін қайтарады.
- Postman арқылы тексерілді: токен алу, 401, жолдама жасау, refresh.

## Рөлдер және рұқсаттар (12-апта, СРСП 3)

Рөлдер Django топтары арқылы жүзеге асады: `admin` және `user`. Жаңа тіркелген пайдаланушы автоматты `user` тобына түседі (`delivery/signals.py`), суперпайдаланушы `admin` тобына түседі. Бар пайдаланушыларға рөл беру: `python setup_roles.py`.

Permission-класстар `delivery/permissions.py` ішінде: `IsAdminRole`, `IsOwnerOrAdmin`, `ParcelOpenOrAdmin`, `TripStopOwnerOrAdmin`.

Тест пайдаланушылар: `admin1` (әкімші), `owner1` және `other2` (пайдаланушы).

### Рұқсат матрицасы

| Әрекет | Анонимді | Пайдаланушы | Әкімші |
| --- | --- | --- | --- |
| Жолдамалар мен сапарларды көру | иә | иә | иә |
| Жолдама жасау | жоқ (401) | иә | иә |
| Сапар жасау | жоқ (401) | иә | иә |
| Өз жолдамасын өзгерту, өшіру (open күйінде) | жоқ (401) | иә | иә |
| Өз жолдамасын өзгерту, өшіру (open емес күйде) | жоқ (401) | жоқ (403) | иә |
| Басқа адамның жолдамасын өзгерту, өшіру | жоқ (401) | жоқ (403) | иә |
| Өз сапарын өзгерту, өшіру | жоқ (401) | иә | иә |
| Басқа адамның сапарын өзгерту, өшіру | жоқ (401) | жоқ (403) | иә |
| Басқа адамның сапарына аялдама қосу | жоқ (401) | жоқ (403) | иә |
| Пайдаланушылар тізімі (`GET /api/users/`) | жоқ (401) | жоқ (403) | иә |

### Тексеру сценарийлері

| Сценарий | Нәтиже |
| --- | --- |
| Токенсіз `PATCH /api/parcels/<id>/` | 401 |
| `other2` басқа адамның жолдамасын өзгертеді | 403 |
| `owner1` өз жолдамасын өзгертеді | 200 |
| `admin1` басқа адамның жолдамасын өзгертеді | 200 |
| `owner1` `assigned` күйіндегі жолдаманы өзгертеді | 403 |
| `owner1` жолдама жасайды, `sender` токеннен алынады | 201 |
| `owner1` сапар жасайды, `courier` токеннен алынады | 201 |
| `owner1` `GET /api/users/` жібереді | 403 |
| `admin1` `GET /api/users/` жібереді | 200 |

Рұқсаттарды автоматты тексеру: `python check_roles.py` (19 тексеру, уақытша пайдаланушылар жасап, өшіреді).

## Қабылдау, баға ұсыныстары және жеткізу күйлері (12 Б)

| Маршрут | Кім | Сипаттама |
| --- | --- | --- |
| `POST /api/parcels/<id>/accept/` | кірген пайдаланушы (өз жолдамасынан басқа) | Жолдаманы тізімдегі бағамен бірден қабылдайды, жеткізу жасалады |
| `GET, POST /api/parcels/<id>/offers/` | кірген пайдаланушы | `POST`: курьер баға ұсынады (`price`, `message`). `GET`: иесі барлық ұсынысты, курьер өз ұсынысын көреді |
| `POST /api/offers/<id>/accept/` | жолдама иесі, әкімші | Ұсынысты қабылдайды, қалғандары автоматты `rejected` болады |
| `POST /api/offers/<id>/reject/` | жолдама иесі, әкімші | Ұсынысты қайтарады |
| `GET /api/deliveries/`, `GET /api/deliveries/<id>/` | қатысушылар, әкімші | Өз жеткізулерін көреді |
| `POST /api/deliveries/<id>/pickup/` | сол курьер, әкімші | Алды (`accepted` → `picked_up`) |
| `POST /api/deliveries/<id>/deliver/` | сол курьер, әкімші | Тапсырды (`picked_up` → `delivered`) |

Ережелер: өз жолдамасын қабылдауға не оған ұсыныс жасауға болмайды (400), тек `open` күйдегі жолдамаға қабылдау және ұсыныс жасалады (400), бөтен жеткізудің күйін өзгертуге болмайды (403), күй реті бұзылса 400.

Автоматты тексеру: `python check_flow.py` (қабылдау, ұсыныстар, жеткізу күйлері).

## Практикалық жұмыс 13 (work-13): Валидация және автоматты тесттер

### Валидация ережелері

Ережелер `delivery/serializers.py` ішінде (`ParcelSerializer`):

| Ереже | Өріс | Қате кезінде |
| --- | --- | --- |
| Салмақ 0-ден үлкен және 30 кг-нан аспайды | `weight_kg` | 400 |
| Баға 0-ден үлкен | `price` | 400 |
| Тыйым салынған зат жоқ екені расталған | `is_declaration_confirmed` | 400 |
| Жіберу және баратын қала әртүрлі | `to_city` | 400 |
| Жеткізу мерзімі алу уақытынан кеш | `deliver_by` | 400 |

Қосымша ережелер: курьер өз жолдамасын қабылдай алмайды, жолдаманы екі рет қабылдауға болмайды, жеткізу күйі ретімен өзгереді (12Б).

### Қателердің бірыңғай форматы

Барлық қате (400, 401, 403, 404) бір пішінде қайтады (`delivery/exceptions.py`, `EXCEPTION_HANDLER`):

```json
{
  "status": 400,
  "message": "Деректер дұрыс емес.",
  "errors": {
    "weight_kg": ["Салмақ 0-ден үлкен және 30 кг-нан аспауы керек."]
  }
}
```

Өріске қатысты емес қателерде (401, 403, 404) `errors` бос болады, ал `message` ішінде түсініктеме тұрады.

### Автоматты тесттер

Тесттер `delivery/tests.py` ішінде (`APITestCase`): CRUD, валидация, рұқсаттар, қабылдау және ұсыныстар, сүзу, кіру және тіркелу. Іске қосу:

```bash
python manage.py test delivery -v 2
```

Django әр іске қосуда уақытша база жасайды, нақты деректер өзгермейді.

## Іске қосу

Талап: Python 3.12+, PostgreSQL 16+ (орнатылған және қосулы).

1. PostgreSQL-де база мен пайдаланушы жасау (`psql -U postgres -h localhost`):

```sql
CREATE USER intercity_user WITH PASSWORD 'өз_құпиясөзің' CREATEDB;
CREATE DATABASE intercity_db OWNER intercity_user;
```

2. Орта айнымалыларын баптау. `.env.example` файлын `.env` деп көшіріп, мәндерін толтыру (`SECRET_KEY` жасау үшін: `python -c "import secrets; print(secrets.token_urlsafe(50))"`):

```bash
copy .env.example .env
```

3. Орта мен тәуелділіктерді орнату, миграция, тест деректер:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python seed_users.py
python seed_parcels.py
python manage.py runserver
```

- Тест аккаунттар (`seed_users.py`): `admin1` / `Admin12345!` (әкімші), `owner1` / `Owner12345!`, `other2` / `Other12345!`, `sender1` / `Sender12345!` (пайдаланушылар). Бұл тек жергілікті демонстрация үшін.
- `seed_parcels.py` қалаларды және 20 тест жолдаманы қосады.
- Админ панель: http://127.0.0.1:8000/admin/

Автоматты тексеру:

```bash
python manage.py test delivery -v 2
python check_roles.py
python check_flow.py
```

## Практикалық жұмыс 14 (work-14): PostgreSQL және баптаулар

- Дерекқор SQLite-тан PostgreSQL-ге көшірілді. Драйвер: `psycopg`.
- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` және база байланысының деректері кодтан алынып, `.env` файлына көшірілді. `taskmanager/settings.py` оларды `python-dotenv` арқылы оқиды.
- `.env` Git-ке түспейді (`.gitignore` ішінде). Үлгі: `.env.example` (құпиясыз).
- Ескі `SECRET_KEY` ауыстырылды, жаңасы тек `.env` ішінде.

### Орта айнымалылары

| Айнымалы | Мағынасы | Мысал |
| --- | --- | --- |
| `SECRET_KEY` | Django құпия кілті | ұзын кездейсоқ мәтін |
| `DEBUG` | Жөндеу режимі (өндірісте `False`) | `True` |
| `ALLOWED_HOSTS` | Рұқсат етілген хосттар, үтірмен | `127.0.0.1,localhost` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | PostgreSQL базасы, пайдаланушысы, құпиясөзі | `intercity_db` |
| `DB_HOST`, `DB_PORT` | PostgreSQL мекенжайы | `localhost`, `5432` |

### Қорғау сұрақтары

- **PostgreSQL мен SQLite айырмашылығы.** SQLite бір файл, серверсіз, бір пайдаланушыға лайық. PostgreSQL бөлек сервер: көп пайдаланушының бір мезгілдегі жұмысын, транзакцияларды, құқықтарды және үлкен деректі қолдайды.
- **Орта айнымалылары не үшін.** Құпия деректі (кілт, құпиясөз) кодтан және Git-тен бөлек сақтау үшін, және әр ортада (өз компьютер, сервер, Docker) өзгеше баптау беру үшін.
- **Неге `DEBUG` өндірісте өшірулі.** Қате кезінде Django код, баптаулар және ішкі жолдарды браузерге көрсетеді, бұл шабуылшыға ақпарат береді.

## СРСП 4: орналастыруға дайындық

### Архитектура схемасы

```mermaid
flowchart LR
    Client["Postman / Браузер"] --> URLS["taskmanager/urls.py"]
    URLS --> Views["delivery және accounts view-лары"]
    Views --> Perm["Permission-класстар (JWT, рөлдер)"]
    Views --> Ser["Serializer-лер (валидация)"]
    Ser --> ORM["Django ORM"]
    ORM --> DB[("PostgreSQL")]
    Views --> Err["exceptions.py (бірыңғай қате форматы)"]
    Env[".env (құпия баптаулар)"] --> Settings["settings.py"]
    Settings --> DB


## Docker арқылы іске қосу (15-апта)

### Талаптар
- Docker Desktop (Engine running күйінде)
- Жоба түбінде `.env` файлы (`.env.example` файлынан көшіріп толтырыңыз)

### Іске қосу
```
docker compose up --build -d
```
Контейнер қосылғанда миграциялар мен `collectstatic` автоматты орындалады.

### Тест деректер (бірінші рет)
```
docker compose exec web python seed_users.py
docker compose exec web python seed_parcels.py
docker compose exec web python setup_roles.py
```

### Тексеру
- API: http://127.0.0.1:8000/api/parcels/
- Admin: http://127.0.0.1:8000/admin/
- Тесттер: `docker compose exec web python manage.py test delivery -v 2`
- Күй: `docker compose ps`, журнал: `docker compose logs web`

### Тоқтату
```
docker compose down
```
Деректер `pgdata` көлемінде сақталады. `docker compose down -v` деректерді өшіреді.

### Құрылым
- `web`: Django + gunicorn (порт 8000)
- `db`: PostgreSQL 16, сыртқа порт шығарылмаған; `web` оған `db` атымен қосылады (`DB_HOST=db`)

### Жиі қателер
| Қате | Шешімі |
|---|---|
| port is already allocated (8000) | Жергілікті `runserver` тоқтату |
| password authentication failed | `docker compose down -v`, қайта іске қосу |
| DisallowedHost | `.env` ішіндегі `ALLOWED_HOSTS` тексеру |
| entrypoint қатесі (CRLF) | `Dockerfile` ішіндегі `sed` жолы мұны түзетеді |


## Сайт үшін API толықтырулары

| Өзгеріс | Сипаттама |
| --- | --- |
| `GET /api/cities/` | Бет-бетке бөлінбейді, барлық қала бір жауапта (тізім) |
| `GET /api/parcels/?mine=true` | Тек өз жолдамаларым (токен керек, токенсіз тізім бос) |
| `GET /api/parcels/?sender=<id>` | Жіберуші бойынша сүзу |
| `GET /api/trips/?mine=true` | Тек өз сапарларым (токен керек, токенсіз тізім бос) |
| `GET /api/trips/?courier=<id>` | Курьер бойынша сүзу |
| `GET /api/offers/` | Курьер өз ұсыныстарын көреді (әкімші бәрін). Сүзгі: `status`, `parcel`. Сұрыптау: `created_at`, `price`. Токен керек (401) |
| `GET /api/auth/me/` | Жауапқа `is_admin` қосылды |


## 13Б: Төлем имитациясы (Escrow) және курьер орналасуы (LocationPing)

### Жаңа API маршруттары

| Әдіс | Маршрут | Кімге рұқсат | Сипаттама |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/deliveries/<id>/pay/` | Жолдама иесі, әкімші | Жеткізу `accepted` күйінде болғанда төлем жасалады (`status = held`, `amount = total_price`) және 6 таңбалы растау коды жасалады. |
| `POST` | `/api/deliveries/<id>/confirm/` | Сол курьер, әкімші | Денеде `{"code": "123456"}` жіберіледі. Жеткізу `delivered` және төлем `held` күйінде болса, код сәйкес келгенде жеткізу `confirmed`, ал төлем `released` болады. |
| `POST` | `/api/deliveries/<id>/location/` | Сол курьер, әкімші | Жеткізу `picked_up` күйінде болғанда курьер координаталарын (`latitude`: -90..90, `longitude`: -180..180) жібереді. |
| `GET` | `/api/deliveries/<id>/location/` | Қатысушылар (жіберуші, курьер), әкімші | Жеткізу бойынша соңғы 20 координат нүктесін (`-recorded_at` ретімен) қайтарады. Бөтен адамға `404`. |

### Бизнес-ережелер мен қауіпсіздік
* **Растау кодын жасыру:** `confirmation_code` өрісі `GET /api/parcels/` және `GET /api/parcels/<id>/` жауабында тек жолдама иесіне (`sender`) және әкімшіге көрінеді; курьер мен басқа пайдаланушыларға қайтарылмайды.
* **Төлем күйі:** `DeliverySerializer` жауабына `payment_status` өрісі қосылды (төлем жасалмаса `null`, төленсе `held`, расталса `released`).
* **Транзакциялық қорғаныс:** Төлем жасау (`pay`) және растау (`confirm`) әрекеттері `transaction.atomic()` және `select_for_update()` арқылы орындалады, қайталап төлеуге немесе қате күйде растауға `400` қайтарылады.


## Сайт (web қосымшасы)

Сайт Django шаблондары мен JavaScript (fetch) арқылы API-ды қолданады. Bootstrap 5, React жоқ.

| Бет | Адрес |
|---|---|
| Тақта | / |
| Кіру, Тіркелу, Профиль | /login/, /register/, /profile/ |
| Жолдама жасау, беті, менікі | /parcels/new/, /parcels/<id>/, /my/parcels/ |
| Сапарлар, сапар жасау | /trips/, /trips/new/ |
| Жеткізу беті, менікі | /deliveries/<id>/, /my/deliveries/ |

Токендер localStorage-та сақталады (оқу жобасы үшін). Өндірісте HttpOnly cookie қауіпсізірек.
Пайдаланушы мәтіні бетке textContent арқылы қойылады (XSS-тен қорғау).