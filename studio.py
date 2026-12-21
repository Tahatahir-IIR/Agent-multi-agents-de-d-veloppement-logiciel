"""Studio web : décrire un projet dans le navigateur et suivre les agents en direct.

Lancer :  python studio.py      (ouvre http://127.0.0.1:8765)

Chaque demande exécute main.py dans un processus séparé : la sortie console des agents est
relayée dans la page, puis le résultat est lu dans output/<projet>/memory.json.
Le studio peut aussi démarrer l'API générée (app.py) sur un port libre pour la tester.
Il n'écoute que sur 127.0.0.1, car il lance des processus sur la machine.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from multiagent import knowledge, models
from multiagent import report as nlp_report
from multiagent.agents import slug

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
PAGE = ROOT / "web" / "index.html"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SLUG = re.compile(r"[a-z0-9_]{1,150}")
NUMBER = re.compile(r"[0-9]{1,9}")
MAX_REQUEST = 200
MAX_BODY = 4_000
# Lance app.py et le termine dès que son entrée standard se ferme, c'est-à-dire quand le studio
# s'arrête, même brutalement : aucune API ne reste orpheline en gardant son port et son data.db.
APP_LAUNCHER = (
    "import os, runpy, sys, threading\n"
    "threading.Thread(target=lambda: (sys.stdin.read(), os._exit(0)), daemon=True).start()\n"
    "runpy.run_path('app.py', run_name='__main__')\n"
)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def project_summary(name: str, port: int | None = None) -> dict | None:
    """Résumé d'un projet généré, lu dans son memory.json (None s'il n'existe pas)."""
    mem_path = OUTPUT / name / "memory.json"
    try:
        mem = json.loads(mem_path.read_text(encoding="utf-8"))
        modified = mem_path.stat().st_mtime
    except (OSError, ValueError):
        return None
    art = mem.get("artifacts", {})
    req = art.get("requirements") or {}
    timeline = art.get("timeline") or []
    quality = art.get("quality") or {}
    tests = art.get("test_report") or {}
    sec = art.get("security_report") or {}
    ml = art.get("ml_model")
    metrics = ml.get("metrics") if isinstance(ml, dict) else None
    scope = art.get("scope") or {}
    # Comme l'orchestrateur : un groupe parallèle en échec ne compte que pour un retour en arrière.
    reworks = {("groupe", s.get("parallel_group")) if s.get("parallel") else ("étape", s.get("step"))
               for s in timeline if not s.get("ok")}
    return {
        "slug": name,
        "request": mem.get("request", name),
        "entity": req.get("entity"),
        "resource": req.get("resource"),
        "method": (req.get("nlp") or {}).get("method"),
        "nlp": {key: (req.get("nlp") or {}).get(key) for key in ("predicted_domain", "confidence", "words", "rule")},
        "understanding": req.get("understanding"),
        # Demande hors périmètre : aucun livrable, seulement l'explication et des exemples.
        "stopped": {"reasons": scope.get("reasons") or [], "suggestions": scope.get("suggestions") or []}
        if scope.get("in_scope") is False else None,
        "endpoints": len((art.get("architecture") or {}).get("endpoints") or []),
        "score": quality.get("score"),
        "criteria": quality.get("criteria") or {},
        "steps": len(timeline),
        "reworks": len(reworks),
        "tests": [tests.get("passed", 0), tests.get("total", 0)],
        "security": [sec.get("checks", 0) - len(sec.get("findings") or []), sec.get("checks", 0)],
        "ml": {"r2": metrics["regression"]["r2"], "accuracy": metrics["classification"]["accuracy"]} if metrics else None,
        "modified": modified,
        "has_report": (OUTPUT / name / "rapport.html").is_file(),
        "site": {"kind": site.get("kind"), "title": site.get("title"), "orders": bool(site.get("features", {}).get("cart"))}
        if (site := (art.get("architecture") or {}).get("website")) else None,
        "port": port,
    }


class Job:
    """Une exécution de main.py et les lignes de console qu'elle a produites."""

    def __init__(self, job_id: int, request: str, sequential: bool):
        self.id, self.request, self.sequential = job_id, request, sequential
        self.slug = slug(request) or "projet"  # même dossier que main.py
        self.lines: list[str] = []
        self.status = "running"  # running | done | error
        self.started = time.time()
        self.ended: float | None = None
        self.proc: subprocess.Popen | None = None


