"""Génère un rapport HTML autonome de l'exécution multi-agents."""
from __future__ import annotations

import html
from pathlib import Path


def _verb_class(verb: str) -> str:
    return {
        "GET": "v-get",
        "POST": "v-post",
        "PUT": "v-put",
        "DELETE": "v-del",
    }.get(verb.upper(), "v-get")


def build(memory, result, path: Path) -> None:
    e = html.escape
    req = memory.get("requirements")
    arch = memory.get("architecture")
    ml = memory.get("ml_model")
    q = result["quality"]
    pstats = result.get("parallel_stats", {})

    steps = "".join(
        f"""<li class="step {'ok' if s['ok'] else 'ko'}" data-agent="{e(s['agent'])}"><details{'' if s['ok'] else ' open'}>
        <summary>
          <span class="step-left">
            <span class="step-idx">#{s['step']}</span>
            <b>{e(s['agent'])}</b>
            {'<span class="badge par">parallèle</span>' if s.get('parallel') else ''}
            {'' if s['ok'] else '<span class="badge bad">REWORK</span>'}
          </span>
          <small class="step-dur">{s['duration']}s</small>
        </summary>
        <div class="step-body">
          <p>{e(s['summary'])}</p>
          {'<p class="back">Renvoi à <b>' + e(s['rework_to']) + '</b></p><ul class="issues">' + ''.join(f'<li>{e(i)}</li>' for i in s['issues']) + '</ul>' if not s['ok'] else ''}
        </div>
        </details></li>"""
        for s in result["timeline"]
    )
    agent_options = "".join(f"<option>{e(a)}</option>" for a in dict.fromkeys(s["agent"] for s in result["timeline"]))

    max_crit = max((int(v) for v in q["criteria"].values()), default=15) or 15
    crits = "".join(
        f'<div class="crit-row">'
        f'<div class="crit-top"><span>{e(k)}</span><b>{v} pts</b></div>'
        f'<div class="crit-bar"><i style="width:{min(100, round(100 * int(v) / max(max_crit, 15)))}%"></i></div>'
        f'</div>'
        for k, v in q["criteria"].items()
    )

    endpoints = "".join(
        f'<tr><td><span class="verb {_verb_class(v)}">{e(v)}</span></td>'
        f'<td><code>{e(p)}</code></td><td>{e(d)}</td></tr>'
        for v, p, d in arch["endpoints"]
    )
    req_yes = '<span class="req-yes">requis</span>'
    req_no = '<span class="req-no">optionnel</span>'
    fields = "".join(
        f'<tr><td><code>{e(f["name"])}</code></td>'
        f'<td><span class="type-pill">{e(f["type"])}</span></td>'
        f'<td>{req_yes if f["required"] else req_no}</td></tr>'
        for f in req["fields"]
    )

    nlp = req.get("nlp")
    nlp_html = (
        f'<p class="meta-line">Détection NLP : <b>{e(nlp["predicted_domain"])}</b> '
        f'<span class="badge">{nlp["confidence"]:.0%}</span> <span class="muted">{e(nlp["method"])}</span></p>'
        if nlp else ""
    )

    ml_html = ""
    if isinstance(ml, dict) and "metrics" in ml:
        reg = ml["metrics"]["regression"]
        clf = ml["metrics"]["classification"]
        cv = ml["metrics"]["cv"]
        cm = clf["confusion_matrix"]
        top = ml.get("top_features", [])
        max_w = max((abs(t["weight"]) for t in top), default=1.0) or 1.0
        bars = "".join(
            f'<div class="bar-row"><code>{e(t["feature"])}</code>'
            f'<div class="bar-track"><div class="bar-fill {"neg" if t["weight"] < 0 else ""}" '
            f'style="width:{round(100 * abs(t["weight"]) / max_w, 1)}%"></div></div>'
            f'<small class="num">{t["weight"]:+.3f}</small></div>'
            for t in top
        )
        ml_html = f"""<section class="card">
        <div class="card-head">
          <div>
            <h2>Modèle ML entraîné (<code>model.json</code>)</h2>
            <p class="muted small">{e(ml.get("algorithm", ""))} · cible : <code>{e(ml["target"])}</code> (seuil {ml["pass_threshold"]}) · {ml["n_samples"]} lignes</p>
          </div>
        </div>
        <div class="kpi-row">
          <div class="kpi"><span>R² test</span><b>{reg['r2']:.3f}</b></div>
          <div class="kpi"><span>CV R² ({cv['folds']}-fold)</span><b>{cv['r2']:.3f}</b></div>
          <div class="kpi"><span>Exactitude</span><b>{clf['accuracy']:.1%}</b></div>
          <div class="kpi"><span>Score F1</span><b>{clf['f1']:.3f}</b></div>
        </div>
        <div class="grid two">
         <div class="subcard"><h3>Régression</h3><table>
          <tr><td>R² (test)</td><td class="num">{reg['r2']:.3f}</td></tr>
          <tr><td>MAE (test)</td><td class="num">{reg['mae']:.3f}</td></tr>
          <tr><td>RMSE (test)</td><td class="num">{reg['rmse']:.3f}</td></tr>
          <tr><td>CV R² ({cv['folds']}-fold)</td><td class="num">{cv['r2']:.3f}</td></tr>
          <tr><td>CV MAE ({cv['folds']}-fold)</td><td class="num">{cv['mae']:.3f}</td></tr>
         </table></div>
         <div class="subcard"><h3>Classification (réussite)</h3><table>
          <tr><td>Exactitude</td><td class="num">{clf['accuracy']:.1%}</td></tr>
          <tr><td>Précision</td><td class="num">{clf['precision']:.1%}</td></tr>
          <tr><td>Rappel</td><td class="num">{clf['recall']:.1%}</td></tr>
          <tr><td>Score F1</td><td class="num">{clf['f1']:.3f}</td></tr>
          <tr><td>Matrice (VP/FP/FN/VN)</td><td class="num">{cm['tp']}/{cm['fp']}/{cm['fn']}/{cm['tn']}</td></tr>
         </table></div>
        </div>
        <h3 class="sub-h">Variables les plus influentes</h3>
        <div class="bars">{bars}</div>
        </section>"""

    site = arch.get("website")
    site_html = ""
    if site:
        features = [
            name for name, on in (
                ("Panier & commandes", site["features"]["cart"]),
                ("Ajout depuis le site", site["features"]["create"]),
                ("Changement de statut", site["features"]["move"]),
                ("Prédiction ML", site["features"]["predict"]),
            ) if on
        ]
        feat_badges = "".join(f'<span class="badge">{e(f)}</span>' for f in features)
        site_html = (
            f'<section class="card">'
            f'<div class="card-head"><div><h2>Site web généré : {e(site["title"])}</h2>'
            f'<p class="muted small">Type <b>{e(site["kind"])}</b> · mise en page <b>{e(site["layout"])}</b></p></div>'
            f'<div class="badges">{feat_badges}</div></div>'
            f'<p class="meta-line">Pages : <code>/</code> (site public) et <code>/admin</code> · '
            f'recherche sur <b>{e(", ".join(site["search"])) or "—"}</b> · '
            f'lancer <code>python app.py</code> puis ouvrir <code>http://localhost:8000</code></p>'
            f'</section>'
        )

    dataset_html = (
        f'<section class="card"><h2>Dataset utilisé</h2>'
        f'<p>{e(req["dataset"]["source"])} — <b>{req["dataset"]["rows"]} étudiants réels</b>. '
        f'Modèle déduit des données par l&#39;Analyste, lignes réelles importées par le Testeur.</p>'
        f'<p class="muted small">{e(req["dataset"]["url"])}</p></section>'
        if req.get("dataset") else ""
    )

    parallel_line = (
        f'<p class="muted small">Exécution parallèle ({pstats["groups"]} groupe(s)) : '
        f'<b>{pstats["wall_time"]}s</b> vs séquentiel {pstats["sequential_time"]}s '
        f'(gain {pstats["time_saved"]}s)</p>'
        if pstats.get("groups", 0) > 0 else ""
    )

    score_pct = max(0, min(100, int(q["score"])))

    path.write_text(f"""<!doctype html>
<html lang="fr" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rapport multi-agents · {e(memory.request)}</title>
<style>
:root{{
  --bg:#f8fafc;--surface:#ffffff;--surface-2:#f1f5f9;--ink:#0f172a;--mute:#64748b;
  --line:#e2e8f0;--acc:#4f46e5;--acc-soft:rgba(79,70,229,.09);
  --ok:#15803d;--ok-soft:rgba(21,128,61,.1);--warn:#b45309;--warn-soft:rgba(180,83,9,.1);
  --ko:#dc2626;--ko-soft:rgba(220,38,38,.09);
  --shadow-sm:0 1px 2px rgba(15,23,42,.04),0 1px 3px rgba(15,23,42,.04);
  --font:"Inter",ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --mono:ui-monospace,"Cascadia Code","Fira Code",Consolas,monospace;
}}
html[data-theme="dark"]{{
  --bg:#0b0f19;--surface:#111827;--surface-2:#1a2234;--ink:#f1f5f9;--mute:#94a3b8;
  --line:#1f2937;--acc:#818cf8;--acc-soft:rgba(129,140,248,.14);
  --ok:#4ade80;--ok-soft:rgba(74,222,128,.12);--warn:#fbbf24;--warn-soft:rgba(251,191,36,.12);
  --ko:#f87171;--ko-soft:rgba(248,113,113,.12);
  --shadow-sm:0 1px 2px rgba(0,0,0,.3);
}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 var(--font);-webkit-font-smoothing:antialiased;transition:background .2s,color .2s}}
.topbar{{position:sticky;top:0;z-index:10;background:color-mix(in srgb,var(--bg) 84%,transparent);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}}
.wrap{{max-width:1020px;margin:0 auto;padding:0 20px}}
.topbar-in{{display:flex;align-items:center;justify-content:space-between;gap:12px;height:60px}}
.brand{{display:flex;align-items:center;gap:10px;font-weight:700;font-size:15px}}
.brand-dot{{width:10px;height:10px;border-radius:50%;background:var(--acc)}}
.theme-btn{{display:inline-flex;align-items:center;gap:6px;height:34px;padding:0 12px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink);font:550 13px var(--font);cursor:pointer}}
.theme-btn:hover{{border-color:var(--acc);color:var(--acc)}}
main{{padding:28px 0 60px;display:flex;flex-direction:column;gap:18px}}
.hero h1{{margin:0 0 6px;font-size:clamp(22px,3vw,28px);font-weight:780;letter-spacing:-.025em}}
.hero p{{margin:0;color:var(--mute);font-size:15.5px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px}}
.grid.two{{margin-top:14px}}
.card{{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:20px 24px;box-shadow:var(--shadow-sm)}}
.subcard{{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.card-head{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:12px}}
h2{{margin:0 0 10px;font-size:16.5px;font-weight:700;letter-spacing:-.015em}}
.card-head h2{{margin:0}}
h3{{margin:0 0 8px;font-size:14px;font-weight:700;color:var(--ink)}}
.sub-h{{margin:18px 0 10px}}
.muted{{color:var(--mute)}}
.small{{font-size:13px;margin:2px 0 0}}
.meta-line{{margin:0 0 12px;font-size:14px;color:var(--mute)}}
code{{font-family:var(--mono);font-size:.88em;background:var(--surface-2);padding:2px 6px;border-radius:6px;color:var(--ink)}}

/* Score */
.score-top{{display:flex;align-items:center;gap:20px;margin-bottom:16px;flex-wrap:wrap}}
.score-ring{{width:96px;height:96px;border-radius:50%;flex:none;background:conic-gradient(var(--acc) {score_pct}%,var(--line) 0);display:grid;place-items:center}}
.score-ring-in{{width:74px;height:74px;border-radius:50%;background:var(--surface);display:flex;flex-direction:column;align-items:center;justify-content:center}}
.score-val{{font-size:26px;font-weight:800;line-height:1;letter-spacing:-.03em}}
.score-max{{font-size:11.5px;color:var(--mute);font-weight:600}}
.crit-list{{display:flex;flex-direction:column;gap:10px}}
.crit-row{{display:flex;flex-direction:column;gap:4px}}
.crit-top{{display:flex;justify-content:space-between;font-size:13px}}
.crit-top span{{color:var(--mute)}}
.crit-bar{{height:6px;border-radius:999px;background:var(--surface-2);overflow:hidden}}
.crit-bar i{{display:block;height:100%;border-radius:inherit;background:var(--acc)}}

/* Tables & pills */
table{{width:100%;border-collapse:collapse;font-size:13.5px}}
td{{padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:middle}}
tr:last-child td{{border-bottom:0}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}
.type-pill{{font-family:var(--mono);font-size:12px;padding:2px 7px;border-radius:6px;background:var(--surface-2);color:var(--mute)}}
.req-yes{{font-size:12px;font-weight:600;color:var(--acc)}}
.req-no{{font-size:12px;color:var(--mute)}}
.verb{{display:inline-block;font-family:var(--mono);font-size:11.5px;font-weight:700;padding:2px 8px;border-radius:6px;min-width:58px;text-align:center}}
.v-get{{background:var(--acc-soft);color:var(--acc)}}
.v-post{{background:var(--ok-soft);color:var(--ok)}}
.v-put{{background:var(--warn-soft);color:var(--warn)}}
.v-del{{background:var(--ko-soft);color:var(--ko)}}
.badges{{display:flex;flex-wrap:wrap;gap:6px}}
.badge{{display:inline-flex;align-items:center;font-size:11.5px;font-weight:650;padding:2px 9px;border-radius:999px;background:var(--acc-soft);color:var(--acc)}}
.badge.bad{{background:var(--ko-soft);color:var(--ko)}}

/* ML KPIs & bars */
.kpi-row{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin-top:8px}}
.kpi{{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:10px 14px}}
.kpi span{{display:block;font-size:11.5px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.04em}}
.kpi b{{display:block;font-size:20px;font-weight:800;margin-top:2px;font-variant-numeric:tabular-nums}}
.bars{{display:flex;flex-direction:column;gap:7px}}
.bar-row{{display:grid;grid-template-columns:130px 1fr 60px;align-items:center;gap:10px}}
.bar-track{{height:8px;background:var(--surface-2);border-radius:999px;overflow:hidden}}
.bar-fill{{height:100%;background:var(--acc);border-radius:999px}}
.bar-fill.neg{{background:var(--ko)}}

/* Timeline */
.tools{{display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-bottom:14px;font-size:13px}}
.tools label{{display:inline-flex;align-items:center;gap:6px;color:var(--mute);font-weight:550}}
.tools select,.tools button{{font:550 13px var(--font);padding:5px 11px;border:1px solid var(--line);border-radius:9px;background:var(--bg);color:var(--ink);cursor:pointer}}
.tools button:hover,.tools select:hover{{border-color:var(--acc)}}
ol{{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:8px}}
ol>li{{border:1px solid var(--line);border-radius:12px;background:var(--bg);overflow:hidden}}
ol>li[hidden]{{display:none}}
ol>li.ko{{border-color:color-mix(in srgb,var(--ko) 40%,var(--line))}}
summary{{cursor:pointer;list-style:none;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:11px 14px}}
summary::-webkit-details-marker{{display:none}}
.step-left{{display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.step-idx{{font-family:var(--mono);font-size:12px;color:var(--mute)}}
.ok b{{color:var(--ok)}}
.ko b{{color:var(--ko)}}
.step-dur{{font-family:var(--mono);font-size:12px;color:var(--mute)}}
.step-body{{padding:0 14px 12px 14px;border-top:1px solid var(--line);font-size:14px}}
.step-body p{{margin:10px 0 0}}
.back{{color:var(--ko);font-weight:600}}
.issues{{margin:6px 0 0;padding-left:20px;color:var(--mute)}}
@media (max-width:640px){{.card{{padding:16px}}.bar-row{{grid-template-columns:100px 1fr 52px}}}}
</style>
</head>
<body>
<header class="topbar">
  <div class="wrap topbar-in">
    <div class="brand"><span class="brand-dot"></span>Rapport d'orchestration multi-agents</div>
    <button type="button" class="theme-btn" id="theme-btn">Mode sombre</button>
  </div>
</header>
<main class="wrap">
  <section class="hero">
    <h1>« {e(memory.request)} »</h1>
    <p>Synthèse complète de la génération : qualité, modèle de données, site web, API REST et déroulé des 7 agents.</p>
  </section>

  <div class="grid">
    <section class="card">
      <h2>Qualité finale</h2>
      <div class="score-top">
        <div class="score-ring"><div class="score-ring-in"><span class="score-val">{q['score']}</span><span class="score-max">/ 100</span></div></div>
        <div>
          <p class="small"><b>{result['steps']} étapes</b> · <b>{result['reworks']} retour{'s' if result['reworks'] > 1 else ''} en arrière</b></p>
          {parallel_line}
        </div>
      </div>
      <div class="crit-list">{crits}</div>
    </section>

    <section class="card">
      <h2>Modèle « {e(req['entity'])} »</h2>
      {nlp_html}
      <table>{fields}</table>
    </section>
  </div>

  {dataset_html}
  {site_html}
  {ml_html}

  <section class="card">
    <h2>Endpoints REST conçus par l'Architecte</h2>
    <table>{endpoints}</table>
  </section>

  <section class="card">
    <h2>Déroulé de l'orchestration</h2>
    <div class="tools">
      <label>Agent <select id="agent"><option value="">Tous</option>{agent_options}</select></label>
      <label><input type="checkbox" id="only-ko"> Échecs seulement</label>
      <button type="button" id="toggle">Tout déplier</button>
      <span class="muted" id="shown"></span>
    </div>
    <ol id="steps">{steps}</ol>
  </section>
</main>
<script>
const root = document.documentElement;
const themeBtn = document.getElementById("theme-btn");
function applyTheme(t) {{
  root.dataset.theme = t;
  try {{ localStorage.setItem("studio-theme", t); }} catch (_) {{}}
  themeBtn.textContent = t === "dark" ? "Mode clair" : "Mode sombre";
}}
applyTheme((() => {{ try {{ return localStorage.getItem("studio-theme") || "light"; }} catch (_) {{ return "light"; }} }})());
themeBtn.addEventListener("click", () => applyTheme(root.dataset.theme === "dark" ? "light" : "dark"));

const items = [...document.querySelectorAll("#steps > li")];
const agent = document.getElementById("agent"), onlyKo = document.getElementById("only-ko"), toggle = document.getElementById("toggle");
function filter() {{
  items.forEach((li) => {{ li.hidden = (agent.value && li.dataset.agent !== agent.value) || (onlyKo.checked && !li.classList.contains("ko")); }});
  document.getElementById("shown").textContent = items.filter((li) => !li.hidden).length + " / " + items.length + " étapes";
}}
agent.addEventListener("change", filter);
onlyKo.addEventListener("change", filter);
toggle.addEventListener("click", () => {{
  const open = toggle.textContent === "Tout déplier";
  items.forEach((li) => {{ li.querySelector("details").open = open; }});
  toggle.textContent = open ? "Tout replier" : "Tout déplier";
}});
filter();
</script>
</body>
</html>""", encoding="utf-8")
