"""Gabarits du site web généré (pages, feuille de style et moteur JavaScript).

Le Développeur remplace les marqueurs __XXX__ ; la spécification de l'Architecte est injectée
en JSON dans un bloc <script type="application/json"> (données, jamais exécutées).
Aucun script en ligne ni attribut style : la politique CSP du serveur (default-src 'self') reste
stricte. Les visuels (icônes, vignettes, avatars) sont construits en JS via le DOM et le CSSOM.
"""

SITE_INDEX = '''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__TAGLINE__">
<link rel="stylesheet" href="/style.css">
<script id="spec" type="application/json">__SPEC__</script>
<script src="/site.js" defer></script>
</head>
<body class="site kind-__KIND__">
<a class="skip" href="#content">Aller au contenu</a>
<header class="topbar">
  <div class="wrap topbar-in">
    <a class="brand" href="/"><span class="brand-mark" data-icon="kind" aria-hidden="true"></span><span>__TITLE__</span></a>
    <nav aria-label="Navigation principale">
      <a href="/" aria-current="page">Accueil</a>
      <a href="/admin">Administration</a>
      <button class="btn primary cart-btn" id="cart-btn" type="button" hidden><span data-icon="cart" aria-hidden="true"></span>Panier <span class="count" id="cart-count">0</span></button>
    </nav>
  </div>
</header>
<section class="hero">
  <div class="wrap hero-in">
    <div class="hero-text">
      <p class="eyebrow" id="eyebrow"></p>
      <h1>__TITLE__</h1>
      <p class="lead">__TAGLINE__</p>
      <div class="hero-actions" id="hero-actions"></div>
      <div class="stats" id="stats"></div>
    </div>
    <div class="hero-art" id="hero-art" aria-hidden="true"></div>
  </div>
</section>
<main class="wrap main" id="main">
  <section class="panel" id="game" hidden></section>
  <div class="section-head" id="liste"><h2 id="section-title"></h2><span class="muted" id="result-count"></span></div>
  <section class="toolbar" id="toolbar" aria-label="Recherche et filtres"></section>
  <section id="content" aria-live="polite"><p class="muted loading">Chargement…</p></section>
  <section class="panel" id="create" hidden></section>
  <section class="panel" id="predict" hidden></section>
</main>
<footer class="foot">
  <div class="wrap foot-in">
    <span class="brand small"><span class="brand-mark" data-icon="kind" aria-hidden="true"></span>__TITLE__</span>
    <span class="muted">Site généré par le système multi-agents · <a href="/__RESOURCE__">API JSON</a> · <a href="/admin">Administration</a></span>
  </div>
</footer>
<dialog id="detail" aria-labelledby="detail-title"></dialog>
<dialog id="cart" aria-labelledby="cart-title"></dialog>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
</body>
</html>
'''

ADMIN_HTML = '''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Administration · __TITLE__</title>
<link rel="stylesheet" href="/style.css">
<script id="spec" type="application/json">__SPEC__</script>
<script src="/admin.js" defer></script>
</head>
<body class="admin kind-__KIND__">
<header class="topbar">
  <div class="wrap topbar-in">
    <a class="brand" href="/"><span class="brand-mark" data-icon="kind" aria-hidden="true"></span><span>__TITLE__</span></a>
    <nav aria-label="Navigation principale">
      <a href="/">Voir le site</a>
      <a href="/admin" aria-current="page">Administration</a>
    </nav>
  </div>
</header>
<section class="hero hero-sm">
  <div class="wrap">
    <p class="eyebrow"><span class="eyebrow-icon" data-icon="shield" aria-hidden="true"></span>Espace d'administration</p>
    <h1>Administration</h1>
    <p class="lead">Ressource <code>/__RESOURCE__</code> · <a href="/__RESOURCE__">API JSON</a></p>
  </div>
</section>
<main class="wrap main">
  <div class="admin-grid">
    <section class="card" id="ml-card" hidden>
      <h2><span class="h-icon" data-icon="sparkles" aria-hidden="true"></span>Prédiction ML</h2>
      <p class="muted" id="ml-metrics">Chargement des métriques…</p>
      <form id="ml-form"><div class="form-grid" id="ml-fields"></div><button class="btn primary" type="submit">Prédire</button></form>
      <p class="err" id="ml-err" role="alert"></p>
      <div class="result" id="ml-res" hidden></div>
    </section>
    <section class="card">
      <h2><span class="h-icon" data-icon="plus" aria-hidden="true"></span>Ajouter un enregistrement</h2>
      <form id="crud-form"><div class="form-grid" id="crud-fields"></div><button class="btn primary" type="submit">Ajouter</button></form>
      <p class="err" id="crud-err" role="alert"></p>
    </section>
  </div>
  <section class="card" id="orders-card" hidden>
    <h2><span class="h-icon" data-icon="cart" aria-hidden="true"></span>Commandes</h2>
    <form class="inline-form" id="token-form">
      <label class="field"><span>Jeton administrateur</span><input type="password" id="token" autocomplete="off" required></label>
      <button class="btn" type="submit">Afficher les commandes</button>
    </form>
    <p class="err" id="orders-err" role="alert"></p>
    <div id="orders"></div>
  </section>
  <section class="card">
    <h2><span class="h-icon" data-icon="list" aria-hidden="true"></span>Enregistrements <span class="pill" id="count">0</span></h2>
    <div class="table-wrap"><table><thead id="tbl-head"></thead><tbody id="tbl-body"></tbody></table></div>
  </section>
</main>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
</body>
</html>
'''

