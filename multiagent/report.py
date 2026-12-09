"""Génère un rapport HTML autonome de l'exécution multi-agents."""
from __future__ import annotations

import html
from pathlib import Path

def build(memory, result, path: Path) -> None:
    e = html.escape
    req = memory.get("requirements")
    arch = memory.get("architecture")
    q = result["quality"]

    steps = "".join(
        f"""<li class="{'ok' if s['ok'] else 'ko'}">
        <div><b>{e(s['agent'])}</b> <small>étape {s['step']} · {s['duration']}s</small><p>{e(s['summary'])}</p>
        {'<p class="back">Renvoi à <b>' + e(s['rework_to']) + '</b></p><ul>' + ''.join(f'<li>{e(i)}</li>' for i in s['issues']) + '</ul>' if not s['ok'] else ''}
        </div></li>""" for s in result["timeline"])
    crits = "".join(f"<tr><td>{e(k)}</td><td>{v}</td></tr>" for k, v in q["criteria"].items())
    endpoints = "".join(f"<tr><td><code>{v}</code></td><td><code>{e(p)}</code></td><td>{e(d)}</td></tr>" for v, p, d in arch["endpoints"])
    fields = "".join(f"<tr><td><code>{f['name']}</code></td><td>{f['type']}</td><td>{'oui' if f['required'] else 'non'}</td></tr>" for f in req["fields"])

    path.write_text(f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rapport multi-agents</title><style>
:root{{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1f;--mute:#6b6b70;--ok:#1f8a4c;--ko:#c2410c;--line:#e4e4e0;--acc:#4f46e5}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--card:#1f1f23;--ink:#ececf0;--mute:#9a9aa3;--line:#2e2e34;--ok:#4ade80;--ko:#fb923c;--acc:#818cf8}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}}
main{{max-width:960px;margin:auto;padding:24px 16px}} h1{{margin:0 0 4px}} .sub{{color:var(--mute);margin:0 0 24px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 20px;margin-bottom:16px}}
.score{{font-size:56px;font-weight:700;color:var(--acc);line-height:1}} table{{width:100%;border-collapse:collapse}}
td{{padding:4px 0;border-bottom:1px solid var(--line)}} td:last-child{{text-align:right}}
ol{{list-style:none;padding:0;margin:0}} ol>li{{display:flex;gap:12px;padding:10px 0;border-bottom:1px solid var(--line)}}
ol>li p{{margin:2px 0}} .ico{{font-size:22px}} .ok b{{color:var(--ok)}} .ko b{{color:var(--ko)}} .back{{color:var(--ko)}}
small{{color:var(--mute)}} code{{font-size:13px}}
</style></head><body><main>
<h1>Système multi-agents de développement</h1><p class="sub">Demande : « {e(memory.request)} »</p>
<div class="grid">
 <div class="card"><h3>Qualité finale</h3><div class="score">{q['score']}<small>/100</small></div>
 <p><small>{result['steps']} étapes · {result['reworks']} retours en arrière</small></p><table>{crits}</table></div>
 <div class="card"><h3>Modèle « {e(req['entity'])} »</h3><table>{fields}</table></div>
</div>
{f'<div class="card"><h3>Dataset utilisé</h3><p>{e(req["dataset"]["source"])} — {req["dataset"]["rows"]} étudiants réels. '
  f'Modèle déduit des données par l&#39;analyste, lignes réelles importées par le testeur.</p><p><small>{e(req["dataset"]["url"])}</small></p></div>' if req.get("dataset") else ''}
<div class="card"><h3>Endpoints conçus par l'architecte</h3><table>{endpoints}</table></div>
<div class="card"><h3>Déroulé de l'orchestration</h3><ol>{steps}</ol></div>
</main></body></html>""", encoding="utf-8")
