"""Moteur JavaScript métier partagé par tous les designs et par l'administration.

Contraintes strictes respectées :
- Zéro innerHTML / outerHTML / insertAdjacentHTML / document.write / eval / new Function.
- Zéro style.setProperty (CSSOM) : utilise data-tone="0".."11" et <progress value="..." max="100">.
- 100 % compatible CSP stricte (default-src 'self'; script-src 'self'; style-src 'self').
"""

COMMON_JS = r'''const spec = JSON.parse(document.getElementById("spec").textContent);
const API = "/" + spec.resource;
const KIND = (document.body.className.match(/kind-(\w+)/) || [])[1] || "liste";
const money = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" });
const $ = (id) => document.getElementById(id);

// Construction DOM sûre : texte uniquement, jamais de HTML brut ni de style en ligne.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  children.flat().forEach((child) => child !== null && child !== undefined && child !== false && node.append(child));
  return node;
}

// Icônes SVG (24x24) construites via createElementNS (100 % compatible CSP).
const ICONS = {
  bag: [["path", "M5 8h14l-1.2 12.2a2 2 0 0 1-2 1.8H8.2a2 2 0 0 1-2-1.8L5 8z"], ["path", "M9 8V6.5a3 3 0 0 1 6 0V8"]],
  cart: [["path", "M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.5L21 8H6.2"], ["circle", 10, 20.5, 1.3], ["circle", 17, 20.5, 1.3]],
  book: [["path", "M4 18.5V5a2 2 0 0 1 2-2h14v14H6.5a2.5 2.5 0 0 0 0 5H20"], ["path", "M8 7h8"]],
  board: [["rect", 3, 4, 5, 16, 1.5], ["rect", 10, 4, 5, 11, 1.5], ["rect", 17, 4, 4, 7, 1.5]],
  users: [["circle", 9, 8, 3.5], ["path", "M2.5 20a6.5 6.5 0 0 1 13 0"], ["path", "M16 4.6a3.5 3.5 0 0 1 0 6.8"], ["path", "M18 14.4a6.5 6.5 0 0 1 3.5 5.6"]],
  cap: [["path", "M2 9.5 12 5l10 4.5-10 4.5z"], ["path", "M6 11.6V16c3.5 2.5 8.5 2.5 12 0v-4.4"], ["path", "M22 9.5V15"]],
  list: [["path", "M9 6h11M9 12h11M9 18h11"], ["circle", 4.5, 6, 1], ["circle", 4.5, 12, 1], ["circle", 4.5, 18, 1]],
  search: [["circle", 11, 11, 7], ["path", "M20 20l-3.5-3.5"]],
  plus: [["path", "M12 5v14M5 12h14"]],
  check: [["path", "M5 12.5l4.5 4.5L19 7.5"]],
  close: [["path", "M6 6l12 12M18 6 6 18"]],
  down: [["path", "M12 5v14M6 13l6 6 6-6"]],
  left: [["path", "M19 12H5M11 6l-6 6 6 6"]],
  sparkles: [["path", "M12 3l1.8 4.7 4.7 1.8-4.7 1.8L12 16l-1.8-4.7-4.7-1.8 4.7-1.8z"]],
  shield: [["path", "M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"], ["path", "M9 12l2 2 4-4"]],
  inbox: [["path", "M3 13l3-8h12l3 8v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"], ["path", "M3 13h5l1.5 3h5l1.5-3h5"]],
  moon: [["path", "M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"]],
  sun: [["circle", 12, 12, 4], ["path", "M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"]],
  code: [["path", "M8 6l-5 6 5 6M16 6l5 6-5 6"]],
};
const KIND_ICON = { boutique: "bag", catalogue: "book", kanban: "board", annuaire: "users", scolarite: "cap", liste: "list" };

function icon(name) {
  const NS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "i");
  svg.setAttribute("aria-hidden", "true");
  for (const [tag, ...a] of ICONS[name] || ICONS.list) {
    const node = document.createElementNS(NS, tag);
    const attrs = tag === "path" ? { d: a[0] } : tag === "circle" ? { cx: a[0], cy: a[1], r: a[2] }
      : { x: a[0], y: a[1], width: a[2], height: a[3], rx: a[4] };
    Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, String(v)));
    svg.append(node);
  }
  return svg;
}

function decorate() {
  document.querySelectorAll("[data-icon]").forEach((node) =>
    node.replaceChildren(icon(node.dataset.icon === "kind" ? KIND_ICON[KIND] : node.dataset.icon)));
}

// Indice de teinte déterministe (0..11) mappé en CSS via [data-tone="N"] (zéro CSSOM).
function toneIndex(text) {
  let h = 0;
  for (const ch of String(text)) h = (h * 31 + ch.codePointAt(0)) % 9973;
  return String(h % 12);
}

function initials(text) {
  const words = String(text).split(/[\s\-']+/).filter((w) => w && /[\p{L}\p{N}]/u.test(w[0]));
  const main = words.filter((w) => w.length > 2 || /\d/.test(w));
  return ((main[0] || words[0] || "?")[0] + ((main[1] || words[1] || "")[0] || "")).toUpperCase();
}

async function api(path, options = {}) {
  const init = options.body === undefined && !options.method ? {} : {
    method: options.method || "POST",
    headers: Object.assign({ "Content-Type": "application/json" }, options.headers || {}),
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  };
  if (options.headers && !init.method) init.headers = options.headers;
  const res = await fetch(path, init);
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const errors = data && (data.errors || (data.error ? [data.error] : null));
    throw new Error(errors ? errors.join(" · ") : "Erreur " + res.status);
  }
  return data;
}

let toastTimer;
function notify(message, error = false) {
  const toast = $("toast");
  if (!toast) return;
  toast.replaceChildren(icon(error ? "close" : "check"), el("span", { text: message }));
  toast.className = "toast show" + (error ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.className = "toast"; }, 2600);
}

function show(name, value) {
  if (value === null || value === undefined || value === "") return "—";
  if (name === spec.price) return money.format(value / 100);
  const labels = (spec.value_labels || {})[name];
  return labels && labels[value] !== undefined ? labels[value] : String(value);
}

function input(field, prefix, value) {
  const id = prefix + "-" + field.name;
  let control;
  if (field.choices && field.choices.length) {
    control = el("select", { id, name: field.name, required: field.required },
      field.required ? null : el("option", { value: "", text: "—" }),
      field.choices.map((c) => el("option", { value: String(c), text: show(field.name, c) })));
  } else if (field.name === "description" || field.name === "adresse") {
    control = el("textarea", { id, name: field.name, required: field.required, maxlength: field.name === "adresse" ? "200" : "120" });
  } else {
    control = el("input", {
      id, name: field.name, required: field.required,
      type: field.type === "int" ? "number" : field.type === "email" ? "email" : "text",
      min: field.min, max: field.max, step: field.type === "int" ? "1" : null,
      maxlength: field.type === "int" ? null : "120",
      inputmode: field.type === "int" ? "numeric" : null,
      autocomplete: field.name === "email" ? "email" : field.name === "nom" && prefix === "co" ? "name" : null,
    });
  }
  if (value !== undefined && value !== null) control.value = String(value);
  const wide = field.name === "description" || field.name === "adresse" ? " wide" : "";
  const text = field.label + (field.hint ? ` (${field.hint})` : "") + (field.required ? " *" : "");
  return el("label", { class: "field" + wide, for: id }, el("span", { text }), control);
}

function readForm(form, fields) {
  const payload = {};
  for (const field of fields) {
    const raw = form.elements[field.name].value.trim();
    if (raw === "" && !field.required) continue;
    payload[field.name] = field.type === "int" && raw !== "" && !Number.isNaN(Number(raw)) ? Number(raw) : raw;
  }
  return payload;
}

function initTheme() {
  const btn = $("theme-btn");
  const defaultTheme = document.documentElement.dataset.theme || "light";
  const apply = (theme) => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("site-theme", theme); } catch (_) {}
    if (!btn) return;
    const dark = theme === "dark";
    btn.replaceChildren(icon(dark ? "sun" : "moon"), el("span", { text: dark ? "Clair" : "Sombre" }));
  };
  let saved = defaultTheme;
  try { saved = localStorage.getItem("site-theme") || defaultTheme; } catch (_) {}
  apply(saved);
  if (btn) btn.addEventListener("click", () => apply(document.documentElement.dataset.theme === "dark" ? "light" : "dark"));
}

decorate();
initTheme();
'''

