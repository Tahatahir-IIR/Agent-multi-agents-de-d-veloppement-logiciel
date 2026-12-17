"""Point d'entrée : python main.py "Créer une API de gestion des étudiants" """
import os
import shutil
import sys
from pathlib import Path

from multiagent.agents import Analyst, Architect, DataScientist, Developer, DevOps, Security, Tester, slug
from multiagent.core import BOLD, RESET, Orchestrator, SharedMemory
from multiagent import report


def main():
    os.system("")  # active les couleurs ANSI sous Windows
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    sequential = False
    design_id = None
    request_args = []
    i = 0
    while i < len(args):
        if args[i] == "--sequential":
            sequential = True
        elif args[i] == "--design" and i + 1 < len(args):
            design_id = args[i + 1]
            i += 1
        elif args[i].startswith("--design="):
            design_id = args[i].split("=", 1)[1]
        else:
            request_args.append(args[i])
        i += 1
    request = " ".join(request_args) or "Créer une API de gestion des étudiants"

    workdir = Path("output") / (slug(request) or "projet")
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir(parents=True)

    memory = SharedMemory(request, workdir)
    if design_id:
        memory.put("requested_design", design_id)
    if sequential:
        stages = [Analyst(), DataScientist(), Architect(), Developer(), Tester(), Security(), DevOps()]
    else:
        stages = [Analyst(), DataScientist(), Architect(), Developer(), (Tester(), Security()), DevOps()]

    orchestrator = Orchestrator(stages)
    result = orchestrator.run(memory)

    report.build(memory, result, workdir / "rapport.html")
    q = result["quality"]
    print(f"\n{BOLD}Score qualité : {q['score']}/100{RESET}  ({result['steps']} étapes, {result['reworks']} retours en arrière)")
    for k, v in q["criteria"].items():
        print(f"   {k:<36} {v}")

    ml = memory.get("ml_model")
    if isinstance(ml, dict) and "metrics" in ml:
        reg = ml["metrics"]["regression"]
        clf = ml["metrics"]["classification"]
        cv = ml["metrics"]["cv"]
        print(f"\nModèle ML     : R²={reg['r2']:.3f} (CV {cv['r2']:.3f}), MAE={reg['mae']:.3f}, "
              f"Exactitude={clf['accuracy']:.1%}, F1={clf['f1']:.3f}")

    pstats = result.get("parallel_stats", {})
    if pstats.get("groups", 0) > 0:
        print(f"Parallélisme  : {pstats['groups']} groupe(s), mur {pstats['wall_time']}s vs séquentiel {pstats['sequential_time']}s")

    print(f"\nProjet généré : {workdir.resolve()}")
    print(f"Rapport HTML  : {(workdir / 'rapport.html').resolve()}")
    print(f"Site web      : cd \"{workdir}\" && python app.py   puis   http://localhost:8000")


if __name__ == "__main__":
    main()
