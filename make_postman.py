import json, os

BASE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(BASE, "postman"), exist_ok=True)
OUT = os.path.join(BASE, "postman", "intercity-delivery.postman_collection.json")

def st(code):
    return f'pm.test("Статус {code}", () => pm.response.to.have.status({code}));'
def one(codes):
    return f'pm.test("Статус {codes}", () => pm.expect(pm.response.code).to.be.oneOf({codes}));'
def setvar(name, expr):
    return f'pm.collectionVariables.set("{name}", {expr});'

def auth(tok):
    if tok is None:
        return {"type": "noauth"}
    return {"type": "bearer", "bearer": [{"key": "token", "value": "{{%s}}" % tok, "type": "string"}]}

def req(name, method, path, tok=None, body=None, tests=None, pre=None):
    r = {"method": method, "header": [], "url": "{{base_url}}" + path, "auth": auth(tok)}
    if body is not None:
        r["header"].append({"key": "Content-Type", "value": "application/json"})
        r["body"] = {"mode": "raw", "raw": body if isinstance(body, str) else json.dumps(body, ensure_ascii=False, indent=2),
                     "options": {"raw": {"language": "json"}}}
    ev = []
    if pre:
        ev.append({"listen": "prerequest", "script": {"type": "text/javascript", "exec": pre}})
    if tests:
        ev.append({"listen": "test", "script": {"type": "text/javascript", "exec": tests}})
    item = {"name": name, "request": r}
    if ev:
        item["event"] = ev
    return item

def login(name, user, pw, tokvar, refvar=None):
    t = [st(200), "const j = pm.response.json();",
         'pm.test("access токен бар", () => pm.expect(j.access).to.be.a("string"));',
         setvar(tokvar, "j.access")]
    if refvar:
        t.append(setvar(refvar, "j.refresh"))
    return req(name, "POST", "/api/auth/token/", None,
               '{"username": "%s", "password": "%s"}' % (user, pw), t)

def folder(name, items):
    return {"name": name, "item": items}

PARCEL_OK = '''{
  "from_city": {{city_a}},
  "to_city": {{city_b}},
  "title": "Postman тест жолдамасы",
  "declared_contents": "Құжаттар",
  "weight_kg": "2.5",
  "size": "S",
  "pickup_from": "{{pickup_from}}",
  "deliver_by": "{{deliver_by}}",
  "price": "5000",
  "allow_offers": true,
  "handover_method": "courier_pickup",
  "pickup_address": "Ақтау",
  "pickup_fee": "500",
  "is_declaration_confirmed": true
}'''
PARCEL_BAD = PARCEL_OK.replace('"weight_kg": "2.5"', '"weight_kg": "50"')

auth_f = folder("1. Auth", [
    req("1.1 Тіркелу (жаңа пайдаланушы, 201)", "POST", "/api/auth/register/", None,
        '{"username": "{{new_username}}", "email": "{{new_username}}@example.com", "password": "Newuser12345!"}',
        [st(201)],
        ['pm.collectionVariables.set("new_username", "user" + Date.now());',
         'const iso = (n) => new Date(Date.now() + n * 86400000).toISOString().replace(/\\.\\d+Z$/, "Z");',
         'pm.collectionVariables.set("pickup_from", iso(3));',
         'pm.collectionVariables.set("deliver_by", iso(6));',
         'pm.collectionVariables.set("departure_at", iso(5));']),
    login("1.2 Кіру admin1 (200)", "admin1", "Admin12345!", "admin_token"),
    login("1.3 Кіру owner1 (200)", "owner1", "Owner12345!", "owner_token", "owner_refresh"),
    login("1.4 Кіру other2 (200)", "other2", "Other12345!", "other_token"),
    req("1.5 Кіру жаңа пайдаланушы - курьер (200)", "POST", "/api/auth/token/", None,
        '{"username": "{{new_username}}", "password": "Newuser12345!"}',
        [st(200), 'pm.test("access токен бар", () => pm.expect(pm.response.json().access).to.be.a("string"));',
         setvar("new_token", "pm.response.json().access")]),
    req("1.6 Қате құпиясөз (401)", "POST", "/api/auth/token/", None,
        '{"username": "owner1", "password": "дұрыс-емес"}', [st(401)]),
    req("1.7 Refresh токен (200)", "POST", "/api/auth/token/refresh/", None,
        '{"refresh": "{{owner_refresh}}"}',
        [st(200), 'pm.test("жаңа access бар", () => pm.expect(pm.response.json().access).to.be.a("string"));']),
    req("1.8 me - токенмен (200)", "GET", "/api/auth/me/", "owner_token", None,
        [st(200), 'pm.test("username owner1", () => pm.expect(pm.response.json().username).to.eql("owner1"));']),
    req("1.9 me - токенсіз (401)", "GET", "/api/auth/me/", None, None,
        [st(401), 'pm.test("бірыңғай қате форматы", () => pm.expect(pm.response.json().status).to.eql(401));']),
])