STYLE_CSS = r'''/* Feuille de style du site généré : une palette par type de site, thèmes clair et sombre. */
:root{
  --bg:#fff;--bg2:#f6f7f9;--card:#fff;--ink:#14161a;--mute:#5b616e;--line:#e6e8ec;
  --ok:#15803d;--ko:#c2410c;--acc:#4f46e5;--acc2:#ec4899;--acc-ink:#fff;
  --radius:18px;--shadow-sm:0 1px 2px rgba(16,24,40,.05),0 1px 3px rgba(16,24,40,.07);
  --shadow:0 18px 40px -18px rgba(16,24,40,.28),0 2px 6px rgba(16,24,40,.06);
  --font:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --serif:Georgia,"Times New Roman",serif;--l1:93%;--l2:82%;--s1:75%;--tl:28%;--glow:.3
}
.kind-boutique{--acc:#c2410c;--acc2:#f59e0b}
.kind-catalogue{--acc:#0f766e;--acc2:#84cc16}
.kind-kanban{--acc:#4f46e5;--acc2:#ec4899}
.kind-annuaire{--acc:#0369a1;--acc2:#22d3ee}
.kind-scolarite{--acc:#7c3aed;--acc2:#f472b6}
.kind-liste{--acc:#2563eb;--acc2:#a855f7}
.kind-vitrine{--acc:#be185d;--acc2:#fb923c}
.kind-registre{--acc:#047857;--acc2:#0ea5e9}
.kind-jeu{--acc:#c026d3;--acc2:#06b6d4}
@media (prefers-color-scheme:dark){
  :root{--bg:#0e1014;--bg2:#13161c;--card:#181b22;--ink:#eceef3;--mute:#a0a6b4;--line:#272b35;--ok:#4ade80;--ko:#fb923c;
    --acc-ink:#0e1014;--shadow-sm:0 1px 2px rgba(0,0,0,.4);--shadow:0 18px 40px -16px rgba(0,0,0,.7);--l1:26%;--l2:34%;--s1:35%;--tl:86%;--glow:.07}
  .kind-boutique{--acc:#fb923c;--acc2:#fbbf24}
  .kind-catalogue{--acc:#2dd4bf;--acc2:#a3e635}
  .kind-kanban{--acc:#818cf8;--acc2:#f472b6}
  .kind-annuaire{--acc:#38bdf8;--acc2:#67e8f9}
  .kind-scolarite{--acc:#a78bfa;--acc2:#f9a8d4}
  .kind-liste{--acc:#60a5fa;--acc2:#c084fc}
  .kind-vitrine{--acc:#f472b6;--acc2:#fdba74}
  .kind-registre{--acc:#34d399;--acc2:#38bdf8}
  .kind-jeu{--acc:#e879f9;--acc2:#22d3ee}
}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{color-scheme:light dark;scroll-behavior:smooth;scroll-padding-top:84px}
body{--soft:color-mix(in srgb,var(--acc) 11%,transparent);margin:0;background:var(--bg);color:var(--ink);font:15.5px/1.55 var(--font);-webkit-font-smoothing:antialiased}
a{color:var(--acc);text-underline-offset:3px}
code{font-size:.9em;background:var(--soft);padding:1px 6px;border-radius:6px}
h2{font-size:18px;margin:0 0 6px;letter-spacing:-.01em}
svg.i{width:1.15em;height:1.15em;flex:none;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}
.skip{position:absolute;left:-999px;top:8px;background:var(--card);padding:8px 12px;border-radius:8px;z-index:30}
.skip:focus{left:8px}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}

/* Barre du haut */
.topbar{position:sticky;top:0;z-index:10;background:color-mix(in srgb,var(--bg) 82%,transparent);backdrop-filter:saturate(1.6) blur(14px);-webkit-backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid var(--line)}
.topbar-in{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:66px}
.brand{display:inline-flex;align-items:center;gap:10px;font-weight:750;font-size:16.5px;color:var(--ink);text-decoration:none;letter-spacing:-.01em}
.brand-mark{width:34px;height:34px;border-radius:11px;display:grid;place-items:center;color:#fff;background:linear-gradient(135deg,var(--acc),var(--acc2));box-shadow:0 6px 14px -6px var(--acc)}
.brand-mark svg.i{width:19px;height:19px}
.brand.small{font-size:14.5px}.brand.small .brand-mark{width:28px;height:28px;border-radius:9px}
.topbar nav{display:flex;align-items:center;gap:4px;flex-wrap:wrap}
.topbar nav a{color:var(--mute);text-decoration:none;padding:8px 13px;border-radius:999px;font-size:14px;font-weight:550}
.topbar nav a:hover,.topbar nav a[aria-current]{color:var(--ink);background:var(--soft)}
.cart-btn{margin-left:6px}
.cart-btn .count{background:var(--acc-ink);color:var(--acc);border-radius:999px;padding:0 7px;font-size:12px;min-width:21px;text-align:center;line-height:20px}

/* Bandeau d'accueil */
.hero{position:relative;overflow:hidden;border-bottom:1px solid var(--line);
  background:radial-gradient(55% 75% at 88% 12%,color-mix(in srgb,var(--acc2) 24%,transparent),transparent 62%),
             radial-gradient(45% 70% at 8% 0%,color-mix(in srgb,var(--acc) 18%,transparent),transparent 60%),var(--bg2)}
.hero::before{content:"";position:absolute;inset:0;pointer-events:none;
  background-image:radial-gradient(color-mix(in srgb,var(--ink) 10%,transparent) 1px,transparent 1.2px);background-size:22px 22px;
  -webkit-mask-image:linear-gradient(to bottom,#000 10%,transparent 90%);mask-image:linear-gradient(to bottom,#000 10%,transparent 90%)}
.hero>.wrap{position:relative}
.hero-in{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:56px;align-items:center;padding-top:64px;padding-bottom:60px}
.hero h1{margin:16px 0 14px;font-size:clamp(34px,4.8vw,56px);line-height:1.04;letter-spacing:-.03em;font-weight:820}
.lead{margin:0;color:var(--mute);max-width:52ch;font-size:18px;line-height:1.55}
.eyebrow{display:inline-flex;align-items:center;gap:8px;margin:0;padding:5px 14px 5px 6px;border-radius:999px;background:var(--card);border:1px solid var(--line);color:var(--acc);font-size:13px;font-weight:650;box-shadow:var(--shadow-sm)}
.eyebrow:empty{display:none}
.eyebrow-icon{width:24px;height:24px;border-radius:50%;display:grid;place-items:center;background:var(--soft)}
.eyebrow-icon svg.i{width:14px;height:14px}
.hero-actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:26px}
.hero-actions:empty{display:none}
.stats{display:flex;flex-wrap:wrap;gap:12px;margin-top:30px}
.stats:empty{display:none}
.stat{background:color-mix(in srgb,var(--card) 78%,transparent);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border:1px solid var(--line);border-radius:16px;padding:12px 18px;min-width:128px;box-shadow:var(--shadow-sm)}
.stat b{display:block;font-size:24px;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums;line-height:1.15}
.stat span{font-size:13px;color:var(--mute)}
.hero-sm{padding:40px 0 36px}
.hero-sm h1{font-size:clamp(30px,4vw,42px);margin:14px 0 8px}

/* Aperçu dans le bandeau : trois fiches flottantes */
.hero-art{position:relative;min-height:320px;display:flex;flex-direction:column;justify-content:center;gap:14px;padding:10px 0}
.hero-art::before{content:"";position:absolute;width:340px;height:340px;right:6%;top:50%;transform:translateY(-50%);border-radius:50%;
  background:linear-gradient(135deg,color-mix(in srgb,var(--acc) 55%,transparent),color-mix(in srgb,var(--acc2) 55%,transparent));filter:blur(48px);opacity:.45}
.mini{position:relative;display:grid;grid-template-columns:52px minmax(0,1fr) auto;align-items:center;gap:14px;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:12px 16px 12px 12px;box-shadow:var(--shadow);max-width:420px;width:88%;animation:float 6s ease-in-out infinite}
.mini:nth-child(1){margin-left:4%;transform:rotate(-2deg)}
.mini:nth-child(2){margin-left:14%;animation-delay:-2s}
.mini:nth-child(3){margin-left:7%;transform:rotate(1.5deg);animation-delay:-4s}
.mini b{display:block;font-size:14.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mini small{display:block;color:var(--mute);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mini .val{font-weight:750;font-size:14.5px;color:var(--acc);white-space:nowrap}
.mini .thumb,.mini .avatar{width:52px;height:52px;aspect-ratio:auto;border-radius:14px}
.mini .ini{font-size:18px}
@keyframes float{50%{translate:0 -6px}}

/* Boutons et champs */
.btn{font:650 14px/1 var(--font);padding:11px 18px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;justify-content:center;gap:8px;white-space:nowrap;transition:transform .15s,box-shadow .15s,background .15s,border-color .15s,color .15s}
.btn:hover{border-color:var(--acc);color:var(--acc)}
.btn.primary{background:var(--acc);border-color:var(--acc);color:var(--acc-ink);box-shadow:0 8px 18px -8px var(--acc)}
.btn.primary:hover{transform:translateY(-1px);filter:brightness(1.06);color:var(--acc-ink)}
.btn.small{padding:8px 13px;font-size:13px}
.btn.ghost{border-color:transparent;background:transparent;padding:7px 10px;box-shadow:none}
.btn.ghost:hover{background:var(--soft)}
.btn.icon{width:38px;height:38px;padding:0;border-radius:50%}
.btn.danger{color:var(--ko)}
.btn:disabled{opacity:.55;cursor:progress;transform:none}
.link{background:none;border:0;padding:0;font:inherit;color:inherit;text-align:left;cursor:pointer}
.link:hover{color:var(--acc)}
input,select,textarea{font:inherit;font-size:14.5px;color:var(--ink);background-color:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 12px;min-width:0;transition:border-color .15s,box-shadow .15s}
input,select{height:44px}
input:focus,select:focus,textarea:focus{outline:none;border-color:var(--acc);box-shadow:0 0 0 4px var(--soft)}
select{appearance:none;-webkit-appearance:none;padding-right:36px;cursor:pointer;
  background-image:linear-gradient(45deg,transparent 50%,var(--mute) 50%),linear-gradient(135deg,var(--mute) 50%,transparent 50%);
  background-position:calc(100% - 19px) 52%,calc(100% - 14px) 52%;background-size:5px 5px;background-repeat:no-repeat}
textarea{resize:vertical;min-height:84px}
.muted{color:var(--mute)}

/* En-tête de section et barre d'outils */
.main{padding-bottom:24px}
.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:44px 0 16px}
.section-head h2{font-size:26px;font-weight:800;letter-spacing:-.02em;margin:0}
.section-head .muted{font-size:14px}
.toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:22px}
.toolbar:empty{display:none}
.search{position:relative;flex:1 1 300px;display:flex}
.search svg.i{position:absolute;left:14px;top:50%;transform:translateY(-50%);color:var(--mute);pointer-events:none}
.search input{width:100%;padding-left:42px;border-radius:999px}
.toolbar select{border-radius:999px}

/* Cartes */
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:20px 22px;box-shadow:var(--shadow-sm)}
.card>h2{display:flex;align-items:center;gap:10px}
.h-icon{width:32px;height:32px;border-radius:10px;display:inline-grid;place-items:center;background:var(--soft);color:var(--acc)}
.h-icon svg.i{width:17px;height:17px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:22px}
.grid.covers{grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}
.item{display:flex;flex-direction:column;gap:8px;transition:transform .2s,box-shadow .2s,border-color .2s}
.item:hover{transform:translateY(-3px);box-shadow:var(--shadow);border-color:color-mix(in srgb,var(--acc) 30%,var(--line))}
.item.visual{padding:0;overflow:hidden}
.item-body{display:flex;flex-direction:column;gap:6px;padding:16px 18px 18px;flex:1}
.item h3{margin:0;font-size:16.5px;line-height:1.3;letter-spacing:-.01em}
.item .sub{margin:0;color:var(--mute);font-size:14px}
.person{display:flex;align-items:center;gap:14px}
.person>div{min-width:0}
.badge{align-self:flex-start;display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:650;padding:3px 10px;border-radius:999px;background:var(--soft);color:var(--acc)}
.badge.prio-hi{background:color-mix(in srgb,#dc2626 13%,transparent);color:#dc2626}
.badge.prio-mid{background:color-mix(in srgb,#d97706 15%,transparent);color:#b45309}
.badge.prio-lo{background:color-mix(in srgb,var(--mute) 14%,transparent);color:var(--mute)}
.meta{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;margin:4px 0 0;font-size:13.5px}
.meta dt{color:var(--mute)}
.meta dd{margin:0;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.card-foot{margin-top:auto;padding-top:12px;display:flex;align-items:center;justify-content:space-between;gap:10px}
.price{font-size:19px;font-weight:800;letter-spacing:-.01em;font-variant-numeric:tabular-nums}
.more{display:flex;margin:26px auto 0}

/* Visuels générés : vignettes, couvertures, avatars (teinte calculée à partir du nom) */
.thumb{--h:220;position:relative;overflow:hidden;aspect-ratio:4/3;display:grid;place-items:center;
  background:linear-gradient(135deg,hsl(var(--h) var(--s1) var(--l1)),hsl(calc(var(--h) + 38) var(--s1) var(--l2)));color:hsl(var(--h) 45% var(--tl))}
.thumb::before,.thumb::after{content:"";position:absolute;border-radius:50%;background:rgb(255 255 255/var(--glow))}
.thumb::before{width:70%;aspect-ratio:1;right:-18%;top:-30%}
.thumb::after{width:38%;aspect-ratio:1;left:-10%;bottom:-16%;opacity:.6}
.ini{position:relative;z-index:1;font-size:44px;font-weight:820;letter-spacing:-.03em}
.clickable{cursor:pointer}
.mini .thumb>svg.i,.line .thumb>svg.i{display:none}
.cover-ini{position:relative;z-index:1;font-family:var(--serif);font-size:24px;font-weight:700;margin:auto}
.mini .cover,.line .cover{padding:0 0 0 6px;place-items:center}
.mini .cover::before,.line .cover::before{width:5px}
.art-icon{position:relative;margin:auto;width:180px;height:180px;border-radius:48px;display:grid;place-items:center;color:#fff;background:linear-gradient(135deg,var(--acc),var(--acc2));box-shadow:var(--shadow);transform:rotate(-6deg)}
.art-icon svg.i{width:84px;height:84px;stroke-width:1.6}
.thumb>svg.i{position:absolute;z-index:1;right:14px;bottom:12px;width:22px;height:22px;opacity:.55}
.cover{aspect-ratio:3/4;place-items:start;padding:22px 20px 20px 30px;color:#fff;
  background:linear-gradient(160deg,hsl(var(--h) 48% 36%),hsl(calc(var(--h) + 32) 55% 22%))}
.cover::before{width:9px;height:100%;aspect-ratio:auto;left:0;top:0;right:auto;border-radius:0;background:rgba(0,0,0,.22)}
.cover::after{width:60%;left:auto;right:-20%;bottom:-12%;background:rgba(255,255,255,.08)}
.cover-title{position:relative;z-index:1;font-family:var(--serif);font-size:21px;font-weight:700;line-height:1.2;overflow-wrap:anywhere}
.cover-author{position:absolute;z-index:1;left:30px;right:18px;bottom:18px;font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;opacity:.85}
.avatar{--h:220;flex:none;width:52px;height:52px;border-radius:50%;display:grid;place-items:center;font-weight:750;font-size:17px;
  background:linear-gradient(135deg,hsl(var(--h) var(--s1) var(--l1)),hsl(calc(var(--h) + 38) var(--s1) var(--l2)));color:hsl(var(--h) 45% var(--tl))}
.avatar.sm{width:32px;height:32px;font-size:12px}
.avatar.lg{width:72px;height:72px;font-size:24px}
.avatar .ini{font-size:inherit}

/* Tableau kanban */
.board{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:18px;align-items:start}
.column{background:var(--bg2);border:1px solid var(--line);border-radius:20px;padding:14px;display:flex;flex-direction:column;gap:12px}
.column h2{margin:4px 6px 2px;font-size:15px;display:flex;align-items:center;gap:9px}
.column h2 .pill{margin-left:auto}
.dot{width:10px;height:10px;border-radius:50%;background:#94a3b8;box-shadow:0 0 0 4px color-mix(in srgb,#94a3b8 22%,transparent)}
.col-mid .dot{background:#f59e0b;box-shadow:0 0 0 4px color-mix(in srgb,#f59e0b 22%,transparent)}
.col-last .dot{background:#22c55e;box-shadow:0 0 0 4px color-mix(in srgb,#22c55e 22%,transparent)}
.column .item{padding:16px}
.column .empty-col{margin:6px;padding:18px;text-align:center;border:1.5px dashed var(--line);border-radius:14px;color:var(--mute);font-size:14px}
.pill{font-size:12px;background:var(--card);border:1px solid var(--line);border-radius:999px;padding:1px 9px;color:var(--mute);font-weight:650}
h2 .pill{font-size:12.5px}
.move{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--mute);margin-top:8px}
.move select{flex:1;height:36px;padding:5px 32px 5px 10px;font-size:13.5px}

/* Tableaux */
.table-wrap{overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow-sm)}
.admin .table-wrap{max-height:560px;box-shadow:none}
table{width:100%;border-collapse:collapse;font-size:14.5px}
th,td{padding:12px 16px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{font-size:11.5px;text-transform:uppercase;letter-spacing:.07em;color:var(--mute);font-weight:700;background:var(--card);position:sticky;top:0;z-index:1}
tbody tr{transition:background .12s}
tbody tr:hover{background:color-mix(in srgb,var(--acc) 5%,transparent)}
tbody tr:last-child td{border-bottom:0}
.who{display:flex;align-items:center;gap:12px;font-weight:600}
.num{text-align:right;font-variant-numeric:tabular-nums}
.grade{display:inline-block;min-width:44px;text-align:center;padding:3px 10px;border-radius:999px;font-weight:750}
.grade.pass{color:var(--ok);background:color-mix(in srgb,var(--ok) 13%,transparent)}
.grade.fail{color:var(--ko);background:color-mix(in srgb,var(--ko) 13%,transparent)}

/* États, formulaires, panneaux */
.empty{text-align:center;padding:56px 24px;color:var(--mute)}
.empty p{margin:0 0 14px}
.empty-icon{width:64px;height:64px;margin:0 auto 16px;border-radius:50%;display:grid;place-items:center;background:var(--soft);color:var(--acc)}
.empty-icon svg.i{width:28px;height:28px}
.loading{padding:40px 0;text-align:center}
.panel{margin:34px 0 8px}
.panel-head{display:flex;align-items:center;gap:14px;margin-bottom:4px}
.panel-head h2{margin:0;font-size:20px}
.panel-head p{margin:2px 0 0}
.panel-icon{width:46px;height:46px;border-radius:14px;display:grid;place-items:center;color:#fff;background:linear-gradient(135deg,var(--acc),var(--acc2));flex:none}
.panel-icon svg.i{width:22px;height:22px}
.form-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:14px;margin:18px 0}
.field{display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600;color:var(--mute)}
.field.wide{grid-column:1/-1}
.inline-form{display:flex;flex-wrap:wrap;align-items:flex-end;gap:10px;margin:12px 0}
.err{color:var(--ko);font-size:13.5px;margin:10px 0 0}
.err:empty{display:none}
.result{margin-top:16px;padding:18px 20px;border-radius:16px;background:linear-gradient(135deg,color-mix(in srgb,var(--acc) 10%,transparent),color-mix(in srgb,var(--acc2) 10%,transparent));border:1px solid color-mix(in srgb,var(--acc) 22%,transparent)}
.result[hidden]{display:none}
.verdict{display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 22px;align-items:center}
.verdict .big{grid-row:span 2;font-size:44px;font-weight:850;letter-spacing:-.03em;color:var(--acc);line-height:1}
.verdict .big small{font-size:18px;color:var(--mute);font-weight:650}
.verdict strong{font-size:16px}
.bar{height:9px;border-radius:999px;background:color-mix(in srgb,var(--ink) 9%,transparent);overflow:hidden}
.bar i{display:block;height:100%;border-radius:inherit;background:linear-gradient(90deg,var(--acc),var(--acc2));width:0;transition:width .6s ease}
.admin-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:20px;margin:32px 0 20px}
.admin main>.card{margin-bottom:20px}

/* Fenêtres (fiche, panier) */
dialog{border:1px solid var(--line);border-radius:24px;padding:0;overflow:auto;background:var(--card);color:var(--ink);width:min(600px,calc(100vw - 32px));max-height:calc(100vh - 48px);box-shadow:0 30px 80px -20px rgba(0,0,0,.45)}
dialog[open]{animation:pop .2s ease-out}
dialog::backdrop{background:rgba(12,14,20,.5);backdrop-filter:blur(4px);-webkit-backdrop-filter:blur(4px)}
@keyframes pop{from{opacity:0;transform:translateY(10px) scale(.98)}}
.dialog{padding:22px 24px 24px;display:flex;flex-direction:column;gap:16px}
.dialog-visual{margin:-22px -24px 0;max-height:220px}
.dialog-visual.thumb{aspect-ratio:auto;height:200px}
.dialog-visual.cover{aspect-ratio:auto;height:220px}
.dialog-head{display:flex;justify-content:space-between;align-items:center;gap:12px}
.dialog-head h2{margin:0;font-size:21px;line-height:1.25}
.dialog-head .person{gap:16px}
.details{display:grid;grid-template-columns:auto 1fr;gap:10px 20px;margin:0;padding:16px 18px;background:var(--bg2);border-radius:16px}
.details dt{color:var(--mute)}
.details dd{margin:0;overflow-wrap:anywhere;font-weight:550}
.dialog-foot{display:flex;justify-content:space-between;align-items:center;gap:12px;border-top:1px solid var(--line);padding-top:16px}
.lines{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:14px}
.line{display:grid;grid-template-columns:48px minmax(0,1fr) auto auto;gap:14px;align-items:center}
.line .thumb{width:48px;height:48px;aspect-ratio:auto;border-radius:12px}
.line .ini{font-size:16px}
.line small{display:block;color:var(--mute)}
.stepper{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:999px;background:var(--bg2)}
.stepper button{border:0;background:none;color:var(--ink);width:34px;height:34px;cursor:pointer;font-size:17px;border-radius:50%}
.stepper button:hover{color:var(--acc)}
.stepper span{min-width:24px;text-align:center;font-variant-numeric:tabular-nums;font-weight:650}
.total{display:flex;justify-content:space-between;font-weight:800;font-size:18px;border-top:1px solid var(--line);padding-top:14px}
.checkout{display:grid;gap:12px}
.checkout h3{margin:4px 0 0;font-size:16px}
.success{text-align:center;padding:10px 0 4px}
.success-icon{width:68px;height:68px;margin:0 auto 14px;border-radius:50%;display:grid;place-items:center;color:#fff;background:linear-gradient(135deg,#16a34a,#22c55e);box-shadow:0 12px 26px -10px #16a34a}
.success-icon svg.i{width:32px;height:32px;stroke-width:2.6}
.success h3{margin:0 0 6px;font-size:21px}
.success p{margin:0;color:var(--mute)}

/* Mini-jeux : onglets, zone de jeu, grilles, quiz */
.tabs{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 14px}
.tab{font:650 14px/1 var(--font);padding:10px 16px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.tab:hover{border-color:var(--acc)}
.tab[aria-selected=true]{background:var(--acc);border-color:var(--acc);color:var(--acc-ink)}
.stage{min-height:360px;border:1px solid var(--line);border-radius:16px;background:var(--bg2);padding:18px;display:flex;flex-direction:column;gap:14px;justify-content:center}
.stage-msg{text-align:center;display:flex;flex-direction:column;align-items:center;gap:10px;padding:12px}
.stage-msg h3{margin:0;font-size:22px}
.stage-msg p{margin:0;max-width:52ch}
.stage-msg .inline-form{justify-content:center;margin:8px 0 0}
.art-icon.small{width:72px;height:72px;border-radius:22px;transform:none;margin:0}
.art-icon.small svg.i{width:34px;height:34px}
.final{font-size:56px;font-weight:850;letter-spacing:-.03em;color:var(--acc);line-height:1}
.final small{font-size:18px;color:var(--mute);font-weight:650}
.hud{display:flex;justify-content:space-between;align-items:center;gap:12px;font-weight:650;max-width:640px;width:100%;margin:0 auto}
.hud b{font-size:20px;color:var(--acc);font-variant-numeric:tabular-nums}
.canvas{width:100%;max-width:640px;aspect-ratio:16/9;margin:0 auto;display:block;background:var(--card);border:1px solid var(--line);border-radius:14px;touch-action:none;cursor:ew-resize}
.muted.small{font-size:13px;text-align:center;margin:0}
.cells,.mgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;max-width:400px;width:100%;margin:0 auto}
.cell,.mcard{aspect-ratio:1;border-radius:14px;border:1px solid var(--line);background:var(--card);cursor:pointer;font-size:30px;color:var(--ink);padding:0;transition:background .12s,transform .12s}
.cell.lit{background:var(--acc);border-color:var(--acc);box-shadow:0 0 0 5px var(--soft);transform:scale(1.04)}
.cell.miss{background:color-mix(in srgb,var(--ko) 30%,var(--card))}
.mcard{background:linear-gradient(135deg,var(--acc),var(--acc2));border-color:transparent}
.mcard span{visibility:hidden}
.mcard.open{background:var(--card);border-color:var(--line)}
.mcard.open span{visibility:visible}
.mcard.done{opacity:.55;cursor:default}
.quiz{max-width:640px;width:100%;margin:0 auto}
.quiz h3{margin:0 0 14px;font-size:19px;text-align:center}
.choices{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}
.choice{font:550 15px/1.35 var(--font);text-align:left;padding:14px 16px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.choice:hover:enabled{border-color:var(--acc)}
.choice.good{border-color:var(--ok);background:color-mix(in srgb,var(--ok) 14%,var(--card))}
.choice.bad{border-color:var(--ko);background:color-mix(in srgb,var(--ko) 14%,var(--card))}
.rank{display:inline-grid;place-items:center;min-width:26px;height:26px;border-radius:50%;background:var(--soft);color:var(--acc);font-size:12.5px;font-weight:750}

/* Notifications et pied de page */
.toast{position:fixed;bottom:24px;left:50%;transform:translate(-50%,12px);display:flex;align-items:center;gap:10px;background:var(--ink);color:var(--bg);padding:12px 18px;border-radius:999px;font-size:14px;font-weight:550;opacity:0;transition:opacity .2s,transform .2s;pointer-events:none;z-index:40;box-shadow:var(--shadow)}
.toast.show{opacity:1;transform:translate(-50%,0)}
.toast.error{background:var(--ko);color:#fff}
.foot{border-top:1px solid var(--line);margin-top:56px;background:var(--bg2)}
.foot-in{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;padding-top:26px;padding-bottom:30px;font-size:13.5px}
@media (max-width:900px){.hero-in{grid-template-columns:1fr;gap:0;padding-top:44px;padding-bottom:44px}.hero-art{display:none}}
@media (max-width:640px){.wrap{padding:0 16px}.topbar-in{flex-wrap:wrap;padding-top:8px;padding-bottom:8px}.line{grid-template-columns:40px minmax(0,1fr) auto}.line>strong{grid-column:2/-1;text-align:right}.section-head{margin-top:32px}.lead{font-size:16.5px}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}html{scroll-behavior:auto}}
'''

