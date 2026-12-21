"""Noyau du système multi-agents : messages, mémoire partagée, agent de base, orchestrateur."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, asdict
from pathlib import Path
import threading

# --- Affichage console coloré -------------------------------------------------
COLORS = {
    "Orchestrateur": "\033[97m", "Analyste": "\033[96m", "DataScientist": "\033[36m",
    "Architecte": "\033[95m", "Développeur": "\033[94m", "Testeur": "\033[93m",
    "Sécurité": "\033[91m", "DevOps": "\033[92m",
}
RESET, BOLD, DIM = "\033[0m", "\033[1m", "\033[2m"
_PRINT_LOCK = threading.Lock()


def say(who: str, text: str) -> None:
    with _PRINT_LOCK:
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
    """Résultat d'un agent : OK (on passe au suivant), REWORK vers un agent cible, ou arrêt du pipeline."""
    ok: bool
    summary: str
    rework_to: str | None = None
    issues: list[str] = field(default_factory=list)
    stop: bool = False  # demande hors périmètre : rien ne sert de poursuivre


# --- Mémoire partagée (blackboard) --------------------------------------------
class SharedMemory:
    """Tableau noir commun : chaque agent y lit les artefacts des autres et y dépose les siens."""

    def __init__(self, request: str, workdir: Path):
        self.request = request
        self.workdir = workdir
        self._lock = threading.RLock()
        self.artifacts: dict[str, object] = {}
        self.messages: list[Message] = []
        self.feedback: dict[str, list[str]] = {}  # agent -> retours en attente

    def put(self, key: str, value: object) -> None:
        with self._lock:
            self.artifacts[key] = value

    def get(self, key: str, default=None):
        with self._lock:
            return self.artifacts.get(key, default)

    def post(self, msg: Message) -> None:
        with self._lock:
            self.messages.append(msg)

    def add_feedback(self, agent_name: str, issues: list[str]) -> None:
        with self._lock:
            self.feedback.setdefault(agent_name, []).extend(issues)

    def pop_feedback(self, agent_name: str) -> list[str]:
        with self._lock:
            return self.feedback.pop(agent_name, [])

    def save(self) -> None:
        with self._lock:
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

    def __init__(self, agents: list[Agent | tuple[Agent, ...] | list[Agent]], max_steps: int = 20):
        self.stages: list[tuple[Agent, ...]] = [
            tuple(stage) if isinstance(stage, (tuple, list)) else (stage,)
            for stage in agents
        ]
        self.agents: list[Agent] = [a for stage in self.stages for a in stage]
        self.index: dict[str, int] = {a.name: idx for idx, stage in enumerate(self.stages) for a in stage}
        self.max_steps = max_steps

    def _execute_one(self, memory: SharedMemory, agent: Agent, step_num: int):
        feedback = memory.pop_feedback(agent.name)
        memory.post(Message(self.name, agent.name, "TASK", f"Étape {step_num}: {agent.role}", {"feedback": feedback}))
        t0 = time.time()
        result = agent.run(memory, feedback)
        duration = time.time() - t0
        return agent, result, duration, step_num

    def _record_outcome(self, memory: SharedMemory, timeline: list[dict], agent: Agent, result: AgentResult,
                        duration: float, step_num: int, parallel: bool, group_id: int | None = None) -> None:
        entry = {
            "step": step_num, "agent": agent.name, "ok": result.ok, "summary": result.summary,
            "issues": result.issues, "rework_to": result.rework_to,
            "duration": round(duration, 3), "parallel": parallel,
        }
        if result.stop:
            entry["stop"] = True
        if group_id is not None:
            entry["parallel_group"] = group_id
        timeline.append(entry)
        if result.ok:
            memory.post(Message(agent.name, self.name, "RESULT", result.summary))
            say(agent.name, f"OK : {result.summary}")
        elif result.stop:
            memory.post(Message(agent.name, self.name, "INFO", result.summary, {"issues": result.issues}))
            with _PRINT_LOCK:
                print(f"{COLORS.get(agent.name, '')}{BOLD}[{agent.name:^13}]{RESET} ARRÊT : {result.summary}")
                for issue in result.issues:
                    print(f"{' ' * 16}• {issue}")
        else:
            target = result.rework_to
            memory.post(Message(agent.name, target, "REWORK", result.summary, {"issues": result.issues}))
            with _PRINT_LOCK:
                print(f"{COLORS.get(agent.name, '')}{BOLD}[{agent.name:^13}]{RESET} ÉCHEC : {result.summary} - renvoi à {BOLD}{target}{RESET}")
                for issue in result.issues:
                    print(f"{' ' * 16}• {issue}")

    def run(self, memory: SharedMemory) -> dict:
        say(self.name, f"{BOLD}Demande reçue :{RESET} « {memory.request} »")
        i, steps, reworks, parallel_group_id = 0, 0, 0, 0
        timeline = []
        stopped = None
        parallel_stats = {"groups": 0, "wall_time": 0.0, "sequential_time": 0.0, "time_saved": 0.0}

        while i < len(self.stages) and steps < self.max_steps:
            stage = self.stages[i]
            if len(stage) == 1:
                agent = stage[0]
                steps += 1
                has_fb = bool(memory.feedback.get(agent.name))
                say(self.name, f"{DIM}délègue à {agent.name}{' (avec retours)' if has_fb else ''}{RESET}")
                agent, result, duration, step_num = self._execute_one(memory, agent, steps)
                self._record_outcome(memory, timeline, agent, result, duration, step_num, parallel=False)
                if result.ok:
                    i += 1
                elif result.stop:
                    stopped = {"agent": agent.name, "summary": result.summary, "issues": result.issues}
                    break
                else:
                    reworks += 1
                    memory.add_feedback(result.rework_to, result.issues)
                    i = self.index[result.rework_to]
            else:
                parallel_group_id += 1
                step_nums = [steps + k + 1 for k in range(len(stage))]
                steps += len(stage)
                say(self.name, f"{DIM}délègue en parallèle à {' + '.join(a.name for a in stage)}{RESET}")
                t_wall_0 = time.time()
                with ThreadPoolExecutor(max_workers=len(stage)) as pool:
                    futures = [pool.submit(self._execute_one, memory, ag, sn) for ag, sn in zip(stage, step_nums)]
                    results = [f.result() for f in futures]
                wall = time.time() - t_wall_0
                seq = sum(d for _, _, d, _ in results)
                parallel_stats["groups"] += 1
                parallel_stats["wall_time"] += wall
                parallel_stats["sequential_time"] += seq
                parallel_stats["time_saved"] = max(0.0, parallel_stats["sequential_time"] - parallel_stats["wall_time"])

                failed = []
                for agent, result, duration, step_num in results:
                    self._record_outcome(memory, timeline, agent, result, duration, step_num,
                                         parallel=True, group_id=parallel_group_id)
                    if not result.ok:
                        failed.append((agent, result, duration, step_num))

                if failed:
                    reworks += 1
                    for _, result, _, _ in failed:
                        memory.add_feedback(result.rework_to, result.issues)
                    i = min(self.index[r.rework_to] for _, r, _, _ in failed)
                else:
                    i += 1

        for key in ("wall_time", "sequential_time", "time_saved"):
            parallel_stats[key] = round(parallel_stats[key], 3)

        # Pipeline arrêté : aucun livrable, donc aucun score (un 0/100 laisserait croire à un projet raté).
        quality = {"criteria": {}, "score": None} if stopped else self.evaluate(memory, reworks)
        memory.put("quality", quality)
        memory.put("timeline", timeline)
        memory.put("parallel_stats", parallel_stats)
        memory.save()
        return {"timeline": timeline, "quality": quality, "steps": steps, "reworks": reworks,
                "parallel_stats": parallel_stats, "stopped": stopped}

    @staticmethod
    def evaluate(memory: SharedMemory, reworks: int) -> dict:
        """Évaluation de la qualité finale du livrable (score sur 100)."""
        tests = memory.get("test_report", {})
        sec = memory.get("security_report", {})
        devops = memory.get("devops_report", {})
        reqs = memory.get("requirements", {})
        arch = memory.get("architecture", {})
        ml = memory.get("ml_model")

        total = tests.get("total", 0) or 1
        cov = min(15, round(15 * len(arch.get("endpoints", [])) / max(1, len(reqs.get("user_stories", [])))))

        if isinstance(ml, dict) and "metrics" in ml:
            reg = ml["metrics"].get("regression", {})
            clf = ml["metrics"].get("classification", {})
            r2 = reg.get("r2", 0.0)
            acc = clf.get("accuracy", 0.0)
            ml_score = 15 if (r2 >= 0.7 and acc >= 0.85) else (10 if (r2 >= 0.5 and acc >= 0.75) else (5 if r2 >= 0.3 else 0))
            crit = {
                "Tests réussis": round(35 * tests.get("passed", 0) / total),
                "Sécurité": max(0, 20 - 10 * len(sec.get("findings", []))),
                "Modèle ML": ml_score,
                "Couverture des besoins": cov,
                "Déploiement prêt": 10 if devops.get("ready") else 0,
                "Efficacité (peu d'allers-retours)": max(0, 5 - 2 * reworks),
            }
        else:
            crit = {
                "Tests réussis": round(40 * tests.get("passed", 0) / total),
                "Sécurité": max(0, 25 - 10 * len(sec.get("findings", []))),
                "Couverture des besoins": cov,
                "Déploiement prêt": 10 if devops.get("ready") else 0,
                "Efficacité (peu d'allers-retours)": max(0, 10 - 2 * reworks),
            }
        return {"criteria": crit, "score": sum(crit.values())}
