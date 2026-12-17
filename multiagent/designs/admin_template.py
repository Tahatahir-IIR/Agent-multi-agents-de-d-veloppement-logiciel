"""Gabarit d'administration : sidebar entièrement blanche, rubrique active noire (texte/icône blancs)."""

ADMIN_HTML = '''<!doctype html>
<html lang="fr" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Administration · __TITLE__</title>
<link rel="stylesheet" href="/style.css">
<script id="spec" type="application/json">__SPEC__</script>
<script src="/admin.js" defer></script>
</head>
<body class="admin kind-__KIND__">
<div class="admin-shell">
  <aside class="admin-sidebar" aria-label="Navigation administration">
    <div class="side-head">
      <span class="side-kicker">Administration</span>
      <strong class="side-title">__TITLE__</strong>
    </div>
    <nav class="side-nav">
      <button type="button" class="side-item active" data-section="records" aria-current="page">
        <span data-icon="list" aria-hidden="true"></span><span>Enregistrements</span>
      </button>
      <button type="button" class="side-item" data-section="create">
        <span data-icon="plus" aria-hidden="true"></span><span>Ajouter</span>
      </button>
      <button type="button" class="side-item" id="nav-ml" data-section="ml" hidden>
        <span data-icon="sparkles" aria-hidden="true"></span><span>Prédiction ML</span>
      </button>
      <button type="button" class="side-item" id="nav-orders" data-section="orders" hidden>
        <span data-icon="cart" aria-hidden="true"></span><span>Commandes</span>
      </button>
    </nav>
    <div class="side-foot">
      <a class="side-link" href="/"><span data-icon="left" aria-hidden="true"></span><span>Voir le site</span></a>
      <a class="side-link" href="/__RESOURCE__"><span data-icon="code" aria-hidden="true"></span><span>API JSON</span></a>
      <button class="side-link" id="theme-btn" type="button" aria-label="Changer le thème"><span data-icon="moon" aria-hidden="true"></span><span>Sombre</span></button>
    </div>
  </aside>

  <main class="admin-main">
    <section class="admin-section" id="sec-records">
      <div class="admin-head">
        <div>
          <h1>Enregistrements <span class="pill" id="count">0</span></h1>
          <p class="muted">Ressource <code>/__RESOURCE__</code></p>
        </div>
        <button class="btn primary" id="quick-add" type="button"><span data-icon="plus" aria-hidden="true"></span>Ajouter</button>
      </div>
      <div class="toolbar">
        <label class="search"><span data-icon="search" aria-hidden="true"></span><input type="search" id="admin-search" placeholder="Filtrer les enregistrements…" aria-label="Filtrer"></label>
      </div>
      <div class="table-wrap admin-table"><table><thead id="tbl-head"></thead><tbody id="tbl-body"></tbody></table></div>
    </section>

    <section class="admin-section" id="sec-create" hidden>
      <div class="admin-head">
        <div>
          <h1>Ajouter un enregistrement</h1>
          <p class="muted">Ressource <code>/__RESOURCE__</code> · Les champs marqués d'une * sont obligatoires.</p>
        </div>
      </div>
      <div class="card">
        <form id="crud-form"><div class="form-grid" id="crud-fields"></div><button class="btn primary" type="submit">Ajouter</button></form>
        <p class="err" id="crud-err" role="alert"></p>
      </div>
    </section>

    <section class="admin-section" id="sec-ml" hidden>
      <div class="admin-head">
        <div>
          <h1>Prédiction ML</h1>
          <p class="muted" id="ml-metrics">Chargement des métriques…</p>
        </div>
      </div>
      <div class="card">
        <form id="ml-form"><div class="form-grid" id="ml-fields"></div><button class="btn primary" type="submit">Prédire</button></form>
        <p class="err" id="ml-err" role="alert"></p>
        <div class="result" id="ml-res" hidden></div>
      </div>
    </section>

    <section class="admin-section" id="sec-orders" hidden>
      <div class="admin-head">
        <div>
          <h1>Commandes</h1>
          <p class="muted">Accès protégé par jeton administrateur.</p>
        </div>
      </div>
      <div class="card">
        <form class="inline-form" id="token-form">
          <label class="field"><span>Jeton administrateur</span><input type="password" id="token" autocomplete="off" required></label>
          <button class="btn primary" type="submit">Afficher les commandes</button>
        </form>
        <p class="err" id="orders-err" role="alert"></p>
        <div id="orders"></div>
      </div>
    </section>
  </main>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
</body>
</html>
'''

ADMIN_CSS = r'''/* Administration : sidebar entièrement blanche, rubrique sélectionnée noire + texte/icône blancs. */
.admin-shell{display:grid;grid-template-columns:240px minmax(0,1fr);min-height:100vh}
.admin-sidebar{background:#ffffff;border-right:1px solid #e5e5e5;padding:20px 14px;display:flex;flex-direction:column;gap:20px;position:sticky;top:0;height:100vh}
.side-head{padding:4px 10px 14px;border-bottom:1px solid #e5e5e5}
.side-kicker{display:block;font-size:11px;font-weight:650;letter-spacing:.06em;text-transform:uppercase;color:#737373}
.side-title{display:block;font-size:15px;font-weight:650;color:#111111;margin-top:3px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.side-nav{display:flex;flex-direction:column;gap:4px}
.side-item{display:flex;align-items:center;gap:10px;width:100%;padding:9px 12px;border:0;border-radius:6px;background:#ffffff;color:#171717;font:550 13.5px var(--font);text-align:left;cursor:pointer;transition:background .12s,color .12s}
.side-item svg.i{color:#525252}
.side-item:hover{background:#f5f5f5;color:#111111}
.side-item.active,.side-item.active:hover{background:#111111;color:#ffffff}
.side-item.active svg.i{color:#ffffff}
.side-foot{margin-top:auto;padding-top:14px;border-top:1px solid #e5e5e5;display:flex;flex-direction:column;gap:2px}
.side-link{display:flex;align-items:center;gap:10px;padding:8px 12px;border:0;border-radius:6px;background:#ffffff;color:#525252;text-decoration:none;font:500 13px var(--font);cursor:pointer;text-align:left}
.side-link:hover{background:#f5f5f5;color:#111111}
.admin-main{padding:32px 36px;max-width:1160px;width:100%}
.admin-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;margin-bottom:20px}
.admin-head h1{margin:0;font-size:22px;font-weight:700;display:flex;align-items:center;gap:10px}
.admin-head p{margin:4px 0 0;font-size:13.5px}
.admin-table{max-height:620px}
.admin .search span{position:absolute;left:11px;top:50%;transform:translateY(-50%);color:var(--mute);pointer-events:none;display:inline-flex}
@media (max-width:820px){
  .admin-shell{grid-template-columns:1fr}
  .admin-sidebar{position:static;height:auto;border-right:0;border-bottom:1px solid #e5e5e5;padding:14px 16px;gap:12px}
  .side-nav{flex-direction:row;flex-wrap:wrap}
  .side-item{width:auto}
  .side-foot{flex-direction:row;flex-wrap:wrap;margin-top:0}
  .admin-main{padding:20px 16px}
}
'''
