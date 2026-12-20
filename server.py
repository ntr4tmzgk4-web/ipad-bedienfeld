"""iPad-Bedienfeld: kleiner Webserver, der Knöpfe auf dem iPad mit Aktionen auf dem PC verbindet.

Start: im Hintergrund über tray.py (Autostart, siehe einrichten.bat) oder sichtbar über start.bat
Knöpfe stehen in widgets.json, die Aktionen dazu in actions.py.
Änderungen an diesen beiden Dateien gelten sofort, ein Neuladen der Seite auf dem iPad reicht.
"""

import hmac
import importlib
import json
import secrets
import socket
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import actions

BASE = Path(__file__).resolve().parent
CONFIG_FILE = BASE / "config.json"
WIDGETS_FILE = BASE / "widgets.json"
ACTIONS_FILE = BASE / "actions.py"
STATIC = BASE / "static"

# Nur diese Dateien werden ausgeliefert (kein Zugriff auf andere Dateien des PCs).
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/manifest.json": ("manifest.json", "application/manifest+json"),
    "/icon.png": ("icon.png", "image/png"),
    "/wallpaper.jpg": ("wallpaper.jpg", "image/jpeg"),
}

_reload_lock = threading.Lock()
_actions_mtime = ACTIONS_FILE.stat().st_mtime


def load_config():
    """config.json lesen. Beim ersten Start wird eine zufällige PIN angelegt."""
    cfg = {}
    if CONFIG_FILE.exists():
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    changed = False
    if not cfg.get("pin"):
        cfg["pin"] = f"{secrets.randbelow(10**6):06d}"
        changed = True
    if "port" not in cfg:
        cfg["port"] = 8765
        changed = True
    if changed:
        CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return cfg


_mixer_mtime = None


def get_mixer():
    """mixer.py laden und bei Änderungen neu laden (kein Neustart nötig)."""
    global _mixer_mtime
    import mixer
    mtime = (BASE / "mixer.py").stat().st_mtime
    with _reload_lock:
        if _mixer_mtime is not None and mtime != _mixer_mtime:
            importlib.reload(mixer)
            print("mixer.py neu geladen")
        _mixer_mtime = mtime
    return mixer


def load_widgets():
    return json.loads(WIDGETS_FILE.read_text(encoding="utf-8"))


def reload_actions_if_changed():
    """actions.py neu laden, wenn die Datei geändert wurde. So braucht es keinen Neustart."""
    global _actions_mtime
    with _reload_lock:
        mtime = ACTIONS_FILE.stat().st_mtime
        if mtime != _actions_mtime:
            importlib.reload(actions)
            _actions_mtime = mtime
            print("actions.py neu geladen")


