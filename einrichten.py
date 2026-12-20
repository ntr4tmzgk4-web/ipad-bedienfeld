"""Einmal ausführen (über einrichten.bat): installiert das Taskleisten-Symbol,
legt den Autostart an und startet das Bedienfeld im Hintergrund."""

import os
import socket
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def port_in_use(port=8765):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


print("1/4  Prüfe, ob schon ein Bedienfeld läuft ...")
if port_in_use():
    print("     Das Bedienfeld läuft noch (schwarzes Fenster von start.bat?).")
    print("     Bitte dieses Fenster schließen und dann Enter drücken.")
    input()
    if port_in_use():
        print("     Läuft immer noch. Abbruch.")
        sys.exit(1)

print("2/4  Installiere Zusatzpakete (pystray, pillow, pycaw, Sound) ...")
subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                       "pystray", "pillow", "pycaw",
                       "sounddevice", "soundfile", "numpy"])

print("3/4  Lege Autostart an ...")
pythonw = Path(sys.executable).with_name("pythonw.exe")
if not pythonw.exists():
    print(f"     pythonw.exe nicht gefunden neben {sys.executable}")
    sys.exit(1)

# Symbol als .ico für die Verknüpfung
ico = BASE / "static" / "icon.ico"
subprocess.check_call([sys.executable, "-c",
                       "from PIL import Image; import sys; "
                       "Image.open(sys.argv[1]).save(sys.argv[2], sizes=[(16,16),(32,32),(48,48),(64,64)])",
                       str(BASE / "static" / "icon.png"), str(ico)])

startup = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
lnk = startup / "iPad-Bedienfeld.lnk"
ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK); "
      "$s.TargetPath=$env:TARGET; $s.Arguments='\"'+$env:SCRIPT+'\"'; "
      "$s.WorkingDirectory=$env:WD; $s.IconLocation=$env:ICO; "
      "$s.Description='iPad-Bedienfeld'; $s.Save()")
env = dict(os.environ, LNK=str(lnk), TARGET=str(pythonw), SCRIPT=str(BASE / "waechter.pyw"),
           WD=str(BASE), ICO=str(ico))
subprocess.check_call(["powershell", "-NoProfile", "-Command", ps], env=env)
print(f"     {lnk}")

print("4/4  Starte das Bedienfeld im Hintergrund ...")
subprocess.Popen([str(pythonw), str(BASE / "waechter.pyw")], cwd=BASE,
                 creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)

print()
print("Fertig! Unten rechts in der Taskleiste ist jetzt ein Symbol mit vier bunten Kacheln.")
print("Ab jetzt startet das Bedienfeld automatisch mit Windows.")
