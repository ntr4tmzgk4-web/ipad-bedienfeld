"""Startet das Bedienfeld unsichtbar im Hintergrund, mit einem Symbol unten rechts in der Taskleiste.

Wird beim Windows-Start automatisch ausgeführt (Verknüpfung im Autostart-Ordner, angelegt von einrichten.bat).
Rechtsklick aufs Symbol: Adresse/PIN anzeigen, im Browser öffnen, beenden.
Fehler und Meldungen landen in log.txt.
"""

import ctypes
import os
import sys
import threading
import webbrowser
from pathlib import Path

BASE = Path(__file__).resolve().parent
os.chdir(BASE)

# Ohne Konsolenfenster gibt es keine Ausgabe, darum alles in log.txt schreiben.
_log = open(BASE / "log.txt", "a", encoding="utf-8", buffering=1)
sys.stdout = _log
sys.stderr = _log


def message(text):
    """Windows-Hinweisfenster anzeigen, ohne das Symbol zu blockieren."""
    threading.Thread(
        target=lambda: ctypes.windll.user32.MessageBoxW(0, text, "iPad-Bedienfeld", 0x40),
        daemon=True,
    ).start()


import server  # noqa: E402

try:
    httpd, url = server.create_server()
except OSError:
    ctypes.windll.user32.MessageBoxW(
        0,
        "Das Bedienfeld läuft schon, oder Port 8765 ist belegt.\n"
        "Schließe das schwarze Fenster von start.bat und versuch es nochmal.",
        "iPad-Bedienfeld", 0x30)
    sys.exit(0)  # 0, damit der Wächter nicht immer wieder neu startet

threading.Thread(target=httpd.serve_forever, daemon=True).start()
print(f"Gestartet: {url}")

import pystray  # noqa: E402
from PIL import Image  # noqa: E402


def current_url():
    """Adresse jedes Mal neu ermitteln, falls sich die IP des PCs geändert hat."""
    return f"http://{server.local_ip()}:{server.CONFIG['port']}"


def show_info(icon, item):
    message(f"Auf dem iPad in Safari öffnen:\n{current_url()}\n\nPIN: {server.CONFIG['pin']}")


def open_browser(icon, item):
    webbrowser.open(f"http://localhost:{server.CONFIG['port']}")


def quit_app(icon, item):
    httpd.shutdown()
    icon.stop()


icon = pystray.Icon(
    "ipad-bedienfeld",
    Image.open(BASE / "static" / "icon.png"),
    f"iPad-Bedienfeld\n{url}",
    pystray.Menu(
        pystray.MenuItem("Adresse und PIN anzeigen", show_info, default=True),
        pystray.MenuItem("Am PC im Browser öffnen", open_browser),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Beenden", quit_app),
    ),
)
def keep_title_fresh():
    """Tooltip alle 30 Sekunden mit der aktuellen Adresse aktualisieren."""
    import time
    while True:
        time.sleep(30)
        try:
            icon.title = f"iPad-Bedienfeld\n{current_url()}"
        except Exception:
            pass


threading.Thread(target=keep_title_fresh, daemon=True).start()
icon.run()
sys.exit(0)
