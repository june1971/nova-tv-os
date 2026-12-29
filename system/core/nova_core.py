from flask import Flask, jsonify, send_from_directory, abort, request
from datetime import datetime
from pathlib import Path
import json
import os
from werkzeug.utils import safe_join
import re

import sys

NOVA_PROJECT_ROOT = str(Path(__file__).resolve().parents[2])
if NOVA_PROJECT_ROOT not in sys.path:
    sys.path.insert(0, NOVA_PROJECT_ROOT)

from system.sdk.media.player import player
from system.sdk.input.remote_input import remote_input

NOVA_ROOT = Path("/opt/nova-tv-os")
INSTALLED_APPS_DIR = NOVA_ROOT / "apps" / "installed"
SDK_UI_DIR = NOVA_ROOT / "system" / "sdk" / "ui"
PACKAGE_REGISTRY = NOVA_ROOT / "system" / "package-manager" / "data" / "installed.json"

APP_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")

app = Flask(__name__)

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response

NOVA_VERSION = "0.1.0"
NOVA_NAME = "Nova TV OS"

# Registro applicazioni
DATA_DIR = Path(__file__).resolve().parent / "data"
REGISTRY_FILE = DATA_DIR / "apps.json"

APP_CATALOG = [
    {
        "id": "raiplay",
        "name": "RaiPlay",
        "description": "Film, serie e dirette Rai",
        "url": "https://www.raiplay.it/"
    },
    {
        "id": "mediaset",
        "name": "Mediaset Infinity",
        "description": "Film, serie e programmi Mediaset",
        "url": "https://mediasetinfinity.mediaset.it/"
    },
    {
        "id": "paramount",
        "name": "Paramount+",
        "description": "Film e serie Paramount",
        "url": "https://www.paramountplus.com/"
    },
    {
        "id": "prime-video",
        "name": "Prime Video",
        "description": "Film e serie Amazon",
        "url": "https://www.primevideo.com/"
    },
    {
        "id": "netflix",
        "name": "Netflix",
        "description": "Film e serie TV",
        "url": "https://www.netflix.com/"
    },
    {
        "id": "disney",
        "name": "Disney+",
        "description": "Film e serie Disney",
        "url": "https://www.disneyplus.com/"
    }
]

# App già presenti nel launcher attuale
DEFAULT_INSTALLED = [
    "raiplay",
    "prime-video",
    "paramount",
    "netflix",
    "disney"
]


def load_registry():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not REGISTRY_FILE.exists():
        save_registry(DEFAULT_INSTALLED)

    try:
        data = json.loads(REGISTRY_FILE.read_text())
        return data.get("installed", [])
    except (OSError, ValueError):
        return DEFAULT_INSTALLED.copy()


def save_registry(installed):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary_file = REGISTRY_FILE.with_suffix(".tmp")

    temporary_file.write_text(json.dumps({
        "installed": installed
    }, indent=2))

    temporary_file.replace(REGISTRY_FILE)


@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to Nova TV OS",
        "core": NOVA_VERSION
    })


@app.route("/api/status")
def status():
    return jsonify({
        "name": NOVA_NAME,
        "version": NOVA_VERSION,
        "platform": "Khadas Edge-V",
        "architecture": "ARM64",
        "status": "running",
        "time": datetime.now().isoformat()
    })


@app.route("/api/system")
def system():
    with open("/proc/uptime") as uptime_file:
        uptime = uptime_file.read().split()[0]

    return jsonify({
        "hostname": os.uname().nodename,
        "kernel": os.uname().release,
        "architecture": os.uname().machine,
        "uptime": uptime
    })


# API originale, mantenuta per compatibilità
@app.route("/api/apps")
def apps():
    return jsonify([
        {"id": "media", "name": "Media", "status": "available"},
        {"id": "store", "name": "App Store", "status": "development"},
        {"id": "network", "name": "Network", "status": "available"},
        {"id": "settings", "name": "Settings", "status": "development"}
    ])


# Catalogo completo dello Store
@app.route("/api/app-manager/catalog")
def app_catalog():
    installed = load_registry()

    result = []
    for app_info in APP_CATALOG:
        item = app_info.copy()
        item["installed"] = item["id"] in installed
        result.append(item)

    return jsonify(result)


# Elenco delle app installate
@app.route("/api/app-manager/installed")
def installed_apps():
    installed = load_registry()

    return jsonify([
        app_info for app_info in APP_CATALOG
        if app_info["id"] in installed
    ])


# Registrazione installazione
@app.route("/api/app-manager/install/<app_id>", methods=["POST"])
def install_app(app_id):
    if not any(item["id"] == app_id for item in APP_CATALOG):
        return jsonify({"error": "App non trovata"}), 404

    installed = load_registry()

    if app_id not in installed:
        installed.append(app_id)
        save_registry(installed)

    return jsonify({
        "message": "Applicazione registrata",
        "id": app_id,
        "installed": True
    })


