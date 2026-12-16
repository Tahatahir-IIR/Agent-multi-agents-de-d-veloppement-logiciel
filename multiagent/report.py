"""Génère un rapport HTML autonome de l'exécution multi-agents."""
from __future__ import annotations

import html
from pathlib import Path

def build(memory, result, path: Path) -> None:
    e = html.escape
    req = memory.get("requirements")
    arch = memory.get("architecture")
    ml = memory.get("ml_model")
    q = result["quality"]
    pstats = result.get("parallel_stats", {})

    steps = "".join(
        f"""<li class="{'ok' if s['ok'] else 'ko'}" data-agent="{e(s['agent'])}"><details{'' if s['ok'] else ' open'}>
        <summary><b>{e(s['agent'])}</b> {'<span class="badge">parallèle</span>' if s.get('parallel') else ''}
        {'' if s['ok'] else '<span class="badge bad">REWORK</span>'}<small>étape {s['step']} · {s['duration']}s</small></summary>
        <p>{e(s['summary'])}</p>
        {'<p class="back">Renvoi à <b>' + e(s['rework_to']) + '</b></p><ul>' + ''.join(f'<li>{e(i)}</li>' for i in s['issues']) + '</ul>' if not s['ok'] else ''}
        </details></li>""" for s in result["timeline"])
    agent_options = "".join(f"<option>{e(a)}</option>" for a in dict.fromkeys(s["agent"] for s in result["timeline"]))
    crits = "".join(f"<tr><td>{e(k)}</td><td>{v}</td></tr>" for k, v in q["criteria"].items())
    endpoints = "".join(f"<tr><td><code>{v}</code></td><td><code>{e(p)}</code></td><td>{e(d)}</td></tr>" for v, p, d in arch["endpoints"])
    fields = "".join(f"<tr><td><code>{f['name']}</code></td><td>{f['type']}</td><td>{'oui' if f['required'] else 'non'}</td></tr>" for f in req["fields"])

    nlp = req.get("nlp")
    nlp_html = (
        f'<p><small>Détection NLP : <b>{e(nlp["predicted_domain"])}</b> '
        f'({nlp["confidence"]:.0%}, {e(nlp["method"])})</small></p>'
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
            f'<small>{t["weight"]:+.3f}</small></div>'
            for t in top
        )
        ml_html = f"""<div class="card"><h3>Modèle ML entraîné (<code>model.json</code>)</h3>
        <p><small>{e(ml.get("algorithm", ""))} · cible : <code>{e(ml["target"])}</code> (seuil {ml["pass_threshold"]}) · {ml["n_samples"]} lignes</small></p>
        <div class="grid">
         <div><h4>Régression</h4><table>
          <tr><td>R² (test)</td><td>{reg['r2']:.3f}</td></tr>
          <tr><td>MAE (test)</td><td>{reg['mae']:.3f}</td></tr>
          <tr><td>RMSE (test)</td><td>{reg['rmse']:.3f}</td></tr>
          <tr><td>CV R² ({cv['folds']}-fold)</td><td>{cv['r2']:.3f}</td></tr>
          <tr><td>CV MAE ({cv['folds']}-fold)</td><td>{cv['mae']:.3f}</td></tr>
         </table></div>
         <div><h4>Classification (réussite)</h4><table>
          <tr><td>Exactitude</td><td>{clf['accuracy']:.1%}</td></tr>
          <tr><td>Précision</td><td>{clf['precision']:.1%}</td></tr>
          <tr><td>Rappel</td><td>{clf['recall']:.1%}</td></tr>
          <tr><td>Score F1</td><td>{clf['f1']:.3f}</td></tr>
          <tr><td>Matrice (VP/FP/FN/VN)</td><td>{cm['tp']}/{cm['fp']}/{cm['fn']}/{cm['tn']}</td></tr>
         </table></div>
        </div>
        <h4>Variables les plus influentes</h4>{bars}</div>"""

    site = arch.get("website")
    site_html = ""
    if site:
        features = [name for name, on in (("panier et commandes", site["features"]["cart"]), ("ajout depuis le site", site["features"]["create"]),
                                          ("changement de statut", site["features"]["move"]), ("prédiction ML", site["features"]["predict"])) if on]
        site_html = (f'<div class="card"><h3>Site web généré : {e(site["title"])}</h3>'
                     f'<p>Type « {e(site["kind"])} », mise en page « {e(site["layout"])} »'
                     f'{" · " + e(", ".join(features)) if features else ""}.</p>'
                     f'<p><small>Pages : <code>/</code> (site public) et <code>/admin</code> · recherche sur '
                     f'{e(", ".join(site["search"])) or "—"} · lancer <code>python app.py</code> puis ouvrir http://localhost:8000</small></p></div>')

    parallel_line = (
        f'<p><small>Exécution parallèle ({pstats["groups"]} groupe(s)) : '
        f'mur {pstats["wall_time"]}s vs séquentiel {pstats["sequential_time"]}s '
        f'(gain {pstats["time_saved"]}s)</small></p>'
        if pstats.get("groups", 0) > 0 else ""
    )

    path.write_text(f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rapport multi-agents</title><style>
:root{{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1f;--mute:#6b6b70;--ok:#1f8a4c;--ko:#c2410c;--line:#e4e4e0;--acc:#4f46e5}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--card:#1f1f23;--ink:#ececf0;--mute:#9a9aa3;--line:#2e2e34;--ok:#4ade80;--ko:#fb923c;--acc:#818cf8}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}
main{{max-width:960px;margin:auto;padding:24px 16px}} h1{{margin:0 0 4px}} .sub{{color:var(--mute);margin:0 0 24px}}
h4{{margin:12px 0 6px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin-bottom:16px}}
.score{{font-size:56px;font-weight:700;color:var(--acc);line-height:1}} table{{width:100%;border-collapse:collapse}}
td{{padding:4px 0;border-bottom:1px solid var(--line)}} td:last-child{{text-align:right}}
ol{{list-style:none;padding:0;margin:0}} ol>li{{padding:10px 0;border-bottom:1px solid var(--line)}} ol>li[hidden]{{display:none}}
ol>li p{{margin:2px 0}} summary{{cursor:pointer}}
.tools{{display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-bottom:8px}}
.tools button,.tools select{{font:inherit;font-size:13px;padding:4px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}} .ok b{{color:var(--ok)}} .ko b{{color:var(--ko)}} .back{{color:var(--ko)}}
.badge{{display:inline-block;font-size:11px;padding:1px 7px;border-radius:999px;background:rgba(79,70,229,.12);color:var(--acc);margin:0 4px}}
.badge.bad{{background:rgba(194,65,12,.15);color:var(--ko)}}
.bar-row{{display:grid;grid-template-columns:130px 1fr 56px;align-items:center;gap:8px;margin:4px 0}}
.bar-track{{height:8px;background:var(--line);border-radius:4px;overflow:hidden}}
.bar-fill{{height:100%;background:var(--acc);border-radius:4px}} .bar-fill.neg{{background:var(--ko)}}
small{{color:var(--mute)}} code{{font-size:13px}}
</style></head><body><main>
<h1>Système multi-agents de développement</h1><p class="sub">Demande : « {e(memory.request)} »</p>
<div class="grid">
 <div class="card"><h3>Qualité finale</h3><div class="score">{q['score']}<small>/100</small></div>
 <p><small>{result['steps']} étapes · {result['reworks']} retours en arrière</small></p>{parallel_line}<table>{crits}</table></div>
 <div class="card"><h3>Modèle « {e(req['entity'])} »</h3>{nlp_html}<table>{fields}</table></div>
</div>
{f'<div class="card"><h3>Dataset utilisé</h3><p>{e(req["dataset"]["source"])} — {req["dataset"]["rows"]} étudiants réels. '
  f'Modèle déduit des données par l&#39;analyste, lignes réelles importées par le testeur.</p><p><small>{e(req["dataset"]["url"])}</small></p></div>' if req.get("dataset") else ''}
{site_html}
{ml_html}
<div class="card"><h3>Endpoints conçus par l'architecte</h3><table>{endpoints}</table></div>
<div class="card"><h3>Déroulé de l'orchestration</h3>
<div class="tools"><label>Agent <select id="agent"><option value="">Tous</option>{agent_options}</select></label>
<label><input type="checkbox" id="only-ko"> Échecs seulement</label>
<button type="button" id="toggle">Tout déplier</button> <small id="shown"></small></div>
<ol id="steps">{steps}</ol></div>
</main><script>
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
</script></body></html>""", encoding="utf-8")