SITE_JS = r'''"use strict";
// Moteur métier partagé pour les 10 designs et les 6 domaines (zéro duplication).
(() => {
''' + COMMON_JS + r'''
const PAGE = spec.layout === "table" ? 50 : 24;
const fieldByName = Object.fromEntries(spec.fields.map((f) => [f.name, f]));
const label = (name) => (fieldByName[name] || { label: name }).label;
const [singular, plural] = spec.entity_label;
const cap = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const state = { items: [], query: "", filters: {}, sort: 0, limit: PAGE };

const EYEBROW = { boutique: "Boutique", catalogue: "Bibliothèque", kanban: "Gestion de projet",
  annuaire: "Annuaire interne", scolarite: "Suivi scolaire", liste: "Catalogue" };
const SECTION = { boutique: "Produits", catalogue: "Ouvrages", kanban: "Tableau des tâches",
  annuaire: "Équipe", scolarite: "Élèves" };

const fold = (text) => String(text ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const titleOf = (item) => spec.title_fields.map((n) => item[n]).filter((v) => v !== null && v !== undefined && v !== "").join(" ")
  || `${singular} n° ${item.id}`;
const subtitleOf = (item) => (spec.subtitle && item[spec.subtitle] ? show(spec.subtitle, item[spec.subtitle]) : "");

function value(name, raw) {
  const field = fieldByName[name];
  return field && field.type === "email" && raw ? el("a", { href: "mailto:" + raw, text: raw }) : show(name, raw);
}

function compare(a, b) {
  if (typeof a === "number" && typeof b === "number") return a - b;
  if (a === null || a === undefined) return 1;
  if (b === null || b === undefined) return -1;
  return String(a).localeCompare(String(b), "fr", { sensitivity: "base" });
}

function visibleItems() {
  const query = fold(state.query.trim());
  let rows = state.items.filter((item) =>
    (!query || spec.search.some((n) => fold(item[n]).includes(query))) &&
    Object.entries(state.filters).every(([n, v]) => v === "" || String(item[n]) === v));
  const sort = spec.sort[state.sort];
  if (sort) rows = rows.slice().sort((a, b) => compare(a[sort.field], b[sort.field]) * (sort.dir === "desc" ? -1 : 1));
  return rows;
}

// --- Visuels sobres pilotés par data-tone (zéro CSSOM) ---------------------------
function thumb(item, extra = "", compact = false) {
  const name = titleOf(item);
  const tone = toneIndex(name);
  if (KIND === "catalogue" && compact) {
    return el("div", { class: ("thumb cover " + extra).trim(), "data-tone": tone }, el("span", { class: "cover-ini", text: initials(name).charAt(0) }));
  }
  if (KIND === "catalogue") {
    return el("div", { class: ("thumb cover " + extra).trim(), "data-tone": tone },
      el("span", { class: "cover-title", text: name }), subtitleOf(item) ? el("span", { class: "cover-author", text: subtitleOf(item) }) : null);
  }
  return el("div", { class: ("thumb " + extra).trim(), "data-tone": tone }, el("span", { class: "ini", text: initials(name) }), icon(KIND_ICON[KIND]));
}

function avatar(item, size = "") {
  const name = titleOf(item);
  return el("span", { class: ("avatar " + size).trim(), "data-tone": toneIndex(name), "aria-hidden": "true" }, el("span", { class: "ini", text: initials(name) }));
}
const visualKind = () => (KIND === "boutique" || KIND === "catalogue" ? "thumb" : "avatar");

// --- Navigation contextuelle & en-tête ------------------------------------------
function renderNavLinks() {
  const nav = $("nav-links");
  if (!nav) return;
  const links = [el("a", { href: "#liste", text: SECTION[KIND] || cap(plural) })];
  if (spec.features.create) links.push(el("a", { href: "#create", text: "Ajouter" }));
  if (spec.features.predict) links.push(el("a", { href: "#predict", text: "Prédiction ML" }));
  nav.replaceChildren(...links);
}

function renderHero() {
  if ($("eyebrow")) $("eyebrow").textContent = EYEBROW[KIND] || EYEBROW.liste;
  if ($("section-title")) $("section-title").textContent = SECTION[KIND] || cap(plural);
  const actions = $("hero-actions");
  if (!actions) return;
  if (spec.features.create) actions.append(el("a", { class: "btn primary", href: "#create" }, icon("plus"), `Ajouter : ${singular}`));
  if (!spec.features.create && !spec.features.predict) {
    actions.append(el("a", { class: "btn", href: "#liste" }, KIND === "boutique" ? "Voir les produits" : `Voir les ${plural}`, icon("down")));
  }
}

function renderStats(rows) {
  const box = $("stats");
  if (!box) return;
  const tiles = [[String(rows.length), rows.length > 1 ? plural : singular]];
  if (spec.stats) {
    const values = rows.map((r) => r[spec.stats.field]).filter((v) => typeof v === "number");
    if (values.length) {
      const mean = values.reduce((s, v) => s + v, 0) / values.length;
      const pass = values.filter((v) => v >= spec.stats.threshold).length / values.length;
      tiles.push([`${mean.toFixed(1).replace(".", ",")}/${spec.stats.max}`, `moyenne (${label(spec.stats.field).toLowerCase()})`]);
      tiles.push([`${Math.round(pass * 100)} %`, `réussite (≥ ${spec.stats.threshold})`]);
    }
  }
  if (spec.price && rows.length) {
    tiles.push([show(spec.price, Math.min(...rows.map((r) => r[spec.price] ?? Infinity))), "à partir de"]);
  }
  if (spec.group) {
    const done = rows.filter((r) => r[spec.group] === fieldByName[spec.group].choices.at(-1)).length;
    if (rows.length) tiles.push([`${Math.round((done / rows.length) * 100)} %`, show(spec.group, fieldByName[spec.group].choices.at(-1)).toLowerCase()]);
  }
  box.replaceChildren(...tiles.map(([val, text]) => el("div", { class: "stat" }, el("b", { text: val }), el("span", { text }))));
}

// --- Recherche, filtres, tri ----------------------------------------------------
function renderToolbar() {
  const toolbar = $("toolbar");
  if (!toolbar) return;
  const parts = [];
  if (spec.search.length) {
    parts.push(el("label", { class: "search" }, icon("search"), el("input", {
      type: "search", placeholder: `Rechercher (${spec.search.map(label).join(", ").toLowerCase()})…`,
      "aria-label": "Rechercher",
      oninput: (e) => { state.query = e.target.value; state.limit = PAGE; render(); },
    })));
  }
  for (const name of spec.filters) {
    const options = (fieldByName[name] && fieldByName[name].choices) ||
      [...new Set(state.items.map((i) => i[name]).filter((v) => v !== null && v !== undefined && v !== ""))].sort(compare);
    if (!options.length) continue;
    state.filters[name] = "";
    parts.push(el("select", {
      "aria-label": label(name),
      onchange: (e) => { state.filters[name] = e.target.value; state.limit = PAGE; render(); },
    }, el("option", { value: "", text: `${label(name)} : tous` }), options.map((v) => el("option", { value: String(v), text: show(name, v) }))));
  }
  if (spec.sort.length > 1) {
    parts.push(el("select", { "aria-label": "Trier", onchange: (e) => { state.sort = Number(e.target.value); render(); } },
      spec.sort.map((s, i) => el("option", { value: String(i), text: "Tri : " + s.label }))));
  }
  toolbar.replaceChildren(...parts);
}

// --- Vues (grille, kanban, tableau) ---------------------------------------------
function badgeOf(item) {
  if (!spec.badge || item[spec.badge] === null || item[spec.badge] === undefined) return null;
  const field = fieldByName[spec.badge];
  let level = "";
  if (spec.badge === "priorite" && field && field.max) {
    const r = (item[spec.badge] - (field.min || 1)) / Math.max(1, field.max - (field.min || 1));
    level = r < 0.25 ? " prio-hi" : r <= 0.5 ? " prio-mid" : " prio-lo";
  }
  return el("span", { class: "badge" + level, text: spec.badge_prefix + show(spec.badge, item[spec.badge]) });
}

function titleLink(item) {
  return el("h3", {}, el("button", { class: "link", type: "button", text: titleOf(item), onclick: () => openDetail(item) }));
}

function card(item) {
  const action = spec.features.cart
    ? el("button", { class: "btn primary small", type: "button", "aria-label": `Ajouter « ${titleOf(item)} » au panier`, onclick: () => addToCart(item) }, icon("plus"), "Ajouter")
    : el("button", { class: "btn small", type: "button", text: "Détails", onclick: () => openDetail(item) });
  const meta = spec.meta.length ? el("dl", { class: "meta" }, spec.meta.flatMap((n) => [el("dt", { text: label(n) }), el("dd", { title: show(n, item[n]) }, value(n, item[n]))])) : null;
  const foot = el("div", { class: "card-foot" }, spec.price ? el("strong", { class: "price", text: show(spec.price, item[spec.price]) }) : el("span"), action);
  if (visualKind() === "thumb") {
    const visual = thumb(item, "clickable");
    visual.setAttribute("aria-hidden", "true");
    visual.addEventListener("click", () => openDetail(item));
    return el("article", { class: "card item visual" }, visual,
      el("div", { class: "item-body" }, badgeOf(item), titleLink(item),
        subtitleOf(item) ? el("p", { class: "sub", text: subtitleOf(item) }) : null, meta, foot));
  }
  return el("article", { class: "card item" },
    el("div", { class: "person" }, avatar(item), el("div", {}, titleLink(item), subtitleOf(item) ? el("p", { class: "sub", text: subtitleOf(item) }) : null)),
    badgeOf(item), meta, foot);
}

function board(rows) {
  const group = fieldByName[spec.group];
  const last = group.choices.length - 1;
  return el("div", { class: "board" }, group.choices.map((choice, i) => {
    const column = rows.filter((r) => r[spec.group] === choice);
    return el("section", { class: "column " + (i === 0 ? "col-first" : i === last ? "col-last" : "col-mid"), "aria-label": show(spec.group, choice) },
      el("h2", {}, el("span", { class: "dot" }), show(spec.group, choice), el("span", { class: "pill", text: String(column.length) })),
      column.length ? column.map((item) => boardCard(item, group)) : el("p", { class: "empty-col", text: "Rien ici pour l'instant." }));
  }));
}

function boardCard(item, group) {
  const select = el("select", { "aria-label": `Statut de « ${titleOf(item)} »`, onchange: (e) => moveItem(item, e.target) },
    group.choices.map((c) => el("option", { value: c, text: show(spec.group, c) })));
  select.value = item[spec.group];
  return el("article", { class: "card item" },
    badgeOf(item),
    titleLink(item),
    subtitleOf(item) ? el("p", { class: "sub", text: subtitleOf(item) }) : null,
    el("label", { class: "move" }, "Statut", select));
}

async function moveItem(item, select) {
  select.disabled = true;
  const body = Object.assign({}, item, { [spec.group]: select.value });
  delete body.id;
  try {
    Object.assign(item, await api(`${API}/${item.id}`, { method: "PUT", body }));
    notify(`« ${titleOf(item)} » → ${show(spec.group, item[spec.group])}`);
    render();
  } catch (e) {
    notify(e.message, true);
    select.value = item[spec.group];
    select.disabled = false;
  }
}

function table(rows) {
  const target = spec.stats && spec.stats.field;
  const cell = (item, n) => {
    const val = item[n];
    const numeric = typeof val === "number";
    if (n === target) {
      return el("td", { class: "num" }, el("span", { class: "grade " + (val >= spec.stats.threshold ? "pass" : "fail"), text: show(n, val) }));
    }
    return el("td", { class: numeric ? "num" : null, text: show(n, val) });
  };
  return el("div", { class: "table-wrap" }, el("table", {},
    el("thead", {}, el("tr", {}, el("th", { scope: "col", text: cap(singular) }),
      spec.columns.map((n) => el("th", { scope: "col", class: fieldByName[n] && fieldByName[n].type === "int" ? "num" : null, text: label(n) })))),
    el("tbody", {}, rows.map((item) => el("tr", {},
      el("td", {}, el("span", { class: "who" }, avatar(item, "sm"), el("button", { class: "link", type: "button", text: titleOf(item), onclick: () => openDetail(item) }))),
      spec.columns.map((n) => cell(item, n)))))));
}

function emptyState() {
  return el("div", { class: "empty card" },
    el("p", { text: `Pas encore de ${plural} pour l'instant.` }),
    spec.features.create
      ? el("p", { text: "Utilisez le formulaire ci-dessous pour en ajouter." })
      : el("a", { class: "btn primary", href: "/admin", text: "Ajouter depuis l'administration" }));
}

function render() {
  const rows = visibleItems();
  renderStats(rows);
  if ($("result-count")) $("result-count").textContent = `${rows.length} résultat${rows.length > 1 ? "s" : ""}`;
  const content = $("content");
  if (!state.items.length) return content.replaceChildren(emptyState());
  if (!rows.length) {
    return content.replaceChildren(el("div", { class: "empty" }, el("p", { text: "Aucun résultat pour cette recherche." })));
  }
  if (spec.layout === "board") return content.replaceChildren(board(rows));
  const page = rows.slice(0, state.limit);
  const view = spec.layout === "table" ? table(page) : el("div", { class: "grid" }, page.map(card));
  const rest = rows.length - page.length;
  content.replaceChildren(view);
  if (rest > 0) {
    content.append(el("button", { class: "btn more", type: "button", text: `Afficher plus (${rest} restant${rest > 1 ? "s" : ""})`,
      onclick: () => { state.limit += PAGE; render(); } }));
  }
}

// --- Fiche détaillée ------------------------------------------------------------
function openDetail(item) {
  const dialog = $("detail");
  const fields = spec.fields.filter((f) => !spec.title_fields.includes(f.name));
  const close = el("button", { class: "btn ghost icon", type: "button", "aria-label": "Fermer", onclick: () => dialog.close() }, icon("close"));
  const visual = visualKind() === "thumb";
  dialog.replaceChildren(el("div", { class: "dialog" },
    visual ? thumb(item, "dialog-visual") : null,
    el("div", { class: "dialog-head" },
      visual ? el("h2", { id: "detail-title", text: titleOf(item) })
        : el("div", { class: "person" }, avatar(item, "lg"), el("div", {}, el("h2", { id: "detail-title", text: titleOf(item) }),
          subtitleOf(item) ? el("p", { class: "sub muted", text: subtitleOf(item) }) : null)),
      close),
    el("dl", { class: "details" }, fields.flatMap((f) => [el("dt", { text: f.label }), el("dd", {}, value(f.name, item[f.name]))])),
    spec.features.cart ? el("div", { class: "dialog-foot" },
      el("strong", { class: "price", text: show(spec.price, item[spec.price]) }),
      el("button", { class: "btn primary", type: "button", onclick: () => { addToCart(item); dialog.close(); } }, icon("cart"), "Ajouter au panier")) : null));
  dialog.showModal();
}

// --- Panier & commande (boutique) -----------------------------------------------
const CART_KEY = "panier:" + spec.resource;
let cart = {};
try { cart = JSON.parse(localStorage.getItem(CART_KEY) || "{}") || {}; } catch (e) { cart = {}; }

function cartLines() {
  return Object.entries(cart)
    .map(([id, quantity]) => ({ item: state.items.find((i) => i.id === Number(id)), quantity }))
    .filter((line) => line.item && Number.isInteger(line.quantity) && line.quantity > 0);
}

function saveCart() {
  cart = Object.fromEntries(cartLines().map((l) => [l.item.id, l.quantity]));
  localStorage.setItem(CART_KEY, JSON.stringify(cart));
  if ($("cart-count")) $("cart-count").textContent = String(cartLines().reduce((s, l) => s + l.quantity, 0));
}

function addToCart(item) {
  cart[item.id] = Math.min(99, (cart[item.id] || 0) + 1);
  saveCart();
  notify(`« ${titleOf(item)} » ajouté au panier`);
}

function setQuantity(id, quantity) {
  cart[id] = Math.max(0, Math.min(99, quantity));
  saveCart();
  renderCart();
}

function renderCart(order) {
  const dialog = $("cart");
  const head = el("div", { class: "dialog-head" }, el("h2", { id: "cart-title", text: order ? "Commande confirmée" : "Votre panier" }),
    el("button", { class: "btn ghost icon", type: "button", "aria-label": "Fermer", onclick: () => dialog.close() }, icon("close")));
  if (order) {
    return dialog.replaceChildren(el("div", { class: "dialog" }, head, el("div", { class: "success" },
      el("h3", { text: `Commande n° ${order.id} enregistrée` }),
      el("p", { text: `Merci, ${order.client.nom} ! Total : ${money.format(order.total_centimes / 100)} pour ${order.lignes.reduce((s, l) => s + l.quantite, 0)} article(s).` })),
      el("button", { class: "btn primary", type: "button", text: "Continuer mes achats", onclick: () => dialog.close() })));
  }
  const lines = cartLines();
  if (!lines.length) {
    return dialog.replaceChildren(el("div", { class: "dialog" }, head,
      el("div", { class: "empty" }, el("p", { text: "Votre panier est vide." }))));
  }
  const total = lines.reduce((s, l) => s + l.quantity * l.item[spec.price], 0);
  const form = el("form", { class: "checkout" },
    el("h3", { text: "Livraison" }),
    input({ name: "nom", type: "str", required: true, label: "Nom complet" }, "co"),
    input({ name: "email", type: "email", required: true, label: "Email" }, "co"),
    input({ name: "adresse", type: "str", required: true, label: "Adresse de livraison" }, "co"),
    el("p", { class: "err", role: "alert" }),
    el("button", { class: "btn primary", type: "submit", text: `Commander · ${money.format(total / 100)}` }));
  form.addEventListener("submit", (e) => checkout(e, lines));
  dialog.replaceChildren(el("div", { class: "dialog" }, head,
    el("ul", { class: "lines" }, lines.map(({ item, quantity }) => el("li", { class: "line" },
      thumb(item, "", true),
      el("div", {}, el("b", { text: titleOf(item) }), el("small", { text: show(spec.price, item[spec.price]) + " l'unité" })),
      el("div", { class: "stepper" },
        el("button", { type: "button", "aria-label": "Retirer un", text: "−", onclick: () => setQuantity(item.id, quantity - 1) }),
        el("span", { text: String(quantity), "aria-label": "Quantité" }),
        el("button", { type: "button", "aria-label": "Ajouter un", text: "+", onclick: () => setQuantity(item.id, quantity + 1) })),
      el("strong", { class: "num", text: money.format((quantity * item[spec.price]) / 100) })))),
    el("div", { class: "total" }, el("span", { text: "Total" }), el("span", { text: money.format(total / 100) })),
    form));
}

async function checkout(event, lines) {
  event.preventDefault();
  const form = event.target;
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  form.querySelector(".err").textContent = "";
  const client = { nom: form.elements.nom.value.trim(), email: form.elements.email.value.trim(), adresse: form.elements.adresse.value.trim() };
  try {
    const order = await api("/commandes", { body: { client, articles: lines.map((l) => ({ id: l.item.id, quantite: l.quantity })) } });
    cart = {};
    saveCart();
    renderCart(order);
  } catch (e) {
    form.querySelector(".err").textContent = e.message;
    button.disabled = false;
  }
}

// --- Ajout (kanban, liste) et prédiction ML (<progress>) ------------------------
function panelHead(title, text) {
  return el("div", { class: "panel-head" }, el("h2", { text: title }), text ? el("p", { class: "muted", text }) : null);
}

function renderCreate() {
  if (!spec.features.create) return;
  const form = el("form", { class: "card" },
    panelHead(`Ajouter : ${singular}`, "Les champs marqués d'une * sont obligatoires."),
    el("div", { class: "form-grid" }, spec.form.map((f) => input(f, "new"))),
    el("button", { class: "btn primary", type: "submit", text: "Ajouter" }),
    el("p", { class: "err", role: "alert" }));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    form.querySelector(".err").textContent = "";
    try {
      const created = await api(API, { body: readForm(form, spec.form) });
      state.items.push(created);
      form.reset();
      notify(`« ${titleOf(created)} » ajouté`);
      render();
    } catch (err) {
      form.querySelector(".err").textContent = err.message;
    }
  });
  $("create").replaceChildren(form);
  $("create").hidden = false;
}

function renderPredict() {
  if (!spec.features.predict || !spec.ml) return;
  const fields = spec.ml.features.map((f) => Object.assign({}, f, { label: (spec.form.find((g) => g.name === f.name) || {}).label || f.name }));
  const target = label(spec.ml.target).toLowerCase();
  const result = el("div", { class: "result", hidden: true, "aria-live": "polite" });
  const form = el("form", { class: "card" },
    panelHead(`Prédire : ${target}`, "Renseignez le profil d'un élève : le modèle entraîné sur le dataset estime sa note et sa probabilité de réussite."),
    el("div", { class: "form-grid" }, fields.map((f) => input(f, "ml", spec.ml.sample[f.name]))),
    el("button", { class: "btn primary", type: "submit" }, "Prédire"),
    el("p", { class: "err", role: "alert" }),
    result);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    form.querySelector(".err").textContent = "";
    try {
      const p = await api(API + "/predict", { body: readForm(form, fields) });
      const pct = Math.max(0, Math.min(100, Math.round(p.probabilite_reussite * 100)));
      const bar = el("progress", { class: "prob-bar", value: String(pct), max: "100", "aria-label": `Probabilité de réussite : ${pct} %` });
      result.replaceChildren(el("div", { class: "verdict" },
        el("div", { class: "big" }, String(p.prediction).replace(".", ","), el("small", { text: "/20" })),
        el("strong", { text: `${cap(target)} prédite : ${String(p.prediction).replace(".", ",")}/20 · ${p.mention}` }),
        el("div", {}, bar, el("p", { class: "muted", text: `Probabilité de réussite : ${pct} %` }))));
      result.hidden = false;
    } catch (err) {
      form.querySelector(".err").textContent = err.message;
    }
  });
  $("predict").replaceChildren(form);
  $("predict").hidden = false;
  if ($("hero-actions")) $("hero-actions").prepend(el("a", { class: "btn primary", href: "#predict" }, `Prédire une ${target}`));
}

async function init() {
  if (spec.features.cart && $("cart-btn")) {
    $("cart-btn").hidden = false;
    $("cart-btn").addEventListener("click", () => { renderCart(); $("cart").showModal(); });
  }
  renderNavLinks();
  renderHero();
  renderCreate();
  renderPredict();
  try {
    state.items = await api(API);
  } catch (e) {
    $("content").replaceChildren(el("p", { class: "err", text: "Impossible de charger les données : " + e.message }));
    return;
  }
  renderToolbar();
  render();
  if (spec.features.cart) saveCart();
}

init();
})();
'''