# Fonctions partagées par site.js et admin.js (construction sûre du DOM, icônes, appels API, notifications).
_COMMON_JS = r'''const spec = JSON.parse(document.getElementById("spec").textContent);
const API = "/" + spec.resource;
const KIND = (document.body.className.match(/kind-(\w+)/) || [])[1] || "liste";
const money = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" });
const $ = (id) => document.getElementById(id);

// Construit un élément sans jamais interpréter de HTML : les données sont insérées en texte.
// Les styles passent par le CSSOM (style.setProperty), autorisé par la politique CSP.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key === "class") node.className = value;
    else if (key === "style") Object.entries(value).forEach(([k, v]) => node.style.setProperty(k, String(v)));
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  children.flat().forEach((child) => child !== null && child !== undefined && child !== false && node.append(child));
  return node;
}

// Icônes SVG (tracés 24×24) construites élément par élément.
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
  right: [["path", "M5 12h14M13 6l6 6-6 6"]],
  mail: [["rect", 3, 5, 18, 14, 2], ["path", "M3.5 6.5l8.5 6.5 8.5-6.5"]],
  sparkles: [["path", "M12 3l1.8 4.7 4.7 1.8-4.7 1.8L12 16l-1.8-4.7-4.7-1.8 4.7-1.8z"], ["path", "M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"]],
  shield: [["path", "M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"], ["path", "M9 12l2 2 4-4"]],
  inbox: [["path", "M3 13l3-8h12l3 8v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"], ["path", "M3 13h5l1.5 3h5l1.5-3h5"]],
  car: [["path", "M3 13l2-5.5A2 2 0 0 1 6.9 6h10.2a2 2 0 0 1 1.9 1.5L21 13v5h-3v-2H6v2H3z"], ["circle", 7.5, 13.5, 1], ["circle", 16.5, 13.5, 1]],
  film: [["rect", 3, 4, 18, 16, 2], ["path", "M8 4v16M16 4v16M3 9h5M3 15h5M16 9h5M16 15h5"]],
  utensils: [["path", "M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10"], ["path", "M17 3c-1.7 1.5-2.5 4-2.5 7H17v11"]],
  calendar: [["rect", 3, 5, 18, 16, 2], ["path", "M3 10h18M8 3v4M16 3v4"]],
  receipt: [["path", "M6 3h12v18l-3-2-3 2-3-2-3 2z"], ["path", "M9 8h6M9 12h6"]],
  home: [["path", "M3 11.5 12 4l9 7.5"], ["path", "M5.5 10v10h13V10"], ["path", "M10 20v-5h4v5"]],
  paw: [["circle", 7, 9, 1.6], ["circle", 12, 6.5, 1.6], ["circle", 17, 9, 1.6], ["path", "M12 12c-3 0-5 2.5-5 4.8 0 1.7 1.4 2.4 2.8 2 .8-.2 1.5-.5 2.2-.5s1.4.3 2.2.5c1.4.4 2.8-.3 2.8-2 0-2.3-2-4.8-5-4.8z"]],
  box: [["path", "M3 8l9-4.5L21 8v8.5L12 21l-9-4.5z"], ["path", "M3 8l9 4.5L21 8M12 12.5V21"]],
  bed: [["path", "M3 18V6M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5"], ["circle", 7, 10.5, 1.6]],
  gamepad: [["rect", 2.5, 7, 19, 10, 5], ["path", "M7 10.5v3M5.5 12h3"], ["circle", 15.5, 11, 0.9], ["circle", 18, 13, 0.9]],
  trophy: [["path", "M8 4h8v5a4 4 0 0 1-8 0z"], ["path", "M8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v4M8.5 20h7"]],
  star: [["path", "M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.9 6.8 19.6l1-5.8L3.5 9.7l5.9-.8z"]],
  play: [["path", "M8 5.5v13l10.5-6.5z"]],
  target: [["circle", 12, 12, 8.5], ["circle", 12, 12, 4.5], ["circle", 12, 12, 0.8]],
};
const KIND_ICON = { boutique: "bag", catalogue: "book", kanban: "board", annuaire: "users", scolarite: "cap", liste: "list",
  vitrine: "star", registre: "list", jeu: "gamepad" };
// L'Architecte peut préciser l'icône du sujet (voiture, film…) ; sinon celle du type de site.
const GLYPH = ICONS[spec.icon] ? spec.icon : KIND_ICON[KIND] || "list";
const TYPES = Object.fromEntries((spec.form || spec.fields || []).map((f) => [f.name, f.type]));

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
    node.replaceChildren(icon(node.dataset.icon === "kind" ? GLYPH : node.dataset.icon)));
}

// Teinte stable dérivée d'un texte (même nom → même couleur) et initiales pour les visuels.
const HUES = [4, 22, 36, 150, 170, 190, 210, 230, 255, 280, 318, 340];
function hue(text) {
  let h = 0;
  for (const ch of String(text)) h = (h * 31 + ch.codePointAt(0)) % 9973;
  return HUES[h % HUES.length];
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
  toast.replaceChildren(icon(error ? "close" : "check"), el("span", { text: message }));
  toast.className = "toast show" + (error ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.className = "toast"; }, 2600);
}

function show(name, value) {
  if (value === null || value === undefined || value === "") return "—";
  if (name === spec.price || (name.endsWith("_centimes") && typeof value === "number")) return money.format(value / 100);
  if (TYPES[name] === "date" && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return new Date(value + "T00:00:00").toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" });
  }
  const labels = (spec.value_labels || {})[name];
  if (labels && labels[value] !== undefined) return labels[value];
  // Grands nombres : séparateur de milliers (97 000 km), sans toucher aux années (2021).
  return typeof value === "number" && Math.abs(value) >= 10000 ? value.toLocaleString("fr-FR") : String(value);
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
      type: field.type === "int" ? "number" : field.type === "email" ? "email" : field.type === "date" ? "date" : "text",
      min: field.min, max: field.max, step: field.type === "int" ? "1" : null,
      maxlength: field.type === "int" || field.type === "date" ? null : "120",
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

decorate();
'''

