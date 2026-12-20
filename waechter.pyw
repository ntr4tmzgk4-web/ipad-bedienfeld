"""Wächter: startet tray.py und startet es neu, falls es abstürzt.
Wird über den Autostart gestartet (siehe einrichten.py). Beenden über das Taskleisten-Symbol
beendet auch den Wächter, weil tray.py dann mit Code 0 endet."""

import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
pythonw = Path(sys.executable).with_name("pythonw.exe")
if not pythonw.exists():
    pythonw = Path(sys.executable)

VOICEMEETER = r"C:\Program Files (x86)\VB\Voicemeeter\voicemeeterpro_x64.exe"


def ensure_voicemeeter():
    """VoiceMeeter Banana starten, falls es nicht läuft (sonst kommt in Discord nichts an)."""
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq voicemeeterpro_x64.exe", "/NH"],
                             capture_output=True, text=True, creationflags=0x08000000).stdout
        if "voicemeeterpro_x64.exe" not in out.lower() and Path(VOICEMEETER).exists():
            subprocess.Popen([VOICEMEETER])
            with open(BASE / "log.txt", "a", encoding="utf-8") as log:
                log.write("Wächter: VoiceMeeter gestartet\n")
    except Exception as e:
        with open(BASE / "log.txt", "a", encoding="utf-8") as log:
            log.write(f"Wächter: VoiceMeeter-Start fehlgeschlagen: {e}\n")


ensure_voicemeeter()

crashes = []
while True:
    start = time.time()
    code = subprocess.call([str(pythonw), str(BASE / "tray.py")], cwd=BASE)
    if code == 0:
        break                      # normal über „Beenden“ geschlossen
    with open(BASE / "log.txt", "a", encoding="utf-8") as log:
        log.write(f"Wächter: Bedienfeld abgestürzt (Code {code}), starte neu\n")
    crashes = [t for t in crashes if time.time() - t < 60] + [time.time()]
    if len(crashes) >= 5:          # 5 Abstürze in einer Minute: aufgeben statt endlos neu starten
        with open(BASE / "log.txt", "a", encoding="utf-8") as log:
            log.write("Wächter: zu viele Abstürze, gebe auf\n")
        break
    time.sleep(2)