ADMIN_JS = r'''"use strict";
// Administration du site généré : sidebar blanche / actif noir, CRUD, recherche, ML, commandes.
(() => {
''' + COMMON_JS + r'''
let allRows = [];
let filterQuery = "";
let pendingDeleteId = null;

function switchSection(name) {
  document.querySelectorAll(".admin-section").forEach((sec) => {
    sec.hidden = sec.id !== "sec-" + name;
  });
  document.querySelectorAll(".side-item").forEach((btn) => {
    const active = btn.dataset.section === name;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-current", active ? "page" : "false");
  });
}

document.querySelectorAll(".side-item").forEach((btn) => {
  btn.addEventListener("click", () => switchSection(btn.dataset.section));
});

function renderRows() {
  const q = filterQuery.trim().toLowerCase();
  const rows = q ? allRows.filter((row) =>
    String(row.id).includes(q) || spec.fields.some((f) => String(row[f.name] ?? "").toLowerCase().includes(q))
  ) : allRows;
  $("count").textContent = String(rows.length);
  $("tbl-head").replaceChildren(el("tr", {}, ["ID", ...spec.fields.map((f) => f.label), "Action"].map((c) => el("th", { scope: "col", text: c }))));
  $("tbl-body").replaceChildren(...rows.map((row) => {
    const confirming = pendingDeleteId === row.id;
    const delBtn = el("button", {
      className: confirming ? "btn danger small" : "btn ghost danger small",
      type: "button",
      text: confirming ? "Confirmer ?" : "Supprimer",
      onclick: async (e) => {
        if (pendingDeleteId !== row.id) {
          pendingDeleteId = row.id;
          renderRows();
          return;
        }
        e.currentTarget.disabled = true;
        pendingDeleteId = null;
        try {
          await api(`${API}/${row.id}`, { method: "DELETE" });
          notify("Enregistrement supprimé");
        } catch (err) {
          notify(err.message, true);
        }
        refreshList();
      },
    });
    return el("tr", {},
      el("td", { class: "num", text: String(row.id) }),
      spec.fields.map((f) => el("td", { class: f.type === "int" ? "num" : null, text: show(f.name, row[f.name]) })),
      el("td", {}, delBtn));
  }));
}

async function refreshList() {
  allRows = await api(API);
  renderRows();
}

if ($("admin-search")) {
  $("admin-search").addEventListener("input", (e) => {
    filterQuery = e.target.value;
    pendingDeleteId = null;
    renderRows();
  });
}
if ($("quick-add")) {
  $("quick-add").addEventListener("click", () => switchSection("create"));
}

const crud = $("crud-form");
$("crud-fields").replaceChildren(...spec.fields.map((f) => input(f, "crud")));
crud.addEventListener("submit", async (e) => {
  e.preventDefault();
  $("crud-err").textContent = "";
  try {
    await api(API, { body: readForm(crud, spec.fields) });
    crud.reset();
    notify("Enregistrement ajouté");
    await refreshList();
    switchSection("records");
  } catch (err) {
    $("crud-err").textContent = err.message;
  }
});

if (spec.ml) {
  $("nav-ml").hidden = false;
  const fields = spec.ml.features.map((f) => Object.assign({}, f, { label: (spec.fields.find((g) => g.name === f.name) || {}).label || f.name }));
  $("ml-fields").replaceChildren(...fields.map((f) => input(f, "ml", spec.ml.sample[f.name])));
  api(API + "/model").then((info) => {
    const reg = info.metrics.regression, clf = info.metrics.classification, cv = info.metrics.cv;
    $("ml-metrics").textContent = `Cible : ${info.target} · Ridge R² = ${reg.r2} (CV ${cv.r2}), MAE = ${reg.mae} · Réussite : ${Math.round(clf.accuracy * 100)} % (F1 = ${clf.f1})`;
  }).catch((e) => { $("ml-metrics").textContent = e.message; });
  $("ml-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("ml-err").textContent = "";
    try {
      const p = await api(API + "/predict", { body: readForm(e.target, fields) });
      $("ml-res").replaceChildren(el("strong", { text: `${p.target} prédite : ${p.prediction}/20 · ${p.mention} · réussite ${Math.round(p.probabilite_reussite * 100)} %` }));
      $("ml-res").hidden = false;
    } catch (err) {
      $("ml-err").textContent = err.message;
    }
  });
}

if (spec.orders) {
  $("nav-orders").hidden = false;
  const saved = sessionStorage.getItem("jeton-admin");
  if (saved) $("token").value = saved;
  $("token-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    $("orders-err").textContent = "";
    const token = $("token").value.trim();
    try {
      const orders = await api("/commandes", { headers: { Authorization: "Bearer " + token } });
      sessionStorage.setItem("jeton-admin", token);
      $("orders").replaceChildren(orders.length ? el("div", { class: "table-wrap" }, el("table", {},
        el("thead", {}, el("tr", {}, ["N°", "Date", "Client", "Email", "Articles", "Total"].map((c) => el("th", { scope: "col", text: c })))),
        el("tbody", {}, orders.map((o) => el("tr", {},
          el("td", { class: "num", text: String(o.id) }),
          el("td", { text: new Date(o.creee_le).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" }) }),
          el("td", { text: o.client.nom }),
          el("td", { text: o.client.email }),
          el("td", { text: o.lignes.map((l) => `${l.quantite} × ${l.nom}`).join(", ") }),
          el("td", { class: "num", text: money.format(o.total_centimes / 100) })))))) : el("p", { class: "muted", text: "Aucune commande pour l'instant." }));
    } catch (err) {
      $("orders-err").textContent = err.message;
    }
  });
}

switchSection("records");
refreshList().catch((e) => { $("crud-err").textContent = "Impossible de charger les données : " + e.message; });
})();
'''
