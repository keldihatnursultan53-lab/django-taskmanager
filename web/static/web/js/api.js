/* Intercity Delivery: барлық бет қолданатын ортақ код */

// ---------- 1. Токендер (localStorage) ----------
const Auth = {
  get access() { return localStorage.getItem("access"); },
  get refresh() { return localStorage.getItem("refresh"); },
  set(t) {
    localStorage.setItem("access", t.access);
    if (t.refresh) localStorage.setItem("refresh", t.refresh);
  },
  clear() {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
  },
};

// ---------- 2. HTML жасаушы (мәтін әрқашан textContent арқылы, XSS жоқ) ----------
function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") node.className = v;
    else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  (Array.isArray(children) ? children : [children]).forEach((c) => {
    if (c === null || c === undefined || c === false) return;
    node.append(c instanceof Node ? c : document.createTextNode(String(c)));
  });
  return node;
}

function loading() {
  return el("div", { class: "text-center py-5 col-12" }, el("div", { class: "spinner-border text-primary" }));
}

function showAlert(text, type = "danger") {
  const box = document.getElementById("alerts");
  box.replaceChildren(
    el("div", { class: "alert alert-" + type + " alert-dismissible fade show" }, [
      text,
      el("button", { type: "button", class: "btn-close", "data-bs-dismiss": "alert" }),
    ])
  );
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// ---------- 3. API шақыру (токен + автоматты жаңарту) ----------
function rawFetch(path, options = {}) {
  const headers = Object.assign({}, options.headers || {});
  if (options.body) headers["Content-Type"] = "application/json";
  if (Auth.access) headers["Authorization"] = "Bearer " + Auth.access;
  return fetch(path, Object.assign({}, options, { headers }));
}

async function refreshAccess() {
  if (!Auth.refresh) return false;
  const r = await fetch("/api/auth/token/refresh/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: Auth.refresh }),
  });
  if (!r.ok) return false;
  const d = await r.json();
  localStorage.setItem("access", d.access);
  if (d.refresh) localStorage.setItem("refresh", d.refresh);
  return true;
}

async function apiFetch(path, options = {}) {
  let r = await rawFetch(path, options);
  if (r.status === 401 && Auth.refresh) {
    if (!(await refreshAccess())) Auth.clear(); // жарамсыз токенді тастаймыз
    r = await rawFetch(path, options);          // қайталаймыз (токенсіз не жаңа токенмен)
  }
  let data = null;
  if (r.status !== 204) {
    try { data = await r.json(); } catch (e) { data = null; }
  }
  return { ok: r.ok, status: r.status, data };
}

function errorText(res) {
  if (res.status === 401) return "Алдымен жүйеге кіріңіз.";
  return (res.data && res.data.message) || "Қате: " + res.status;
}

// ---------- 4. Форма қателері (400 жауабындағы errors) ----------
function clearFieldErrors(form) {
  form.querySelectorAll(".is-invalid").forEach((i) => i.classList.remove("is-invalid"));
  form.querySelectorAll(".invalid-feedback.js").forEach((d) => d.remove());
}

function showFieldErrors(form, res) {
  clearFieldErrors(form);
  const errors = (res.data && res.data.errors) || {};
  let shown = false;
  for (const [name, msgs] of Object.entries(errors)) {
    const text = Array.isArray(msgs) ? msgs.join(" ") : String(msgs);
    const input = form.elements[name];
    if (input && input.classList) {
      input.classList.add("is-invalid");
      input.insertAdjacentElement("afterend", el("div", { class: "invalid-feedback js" }, text));
    } else {
      showAlert(name + ": " + text);
    }
    shown = true;
  }
  if (!shown) showAlert(errorText(res));
}

// ---------- 5. Ағымдағы пайдаланушы ----------
let _mePromise = null;
async function loadMe() {
  if (!Auth.access && !Auth.refresh) return null;
  const r = await apiFetch("/api/auth/me/");
  if (!r.ok) return null;
  const me = r.data;
  if (me.id === undefined) me.id = me.pk ?? me.user_id;
  return me;
}
function getMe() {
  if (!_mePromise) _mePromise = loadMe();
  return _mePromise;
}
function isAdminUser(me) {
  return !!me && (me.is_admin === true || me.is_staff === true || me.is_superuser === true || me.role === "admin");
}
async function requireLogin() {
  const me = await getMe();
  if (!me) location.href = "/login/?next=" + encodeURIComponent(location.pathname);
  return me;
}

// ---------- 6. Көмекші функциялар ----------
function asList(data) {
  return Array.isArray(data) ? data : (data && data.results) || [];
}
function buildQuery(params) {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== "" && v !== null && v !== undefined) q.set(k, v);
  });
  const s = q.toString();
  return s ? "?" + s : "";
}
function fmtDate(s) {
  if (!s) return "—";
  return new Date(s).toLocaleString("ru-RU", { dateStyle: "short", timeStyle: "short" });
}
function fmtPrice(v) {
  if (v === null || v === undefined || v === "") return "—";
  return Number(v).toLocaleString("ru-RU") + " ₸";
}
function toIso(localValue) {
  return localValue ? new Date(localValue).toISOString() : null;
}

