"""Point d'entrée : python main.py "Créer une API de gestion des étudiants" """
import os
import shutil
import sys
from pathlib import Path

from multiagent.agents import Analyst, Architect, Developer, DevOps, Security, Tester, slug
from multiagent.core import BOLD, RESET, Orchestrator, SharedMemory
from multiagent import report


def main():
    os.system("")  # active les couleurs ANSI sous Windows
    sys.stdout.reconfigure(encoding="utf-8")
    request = " ".join(sys.argv[1:]) or "Créer une API de gestion des étudiants"

    workdir = Path("output") / slug(request)
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir(parents=True)

    memory = SharedMemory(request, workdir)
    orchestrator = Orchestrator([Analyst(), Architect(), Developer(), Tester(), Security(), DevOps()])
    result = orchestrator.run(memory)

    report.build(memory, result, workdir / "rapport.html")
    q = result["quality"]
    print(f"\n{BOLD}Score qualité : {q['score']}/100{RESET}  ({result['steps']} étapes, {result['reworks']} retours en arrière)")
    for k, v in q["criteria"].items():
        print(f"   {k:<36} {v}")
    print(f"\nProjet généré : {workdir.resolve()}")
    print(f"Rapport HTML  : {(workdir / 'rapport.html').resolve()}")


if __name__ == "__main__":
    main()