SITE_JS = r'''"use strict";
// Moteur du site généré : lit la spécification de l'Architecte et affiche boutique, catalogue, vitrine,
// tableau kanban, annuaire, registre, espace scolarité, salle d'arcade ou liste simple selon spec.kind.
(() => {
''' + _COMMON_JS + r'''
const PAGE = spec.layout === "table" ? 50 : 24;
const fieldByName = Object.fromEntries(spec.fields.map((f) => [f.name, f]));
const label = (name) => (fieldByName[name] || { label: name }).label;
const [singular, plural] = spec.entity_label;
const cap = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const state = { items: [], query: "", filters: {}, sort: 0, limit: PAGE };

const EYEBROW = { boutique: "Boutique en ligne", catalogue: "Bibliothèque", kanban: "Gestion de projet",
  annuaire: "Annuaire interne", scolarite: "Suivi scolaire", liste: "Base de données", vitrine: "Catalogue",
  registre: "Registre", jeu: "Mini-jeux" };
// Visuel des fiches : couverture (livres, films), vignette (produits, véhicules…) ou avatar (personnes).
const VISUAL = spec.visual || (KIND === "catalogue" ? "cover" : KIND === "boutique" || KIND === "vitrine" ? "thumb" : "avatar");
const SECTION = { boutique: "Nos produits", catalogue: "Tous les ouvrages", kanban: "Tableau de bord",
  annuaire: "L'équipe", scolarite: "Les élèves" };

const fold = (text) => String(text ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const titleOf = (item) => spec.title_fields.map((n) => item[n]).filter((v) => v !== null && v !== undefined && v !== "").join(" ")
  || `${singular} n° ${item.id}`;
const subtitleOf = (item) => (spec.subtitle && item[spec.subtitle] ? show(spec.subtitle, item[spec.subtitle]) : "");

// Email : lien « mailto: » (le préfixe fixe empêche tout autre schéma, ex. javascript:)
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

// --- Visuels : vignette produit, couverture de livre, avatar ----------------------------
function thumb(item, extra = "", compact = false) {
  const name = titleOf(item);
  if (VISUAL === "cover" && compact) {
    return el("div", { class: "thumb cover " + extra, style: { "--h": hue(name) } }, el("span", { class: "cover-ini", text: initials(name).charAt(0) }));
  }
  if (VISUAL === "cover") {
    return el("div", { class: "thumb cover " + extra, style: { "--h": hue(name) } },
      el("span", { class: "cover-title", text: name }), subtitleOf(item) ? el("span", { class: "cover-author", text: subtitleOf(item) }) : null);
  }
  return el("div", { class: "thumb " + extra, style: { "--h": hue(name) } }, el("span", { class: "ini", text: initials(name) }), icon(GLYPH));
}
function avatar(item, size = "") {
  const name = titleOf(item);
  return el("span", { class: "avatar " + size, style: { "--h": hue(name) }, "aria-hidden": "true" }, el("span", { class: "ini", text: initials(name) }));
}
const visualKind = () => (VISUAL === "avatar" ? "avatar" : "thumb");

// --- En-tête : accroche, chiffres clés, aperçu ------------------------------------------
function renderHero() {
  $("eyebrow").replaceChildren(el("span", { class: "eyebrow-icon" }, icon(GLYPH)), spec.eyebrow || EYEBROW[KIND] || EYEBROW.liste);
  $("section-title").textContent = spec.section || SECTION[KIND] || cap(plural);
  const actions = $("hero-actions");
  if (spec.features.create) actions.append(el("a", { class: "btn primary", href: "#create" }, icon("plus"), `Ajouter : ${singular}`));
  actions.append(el("a", { class: actions.children.length || spec.features.predict || spec.features.game ? "btn" : "btn primary", href: "#liste" },
    spec.features.game ? "Voir le classement" : spec.features.cart ? `Découvrir les ${plural}` : `Voir les ${plural}`, icon("down")));
}

function heroValue(item) {
  if (spec.best) return `${show(spec.best, item[spec.best])} pts`;
  if (spec.price) return show(spec.price, item[spec.price]);
  if (spec.stats) return `${show(spec.stats.field, item[spec.stats.field])}/${spec.stats.max}`;
  if (spec.group) return show(spec.group, item[spec.group]);
  if (spec.badge) return spec.badge_prefix + show(spec.badge, item[spec.badge]);
  return "";
}

function renderHeroArt() {
  let rows = state.items.slice();
  if (spec.stats) rows.sort((a, b) => compare(b[spec.stats.field], a[spec.stats.field]));
  if (spec.best) rows.sort((a, b) => compare(b[spec.best], a[spec.best]));
  const picks = rows.slice(0, 3);
  if (!picks.length) return $("hero-art").replaceChildren(el("div", { class: "art-icon" }, icon(GLYPH)));
  $("hero-art").replaceChildren(...picks.map((item) => el("div", { class: "mini" },
    visualKind() === "thumb" ? thumb(item, "", true) : avatar(item),
    el("div", {}, el("b", { text: titleOf(item) }), el("small", { text: subtitleOf(item) || (spec.meta[0] ? show(spec.meta[0], item[spec.meta[0]]) : cap(singular)) })),
    el("span", { class: "val", text: heroValue(item) }))));
}

function renderStats(rows) {
  const tiles = [[String(rows.length), rows.length > 1 ? plural : singular]];
  if (spec.stats) {
    const values = rows.map((r) => r[spec.stats.field]).filter((v) => typeof v === "number");
    if (values.length) {
      const mean = values.reduce((s, v) => s + v, 0) / values.length;
      const pass = values.filter((v) => v >= spec.stats.threshold).length / values.length;
      tiles.push([`${mean.toFixed(1).replace(".", ",")}/${spec.stats.max}`, `moyenne (${label(spec.stats.field).toLowerCase()})`]);
      tiles.push([`${Math.round(pass * 100)} %`, `de réussite (≥ ${spec.stats.threshold})`]);
    }
  }
  const prices = spec.price ? rows.map((r) => r[spec.price]).filter((v) => typeof v === "number") : [];
  if (prices.length) {
    tiles.push(spec.price_stat === "sum" ? [show(spec.price, prices.reduce((s, v) => s + v, 0)), "au total"]
      : [show(spec.price, Math.min(...prices)), "à partir de"]);
  }
  if (spec.best && rows.length) {
    tiles.push([String(Math.max(...rows.map((r) => r[spec.best] || 0))), "meilleur score"]);
  }
  if (spec.group) {
    const done = rows.filter((r) => r[spec.group] === fieldByName[spec.group].choices.at(-1)).length;
    if (rows.length) tiles.push([`${Math.round((done / rows.length) * 100)} %`, show(spec.group, fieldByName[spec.group].choices.at(-1)).toLowerCase()]);
  }
  $("stats").replaceChildren(...tiles.map(([value, text]) => el("div", { class: "stat" }, el("b", { text: value }), el("span", { text }))));
}

// --- Recherche, filtres, tri ----------------------------------------------------
function renderToolbar() {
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
  $("toolbar").replaceChildren(...parts);
}

// --- Vues -------------------------------------------------------------------------
function badgeOf(item) {
  if (!spec.badge || item[spec.badge] === null || item[spec.badge] === undefined) return null;
  const field = fieldByName[spec.badge];
  let level = "";
  if (spec.badge === "priorite" && field && field.max) {  // 1 = priorité la plus haute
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
    const value = item[n];
    const numeric = typeof value === "number";
    if (n === target) {
      return el("td", { class: "num" }, el("span", { class: "grade " + (value >= spec.stats.threshold ? "pass" : "fail"), text: show(n, value) }));
    }
    return el("td", { class: numeric ? "num" : null, text: show(n, value) });
  };
  return el("div", { class: "table-wrap" }, el("table", {},
    el("thead", {}, el("tr", {}, el("th", { scope: "col", text: spec.title_label || cap(singular) }),
      spec.columns.map((n) => el("th", { scope: "col", class: fieldByName[n] && fieldByName[n].type === "int" ? "num" : null, text: label(n) })))),
    el("tbody", {}, rows.map((item, i) => el("tr", {},
      el("td", {}, el("span", { class: "who" }, spec.best ? el("span", { class: "rank", text: String(i + 1) }) : null, KIND === "registre" ? null : avatar(item, "sm"), el("button", { class: "link", type: "button", text: titleOf(item), onclick: () => openDetail(item) }))),
      spec.columns.map((n) => cell(item, n)))))));
}

function emptyState() {
  return el("div", { class: "empty card" },
    el("div", { class: "empty-icon" }, icon("inbox")),
    el("p", { text: `Pas encore de ${plural} pour l'instant.` }),
    spec.features.game ? el("p", { text: "Jouez une partie pour inscrire le premier score." })
      : spec.features.create
      ? el("p", { text: "Utilisez le formulaire ci-dessous pour en ajouter." })
      : el("a", { class: "btn primary", href: "/admin", text: "Ajouter depuis l'administration" }));
}

function render() {
  const rows = visibleItems();
  renderStats(rows);
  $("result-count").textContent = `${rows.length} résultat${rows.length > 1 ? "s" : ""}`;
  const content = $("content");
  if (!state.items.length) return content.replaceChildren(emptyState());
  if (!rows.length) {
    return content.replaceChildren(el("div", { class: "empty" }, el("div", { class: "empty-icon" }, icon("search")), el("p", { text: "Aucun résultat pour cette recherche." })));
  }
  if (spec.layout === "board") return content.replaceChildren(board(rows));
  const page = rows.slice(0, state.limit);
  const view = spec.layout === "table" ? table(page) : el("div", { class: VISUAL === "cover" ? "grid covers" : "grid" }, page.map(card));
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

// --- Panier et commande (boutique) ---------------------------------------------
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
  $("cart-count").textContent = String(cartLines().reduce((s, l) => s + l.quantity, 0));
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
      el("div", { class: "success-icon" }, icon("check")),
      el("h3", { text: `Commande n° ${order.id} enregistrée` }),
      el("p", { text: `Merci, ${order.client.nom} ! Total : ${money.format(order.total_centimes / 100)} pour ${order.lignes.reduce((s, l) => s + l.quantite, 0)} article(s).` })),
      el("button", { class: "btn primary", type: "button", text: "Continuer mes achats", onclick: () => dialog.close() })));
  }
  const lines = cartLines();
  if (!lines.length) {
    return dialog.replaceChildren(el("div", { class: "dialog" }, head,
      el("div", { class: "empty" }, el("div", { class: "empty-icon" }, icon("cart")), el("p", { text: "Votre panier est vide." }))));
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
    // Le serveur recalcule les prix : seuls les identifiants et quantités sont envoyés.
    const order = await api("/commandes", { body: { client, articles: lines.map((l) => ({ id: l.item.id, quantite: l.quantity })) } });
    cart = {};
    saveCart();
    renderCart(order);
  } catch (e) {
    form.querySelector(".err").textContent = e.message;
    button.disabled = false;
  }
}

// --- Ajout (kanban, liste) et prédiction ML ---------------------------------------
function panelHead(name, title, text) {
  return el("div", { class: "panel-head" }, el("span", { class: "panel-icon" }, icon(name)),
    el("div", {}, el("h2", { text: title }), text ? el("p", { class: "muted", text }) : null));
}

function renderCreate() {
  if (!spec.features.create) return;
  const form = el("form", { class: "card" },
    panelHead("plus", `Ajouter : ${singular}`, "Les champs marqués d'une * sont obligatoires."),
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
    panelHead("sparkles", `Prédire : ${target}`, "Renseignez le profil d'un élève : le modèle entraîné sur le dataset estime sa note et sa probabilité de réussite."),
    el("div", { class: "form-grid" }, fields.map((f) => input(f, "ml", spec.ml.sample[f.name]))),
    el("button", { class: "btn primary", type: "submit" }, icon("sparkles"), "Prédire"),
    el("p", { class: "err", role: "alert" }),
    result);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    form.querySelector(".err").textContent = "";
    try {
      const p = await api(API + "/predict", { body: readForm(form, fields) });
      const pct = Math.round(p.probabilite_reussite * 100);
      const fill = el("i");
      result.replaceChildren(el("div", { class: "verdict" },
        el("div", { class: "big" }, String(p.prediction).replace(".", ","), el("small", { text: "/20" })),
        el("strong", { text: `${cap(target)} prédite : ${String(p.prediction).replace(".", ",")}/20 · ${p.mention}` }),
        el("div", {}, el("div", { class: "bar", role: "img", "aria-label": `Probabilité de réussite : ${pct} %` }, fill),
          el("p", { class: "muted", text: `Probabilité de réussite : ${pct} %` }))));
      result.hidden = false;
      requestAnimationFrame(() => requestAnimationFrame(() => fill.style.setProperty("width", pct + "%")));
    } catch (err) {
      form.querySelector(".err").textContent = err.message;
    }
  });
  $("predict").replaceChildren(form);
  $("predict").hidden = false;
  $("hero-actions").prepend(el("a", { class: "btn primary", href: "#predict" }, icon("sparkles"), `Prédire une ${target}`));
}

/*__GAMES__*/
async function init() {
  if (spec.features.game && typeof renderGame === "function") renderGame();
  if (spec.features.cart) {
    $("cart-btn").hidden = false;
    $("cart-btn").addEventListener("click", () => { renderCart(); $("cart").showModal(); });
  }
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
  renderHeroArt();
  render();
  if (spec.features.cart) saveCart();
}

init();
})();
'''

