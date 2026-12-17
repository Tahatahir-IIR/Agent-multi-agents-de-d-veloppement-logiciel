"""Feuille de style de base et gabarit HTML socle du Design Engine.

Zéro CSSOM requis : les teintes d'avatars/vignettes sont mappées sur data-tone="0".."11"
et les barres de probabilité ML utilisent l'élément natif <progress class="prob-bar">.
"""

DEFAULT_INDEX_HTML = '''<!doctype html>
<html lang="fr" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="description" content="__TAGLINE__">
<link rel="stylesheet" href="/style.css">
<script id="spec" type="application/json">__SPEC__</script>
<script src="/site.js" defer></script>
</head>
<body class="site design-__DESIGN__ kind-__KIND__">
<a class="skip" href="#content">Aller au contenu</a>
<header class="topbar">
  <div class="wrap topbar-in">
    <a class="brand" href="/"><span class="brand-mark" data-icon="kind" aria-hidden="true"></span><span>__TITLE__</span></a>
    <nav aria-label="Navigation principale">
      <div class="nav-links" id="nav-links"></div>
      <a href="/admin">Administration</a>
      <button class="btn small theme-toggle" id="theme-btn" type="button" aria-label="Changer le thème"><span data-icon="moon" aria-hidden="true"></span><span>Sombre</span></button>
      <button class="btn primary cart-btn" id="cart-btn" type="button" hidden><span data-icon="cart" aria-hidden="true"></span>Panier <span class="count" id="cart-count">0</span></button>
    </nav>
  </div>
</header>
<section class="page-head">
  <div class="wrap page-head-in">
    <div class="page-head-main">
      <p class="eyebrow" id="eyebrow"></p>
      <h1>__TITLE__</h1>
      <p class="lead">__TAGLINE__</p>
    </div>
    <div class="hero-actions" id="hero-actions"></div>
  </div>
  <div class="wrap">
    <div class="stats" id="stats"></div>
  </div>
</section>
<main class="wrap main" id="main">
  <div class="section-head" id="liste"><h2 id="section-title"></h2><span class="muted" id="result-count"></span></div>
  <section class="toolbar" id="toolbar" aria-label="Recherche et filtres"></section>
  <section id="content" aria-live="polite"><p class="muted loading">Chargement…</p></section>
  <section class="panel" id="create" hidden></section>
  <section class="panel" id="predict" hidden></section>
</main>
<footer class="foot">
  <div class="wrap foot-in">
    <span class="brand small"><span class="brand-mark" data-icon="kind" aria-hidden="true"></span>__TITLE__</span>
    <span class="muted">Design : __DESIGN_NAME__ · <a href="/__RESOURCE__">API JSON</a> · <a href="/admin">Administration</a></span>
  </div>
</footer>
<dialog id="detail" aria-labelledby="detail-title"></dialog>
<dialog id="cart" aria-labelledby="cart-title"></dialog>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
</body>
</html>
'''

