"""Génère un rapport HTML autonome de l'exécution multi-agents."""
from __future__ import annotations

import html
from pathlib import Path

from . import knowledge as K
from .models import request_evaluation

BASE_CSS = """
:root{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1f;--mute:#6b6b70;--ok:#1f8a4c;--ko:#c2410c;--line:#e4e4e0;--acc:#4f46e5}
@media (prefers-color-scheme:dark){:root{--bg:#151517;--card:#1f1f23;--ink:#ececf0;--mute:#9a9aa3;--line:#2e2e34;--ok:#4ade80;--ko:#fb923c;--acc:#818cf8}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:960px;margin:auto;padding:24px 16px} h1{margin:0 0 4px} .sub{color:var(--mute);margin:0 0 24px}
h4{margin:12px 0 6px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin-bottom:16px}
small{color:var(--mute)} code{font-size:13px} summary{cursor:pointer} a{color:var(--acc)}
"""
NLP_CSS = """
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:12px 0}
.tile{border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.tile b{display:block;font-size:24px;line-height:1.2;font-variant-numeric:tabular-nums}
.tile span{display:block;font-size:13px} .tile small{display:block;font-size:12px}
.cm-wrap{overflow-x:auto;margin:8px 0}
.cm{border-collapse:separate;border-spacing:2px;width:auto;font-size:12px;font-variant-numeric:tabular-nums}
.cm th{font-weight:400;color:var(--mute);text-align:right;padding:0 6px 0 0;white-space:nowrap}
.cm thead th{writing-mode:vertical-rl;transform:rotate(180deg);text-align:left;padding:4px 0;height:96px;vertical-align:bottom}
.cm td{width:22px;min-width:22px;height:22px;padding:0;text-align:center;border:0;border-radius:4px;background:color-mix(in srgb,var(--line) 45%,transparent)}
.cm td:last-child{text-align:center}
.cm td.hit{background:color-mix(in srgb,var(--acc) calc(12% + var(--v) * 33%),transparent)}
.cm td.miss{background:color-mix(in srgb,var(--ko) 38%,transparent);font-weight:700}
.cm td:hover{outline:2px solid var(--ink)}
.legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--mute);margin:4px 0 8px}
.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:-2px;margin-right:5px}
.errors{width:100%;border-collapse:collapse;font-size:13px} .errors td{padding:4px 8px 4px 0;border-bottom:1px solid var(--line);text-align:left}
.errors td:last-child{text-align:left}
"""


def class_label(name: str) -> str:
    """Libellé lisible d'une classe du modèle NLP."""
    special = {"jeu": "Jeux", "hors_perimetre": "Hors périmètre", "sujet_libre": "Sujet libre"}
    label = K.entity_label(name)
    return special.get(name) or (label[1].capitalize() if label else name)


def pct(value: float) -> str:
    return f"{100 * value:.1f}".replace(".", ",") + " %"


def nlp_evaluation_html(evaluation: dict, open_matrix: bool = False) -> str:
    """Évaluation du modèle NLP : chiffres clés, matrice de confusion du jeu de test manuel, erreurs."""
    e = html.escape
    train, cv, holdout, test = evaluation["train"], evaluation["cv"], evaluation["holdout"], evaluation["test"]
    names = test["classes"]
    tiles = "".join(
        f'<div class="tile"><span>{e(title)}</span><b>{e(value)}</b><small>{e(detail)}</small></div>'
        for title, value, detail in [
            ("Demandes d'entraînement", f"{train['requests']:,}".replace(",", " "),
             f"{train['classes']} classes · {train['handwritten']} rédigées à la main, "
             + f"{train['generated']:,} générées".replace(",", " ")),
            (f"Validation croisée ({cv['folds']} plis)", pct(cv["accuracy"]), f"écart-type {pct(cv['std'])}"),
            ("Hold-out 80/20", pct(holdout["accuracy"]), f"{holdout['train']:,} pour entraîner, {holdout['test']} pour tester".replace(",", " ")),
            ("Test manuel, modèle seul", pct(test["model_accuracy"]),
             f"{test['model_correct']} / {test['known']} demandes jamais vues"),
            ("Test manuel, décision complète", pct(test["decision_accuracy"]),
             f"{test['decision_correct']} / {test['requests']}, dont {test['free']} sujets libres"),
        ])
    head = "".join(f"<th scope='col'>{e(class_label(n))}</th>" for n in names)
    rows = []
    for expected, counts in zip(names, test["matrix"]):
        total = sum(counts) or 1
        cells = []
        for predicted, count in zip(names, counts):
            tip = f"Attendu : {class_label(expected)} · décision : {class_label(predicted)} · {count} demande(s)"
            if not count:
                cells.append(f'<td title="{e(tip)}"></td>')
            elif predicted == expected:
                cells.append(f'<td class="hit" style="--v:{count / total:.2f}" title="{e(tip)}">{count}</td>')
            else:
                cells.append(f'<td class="miss" title="{e(tip)}">{count}</td>')
        rows.append(f"<tr><th scope='row'>{e(class_label(expected))}</th>{''.join(cells)}</tr>")
    errors = "".join(
        f"<tr><td>{e(x['text'])}</td><td>{e(class_label(x['expected']))}</td><td>{e(class_label(x['predicted']))}</td></tr>"
        for x in test["errors"])
    return f"""<p><small>{e(evaluation['algorithm'])}. Entraîné à chaque exécution sur <code>{e(train['file'])}</code> ;
{train['keywords']} mots discriminants appris servent de garde-fou : sans l'un d'eux dans la demande, le modèle s'abstient.</small></p>
<div class="tiles">{tiles}</div>
<details{' open' if open_matrix else ''}><summary>Matrice de confusion sur le jeu de test manuel ({test['requests']} demandes)</summary>
<div class="legend"><span><i style="background:color-mix(in srgb,var(--acc) 45%,transparent)"></i>décision correcte</span>
<span><i style="background:color-mix(in srgb,var(--ko) 38%,transparent)"></i>erreur</span>
<span>Lignes : classe attendue · colonnes : décision de l'Analyste</span></div>
<div class="cm-wrap"><table class="cm"><thead><tr><th></th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p><small>« Sujet libre » : demandes sur un sujet absent de l'entraînement (plantes, ruches, timbres…), pour lesquelles
le modèle doit s'abstenir ; l'Analyste reprend alors le nom de la collection tel quel.</small></p>
</details>
<details><summary>Les {len(test['errors'])} demandes mal classées</summary>
<table class="errors"><tr><td><b>Demande</b></td><td><b>Attendu</b></td><td><b>Décision</b></td></tr>{errors}</table></details>
<p><small>Le dataset d'entraînement est construit par l'équipe (<code>tools/generer_demandes.py</code>) : aucun dataset public
de demandes de projets en français n'existe. Le jeu de test est rédigé à la main, séparément ; il a aussi servi à
diagnostiquer les erreurs pendant la mise au point, ce n'est donc pas une mesure totalement indépendante.</small></p>"""


