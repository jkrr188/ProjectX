"""ProjektX – lokaler KI-Builder für Websites, Python- und C-Programme.

Start:
    pip install -r requirements.txt
    python app.py            -> http://127.0.0.1:5000

Konfiguration über Umgebungsvariablen:
    PROJEKTX_MODEL=qwen2.5-coder   PROJEKTX_NUM_CTX=16384
    PROJEKTX_PORT=5000             PROJEKTX_DEBUG=1
    PROJEKTX_RUN_TIMEOUT=10        PROJEKTX_WORKSPACE=/pfad/zum/ordner
    PROJEKTX_ALLOWED_HOSTS=meinpc.local   (zusätzliche erlaubte Hostnamen)
    PROJEKTX_PLAYGROUND_URL=http://127.0.0.1:8000/   (Code-Playground, siehe playground/)
"""

from __future__ import annotations

import json
import os
import threading
from functools import wraps
from pathlib import Path

from flask import Flask, Response, abort, jsonify, render_template, request

from design import STYLES
from inspiration import InspirationError, build_brief
from nlp_processor import MODEL, extract_code, stream_generate
from plugins import LIBRARIES, PLUGINS, get_plugin
from workspace import Workspace

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = Path(os.environ.get("PROJEKTX_WORKSPACE", BASE_DIR / "workspace"))

# Sandbox für "In neuem Tab öffnen": Skripte ja, aber eigener (opaker) Origin,
# damit generierter Code nicht auf die API dieser App zugreifen kann.
PREVIEW_CSP = "sandbox allow-scripts allow-forms allow-modals allow-popups allow-downloads"

# Schutz gegen DNS-Rebinding: Eine fremde Webseite kann ihren Domainnamen auf
# 127.0.0.1 zeigen lassen und dann "same-origin" auf diese App zugreifen –
# inklusive /api/run. Deshalb nur Anfragen mit lokalem Host-Header annehmen.
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"} | {
    h.strip().lower() for h in os.environ.get("PROJEKTX_ALLOWED_HOSTS", "").split(",") if h.strip()
}

app = Flask(__name__)
_locks = {key: threading.Lock() for key in PLUGINS}


def _hostname(host: str) -> str:
    """'localhost:5000' -> 'localhost', '[::1]:5000' -> '::1'."""
    host = host.strip().lower()
    if host.startswith("["):
        return host[1 : host.find("]")] if "]" in host else host
    return host.rsplit(":", 1)[0] if host.count(":") == 1 else host


@app.before_request
def _check_host():
    if _hostname(request.host) not in ALLOWED_HOSTS:
        abort(403, description="Unerlaubter Host-Header.")


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------


def _workspace(mode: str | None):
    plugin = get_plugin(mode)
    if plugin is None:
        abort(404, description=f"Unbekannter Modus: {mode!r}")
    return plugin, Workspace(WORKSPACE_ROOT, plugin)


def api_post(view):
    """Nur JSON-Requests mit eigenem Header – blockt Formulare/Fetches aus generierten Seiten."""

    @wraps(view)
    def wrapper(*args, **kwargs):
        if request.headers.get("X-ProjektX") != "1" or not request.is_json:
            abort(403)
        return view(*args, **kwargs)

    return wrapper


def _busy(plugin) -> bool:
    return _locks[plugin.key].locked()


def _event(kind: str, **data) -> str:
    return json.dumps({"type": kind, **data}, ensure_ascii=False) + "\n"


def _state(plugin, ws: Workspace) -> dict:
    return {"mode": plugin.key, "version": ws.version(), "code": ws.current(), "history": ws.history()}


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
def _json_error(err):
    if request.path.startswith("/api/"):
        return jsonify(error=getattr(err, "description", str(err))), err.code
    return err


# ---------------------------------------------------------------------------
# Seiten
# ---------------------------------------------------------------------------


@app.get("/")
def index():
    config = {
        "model": MODEL,
        "plugins": [p.public() for p in PLUGINS.values()],
        "libraries": [{"key": l.key, "label": l.label} for l in LIBRARIES.values()],
        "styles": [{"key": s.key, "label": s.label, "summary": s.summary} for s in STYLES.values()],
        "playground": os.environ.get("PROJEKTX_PLAYGROUND_URL", "http://127.0.0.1:8000/"),
    }
    return render_template("index.html", config=config)


@app.get("/preview/<mode>")
def preview(mode):
    plugin, ws = _workspace(mode)
    if plugin.preview != "html":
        abort(404)
    code = ws.current() or "<p style='font-family:sans-serif;padding:2rem'>Noch nichts generiert.</p>"
    return Response(code, mimetype="text/html", headers={"Content-Security-Policy": PREVIEW_CSP})


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