cities_f = folder("2. Cities", [
    req("2.1 Қалалар тізімі (200)", "GET", "/api/cities/", None, None,
        [st(200), "const r = pm.response.json().results || pm.response.json();",
         'pm.test("кемінде 3 қала бар", () => pm.expect(r.length).to.be.at.least(3));',
         setvar("city_a", "r[0].id"), setvar("city_b", "r[1].id"), setvar("city_c", "r[2].id")]),
])

parcels_f = folder("3. Parcels", [
    req("3.1 Жолдамалар тізімі (200, пагинация)", "GET", "/api/parcels/", None, None,
        [st(200), 'pm.test("count және results бар", () => { const j = pm.response.json(); pm.expect(j).to.have.property("count"); pm.expect(j.results).to.be.an("array"); });']),
    req("3.2 Сүзу және сұрыптау (200)", "GET", "/api/parcels/?from_city={{city_a}}&ordering=-price", None, None,
        [st(200), 'pm.test("results массив", () => pm.expect(pm.response.json().results).to.be.an("array"));']),
    req("3.3 Жолдама жасау - токенсіз (401)", "POST", "/api/parcels/", None, PARCEL_OK, [st(401)]),
    req("3.4 Жолдама жасау - салмақ 50 кг (400, валидация)", "POST", "/api/parcels/", "owner_token", PARCEL_BAD,
        [st(400), 'pm.test("errors ішінде weight_kg бар", () => { const j = pm.response.json(); pm.expect(j.status).to.eql(400); pm.expect(j.errors).to.have.property("weight_kg"); });']),
    req("3.5 Жолдама жасау - owner1 (201)", "POST", "/api/parcels/", "owner_token", PARCEL_OK,
        [st(201), setvar("parcel_id", "pm.response.json().id")]),
    req("3.6 Бір жолдама (200)", "GET", "/api/parcels/{{parcel_id}}/", None, None, [st(200)]),
    req("3.7 Басқа адам өзгертеді - other2 (403)", "PATCH", "/api/parcels/{{parcel_id}}/", "other_token",
        '{"title": "Бөтен адам өзгертті"}', [st(403)]),
    req("3.8 Иесі өзгертеді - owner1 (200)", "PATCH", "/api/parcels/{{parcel_id}}/", "owner_token",
        '{"title": "Жаңартылған атау"}', [st(200)]),
])