def local_ip():
    """IP-Adresse des PCs im Heimnetz herausfinden (es wird nichts gesendet)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.1.1", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


CONFIG = load_config()


class Handler(BaseHTTPRequestHandler):
    server_version = "Bedienfeld"

    def log_message(self, fmt, *args):
        # Nur Aktionen ins Fenster schreiben, nicht jede Anfrage.
        pass

    def _json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _pin_ok(self):
        given = self.headers.get("X-PIN", "")
        return hmac.compare_digest(given.encode(), str(CONFIG["pin"]).encode())

    def do_GET(self):
        path = self.path.split("?", 1)[0]

        if path in STATIC_FILES:
            name, ctype = STATIC_FILES[path]
            if not (STATIC / name).exists():
                return self._json(404, {"ok": False, "error": "Nicht gefunden"})
            body = (STATIC / name).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/api/mixer":
            if not self._pin_ok():
                return self._json(401, {"ok": False, "error": "Falsche PIN"})
            try:
                return self._json(200, {"ok": True, **get_mixer().get_state()})
            except ImportError:
                return self._json(500, {"ok": False, "error": "pycaw fehlt: einrichten.bat noch einmal starten"})
            except Exception as e:
                traceback.print_exc()
                return self._json(500, {"ok": False, "error": str(e)})

        if path == "/api/widgets":
            if not self._pin_ok():
                return self._json(401, {"ok": False, "error": "Falsche PIN"})
            try:
                return self._json(200, load_widgets())
            except Exception as e:  # z. B. Tippfehler in widgets.json
                return self._json(500, {"ok": False, "error": f"widgets.json fehlerhaft: {e}"})

        self._json(404, {"ok": False, "error": "Nicht gefunden"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/pin":
            return self._change_pin()
        if path == "/api/mixer":
            return self._mixer_set()
        if not path.startswith("/api/action/"):
            return self._json(404, {"ok": False, "error": "Nicht gefunden"})
        if not self._pin_ok():
            return self._json(401, {"ok": False, "error": "Falsche PIN"})

        widget_id = path[len("/api/action/"):]
        try:
            widgets = load_widgets().get("widgets", [])
            widget = next((w for w in widgets if w.get("id") == widget_id), None)
            if widget is None:
                return self._json(404, {"ok": False, "error": f"Knopf '{widget_id}' gibt es nicht"})

            long_press = "long=1" in (self.path.split("?", 1)[1] if "?" in self.path else "")
            if long_press:
                action_name = widget.get("long_action")
                params = widget.get("long_params", {})
                if not action_name:
                    return self._json(400, {"ok": False, "error": "Für diesen Knopf ist kein langes Drücken eingestellt"})
            else:
                action_name = widget.get("action")
                params = widget.get("params", {})

            reload_actions_if_changed()
            func = actions.REGISTRY.get(action_name)
            if func is None:
                return self._json(400, {"ok": False, "error": f"Aktion '{action_name}' fehlt in actions.py"})

            result = func(**params)
            print(f"OK   {widget.get('label', widget_id)}{' (lang)' if long_press else ''}")
            return self._json(200, {"ok": True, "result": result})
        except Exception as e:
            print(f"FEHLER {widget_id}: {e}")
            traceback.print_exc()
            return self._json(500, {"ok": False, "error": str(e)})


_pin_lock = threading.Lock()


def save_config():
    CONFIG_FILE.write_text(json.dumps(CONFIG, indent=2), encoding="utf-8")


def _change_pin_impl(handler):
    if not handler._pin_ok():
        return handler._json(401, {"ok": False, "error": "Alte PIN falsch"})
    try:
        length = int(handler.headers.get("Content-Length", "0"))
        data = json.loads(handler.rfile.read(min(length, 1000)) or b"{}")
    except (ValueError, json.JSONDecodeError):
        return handler._json(400, {"ok": False, "error": "Ungültige Anfrage"})
    new_pin = str(data.get("pin", "")).strip()
    if not (new_pin.isdigit() and 4 <= len(new_pin) <= 8):
        return handler._json(400, {"ok": False, "error": "PIN muss 4 bis 8 Ziffern haben"})
    with _pin_lock:
        CONFIG["pin"] = new_pin
        save_config()
    print("PIN geändert")
    return handler._json(200, {"ok": True})


Handler._change_pin = _change_pin_impl


def _mixer_set_impl(handler):
    if not handler._pin_ok():
        return handler._json(401, {"ok": False, "error": "Falsche PIN"})
    try:
        length = int(handler.headers.get("Content-Length", "0"))
        data = json.loads(handler.rfile.read(min(length, 2000)) or b"{}")
        get_mixer().set_value(str(data.get("target", "")), data.get("volume"), data.get("mute"))
        return handler._json(200, {"ok": True})
    except ImportError:
        return handler._json(500, {"ok": False, "error": "pycaw fehlt: einrichten.bat noch einmal starten"})
    except Exception as e:
        return handler._json(500, {"ok": False, "error": str(e)})


Handler._mixer_set = _mixer_set_impl


def create_server():
    """Server anlegen (noch nicht starten). Gibt Server und Adresse fürs iPad zurück."""
    port = int(CONFIG["port"])
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    return httpd, f"http://{local_ip()}:{port}"


def main():
    httpd, url = create_server()
    print("=" * 50)
    print("  iPad-Bedienfeld läuft")
    print(f"  Auf dem iPad in Safari öffnen:  {url}")
    print(f"  PIN:  {CONFIG['pin']}")
    print("  Beenden: dieses Fenster schließen oder Strg+C")
    print("=" * 50)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