const L = {
  parcel: { open: "Ашық", assigned: "Курьер табылды", in_transit: "Жолда", delivered: "Жеткізілді", cancelled: "Бас тартылды" },
  delivery: { accepted: "Қабылданды", picked_up: "Курьер алды", delivered: "Тапсырылды", confirmed: "Расталды", refused: "Бас тартылды" },
  offer: { pending: "Күтуде", accepted: "Қабылданды", rejected: "Қайтарылды", withdrawn: "Қайтарып алынды" },
  trip: { planned: "Жоспарда", completed: "Аяқталды", cancelled: "Бас тартылды" },
  payment: { pending: "Күтуде", held: "Платформада сақталған", released: "Курьерге берілді", refunded: "Қайтарылды", disputed: "Дау" },
  transport: { car: "Көлік", bus: "Автобус", train: "Пойыз", plane: "Ұшақ" },
  handover: { courier_pickup: "Курьер өзі алып кетеді", sender_dropoff: "Жіберуші курьерге өзі апарады" },
  size: { S: "S (кіші)", M: "M (орташа)", L: "L (үлкен)" },
};
const BADGE = {
  open: "success", assigned: "info", in_transit: "warning", delivered: "primary", cancelled: "secondary",
  accepted: "info", picked_up: "warning", confirmed: "success", refused: "danger",
  pending: "warning", rejected: "danger", withdrawn: "secondary",
  planned: "info", completed: "success", held: "warning", released: "success", refunded: "secondary", disputed: "danger",
};
function badge(kind, status) {
  const text = (L[kind] && L[kind][status]) || status;
  return el("span", { class: "badge text-bg-" + (BADGE[status] || "secondary") }, text);
}

function infoList(pairs) {
  const dl = el("dl", { class: "row mb-0" });
  pairs.filter(Boolean).forEach(([k, v]) =>
    dl.append(
      el("dt", { class: "col-sm-4" }, k),
      el("dd", { class: "col-sm-8" }, v === null || v === undefined || v === "" ? "—" : v)
    )
  );
  return dl;
}

async function fillCities(select, placeholder) {
  const r = await apiFetch("/api/cities/");
  const cities = asList(r.data);
  select.replaceChildren(el("option", { value: "" }, placeholder));
  cities.forEach((c) => select.append(el("option", { value: c.id }, c.name)));
  return cities;
}

function renderPager(box, data, page, onPage, pageSize = 5) {
  box.replaceChildren();
  if (!data || Array.isArray(data) || !data.count) return;
  const pages = Math.ceil(data.count / pageSize);
  if (pages <= 1) return;
  box.append(
    el("button", { class: "btn btn-outline-secondary", disabled: !data.previous, onclick: () => onPage(page - 1) }, "← Алдыңғы"),
    el("span", { class: "text-muted" }, page + " / " + pages + " бет"),
    el("button", { class: "btn btn-outline-secondary", disabled: !data.next, onclick: () => onPage(page + 1) }, "Келесі →")
  );
}

function parcelCard(p) {
  return el("div", { class: "col-md-6 col-lg-4" },
    el("div", { class: "card h-100 shadow-sm" },
      el("div", { class: "card-body d-flex flex-column" }, [
        el("div", { class: "d-flex justify-content-between align-items-start gap-2 mb-2" }, [
          el("h5", { class: "card-title mb-0" }, p.title),
          badge("parcel", p.status),
        ]),
        el("p", { class: "mb-1 fw-semibold" }, (p.from_city_name || p.from_city) + " → " + (p.to_city_name || p.to_city)),
        el("p", { class: "text-muted small mb-1" }, "Жеткізу мерзімі: " + fmtDate(p.deliver_by)),
        el("p", { class: "text-muted small mb-3" }, p.weight_kg + " кг · өлшемі " + p.size),
        el("div", { class: "mt-auto d-flex justify-content-between align-items-center" }, [
          el("span", { class: "fs-5 fw-bold text-primary" }, fmtPrice(p.price)),
          el("a", { class: "btn btn-outline-primary btn-sm", href: "/parcels/" + p.id + "/" }, "Ашу"),
        ]),
      ])
    )
  );
}

// ---------- 7. Жоғарғы мәзір ----------
async function renderNavbar() {
  const me = await getMe();
  const left = document.getElementById("nav-left");
  const right = document.getElementById("nav-right");
  const links = [["/", "Тақта"]];
  if (me) links.push(["/parcels/new/", "Жолдама жасау"], ["/my/parcels/", "Менің жолдамаларым"]);
  links.push(["/trips/", "Сапарлар"]);
  if (me) links.push(["/my/deliveries/", "Менің жеткізулерім"]);

  const navLink = (href, text) =>
    el("li", { class: "nav-item" },
      el("a", { class: "nav-link" + (location.pathname === href ? " active" : ""), href: href }, text));

  left.replaceChildren(...links.map(([h, t]) => navLink(h, t)));
  if (me) {
    right.replaceChildren(
      navLink("/profile/", "👤 " + me.username),
      el("li", { class: "nav-item" },
        el("button", {
          class: "btn btn-outline-light btn-sm ms-lg-2 mt-1 mt-lg-0",
          onclick: () => { Auth.clear(); location.href = "/"; },
        }, "Шығу"))
    );
  } else {
    right.replaceChildren(navLink("/login/", "Кіру"), navLink("/register/", "Тіркелу"));
  }
}
renderNavbar();