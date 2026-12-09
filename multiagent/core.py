"""Noyau du système multi-agents : messages, mémoire partagée, agent de base, orchestrateur."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

# --- Affichage console coloré -------------------------------------------------
COLORS = {
    "Orchestrateur": "\033[97m", "Analyste": "\033[96m", "Architecte": "\033[95m",
    "Développeur": "\033[94m", "Testeur": "\033[93m", "Sécurité": "\033[91m", "DevOps": "\033[92m",
}
RESET, BOLD, DIM = "\033[0m", "\033[1m", "\033[2m"


def say(who: str, text: str) -> None:
    print(f"{COLORS.get(who, '')}{BOLD}[{who:^13}]{RESET} {text}")


# --- Protocole de communication -----------------------------------------------
@dataclass
class Message:
    """Message échangé entre agents. type ∈ {TASK, RESULT, REWORK, INFO}."""
    sender: str
    receiver: str
    type: str
    content: str
    data: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


@dataclass
class AgentResult:
    """Résultat d'un agent : soit OK (on passe au suivant), soit REWORK vers un agent cible."""
    ok: bool
    summary: str
    rework_to: str | None = None
    issues: list[str] = field(default_factory=list)


# --- Mémoire partagée (blackboard) --------------------------------------------
class SharedMemory:
    """Tableau noir commun : chaque agent y lit les artefacts des autres et y dépose les siens."""

    def __init__(self, request: str, workdir: Path):
        self.request = request
        self.workdir = workdir
        self.artifacts: dict[str, object] = {}
        self.messages: list[Message] = []
        self.feedback: dict[str, list[str]] = {}  # agent -> retours en attente

    def put(self, key: str, value: object) -> None:
        self.artifacts[key] = value

    def get(self, key: str, default=None):
        return self.artifacts.get(key, default)

    def post(self, msg: Message) -> None:
        self.messages.append(msg)

    def save(self) -> None:
        dump = {
            "request": self.request,
            "artifacts": {k: v for k, v in self.artifacts.items() if k != "files"},
            "messages": [asdict(m) for m in self.messages],
        }
        (self.workdir / "memory.json").write_text(json.dumps(dump, indent=2, ensure_ascii=False), encoding="utf-8")


# --- Agent de base ------------------------------------------------------------
class Agent:
    name = "Agent"
    role = ""

    def run(self, memory: SharedMemory, feedback: list[str]) -> AgentResult:
        raise NotImplementedError


# --- Orchestrateur ------------------------------------------------------------
class Orchestrator:
    """Supervise le pipeline, route les messages et gère les retours en arrière."""

    name = "Orchestrateur"

    def __init__(self, agents: list[Agent], max_steps: int = 20):
        self.agents = agents
        self.index = {a.name: i for i, a in enumerate(agents)}
        self.max_steps = max_steps

    def run(self, memory: SharedMemory) -> dict:
        say(self.name, f"{BOLD}Demande reçue :{RESET} « {memory.request} »")
        i, steps, reworks = 0, 0, 0
        timeline = []
        while i < len(self.agents) and steps < self.max_steps:
            agent = self.agents[i]
            steps += 1
            feedback = memory.feedback.pop(agent.name, [])
            memory.post(Message(self.name, agent.name, "TASK", f"Étape {steps}: {agent.role}", {"feedback": feedback}))
            say(self.name, f"{DIM}délègue à {agent.name}{' (avec retours)' if feedback else ''}{RESET}")

            t0 = time.time()
            result = agent.run(memory, feedback)
            duration = time.time() - t0

            timeline.append({"step": steps, "agent": agent.name, "ok": result.ok, "summary": result.summary,
                             "issues": result.issues, "rework_to": result.rework_to, "duration": round(duration, 2)})
            if result.ok:
                memory.post(Message(agent.name, self.name, "RESULT", result.summary))
                say(agent.name, f"OK : {result.summary}")
                i += 1
            else:
                reworks += 1
                target = result.rework_to
                memory.post(Message(agent.name, target, "REWORK", result.summary, {"issues": result.issues}))
                say(agent.name, f"ÉCHEC : {result.summary} - renvoi à {BOLD}{target}{RESET}")
                for issue in result.issues:
                    print(f"{' ' * 16}• {issue}")
                memory.feedback.setdefault(target, []).extend(result.issues)
                i = self.index[target]

        quality = self.evaluate(memory, reworks)
        memory.put("quality", quality)
        memory.put("timeline", timeline)
        memory.save()
        return {"timeline": timeline, "quality": quality, "steps": steps, "reworks": reworks}

    @staticmethod
    def evaluate(memory: SharedMemory, reworks: int) -> dict:
        """Évaluation de la qualité finale du livrable (score sur 100)."""
        tests = memory.get("test_report", {})
        sec = memory.get("security_report", {})
        devops = memory.get("devops_report", {})
        reqs = memory.get("requirements", {})
        arch = memory.get("architecture", {})

        total = tests.get("total", 0) or 1
        crit = {
            "Tests réussis": round(40 * tests.get("passed", 0) / total),
            "Sécurité": max(0, 25 - 10 * len(sec.get("findings", []))),
            "Couverture des besoins": round(15 * len(arch.get("endpoints", [])) / max(1, len(reqs.get("user_stories", [])))),
            "Déploiement prêt": 10 if devops.get("ready") else 0,
            "Efficacité (peu d'allers-retours)": max(0, 10 - 2 * reworks),
        }
        crit["Couverture des besoins"] = min(15, crit["Couverture des besoins"])
        return {"criteria": crit, "score": sum(crit.values())}