@app.get("/api/state")
def state():
    plugin, ws = _workspace(request.args.get("mode"))
    return jsonify(_state(plugin, ws))


@app.post("/api/generate")
@api_post
def generate():
    data = request.get_json(silent=True) or {}
    plugin, ws = _workspace(data.get("mode"))

    prompt = str(data.get("prompt", "")).strip()
    if not prompt:
        return jsonify(error="Der Prompt ist leer."), 400

    libraries, style, inspiration_url = [], None, ""
    if plugin.supports_libraries:
        libraries = [k for k in data.get("libraries", []) if k in LIBRARIES]
        style = data.get("style") if data.get("style") in STYLES else None
        inspiration_url = str(data.get("inspiration") or "").strip()

    lock = _locks[plugin.key]
    if not lock.acquire(blocking=False):
        return jsonify(error="In diesem Modus läuft schon eine Generierung."), 409

    existing = ws.current()
    history = [e["prompt"] for e in ws.history() if e.get("kind") == "ai"][-5:]

    def events():
        try:
            brief = ""
            if inspiration_url:
                yield _event("status", text=f"Hole Inspiration von {inspiration_url} …")
                try:
                    brief = build_brief(inspiration_url)
                    yield _event("inspiration", brief=brief)
                except InspirationError as exc:
                    yield _event("warning", text=f"Inspiration übersprungen: {exc}")

            parts = []
            for piece in stream_generate(plugin, prompt, existing, libraries, history, style, brief):
                parts.append(piece)
                yield _event("chunk", text=piece)

            code = extract_code("".join(parts), plugin)
            if not code.strip():
                raise ValueError("Das Modell hat keinen brauchbaren Code zurückgegeben.")

            version = ws.save(code, prompt)
            yield _event("done", version=version, code=code)
        except Exception as exc:  # Fehler an die UI weitergeben statt 500
            yield _event("error", message=f"{type(exc).__name__}: {exc}")

    response = Response(
        events(),
        mimetype="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
    # Wird auch aufgerufen, wenn der Browser die Verbindung abbricht (Stopp-Button).
    response.call_on_close(lock.release)
    return response


@app.post("/api/save")
@api_post
def save():
    data = request.get_json(silent=True) or {}
    plugin, ws = _workspace(data.get("mode"))
    if _busy(plugin):
        return jsonify(error="Gerade läuft eine Generierung – bitte kurz warten."), 409
    code = str(data.get("code", ""))
    if not code.strip():
        return jsonify(error="Leerer Code wird nicht gespeichert."), 400
    ws.save(code if code.endswith("\n") else code + "\n", "Manuell bearbeitet", kind="manual")
    return jsonify(_state(plugin, ws))


@app.post("/api/undo")
@api_post
def undo():
    plugin, ws = _workspace((request.get_json(silent=True) or {}).get("mode"))
    if _busy(plugin):
        return jsonify(error="Gerade läuft eine Generierung – bitte kurz warten."), 409
    ws.undo()
    return jsonify(_state(plugin, ws))


@app.post("/api/reset")
@api_post
def reset():
    plugin, ws = _workspace((request.get_json(silent=True) or {}).get("mode"))
    if _busy(plugin):
        return jsonify(error="Gerade läuft eine Generierung – bitte kurz warten."), 409
    ws.reset()
    return jsonify(_state(plugin, ws))


@app.post("/api/run")
@api_post
def run():
    data = request.get_json(silent=True) or {}
    plugin, ws = _workspace(data.get("mode"))
    if plugin.runner is None:
        return jsonify(error=f"Der Modus {plugin.label} kann nicht ausgeführt werden."), 400

    # Ungespeicherter Code aus dem Editor hat Vorrang, sonst die aktuelle Version.
    code = data.get("code") or ws.current()
    if not str(code).strip():
        return jsonify(error="Es gibt noch keinen Code zum Ausführen."), 400

    return jsonify(plugin.runner(str(code), str(data.get("stdin", ""))))


@app.get("/api/download")
def download():
    plugin, ws = _workspace(request.args.get("mode"))
    code = ws.current()
    if not code:
        abort(404, description="Noch nichts zum Herunterladen.")
    filename = f"projektx-{plugin.key}-v{ws.version()}{plugin.extension}"
    return Response(
        code,
        mimetype=plugin.mimetype,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


if __name__ == "__main__":
    debug = os.environ.get("PROJEKTX_DEBUG") == "1"
    app.run(
        host="127.0.0.1",  # nur lokal erreichbar – /api/run führt Code aus!
        port=int(os.environ.get("PROJEKTX_PORT", "5000")),
        debug=debug,
        threaded=True,
        # Sonst startet der Debug-Reloader neu, sobald eine .py-Version gespeichert wird.
        exclude_patterns=[str(WORKSPACE_ROOT / "*")] if debug else None,
    )