class Studio:
    def __init__(self):
        self.lock = threading.Lock()
        self.app_lock = threading.Lock()  # un seul démarrage d'API à la fois
        self.jobs: dict[int, Job] = {}
        self.current: Job | None = None
        self.apps: dict[str, tuple[subprocess.Popen, int, str]] = {}  # projet -> (processus, port, jeton admin)

    # --- Génération -----------------------------------------------------------
    def start_job(self, request: str, sequential: bool) -> Job:
        with self.lock:
            if self.current and self.current.status == "running":
                raise RuntimeError("Une génération est déjà en cours")
            job = Job(len(self.jobs) + 1, request, sequential)
            self.jobs[job.id] = job
            self.current = job
        threading.Thread(target=self._run, args=(job,), daemon=True).start()
        return job

    def _run(self, job: Job) -> None:
        # Sous Windows, une API générée encore lancée verrouille son data.db
        # et empêcherait main.py de régénérer le dossier.
        self.stop_app(job.slug)
        cmd = [sys.executable, "-u", "main.py", *(["--sequential"] if job.sequential else []), job.request]
        try:
            job.proc = subprocess.Popen(
                cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            )
            for line in job.proc.stdout:
                with self.lock:
                    job.lines.append(ANSI.sub("", line.rstrip()))
            code = job.proc.wait()
        except (OSError, ValueError) as exc:
            with self.lock:
                job.lines.append(f"Impossible de lancer main.py : {exc}")
            code = -1
        done = code == 0 and project_summary(job.slug) is not None
        with self.lock:
            job.status = "done" if done else "error"
            job.ended = time.time()

    def job_state(self, job_id: int, since: int) -> dict | None:
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return None
            state = {
                "id": job.id, "request": job.request, "slug": job.slug, "status": job.status,
                "elapsed": round((job.ended or time.time()) - job.started, 1),
                "lines": job.lines[since:], "next": len(job.lines),
            }
        if state["status"] == "done":
            state["project"] = self.summary(job.slug)
        return state

    def projects(self) -> dict:
        names = [p.name for p in OUTPUT.iterdir() if p.is_dir() and SLUG.fullmatch(p.name)] if OUTPUT.is_dir() else []
        items = [s for name in names if (s := self.summary(name)) and not s["stopped"]]
        items.sort(key=lambda s: s["modified"], reverse=True)
        with self.lock:
            running = self.current.id if self.current and self.current.status == "running" else None
        return {"projects": items, "running_job": running}

    def summary(self, name: str) -> dict | None:
        item = project_summary(name, self.app_port(name))
        if item and item["site"] and item["site"]["orders"]:
            item["admin_token"] = self.app_token(name)
        return item

    # --- API générées ---------------------------------------------------------
    def app_port(self, name: str) -> int | None:
        with self.lock:
            app = self.apps.get(name)
            if app and app[0].poll() is None:
                return app[1]
            self.apps.pop(name, None)
            return None

    def app_token(self, name: str) -> str | None:
        with self.lock:
            app = self.apps.get(name)
            return app[2] if app and app[0].poll() is None else None

    def start_app(self, name: str) -> int:
        folder = OUTPUT / name
        with self.app_lock:
            port = self.app_port(name)
            if port:
                return port
            with self.lock:
                if self.current and self.current.status == "running" and self.current.slug == name:
                    raise RuntimeError("Ce projet est en cours de génération")
            if not (folder / "app.py").is_file():
                raise LookupError("Projet introuvable")
            port, token = free_port(), secrets.token_urlsafe(12)
            proc = subprocess.Popen(
                [sys.executable, "-c", APP_LAUNCHER], cwd=folder, stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                env=dict(os.environ, PORT=str(port), HOST="127.0.0.1", ADMIN_TOKEN=token, PYTHONIOENCODING="utf-8"),
            )
            deadline = time.time() + 10
            while proc.poll() is None and time.time() < deadline:
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                        pass
                except OSError:
                    time.sleep(0.15)
                    continue
                with self.lock:
                    self.apps[name] = (proc, port, token)
                return port
            proc.kill()
            raise RuntimeError("L'API générée n'a pas démarré")

    def stop_app(self, name: str) -> None:
        with self.lock:
            app = self.apps.pop(name, None)
        if app and app[0].poll() is None:
            app[0].terminate()
            try:
                app[0].wait(timeout=5)
            except subprocess.TimeoutExpired:
                app[0].kill()

    def shutdown(self) -> None:
        for name in list(self.apps):
            self.stop_app(name)
        job = self.current
        if job and job.proc and job.proc.poll() is None:
            job.proc.terminate()


