"""Point d'entrée : python main.py "Créer une API de gestion des étudiants" """
import os
import shutil
import sys
from pathlib import Path

from multiagent.agents import Analyst, Architect, DataScientist, Developer, DevOps, Security, Tester, slug
from multiagent.core import BOLD, RESET, Orchestrator, SharedMemory
from multiagent import knowledge, models, report


def print_capabilities():
    caps = knowledge.capabilities()
    print(f"{BOLD}Ce que le système sait générer{RESET}")
    for d in caps["domains"]:
        print(f"   • {d['label']} : {d['detail']}")
    print(f"   • Autres sujets reconnus : {', '.join(caps['catalog'])}")
    print(f"   • Mini-jeux : {', '.join(caps['games'])} (avec classement)")
    print(f"   • {caps['free']}")
    nlp = caps["nlp"]
    if nlp:
        print(f"\n{BOLD}Modèle NLP de l'Analyste{RESET}")
        print(f"   • Entraîné sur {nlp['requests']} demandes étiquetées, {nlp['classes']} classes (data/demandes.csv)")
        print(f"   • Exactitude : {nlp['cv_accuracy']:.1%} en validation croisée, {nlp['model_accuracy']:.1%} sur "
              f"{nlp['test_known']} demandes de test rédigées à la main")
        print("   • Détail et matrice de confusion : python main.py --evaluation-nlp")
    print(f"\n{BOLD}Limites{RESET}")
    for limit in caps["limits"]:
        print(f"   • {limit}")
    print(f"\n{BOLD}Exemples{RESET}")
    for example in caps["examples"]:
        print(f'   python main.py "{example}"')


def print_nlp_evaluation():
    """Entraîne et évalue le modèle NLP de l'Analyste, puis enregistre l'évaluation."""
    print("Évaluation du modèle NLP de l'Analyste (validation croisée en cours)…")
    evaluation = models.save_request_evaluation()
    train, cv, holdout, test = evaluation["train"], evaluation["cv"], evaluation["holdout"], evaluation["test"]
    print(f"\n{BOLD}Dataset{RESET}       : {train['file']}, {train['requests']} demandes, {train['classes']} classes "
          f"({train['handwritten']} rédigées à la main, {train['generated']} générées)")
    print(f"Algorithme    : {evaluation['algorithm']}")
    print(f"\n{BOLD}Sur le dataset{RESET}")
    print(f"   Hold-out 80/20            {holdout['accuracy']:.1%}  ({holdout['train']} / {holdout['test']} demandes)")
    print(f"   Validation croisée        {cv['accuracy']:.1%}  ({cv['folds']} plis, écart-type {cv['std']:.1%})")
    print(f"\n{BOLD}Sur le jeu de test rédigé à la main{RESET}  ({test['file']}, jamais vu à l'entraînement)")
    print(f"   Modèle seul               {test['model_accuracy']:.1%}  ({test['model_correct']} / {test['known']})")
    print(f"   Décision de l'Analyste    {test['decision_accuracy']:.1%}  ({test['decision_correct']} / {test['requests']}, "
          f"dont {test['free']} sujets libres où le modèle doit s'abstenir)")
    print(f"\n{BOLD}Rappel par classe{RESET} (demandes correctement décidées)")
    for name, stats in test["per_class"].items():
        bar = "█" * stats["correct"] + "·" * (stats["total"] - stats["correct"])
        print(f"   {report.class_label(name):<16} {bar}  {stats['correct']}/{stats['total']}")
    print(f"\n{BOLD}Erreurs{RESET} (attendu -> décision)")
    for error in test["errors"]:
        print(f"   {report.class_label(error['expected'])} -> {report.class_label(error['predicted'])} : {error['text']}")
    page = Path("output") / "evaluation_nlp.html"
    page.parent.mkdir(exist_ok=True)
    page.write_text(report.nlp_page(evaluation), encoding="utf-8")
    print(f"\nÉvaluation enregistrée : {models.EVALUATION_FILE.resolve()}")
    print(f"Matrice de confusion   : {page.resolve()}")


def main():
    os.system("")  # active les couleurs ANSI sous Windows
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if "--capacites" in args:
        return print_capabilities()
    if "--evaluation-nlp" in args:
        return print_nlp_evaluation()
    sequential = "--sequential" in args
    request_args = [a for a in args if a != "--sequential"]
    request = " ".join(request_args) or "Créer une API de gestion des étudiants"

    workdir = Path("output") / (slug(request) or "projet")
    shutil.rmtree(workdir, ignore_errors=True)
    workdir.mkdir(parents=True)

    memory = SharedMemory(request, workdir)
    if sequential:
        stages = [Analyst(), DataScientist(), Architect(), Developer(), Tester(), Security(), DevOps()]
    else:
        stages = [Analyst(), DataScientist(), Architect(), Developer(), (Tester(), Security()), DevOps()]

    orchestrator = Orchestrator(stages)
    result = orchestrator.run(memory)

    if result["stopped"]:
        # Hors périmètre : aucun livrable ni score, mais une explication et des pistes.
        scope = memory.get("scope")
        print(f"\n{BOLD}Demande hors périmètre : aucun projet généré.{RESET}")
        for reason in scope["reasons"]:
            print(f"   • Non pris en charge : {reason['label']}. {reason['text']}")
        print("\nExemples de demandes prises en charge (liste complète : python main.py --capacites) :")
        for example in scope["suggestions"]:
            print(f'   python main.py "{example}"')
        return

    report.build(memory, result, workdir / "rapport.html")
    q = result["quality"]
    print(f"\n{BOLD}Score qualité : {q['score']}/100{RESET}  ({result['steps']} étapes, {result['reworks']} retours en arrière)")
    for k, v in q["criteria"].items():
        print(f"   {k:<36} {v}")
    understanding = memory.get("requirements")["understanding"]
    print(f"\n{BOLD}Compréhension de la demande : {understanding['level']}{RESET}  ({understanding['basis']})")
    for warning in understanding["warnings"]:
        print(f"   ! Non pris en charge : {warning['label']}. {warning['text']}")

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