od_f = folder("4. Offers and Deliveries", [
    req("4.1 Өз жолдамасына ұсыныс (400)", "POST", "/api/parcels/{{parcel_id}}/offers/", "owner_token",
        '{"price": "4000", "message": "Өзіме"}', [st(400)]),
    req("4.2 Курьер баға ұсынады (201)", "POST", "/api/parcels/{{parcel_id}}/offers/", "new_token",
        '{"price": "4000", "message": "Жолай аламын"}',
        [st(201), setvar("offer_id", "pm.response.json().id")]),
    req("4.3 Иесі ұсыныстарды көреді (200)", "GET", "/api/parcels/{{parcel_id}}/offers/", "owner_token", None, [st(200)]),
    req("4.4 Басқа адам ұсынысты қабылдайды - other2 (403)", "POST", "/api/offers/{{offer_id}}/accept/", "other_token", "{}", [st(403)]),
    req("4.5 Иесі ұсынысты қабылдайды (жеткізу жасалады)", "POST", "/api/offers/{{offer_id}}/accept/", "owner_token", "{}", [one([200, 201])]),
    req("4.6 Курьердің жеткізулері (200)", "GET", "/api/deliveries/", "new_token", None,
        [st(200), "const r = pm.response.json().results || pm.response.json();",
         'pm.test("жеткізу бар", () => pm.expect(r.length).to.be.at.least(1));',
         setvar("delivery_id", "r[0].id")]),
    req("4.7 Бөтен адам жеткізуді көреді - other2 (403 не 404)", "GET", "/api/deliveries/{{delivery_id}}/", "other_token", None, [one([403, 404])]),
    req("4.8 Бөтен адам pickup жасайды - other2 (403 не 404)", "POST", "/api/deliveries/{{delivery_id}}/pickup/", "other_token", "{}", [one([403, 404])]),
    req("4.9 deliver pickup-сыз (400, күй реті)", "POST", "/api/deliveries/{{delivery_id}}/deliver/", "new_token", "{}", [st(400)]),
    req("4.10 Курьер pickup жасайды", "POST", "/api/deliveries/{{delivery_id}}/pickup/", "new_token", "{}", [one([200, 201])]),
    req("4.11 Курьер deliver жасайды", "POST", "/api/deliveries/{{delivery_id}}/deliver/", "new_token", "{}", [one([200, 201])]),
    req("4.12 Жіберуші жеткізуді көреді (200)", "GET", "/api/deliveries/{{delivery_id}}/", "owner_token", None, [st(200)]),
    req("4.13 Қабылданған жолдаманы қайта қабылдау (400)", "POST", "/api/parcels/{{parcel_id}}/accept/", "other_token", "{}", [st(400)]),
])

roles_f = folder("5. Roles", [
    req("5.1 users - токенсіз (401)", "GET", "/api/users/", None, None, [st(401)]),
    req("5.2 users - user рөлі (403)", "GET", "/api/users/", "owner_token", None,
        [st(403), 'pm.test("бірыңғай қате форматы", () => { const j = pm.response.json(); pm.expect(j.status).to.eql(403); pm.expect(j).to.have.property("message"); });']),
    req("5.3 users - әкімші (200)", "GET", "/api/users/", "admin_token", None, [st(200)]),
    req("5.4 Басқаның жолдамасын өшіру - other2 (403)", "DELETE", "/api/parcels/{{parcel_id}}/", "other_token", None, [st(403)]),
    req("5.5 open емес жолдаманы иесі өзгертеді (403)", "PATCH", "/api/parcels/{{parcel_id}}/", "owner_token",
        '{"title": "Кеш"}', [st(403)]),
])

TRIP = '''{
  "from_city": {{city_a}},
  "to_city": {{city_b}},
  "departure_at": "{{departure_at}}",
  "free_capacity_kg": "15",
  "transport": "car"
}'''
trips_f = folder("6. Trips", [
    req("6.1 Сапарлар тізімі (200)", "GET", "/api/trips/", None, None, [st(200)]),
    req("6.2 Сапар жасау - токенсіз (401)", "POST", "/api/trips/", None, TRIP, [st(401)]),
    req("6.3 Сапар жасау - owner1 (201)", "POST", "/api/trips/", "owner_token", TRIP,
        [st(201), setvar("trip_id", "pm.response.json().id")]),
    req("6.4 Аялдама қосу - сапар иесі (201)", "POST", "/api/trips/{{trip_id}}/stops/", "owner_token",
        '{"city": {{city_c}}, "order": 1}', [st(201)]),
    req("6.5 Бөтен сапарға аялдама - other2 (403)", "POST", "/api/trips/{{trip_id}}/stops/", "other_token",
        '{"city": {{city_c}}, "order": 2}', [st(403)]),
    req("6.6 Бөтен сапарды өшіру - other2 (403)", "DELETE", "/api/trips/{{trip_id}}/", "other_token", None, [st(403)]),
])

col = {
    "info": {"name": "Intercity Delivery", "description": "СРСП 4: негізгі сценарийлер, 401/403 тексеруі. Алдымен 1-қапшықтан бастап ретімен іске қосу керек (Collection Runner).",
             "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
    "variable": [{"key": "base_url", "value": "http://127.0.0.1:8000"}],
    "item": [auth_f, cities_f, parcels_f, od_f, roles_f, trips_f],
}
json.dump(col, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
n = sum(len(f["item"]) for f in col["item"])
print("Дайын:", OUT, "| сұраныс саны:", n)