BASE_CSS = r'''/* Socle CSS commun du Design Engine — 100 % CSP strict, zéro CSSOM, thèmes clair & sombre. */
:root{
  --bg:#fafafa;--bg2:#f5f5f5;--card:#ffffff;--ink:#111111;--ink2:#525252;--mute:#737373;--line:#e5e5e5;--line-strong:#d4d4d4;
  --ok:#15803d;--ok-soft:#f0fdf4;--ko:#b91c1c;--ko-soft:#fef2f2;--warn:#b45309;--warn-soft:#fffbeb;
  --acc:#15803d;--acc-hover:#166534;--acc-soft:#f0fdf4;--acc-ink:#ffffff;
  --radius:8px;--radius-sm:6px;
  --shadow-sm:0 1px 2px rgba(0,0,0,.04);--shadow:0 8px 24px -10px rgba(0,0,0,.14);
  --font:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --serif:Georgia,"Times New Roman",serif;
  --mono:ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,monospace;
}
html[data-theme="dark"]{
  --bg:#0a0a0a;--bg2:#171717;--card:#111111;--ink:#f5f5f5;--ink2:#a3a3a3;--mute:#737373;--line:#262626;--line-strong:#404040;
  --ok:#22c55e;--ok-soft:#052e16;--ko:#f87171;--ko-soft:#2b0c0c;--warn:#f59e0b;--warn-soft:#271a03;
  --acc:#22c55e;--acc-hover:#16a34a;--acc-soft:#052e16;--acc-ink:#052e16;
  --shadow-sm:0 1px 2px rgba(0,0,0,.35);--shadow:0 12px 28px -10px rgba(0,0,0,.6);
}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{scroll-behavior:smooth;scroll-padding-top:76px}
body{margin:0;background:var(--bg);color:var(--ink);font:14.5px/1.6 var(--font);-webkit-font-smoothing:antialiased}
a{color:var(--ink);text-underline-offset:3px}
a:hover{color:var(--acc)}
code{font-family:var(--mono);font-size:.86em;background:var(--bg2);border:1px solid var(--line);padding:1px 5px;border-radius:4px}
h1,h2,h3{letter-spacing:-.02em;color:var(--ink)}
h2{font-size:18px;margin:0 0 6px}
svg.i{width:15px;height:15px;flex:none;stroke:currentColor;fill:none;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
.skip{position:absolute;left:-999px;top:8px;background:var(--card);border:1px solid var(--line);padding:8px 12px;border-radius:var(--radius-sm);z-index:30}
.skip:focus{left:8px}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.muted{color:var(--mute)}
.err{color:var(--ko);font-size:13px;font-weight:500;margin:10px 0 0}
.err:empty{display:none}

/* Barre du haut */
.topbar{position:sticky;top:0;z-index:15;background:var(--card);border-bottom:1px solid var(--line)}
.topbar-in{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:58px}
.brand{display:inline-flex;align-items:center;gap:9px;font-weight:650;font-size:15px;color:var(--ink);text-decoration:none}
.brand-mark{width:28px;height:28px;border-radius:var(--radius-sm);display:grid;place-items:center;background:var(--ink);color:var(--card)}
.brand.small{font-size:13.5px}
.brand.small .brand-mark{width:24px;height:24px}
.topbar nav{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.nav-links{display:inline-flex;align-items:center;gap:4px}
.topbar nav a{color:var(--ink2);text-decoration:none;padding:6px 10px;border-radius:var(--radius-sm);font-size:13.5px;font-weight:500}
.topbar nav a:hover,.topbar nav a[aria-current]{color:var(--ink);background:var(--bg2)}
.cart-btn .count{background:var(--acc-ink);color:var(--acc);border-radius:4px;padding:0 6px;font-size:11.5px;font-weight:700;min-width:19px;text-align:center;line-height:18px}

/* En-tête applicatif */
.page-head{background:var(--card);border-bottom:1px solid var(--line);padding:28px 0 22px}
.page-head-in{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:18px}
.page-head-main{max-width:640px}
.eyebrow{display:inline-flex;align-items:center;gap:6px;margin:0 0 8px;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;color:var(--mute)}
.eyebrow:empty{display:none}
.page-head h1{margin:0 0 6px;font-size:clamp(24px,3.2vw,32px);font-weight:700;line-height:1.2}
.lead{margin:0;color:var(--ink2);font-size:15px}
.hero-actions{display:flex;flex-wrap:wrap;gap:8px}
.hero-actions:empty{display:none}
.stats{display:flex;flex-wrap:wrap;gap:24px;margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}
.stats:empty{display:none}
.stat{display:flex;flex-direction:column}
.stat b{font-size:20px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.2}
.stat span{font-size:12.5px;color:var(--mute)}

/* Boutons et champs */
.btn{font:550 13.5px/1 var(--font);padding:9px 14px;border-radius:var(--radius-sm);border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;justify-content:center;gap:7px;white-space:nowrap;transition:border-color .15s,background .15s,color .15s}
.btn:hover:not(:disabled){border-color:var(--line-strong);background:var(--bg2);color:var(--ink)}
.btn.primary{background:var(--acc);border-color:var(--acc);color:#ffffff}
.btn.primary:hover:not(:disabled){background:var(--acc-hover);border-color:var(--acc-hover);color:#ffffff}
.btn.small{padding:6px 11px;font-size:12.5px}
.btn.ghost{border-color:transparent;background:transparent;padding:6px 9px}
.btn.ghost:hover:not(:disabled){background:var(--bg2)}
.btn.icon{width:34px;height:34px;padding:0}
.btn.danger{color:var(--ko)}
.btn.danger:hover:not(:disabled){background:var(--ko-soft);border-color:var(--ko)}
.btn:disabled{opacity:.5;cursor:progress}
.link{background:none;border:0;padding:0;font:inherit;color:inherit;text-align:left;cursor:pointer}
.link:hover{color:var(--acc);text-decoration:underline}

input,select,textarea{font:inherit;font-size:14px;color:var(--ink);background:var(--card);border:1px solid var(--line-strong);border-radius:var(--radius-sm);padding:8px 11px;min-width:0}
input,select{height:38px}
input:focus,select:focus,textarea:focus{outline:none;border-color:var(--ink)}
textarea{resize:vertical;min-height:80px}

/* Contenu et barre d'outils */
.main{padding:28px 0 40px}
.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:0 0 14px}
.section-head h2{font-size:19px;font-weight:650;margin:0}
.section-head .muted{font-size:13px}
.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:18px}
.toolbar:empty{display:none}
.search{position:relative;flex:1 1 260px;display:flex}
.search svg.i{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--mute);pointer-events:none}
.search input{width:100%;padding-left:34px}

/* Cartes et grilles */
.card{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:18px 20px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px}
.kind-catalogue .grid{grid-template-columns:repeat(auto-fill,minmax(195px,1fr))}
.item{display:flex;flex-direction:column;gap:8px;transition:border-color .15s}
.item:hover{border-color:var(--line-strong)}
.item.visual{padding:0;overflow:hidden}
.item-body{display:flex;flex-direction:column;gap:6px;padding:14px 16px 16px;flex:1}
.item h3{margin:0;font-size:15.5px;font-weight:650;line-height:1.3}
.item .sub{margin:0;color:var(--ink2);font-size:13.5px}
.person{display:flex;align-items:center;gap:12px}
.person>div{min-width:0}
.badge{align-self:flex-start;display:inline-flex;align-items:center;gap:5px;font-size:11.5px;font-weight:600;padding:2px 8px;border-radius:4px;background:var(--bg2);border:1px solid var(--line);color:var(--ink2)}
.badge.prio-hi{background:var(--ko-soft);border-color:var(--ko);color:var(--ko)}
.badge.prio-mid{background:var(--warn-soft);border-color:var(--warn);color:var(--warn)}
.badge.prio-lo{background:var(--bg2);color:var(--mute)}
.meta{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;margin:4px 0 0;font-size:13px}
.meta dt{color:var(--mute)}
.meta dd{margin:0;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.card-foot{margin-top:auto;padding-top:10px;border-top:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;gap:10px}
.price{font-size:16.5px;font-weight:700;font-variant-numeric:tabular-nums}
.more{display:flex;margin:22px auto 0}

/* Visuels sobres pilotés par data-tone="0".."11" (zéro CSSOM) */
.thumb{position:relative;overflow:hidden;aspect-ratio:4/3;display:grid;place-items:center;background:var(--bg2);color:var(--ink2);border-bottom:1px solid var(--line)}
.ini{font-size:32px;font-weight:700;letter-spacing:-.02em}
.clickable{cursor:pointer}
.thumb>svg.i{position:absolute;right:12px;bottom:10px;width:18px;height:18px;opacity:.45}
.cover{aspect-ratio:3/4;place-items:start;padding:18px 16px 16px 22px;color:#ffffff;background:#262626}
.cover-title{font-family:var(--serif);font-size:18px;font-weight:700;line-height:1.25;overflow-wrap:anywhere}
.cover-author{position:absolute;left:22px;right:14px;bottom:14px;font-size:11px;letter-spacing:.1em;text-transform:uppercase;opacity:.82}
.cover-ini{font-family:var(--serif);font-size:20px;font-weight:700;margin:auto}
.avatar{flex:none;width:44px;height:44px;border-radius:var(--radius-sm);display:grid;place-items:center;font-weight:650;font-size:15px;background:var(--bg2);color:var(--ink);border:1px solid var(--line)}
.avatar.sm{width:30px;height:30px;font-size:11.5px}
.avatar.lg{width:56px;height:56px;font-size:19px}
.avatar .ini{font-size:inherit}

/* 12 teintes prédéfinies sobres (mode clair & sombre) */
[data-tone="0"]{background:#f1f5f9;color:#334155}
[data-tone="1"]{background:#f0fdf4;color:#166534}
[data-tone="2"]{background:#fefce8;color:#854d0e}
[data-tone="3"]{background:#fff7ed;color:#9a3412}
[data-tone="4"]{background:#f5f3ff;color:#5b21b6}
[data-tone="5"]{background:#ecfeff;color:#155e75}
[data-tone="6"]{background:#fdf2f8;color:#9d174d}
[data-tone="7"]{background:#f4f4f5;color:#27272a}
[data-tone="8"]{background:#eff6ff;color:#1e40af}
[data-tone="9"]{background:#ecfdf5;color:#065f46}
[data-tone="10"]{background:#faf5ff;color:#6b21a8}
[data-tone="11"]{background:#fef2f2;color:#991b1b}
html[data-theme="dark"] [data-tone]{background:#1f1f1f;color:#e5e5e5}
.cover[data-tone="0"]{background:#1e293b;color:#f8fafc}
.cover[data-tone="1"]{background:#14532d;color:#f0fdf4}
.cover[data-tone="2"]{background:#422006;color:#fefce8}
.cover[data-tone="3"]{background:#431407;color:#fff7ed}
.cover[data-tone="4"]{background:#2e1065;color:#f5f3ff}
.cover[data-tone="5"]{background:#164e63;color:#ecfeff}
.cover[data-tone="6"]{background:#500724;color:#fdf2f8}
.cover[data-tone="7"]{background:#27272a;color:#fafafa}
.cover[data-tone="8"]{background:#1e3a8a;color:#eff6ff}
.cover[data-tone="9"]{background:#064e3b;color:#ecfdf5}
.cover[data-tone="10"]{background:#3b0764;color:#faf5ff}
.cover[data-tone="11"]{background:#450a0a;color:#fef2f2}

/* Kanban */
.board{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:16px;align-items:start}
.column{background:var(--bg2);border:1px solid var(--line);border-radius:var(--radius);padding:12px;display:flex;flex-direction:column;gap:10px}
.column h2{margin:2px 4px 4px;font-size:13.5px;font-weight:650;display:flex;align-items:center;gap:8px}
.column h2 .pill{margin-left:auto}
.dot{width:8px;height:8px;border-radius:50%;background:var(--mute)}
.col-mid .dot{background:var(--warn)}
.col-last .dot{background:var(--ok)}
.column .item{padding:14px}
.column .empty-col{margin:4px;padding:16px;text-align:center;border:1px dashed var(--line-strong);border-radius:var(--radius-sm);color:var(--mute);font-size:13px}
.pill{font-family:var(--mono);font-size:11.5px;background:var(--card);border:1px solid var(--line);border-radius:4px;padding:1px 7px;color:var(--ink2);font-weight:600}
.move{display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--mute);margin-top:6px}
.move select{flex:1;height:32px;padding:4px 8px;font-size:13px}

/* Tableaux */
.table-wrap{overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:var(--radius)}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{padding:10px 14px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{font-size:11.5px;text-transform:uppercase;letter-spacing:.05em;color:var(--mute);font-weight:600;background:var(--bg2);position:sticky;top:0;z-index:1}
tbody tr:hover{background:var(--bg2)}
tbody tr:last-child td{border-bottom:0}
.who{display:flex;align-items:center;gap:10px;font-weight:550}
.num{text-align:right;font-variant-numeric:tabular-nums}
.grade{display:inline-block;min-width:38px;text-align:center;padding:2px 8px;border-radius:4px;font-family:var(--mono);font-weight:650;font-size:12.5px}
.grade.pass{color:var(--ok);background:var(--ok-soft)}
.grade.fail{color:var(--ko);background:var(--ko-soft)}

/* Formulaires, panneaux, prédiction ML (<progress>) */
.empty{text-align:center;padding:44px 20px;color:var(--mute)}
.empty p{margin:0 0 12px}
.loading{padding:36px 0;text-align:center}
.panel{margin:32px 0 0}
.panel-head{margin-bottom:4px}
.panel-head h2{margin:0;font-size:18px}
.panel-head p{margin:3px 0 0;font-size:13.5px}
.form-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(185px,1fr));gap:12px;margin:16px 0}
.field{display:flex;flex-direction:column;gap:5px;font-size:12.5px;font-weight:600;color:var(--ink2)}
.field.wide{grid-column:1/-1}
.inline-form{display:flex;flex-wrap:wrap;align-items:flex-end;gap:10px;margin:12px 0}
.result{margin-top:16px;padding:16px 18px;border-radius:var(--radius);background:var(--bg2);border:1px solid var(--line)}
.verdict{display:grid;grid-template-columns:auto minmax(0,1fr);gap:6px 20px;align-items:center}
.verdict .big{grid-row:span 2;font-size:38px;font-weight:700;letter-spacing:-.03em;color:var(--acc);line-height:1;font-variant-numeric:tabular-nums}
.verdict .big small{font-size:16px;color:var(--mute);font-weight:550}
.verdict strong{font-size:15px}
.prob-bar{appearance:none;-webkit-appearance:none;width:100%;height:8px;border:0;border-radius:4px;overflow:hidden;background:var(--line);display:block;margin:4px 0}
.prob-bar::-webkit-progress-bar{background:var(--line);border-radius:4px}
.prob-bar::-webkit-progress-value{background:var(--acc);border-radius:4px}
.prob-bar::-moz-progress-bar{background:var(--acc);border-radius:4px}

/* Modales <dialog> */
dialog{border:1px solid var(--line);border-radius:10px;padding:0;overflow:auto;background:var(--card);color:var(--ink);width:min(560px,calc(100vw - 32px));max-height:calc(100vh - 48px);box-shadow:var(--shadow)}
dialog::backdrop{background:rgba(0,0,0,.45)}
.dialog{padding:20px 22px 22px;display:flex;flex-direction:column;gap:14px}
.dialog-visual{margin:-20px -22px 0;max-height:200px}
.dialog-visual.thumb{aspect-ratio:auto;height:180px}
.dialog-visual.cover{aspect-ratio:auto;height:200px}
.dialog-head{display:flex;justify-content:space-between;align-items:center;gap:12px}
.dialog-head h2{margin:0;font-size:19px}
.details{display:grid;grid-template-columns:auto 1fr;gap:8px 18px;margin:0;padding:14px 16px;background:var(--bg2);border-radius:var(--radius-sm);font-size:13.5px}
.details dt{color:var(--mute)}
.details dd{margin:0;overflow-wrap:anywhere;font-weight:500}
.dialog-foot{display:flex;justify-content:space-between;align-items:center;gap:12px;border-top:1px solid var(--line);padding-top:14px}
.lines{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:12px}
.line{display:grid;grid-template-columns:44px minmax(0,1fr) auto auto;gap:12px;align-items:center}
.line .thumb{width:44px;height:44px;aspect-ratio:auto;border-radius:var(--radius-sm);border:1px solid var(--line)}
.line .thumb>svg.i{display:none}
.line .ini{font-size:14px}
.line small{display:block;color:var(--mute)}
.stepper{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:var(--radius-sm);background:var(--bg2)}
.stepper button{border:0;background:none;color:var(--ink);width:30px;height:30px;cursor:pointer;font-size:15px}
.stepper button:hover{color:var(--acc)}
.stepper span{min-width:22px;text-align:center;font-variant-numeric:tabular-nums;font-weight:600;font-size:13px}
.total{display:flex;justify-content:space-between;font-weight:700;font-size:16px;border-top:1px solid var(--line);padding-top:12px}
.checkout{display:grid;gap:10px}
.checkout h3{margin:4px 0 0;font-size:15px}
.success{text-align:center;padding:8px 0}
.success h3{margin:0 0 6px;font-size:18px;color:var(--acc)}
.success p{margin:0;color:var(--ink2)}

/* Toast & pied de page */
.toast{position:fixed;bottom:20px;left:50%;transform:translate(-50%,10px);display:flex;align-items:center;gap:8px;background:var(--ink);color:var(--card);padding:10px 16px;border-radius:var(--radius-sm);font-size:13.5px;font-weight:550;opacity:0;transition:opacity .18s,transform .18s;pointer-events:none;z-index:40}
.toast.show{opacity:1;transform:translate(-50%,0)}
.toast.error{background:var(--ko);color:#ffffff}
.foot{border-top:1px solid var(--line);margin-top:48px;background:var(--card)}
.foot-in{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;padding:20px 0;font-size:13px}

@media (max-width:760px){
  .wrap{padding:0 16px}
  .topbar-in{flex-wrap:wrap;padding:8px 0}
  .page-head-in{align-items:flex-start}
  .line{grid-template-columns:36px minmax(0,1fr) auto}
  .line>strong{grid-column:2/-1;text-align:right}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}html{scroll-behavior:auto}}
'''