ADMIN_JS = r'''"use strict";
// Administration du site généré : ajout, liste et suppression, prédiction ML, commandes.
(() => {
''' + _COMMON_JS + r'''
async function refreshList() {
  const rows = await api(API);
  $("count").textContent = String(rows.length);
  $("tbl-head").replaceChildren(el("tr", {}, ["id", ...spec.fields.map((f) => f.label), "Action"].map((c) => el("th", { scope: "col", text: c }))));
  $("tbl-body").replaceChildren(...rows.map((row) => el("tr", {},
    el("td", { class: "num", text: String(row.id) }),
    spec.fields.map((f) => el("td", { class: f.type === "int" ? "num" : null, text: show(f.name, row[f.name]) })),
    el("td", {}, el("button", { class: "btn ghost danger small", type: "button", text: "Supprimer", onclick: async (e) => {
      e.currentTarget.disabled = true;
      try { await api(`${API}/${row.id}`, { method: "DELETE" }); notify("Supprimé"); } catch (err) { notify(err.message, true); }
      refreshList();
    } })))));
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
    refreshList();
  } catch (err) {
    $("crud-err").textContent = err.message;
  }
});

if (spec.ml) {
  $("ml-card").hidden = false;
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
  $("orders-card").hidden = false;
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

refreshList().catch((e) => { $("crud-err").textContent = "Impossible de charger les données : " + e.message; });
})();
'''