# Registrazione disinstallazione
@app.route("/api/app-manager/uninstall/<app_id>", methods=["POST"])
def uninstall_app(app_id):
    if not any(item["id"] == app_id for item in APP_CATALOG):
        return jsonify({"error": "App non trovata"}), 404

    installed = load_registry()

    if app_id in installed:
        installed.remove(app_id)
        save_registry(installed)

    return jsonify({
        "message": "Applicazione rimossa dal registro",
        "id": app_id,
        "installed": False
    })

# Applicazioni realmente installate tramite Nova Package Manager
@app.route("/api/package-manager/installed")
def package_manager_installed():
    if not PACKAGE_REGISTRY.exists():
        return jsonify({"installed": []})

    try:
        data = json.loads(PACKAGE_REGISTRY.read_text())
        result = []

        for app_id, info in data.items():
            result.append({
                "id": app_id,
                "name": info.get("name", app_id),
                "version": info.get("version"),
                "architecture": info.get("architecture")
            })

        return jsonify({"installed": result})

    except (OSError, ValueError):
        return jsonify({"error": "Registro applicazioni non leggibile"}), 500


# Apertura delle applicazioni installate
@app.route("/installed-apps/<app_id>/")
@app.route("/installed-apps/<app_id>/<path:filename>")
def serve_installed_app(app_id, filename="index.html"):
    if not APP_ID_PATTERN.fullmatch(app_id):
        abort(404)

    registry = {}
    if PACKAGE_REGISTRY.exists():
        try:
            registry = json.loads(PACKAGE_REGISTRY.read_text())
        except (OSError, ValueError):
            abort(500)

    if app_id not in registry:
        abort(404)

    app_directory = INSTALLED_APPS_DIR / app_id

    if not app_directory.is_dir():
        abort(404)

    safe_path = safe_join(str(app_directory), filename)

    if safe_path is None:
        abort(404)

    return send_from_directory(app_directory, filename)


# Nova TV UI SDK - moduli pubblici per le applicazioni installate
@app.route("/sdk/ui/<path:filename>")
def serve_nova_ui_sdk(filename):
    allowed_files = {
        "remote.js",
        "focus.js",
        "navigation.js",
        "app-bridge.js",
        "index.js",
        "media.js",
    }

    if filename not in allowed_files:
        abort(404)

    return send_from_directory(
        SDK_UI_DIR,
        filename,
        mimetype="text/javascript"
    )




# Nova TV Remote Input SDK
@app.route("/api/remote/events")
def remote_events():
    import json
    from flask import Response, stream_with_context

    channel = remote_input.subscribe()

    def generate():
        try:
            yield "retry: 2000\n\n"

            while True:
                event = channel.get()
                yield "data: " + json.dumps(event) + "\n\n"
        finally:
            remote_input.unsubscribe(channel)

    response = Response(
        stream_with_context(generate()),
        mimetype="text/event-stream"
    )
    response.headers["Cache-Control"] = "no-cache"
    response.headers["X-Accel-Buffering"] = "no"
    return response


@app.route("/api/remote/status")
def remote_status():
    return jsonify({
        "device": "/dev/input/by-path/platform-ir-receiver-event",
        "running": bool(
            remote_input.thread and remote_input.thread.is_alive()
        ),
        "error": remote_input.last_error
    })


# Libreria video per il player del browser
MEDIA_DIR = NOVA_ROOT / "media"

@app.route("/api/library")
def media_library():
    MEDIA_DIR.mkdir(exist_ok=True)
    return jsonify(sorted(
        p.name for p in MEDIA_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in (".mp4", ".m4v", ".webm")
    ))

@app.route("/media-files/<path:filename>")
def media_file(filename):
    return send_from_directory(MEDIA_DIR, filename, conditional=True)


# Nova TV Media SDK
@app.route("/api/media/open", methods=["POST"])
def media_open():
    try:
        data = request.get_json(silent=True) or {}
        return jsonify(player.open(data.get("url")))
    except (ValueError, RuntimeError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/media/play", methods=["POST"])
def media_play():
    try:
        return jsonify(player.play())
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/media/pause", methods=["POST"])
def media_pause():
    try:
        return jsonify(player.pause())
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/media/stop", methods=["POST"])
def media_stop():
    try:
        return jsonify(player.stop())
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/media/seek", methods=["POST"])
def media_seek():
    try:
        data = request.get_json(silent=True) or {}
        return jsonify(player.seek(data.get("position", 0)))
    except (ValueError, TypeError, RuntimeError) as error:
        return jsonify({"error": str(error)}), 400


@app.route("/api/media/status")
def media_status():
    return jsonify(player.status())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8090)