class Handler(BaseHTTPRequestHandler):
    studio: Studio = None

    def log_message(self, *args):  # silencieux
        pass

    def _send(self, code: int, payload, content_type: str = "application/json; charset=utf-8") -> None:
        body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _trusted(self) -> bool:
        """Refuse les autres sites (Origin) et le DNS rebinding (Host) : le studio lance des processus."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {"http://" + h for h in hosts})

    def do_GET(self):
        if not self._trusted():
            return self._send(403, {"error": "Accès refusé"})
        url = urlsplit(self.path)
        parts = [p for p in url.path.split("/") if p]
        if not parts:
            try:
                return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            except OSError:
                return self._send(500, {"error": "web/index.html introuvable"})
        if parts == ["api", "projects"]:
            return self._send(200, self.studio.projects())
        if parts == ["api", "capabilities"]:
            return self._send(200, knowledge.capabilities())
        if parts == ["nlp"]:  # évaluation du modèle NLP de l'Analyste (matrice de confusion)
            page = nlp_report.nlp_page(models.request_evaluation())
            return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")
        if len(parts) == 3 and parts[:2] == ["api", "jobs"] and NUMBER.fullmatch(parts[2]):
            since = parse_qs(url.query).get("since", ["0"])[0]
            state = self.studio.job_state(int(parts[2]), int(since) if NUMBER.fullmatch(since) else 0)
            return self._send(200, state) if state else self._send(404, {"error": "Génération inconnue"})
        if len(parts) == 3 and parts[0] == "output" and SLUG.fullmatch(parts[1]) and parts[2] == "rapport.html":
            report = OUTPUT / parts[1] / "rapport.html"
            if report.is_file():
                return self._send(200, report.read_bytes(), "text/html; charset=utf-8")
        return self._send(404, {"error": "Introuvable"})

    def do_POST(self):
        if not self._trusted():
            return self._send(403, {"error": "Accès refusé"})
        if self.headers.get_content_type() != "application/json":
            return self._send(415, {"error": "Un corps JSON est attendu"})
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            return self._send(413, {"error": "Requête trop volumineuse"})
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, RecursionError):
            return self._send(400, {"error": "JSON invalide"})
        if not isinstance(data, dict):
            return self._send(400, {"error": "Un objet JSON est attendu"})

        parts = [p for p in urlsplit(self.path).path.split("/") if p]
        if parts == ["api", "run"]:
            request = data.get("request")
            if not isinstance(request, str):
                return self._send(400, {"error": "Décrivez le projet à créer"})
            request = " ".join("".join(ch if ch.isprintable() else " " for ch in request).split())
            if not request:
                return self._send(400, {"error": "Décrivez le projet à créer"})
            if len(request) > MAX_REQUEST:
                return self._send(400, {"error": f"Demande trop longue ({MAX_REQUEST} caractères au plus)"})
            try:
                job = self.studio.start_job(request, data.get("sequential") is True)
            except RuntimeError as exc:
                return self._send(409, {"error": str(exc)})
            return self._send(202, {"job": job.id, "slug": job.slug})
        if len(parts) == 4 and parts[:2] == ["api", "projects"] and SLUG.fullmatch(parts[2]) and parts[3] in ("start", "stop"):
            if parts[3] == "stop":
                self.studio.stop_app(parts[2])
                return self._send(200, {"port": None})
            try:
                return self._send(200, {"port": self.studio.start_app(parts[2])})
            except LookupError as exc:
                return self._send(404, {"error": str(exc)})
            except RuntimeError as exc:
                return self._send(409, {"error": str(exc)})
        return self._send(404, {"error": "Introuvable"})


def main():
    os.system("")  # active les couleurs ANSI sous Windows
    sys.stdout.reconfigure(encoding="utf-8")
    port = int(os.environ.get("STUDIO_PORT", 8765))
    studio = Studio()
    Handler.studio = studio
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as exc:
        sys.exit(f"Port {port} indisponible ({exc}). Choisissez-en un autre : STUDIO_PORT=8766 python studio.py")
    url = f"http://127.0.0.1:{port}/"
    print(f"Studio multi-agents : {url}   (Ctrl+C pour arrêter)")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        studio.shutdown()


if __name__ == "__main__":
    main()