# Mini-jeux (insérés dans site.js à la place de /*__GAMES__*/ pour les sites de type « jeu »).
# Quatre jeux originaux, sans dépendance : esquive (canvas 2D), mémoire, quiz et réflexes.
GAMES_JS = r'''// --- Mini-jeux : esquive, mémoire, quiz, réflexes -------------------------------------
const GAME_LIST = spec.game.games;
const GAME_ICON = { esquive: "gamepad", memoire: "star", quiz: "sparkles", reflexes: "target" };
const PSEUDO_KEY = "pseudo:" + spec.resource;
const arcade = { id: spec.game.default, stop: null };
const rand = (n) => Math.floor(Math.random() * n);
const cssVar = (name) => getComputedStyle(document.body).getPropertyValue(name).trim();

function shuffle(list) {
  const copy = list.slice();
  for (let i = copy.length - 1; i > 0; i--) {
    const j = rand(i + 1);
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

function hud() {
  const score = el("b", { text: "0" });
  const info = el("span", { class: "muted" });
  return {
    node: el("div", { class: "hud", "aria-live": "off" }, el("span", {}, "Score : ", score), info),
    set(points, text) { score.textContent = String(points); info.textContent = text; },
  };
}

function renderGame() {
  const tabs = el("div", { class: "tabs", role: "tablist", "aria-label": "Choix du mini-jeu" }, GAME_LIST.map((g) =>
    el("button", { class: "tab", type: "button", role: "tab", id: "tab-" + g.id, "aria-controls": "stage", text: g.label,
      onclick: () => selectGame(g.id) })));
  $("game").replaceChildren(el("div", { class: "card" },
    panelHead("gamepad", "À vous de jouer", "Choisissez un mini-jeu, puis enregistrez votre score dans le classement."),
    tabs, el("div", { class: "stage", id: "stage", role: "tabpanel" })));
  $("game").hidden = false;
  $("hero-actions").prepend(el("a", { class: "btn primary", href: "#game" }, icon("play"), "Jouer"));
  selectGame(arcade.id);
}

function selectGame(id) {
  if (arcade.stop) arcade.stop();
  arcade.stop = null;
  arcade.id = id;
  GAME_LIST.forEach((g) => $("tab-" + g.id).setAttribute("aria-selected", String(g.id === id)));
  const game = GAME_LIST.find((g) => g.id === id);
  $("stage").replaceChildren(el("div", { class: "stage-msg" },
    el("div", { class: "art-icon small" }, icon(GAME_ICON[id])),
    el("h3", { text: game.label }),
    el("p", { class: "muted", text: game.hint }),
    el("button", { class: "btn primary", type: "button", onclick: play }, icon("play"), "Commencer")));
}

function play() {
  if (arcade.stop) arcade.stop();
  $("stage").replaceChildren();
  arcade.stop = ENGINES[arcade.id]($("stage"), endGame);
}

// Fin de partie : le score est envoyé à l'API comme n'importe quel enregistrement (le serveur le valide).
function endGame(rawPoints, detail) {
  arcade.stop = null;
  const game = GAME_LIST.find((g) => g.id === arcade.id);
  const points = Math.max(0, Math.min(100000, Math.round(rawPoints)));
  const pseudo = el("input", { id: "pseudo", name: "joueur", type: "text", maxlength: "20", required: true, autocomplete: "nickname", placeholder: "Votre pseudo" });
  try { pseudo.value = localStorage.getItem(PSEUDO_KEY) || ""; } catch (e) { pseudo.value = ""; }
  const error = el("p", { class: "err", role: "alert" });
  const save = el("button", { class: "btn primary", type: "submit" }, icon("trophy"), "Enregistrer mon score");
  const form = el("form", { class: "inline-form" },
    el("label", { class: "field", for: "pseudo" }, el("span", { text: "Pseudo" }), pseudo), save,
    el("button", { class: "btn", type: "button", text: "Rejouer", onclick: play }));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    error.textContent = "";
    save.disabled = true;
    try {
      const created = await api(API, { body: { joueur: pseudo.value.trim(), jeu: game.label, points } });
      try { localStorage.setItem(PSEUDO_KEY, created.joueur); } catch (e2) { /* stockage indisponible */ }
      state.items.push(created);
      render();
      renderHeroArt();
      save.replaceChildren(icon("check"), "Score enregistré");
      notify(`Score enregistré : ${points} points`);
    } catch (err) {
      error.textContent = err.message;
      save.disabled = false;
    }
  });
  $("stage").replaceChildren(el("div", { class: "stage-msg", "aria-live": "polite" },
    el("p", { class: "muted", text: game.label + " · partie terminée" }),
    el("div", { class: "final" }, String(points), el("small", { text: " points" })),
    detail ? el("p", { class: "muted", text: detail }) : null, form, error));
}

// Esquive : un palet en bas de l'écran, des blocs (carrés) à éviter et des étoiles (ronds) à attraper.
function playDodge(stage, done) {
  const W = 640, H = 360, FLOOR = H - 26;
  const canvas = el("canvas", { class: "canvas", width: String(W), height: String(H), tabindex: "0", role: "img",
    "aria-label": "Jeu d'esquive : flèches gauche et droite pour déplacer le palet" });
  const ctx = canvas.getContext("2d");
  const board = hud();
  const colors = { player: cssVar("--acc"), block: cssVar("--ko"), star: cssVar("--acc2") };
  const player = { x: W / 2, w: 48, h: 14 };
  const keys = {};
  let things = [], score = 0, lives = 3, spawn = 0.4, last = performance.now(), frame = 0, running = true;

  const onKey = (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    keys[e.key] = e.type === "keydown";
    e.preventDefault();
  };
  const onPointer = (e) => {
    const box = canvas.getBoundingClientRect();
    player.x = ((e.clientX - box.left) / box.width) * W;
  };
  function stop() {
    running = false;
    cancelAnimationFrame(frame);
    window.removeEventListener("keydown", onKey);
    window.removeEventListener("keyup", onKey);
  }
  function draw() {
    ctx.clearRect(0, 0, W, H);
    for (const t of things) {
      ctx.fillStyle = t.star ? colors.star : colors.block;
      if (t.star) {
        ctx.beginPath();
        ctx.arc(t.x, t.y, t.size / 2, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillRect(t.x - t.size / 2, t.y - t.size / 2, t.size, t.size);
      }
    }
    ctx.fillStyle = colors.player;
    ctx.fillRect(player.x - player.w / 2, FLOOR - player.h / 2, player.w, player.h);
  }
  function tick(now) {
    if (!running) return;
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    const level = Math.min(2.6, 1 + score / 400);
    if (keys.ArrowLeft) player.x -= 400 * dt;
    if (keys.ArrowRight) player.x += 400 * dt;
    player.x = Math.max(player.w / 2, Math.min(W - player.w / 2, player.x));
    spawn -= dt;
    if (spawn <= 0) {
      spawn = 0.7 / level;
      const star = Math.random() < 0.22;
      things.push({ x: 20 + rand(W - 40), y: -20, size: star ? 14 : 18 + rand(18), speed: (130 + rand(90)) * level, star });
    }
    things = things.filter((t) => {
      t.y += t.speed * dt;
      const touch = Math.abs(t.x - player.x) < (t.size + player.w) / 2 && Math.abs(t.y - FLOOR) < (t.size + player.h) / 2;
      if (touch) {
        if (t.star) score += 50; else lives -= 1;
        return false;
      }
      if (t.y > H + 30) {
        if (!t.star) score += 5;
        return false;
      }
      return true;
    });
    draw();
    board.set(score, "Vies : " + (lives > 0 ? "♥".repeat(lives) : "0"));
    if (lives <= 0) {
      stop();
      done(score, "Plus de vies : bien joué !");
      return;
    }
    frame = requestAnimationFrame(tick);
  }
  window.addEventListener("keydown", onKey);
  window.addEventListener("keyup", onKey);
  canvas.addEventListener("pointermove", onPointer);
  canvas.addEventListener("pointerdown", onPointer);
  stage.append(board.node, canvas, el("p", { class: "muted small", text: "← → ou la souris pour se déplacer · carrés à éviter, ronds à attraper" }));
  canvas.focus({ preventScroll: true });
  frame = requestAnimationFrame(tick);
  return stop;
}

// Mémoire : huit paires à retrouver ; le score baisse avec le nombre d'essais et le temps.
function playMemory(stage, done) {
  const SYMBOLS = ["★", "♥", "♣", "♦", "☀", "♫", "☂", "✿"];
  const deck = shuffle(SYMBOLS.concat(SYMBOLS));
  const started = Date.now();
  const board = hud();
  let open = [], found = 0, tries = 0, locked = false, timer = 0;
  const cards = deck.map((symbol, i) => el("button", { class: "mcard", type: "button", onclick: () => flip(i) }, el("span", { text: symbol })));

  function reveal(i, visible) {
    cards[i].classList.toggle("open", visible);
    cards[i].setAttribute("aria-label", visible ? `Carte ${i + 1} : ${deck[i]}` : `Carte ${i + 1}, face cachée`);
  }
  function flip(i) {
    if (locked || open.includes(i) || cards[i].disabled) return;
    reveal(i, true);
    open.push(i);
    if (open.length < 2) return;
    tries += 1;
    const [a, b] = open;
    open = [];
    if (deck[a] === deck[b]) {
      found += 1;
      for (const k of [a, b]) { cards[k].disabled = true; cards[k].classList.add("done"); }
    } else {
      locked = true;
      timer = setTimeout(() => { reveal(a, false); reveal(b, false); locked = false; }, 750);
    }
    board.set(found * 100, `${tries} essai${tries > 1 ? "s" : ""}`);
    if (found === SYMBOLS.length) {
      const seconds = Math.round((Date.now() - started) / 1000);
      done(Math.max(100, 1000 - 40 * (tries - SYMBOLS.length) - 4 * seconds), `${tries} essais en ${seconds} s`);
    }
  }
  cards.forEach((_, i) => reveal(i, false));
  board.set(0, "0 essai");
  stage.append(board.node, el("div", { class: "mgrid" }, cards));
  return () => clearTimeout(timer);
}

// Quiz : six questions tirées au hasard ; 100 points par bonne réponse, plus un bonus de rapidité.
function playQuiz(stage, done) {
  const questions = shuffle(spec.game.quiz).slice(0, 6);
  const board = hud();
  const box = el("div", { class: "quiz", "aria-live": "polite" });
  let index = 0, score = 0, right = 0, asked = 0, timer = 0;

  function ask() {
    const question = questions[index];
    const order = shuffle(question.choices.map((text, i) => ({ text, ok: i === question.answer })));
    const buttons = order.map((choice) => el("button", { class: "choice", type: "button", text: choice.text }));
    buttons.forEach((button, i) => button.addEventListener("click", () => answer(order, buttons, i)));
    asked = Date.now();
    board.set(score, `Question ${index + 1} / ${questions.length}`);
    box.replaceChildren(el("h3", { text: question.q }), el("div", { class: "choices" }, buttons));
  }
  function answer(order, buttons, picked) {
    buttons.forEach((button, i) => { button.disabled = true; if (order[i].ok) button.classList.add("good"); });
    if (order[picked].ok) {
      right += 1;
      score += 100 + Math.max(0, 50 - Math.floor((Date.now() - asked) / 200));
    } else {
      buttons[picked].classList.add("bad");
    }
    board.set(score, `Question ${index + 1} / ${questions.length}`);
    timer = setTimeout(() => {
      index += 1;
      if (index < questions.length) ask();
      else done(score, `${right} bonne${right > 1 ? "s" : ""} réponse${right > 1 ? "s" : ""} sur ${questions.length}`);
    }, 1100);
  }
  stage.append(board.node, box);
  ask();
  return () => clearTimeout(timer);
}

// Réflexes : une case s'allume et se déplace de plus en plus vite pendant 20 secondes.
function playReflex(stage, done) {
  const board = hud();
  const cells = Array.from({ length: 16 }, (_, i) => el("button", { class: "cell", type: "button", "aria-label": `Case ${i + 1}`, onclick: () => hit(i) }));
  let score = 0, hits = 0, left = 20, lit = -1, delay = 900, mover = 0;

  function move() {
    let next = rand(16);
    if (next === lit) next = (next + 1) % 16;
    if (lit >= 0) { cells[lit].classList.remove("lit"); cells[lit].setAttribute("aria-label", `Case ${lit + 1}`); }
    lit = next;
    cells[lit].classList.add("lit");
    cells[lit].setAttribute("aria-label", `Case ${lit + 1} : cible`);
    clearTimeout(mover);
    mover = setTimeout(move, delay);
  }
  function hit(i) {
    if (i === lit) {
      score += 10;
      hits += 1;
      delay = Math.max(380, delay - 25);
      move();
    } else {
      score = Math.max(0, score - 5);
      cells[i].classList.add("miss");
      setTimeout(() => cells[i].classList.remove("miss"), 200);
    }
    board.set(score, left + " s");
  }
  function stop() {
    clearInterval(clock);
    clearTimeout(mover);
  }
  const clock = setInterval(() => {
    left -= 1;
    board.set(score, left + " s");
    if (left <= 0) {
      stop();
      done(score, `${hits} cible${hits > 1 ? "s" : ""} touchée${hits > 1 ? "s" : ""} en 20 s`);
    }
  }, 1000);
  board.set(0, "20 s");
  stage.append(board.node, el("div", { class: "cells" }, cells));
  move();
  return stop;
}

const ENGINES = { esquive: playDodge, memoire: playMemory, quiz: playQuiz, reflexes: playReflex };

'''