def nlp_page(evaluation: dict | None) -> str:
    """Page autonome : évaluation du modèle NLP (studio et « main.py --evaluation-nlp »)."""
    body = (nlp_evaluation_html(evaluation, open_matrix=True) if evaluation else
            "<p>Aucune évaluation à jour. Lancez <code>python main.py --evaluation-nlp</code>.</p>")
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Évaluation du modèle NLP</title><style>{BASE_CSS}{NLP_CSS}</style></head><body><main>
<h1>Modèle NLP de l'Analyste</h1><p class="sub">Reconnaître le sujet d'une demande parmi 22 classes : 20 sujets, les jeux et le hors périmètre.</p>
<div class="card">{body}</div></main></body></html>"""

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
        f'<p><small>Modèle NLP : classe <b>{e(class_label(nlp["predicted_domain"]))}</b> '
        f'({"collection nommée dans la demande" if nlp.get("rule") else format(nlp["confidence"], ".0%")}, {e(nlp["method"])})'
        f'{" · mots reconnus : " + e(", ".join(nlp["words"])) if nlp.get("words") else ""}</small></p>'
        if nlp else ""
    )
    evaluation = request_evaluation()
    nlp_card = (f'<div class="card"><h3>Modèle NLP de l&#39;Analyste</h3>{nlp_evaluation_html(evaluation)}</div>'
                if evaluation else "")

    understanding = req.get("understanding")
    understanding_html = ""
    if understanding:
        warnings = "".join(f'<li><b>Non pris en charge : {e(w["label"])}.</b> {e(w["text"])}</li>' for w in understanding["warnings"])
        understanding_html = (
            f'<div class="card"><h3>Compréhension de la demande : <span class="{"ok" if not warnings else "ko"}"><b>{e(understanding["level"])}</b></span></h3>'
            f'<p>{e(understanding["basis"][:1].upper() + understanding["basis"][1:])}. '
            f'<small>Indicateur distinct du score : le score mesure la qualité technique du livrable, pas sa fidélité à la demande.</small></p>'
            f'{"<ul>" + warnings + "</ul>" if warnings else ""}</div>')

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
                                          ("changement de statut", site["features"]["move"]), ("prédiction ML", site["features"]["predict"]),
                                          ("quatre mini-jeux et classement", site["features"].get("game"))) if on]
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
{NLP_CSS}</style></head><body><main>
<h1>Système multi-agents de développement</h1><p class="sub">Demande : « {e(memory.request)} »</p>
<div class="grid">
 <div class="card"><h3>Qualité finale</h3><div class="score">{q['score']}<small>/100</small></div>
 <p><small>{result['steps']} étapes · {result['reworks']} retours en arrière</small></p>{parallel_line}<table>{crits}</table></div>
 <div class="card"><h3>Modèle « {e(req['entity'])} »</h3>{nlp_html}<table>{fields}</table></div>
</div>
{f'<div class="card"><h3>Dataset utilisé</h3><p>{e(req["dataset"]["source"])} — {req["dataset"]["rows"]} étudiants réels. '
  f'Modèle déduit des données par l&#39;analyste, lignes réelles importées par le testeur.</p><p><small>{e(req["dataset"]["url"])}</small></p></div>' if req.get("dataset") else ''}
{understanding_html}
{nlp_card}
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
