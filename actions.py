"""Alle Aktionen, die ein Knopf auslösen kann.

Neue Aktion anlegen:
    @action("name_der_aktion")
    def irgendwas(param1="standard"):
        ...
        return "kurze Rückmeldung"   # optional

Danach in widgets.json einen Knopf mit "action": "name_der_aktion" eintragen.
Werte aus "params" in widgets.json kommen hier als Argumente an.
"""

import os
import subprocess
import sys
import time
import webbrowser

REGISTRY = {}


def action(name):
    """Registriert eine Funktion unter einem Namen, damit widgets.json sie aufrufen kann."""
    def deco(fn):
        REGISTRY[name] = fn
        return fn
    return deco


# ---------- Hilfsfunktion: Taste drücken (nur Windows) ----------

# Virtuelle Tastencodes von Windows
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
VK_MEDIA_PLAY_PAUSE = 0xB3

_KEYEVENTF_EXTENDEDKEY = 0x1
_KEYEVENTF_KEYUP = 0x2


def press_key(vk, times=1):
    """Drückt eine Taste so, als käme sie von der Tastatur."""
    if sys.platform != "win32":
        raise RuntimeError("Tastendruck geht nur unter Windows")
    import ctypes
    user32 = ctypes.windll.user32
    for _ in range(int(times)):
        user32.keybd_event(vk, 0, _KEYEVENTF_EXTENDEDKEY, 0)
        user32.keybd_event(vk, 0, _KEYEVENTF_EXTENDEDKEY | _KEYEVENTF_KEYUP, 0)
        time.sleep(0.01)


# ---------- Medien ----------

@action("play_pause")
def play_pause():
    press_key(VK_MEDIA_PLAY_PAUSE)


@action("next_track")
def next_track():
    press_key(VK_MEDIA_NEXT_TRACK)


@action("prev_track")
def prev_track():
    press_key(VK_MEDIA_PREV_TRACK)


# ---------- Lautstärke ----------

@action("mute")
def mute():
    """Schaltet den PC-Ton aus und wieder an (Lautsprecher, nicht Mikrofon)."""
    press_key(VK_VOLUME_MUTE)


@action("volume_up")
def volume_up(steps=5):
    """Ein Schritt sind 2 %, also 5 Schritte = 10 %."""
    press_key(VK_VOLUME_UP, steps)


@action("volume_down")
def volume_down(steps=5):
    press_key(VK_VOLUME_DOWN, steps)


# ---------- PC ----------

@action("lock_screen")
def lock_screen():
    subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])


# ---------- Allgemein (für eigene Knöpfe) ----------

@action("open_url")
def open_url(url):
    """Öffnet eine Webseite im Standardbrowser des PCs."""
    webbrowser.open(url)


@action("start_program")
def start_program(path):
    """Startet ein Programm oder öffnet eine Datei, z. B. "C:\\Programme\\...\\app.exe"."""
    os.startfile(path)


# ---------- Programme aus dem Startmenü öffnen ----------

_start_apps_cache = {"time": 0, "apps": []}


def _start_apps():
    """Liest alle Apps aus dem Startmenü (auch Store-Apps). Wird 10 Minuten zwischengespeichert."""
    import json
    if time.time() - _start_apps_cache["time"] < 600 and _start_apps_cache["apps"]:
        return _start_apps_cache["apps"]
    cmd = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
           "Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                         capture_output=True, timeout=20,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    apps = json.loads(out.stdout.decode("utf-8") or "[]")
    if isinstance(apps, dict):
        apps = [apps]
    _start_apps_cache.update(time=time.time(), apps=apps)
    return apps


@action("open_app")
def open_app(name):
    """Öffnet ein Programm so, wie es im Startmenü heißt, z. B. "Discord" oder "Mullvad VPN"."""
    apps = _start_apps()
    wanted = name.lower()
    match = next((a for a in apps if a["Name"].lower() == wanted), None)
    if match is None:
        match = next((a for a in apps if wanted in a["Name"].lower()), None)
    if match is None:
        raise RuntimeError(f"'{name}' nicht im Startmenü gefunden")
    subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{match['AppID']}"])
    return f"{match['Name']} wird geöffnet"


# ---------- Tastenkombinationen (z. B. für Discord) ----------

_VK_NAMES = {"ctrl": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B}
_VK_NAMES.update({f"f{i}": 0x6F + i for i in range(1, 25)})  # F1 = 0x70


def _vk(key):
    key = key.lower()
    if key in _VK_NAMES:
        return _VK_NAMES[key]
    if len(key) == 1 and key.isalnum():
        return ord(key.upper())
    raise ValueError(f"Unbekannte Taste: {key}")


@action("hotkey")
def hotkey(keys):
    """Drückt eine Tastenkombination wie "ctrl+shift+f9"."""
    if sys.platform != "win32":
        raise RuntimeError("Tastendruck geht nur unter Windows")
    import ctypes
    user32 = ctypes.windll.user32
    codes = [_vk(k) for k in keys.split("+")]
    def flags(c):
        return _KEYEVENTF_EXTENDEDKEY if c == 0x5B else 0  # Win-Taste braucht das Extended-Flag
    for c in codes:
        user32.keybd_event(c, 0, flags(c), 0)
        time.sleep(0.02)
    for c in reversed(codes):
        user32.keybd_event(c, 0, flags(c) | _KEYEVENTF_KEYUP, 0)
        time.sleep(0.02)


# ---------- Programme schließen ----------

@action("close_app")
def close_app(process):
    """Beendet ein Programm über seinen Prozessnamen, z. B. "Spotify.exe".
    Wird hart beendet, weil viele Apps (Discord, Spotify) sich beim normalen Schließen nur in den Tray legen."""
    out = subprocess.run(["taskkill", "/IM", process, "/F", "/T"], capture_output=True,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if out.returncode != 0:
        raise RuntimeError(f"{process} läuft gerade nicht")
    return f"{process.removesuffix('.exe')} geschlossen"


# ---------- PC herunterfahren ----------

@action("hint")
def hint(text="3 Sekunden halten"):
    """Tut nichts, zeigt nur einen Hinweis auf dem iPad (z. B. bei kurzem Tippen auf den Ausschalter)."""
    return text


@action("shutdown")
def shutdown():
    """Fährt den PC sofort herunter."""
    subprocess.Popen(["shutdown", "/s", "/t", "0"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return "PC fährt herunter"


# ---------- Alle Fenster schließen ----------

_SKIP_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


@action("close_all_windows")
def close_all_windows():
    """Schickt jedem sichtbaren Fenster „Schließen“ (wie ein Klick aufs X).
    Programme mit ungespeicherten Sachen fragen dabei noch nach. Desktop und Taskleiste bleiben."""
    if sys.platform != "win32":
        raise RuntimeError("Geht nur unter Windows")
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    dwmapi = ctypes.windll.dwmapi
    GW_OWNER, GWL_EXSTYLE, WS_EX_TOOLWINDOW, WM_CLOSE, DWMWA_CLOAKED = 4, -20, 0x80, 0x10, 14

    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, GW_OWNER):
            return True
        if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
            return True
        if user32.GetWindowTextLengthW(hwnd) == 0:
            return True
        cls = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, cls, 256)
        if cls.value in _SKIP_CLASSES:
            return True
        cloaked = wintypes.DWORD()
        dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        if cloaked.value:
            return True
        found.append(hwnd)
        return True

    user32.EnumWindows(callback, 0)
    for hwnd in found:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    return f"{len(found)} Fenster geschlossen"


# ---------- Discord stumm / Full Mute über Windows-Audio (ohne Tastenkürzel) ----------
# Simulierte Tastendrücke werden von manchen Spielen (z. B. Valorant/Vanguard) blockiert.
# Darum schalten wir direkt über Windows: Mikrofon(e) stumm und Discord-Ton stumm.

def _com_init():
    import comtypes
    comtypes.CoInitialize()


def _capture_endpoints():
    """Alle aktiven Mikrofone als IAudioEndpointVolume."""
    from ctypes import POINTER, cast
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    enum = AudioUtilities.GetDeviceEnumerator()
    coll = enum.EnumAudioEndpoints(1, 1)  # eCapture, DEVICE_STATE_ACTIVE
    result = []
    for i in range(coll.GetCount()):
        dev = coll.Item(i)
        iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        result.append(cast(iface, POINTER(IAudioEndpointVolume)))
    return result


def _discord_sessions():
    from pycaw.pycaw import AudioUtilities
    out = []
    for s in AudioUtilities.GetAllSessions():
        try:
            if s.Process and s.Process.name().lower() == "discord.exe":
                out.append(s.SimpleAudioVolume)
        except Exception:
            pass
    return out


def _mic_muted(mics):
    return bool(mics) and all(m.GetMute() for m in mics)


def _set_mics(mics, mute):
    for m in mics:
        m.SetMute(int(mute), None)


@action("discord_mic")
def discord_mic():
    """Mikrofon stumm an/aus (alle Mikrofone in Windows)."""
    _com_init()
    mics = _capture_endpoints()
    if not mics:
        raise RuntimeError("Kein Mikrofon gefunden")
    mute = not _mic_muted(mics)
    _set_mics(mics, mute)
    return "Mikro aus 🔇" if mute else "Mikro an 🎙️"


@action("discord_deafen")
def discord_deafen():
    """Full Mute an/aus: Mikrofon stumm und Discord-Ton stumm."""
    _com_init()
    mics = _capture_endpoints()
    sessions = _discord_sessions()
    deafened = bool(sessions) and all(v.GetMute() for v in sessions)
    mute = not deafened
    for v in sessions:
        v.SetMute(int(mute), None)
    _set_mics(mics, mute)
    if mute and not sessions:
        return "Mikro aus. Discord-Ton nicht gefunden (läuft Discord?)"
    return "Full Mute an 🎧" if mute else "Full Mute aus, du hörst wieder alles"


# ---------- Soundboard ----------
# Sounds liegen in sounds/1.mp3 ... sounds/8.mp3 (auch .wav/.ogg/.flac).
# Gespielt wird gleichzeitig auf deinen Lautsprechern und auf dem virtuellen Gerät für Discord
# (config.json: "soundboard_device", z. B. "Soundboard" = umbenanntes Voicemeeter Input). Braucht sounddevice + soundfile.

import threading as _threading
from pathlib import Path as _Path

_SOUND_DIR = _Path(__file__).resolve().parent / "sounds"
_stop_event = _threading.Event()
_play_lock = _threading.Lock()
_threads = []


def _sound_config():
    import json
    try:
        cfg = json.loads((_Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
    except Exception:
        cfg = {}
    return cfg.get("soundboard_device", "VoiceMeeter Input"), float(cfg.get("soundboard_volume", 1.0))


def _find_output(sd, name_part):
    """Erstes Ausgabegerät, dessen Name name_part enthält (MME, damit Windows die Abtastrate anpasst)."""
    mme = next((i for i, h in enumerate(sd.query_hostapis()) if h["name"] == "MME"), None)
    for i, d in enumerate(sd.query_devices()):
        if d["max_output_channels"] > 0 and name_part.lower() in d["name"].lower():
            if mme is None or d["hostapi"] == mme:
                return i
    return None


def _play_on(data, samplerate, device, stop):
    import sounddevice as sd
    block = 1024
    try:
        info = sd.query_devices(kind="output") if device is None else sd.query_devices(device)
        channels = max(1, min(2, int(info["max_output_channels"])))
        if channels == 1:                      # z. B. JBL-Chat-Ausgang ist mono
            data = data.mean(axis=1, keepdims=True).astype("float32")
        with sd.OutputStream(samplerate=samplerate, device=device, channels=channels, dtype="float32") as stream:
            for start in range(0, len(data), block):
                if stop.is_set():
                    break
                stream.write(data[start:start + block])
    except Exception as e:
        print(f"FEHLER Wiedergabe auf Gerät {device}: {e}")


@action("play_sound")
def play_sound(slot):
    files = sorted(_SOUND_DIR.glob(f"{slot}.*"))
    if not files:
        return f"Sound {slot} ist noch leer"
    import numpy as np
    import sounddevice as sd
    import soundfile as sf

    data, sr = sf.read(str(files[0]), dtype="float32", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    data = np.ascontiguousarray(data[:, :2])
    device_name, volume = _sound_config()
    data *= volume

    global _stop_event, _threads
    with _play_lock:  # nie zwei Sounds gleichzeitig starten
        _stop_event.set()                 # laufende Sounds beenden
        for t in _threads:                # warten, bis ihre Audio-Streams wirklich zu sind
            t.join(timeout=2)
        still_running = any(t.is_alive() for t in _threads)
        _threads = [t for t in _threads if t.is_alive()]
        _stop_event = _threading.Event()  # neues Signal für diesen Sound
        # Audiogeräte frisch einlesen, aber nur wenn gerade nichts mehr abspielt (sonst Absturz)
        if not still_running:
            try:
                sd._terminate()
            except Exception:
                pass
            sd._initialize()
        return _start_sound(sd, data, sr, device_name, slot)


def _start_sound(sd, data, sr, device_name, slot):
    targets = [None]                  # None = aktuelles Windows-Standardgerät
    virtual = _find_output(sd, device_name)
    try:
        default_name = sd.query_devices(kind="output")["name"]
    except Exception:
        default_name = "?"
    print(f"Sound {slot}: Standard={default_name}, "
          f"Discord={sd.query_devices(virtual)['name'] if virtual is not None else 'nicht gefunden'}")
    if virtual is not None:
        targets.append(virtual)
    for dev in targets:
        t = _threading.Thread(target=_play_on, args=(data, sr, dev, _stop_event), daemon=True)
        t.start()
        _threads.append(t)
    if virtual is None:
        return f"Sound {slot} läuft nur bei dir ({device_name} nicht gefunden)"
    return f"Sound {slot} ▶"


@action("stop_sounds")
def stop_sounds():
    _stop_event.set()
    return "Sounds gestoppt"


# ---------- Mikrofon umschalten (über VoiceMeeter) ----------
# In VoiceMeeter: Stereo Input 1 = JBL Quantum 800 (Headset), Stereo Input 2 = fifine SC3.
# Beide gehen auf B1 („Discord Mikro“). Es ist immer nur eines nicht stumm.

_VM_DLL = r"C:\Program Files (x86)\VB\Voicemeeter\VoicemeeterRemote64.dll"
_vm_handle = None
MICS = {0: "Headset (JBL)", 1: "fifine"}


def _vm():
    """Verbindung zur VoiceMeeter-Fernsteuerung (wird einmal aufgebaut)."""
    global _vm_handle
    if _vm_handle is None:
        import ctypes
        dll = ctypes.WinDLL(_VM_DLL)
        dll.VBVMR_SetParameterFloat.argtypes = [ctypes.c_char_p, ctypes.c_float]
        dll.VBVMR_GetParameterFloat.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_float)]
        result = dll.VBVMR_Login()
        if result == -2:  # -2 = schon angemeldet (z. B. nach Neuladen von actions.py): passt
            result = 0
        if result < 0:
            raise RuntimeError(f"VoiceMeeter-Fernsteuerung nicht erreichbar (Code {result})")
        if result == 1:  # 1 = VoiceMeeter läuft nicht: Banana starten
            dll.VBVMR_RunVoicemeeter(2)
            time.sleep(3)
        time.sleep(0.3)
        _vm_handle = dll
    return _vm_handle


def _vm_get(name):
    import ctypes
    dll = _vm()
    dll.VBVMR_IsParametersDirty()
    v = ctypes.c_float()
    dll.VBVMR_GetParameterFloat(name.encode(), ctypes.byref(v))
    return v.value


def _vm_set(name, value):
    _vm().VBVMR_SetParameterFloat(name.encode(), float(value))


@action("mic_switch")
def mic_switch():
    """Wechselt das Discord-Mikrofon zwischen Headset und fifine."""
    headset_on = _vm_get("Strip[0].Mute") < 0.5
    new = 1 if headset_on else 0
    _vm_set(f"Strip[{new}].Mute", 0)
    _vm_set(f"Strip[{1 - new}].Mute", 1)
    return f"Mikro: {MICS[new]} 🎙️"


# ---------- VoiceMeeter reparieren ----------
# A1 (Hardware-Ausgang) muss ein Gerät sein, das immer da ist, sonst bleibt die VoiceMeeter-Engine stehen
# (z. B. wenn das JBL-Headset aus ist und AirPods benutzt werden). Darum A1 = fifine SC3 Lautsprecher.

VM_A1_DEVICE = "Lautsprecher (fifine SC3)"


@action("voicemeeter_fix")
def voicemeeter_fix():
    import ctypes
    dll = _vm()
    dll.VBVMR_SetParametersW.argtypes = [ctypes.c_wchar_p]
    script = (
        f'Bus[0].device.mme="{VM_A1_DEVICE}";'
        "Strip[0].B1=1;Strip[1].B1=1;Strip[0].A1=0;Strip[1].A1=0;"
        "Strip[3].B1=1;Strip[3].A1=0;"  # Strip[3] = virtueller Eingang „Soundboard“
    )
    r = dll.VBVMR_SetParametersW(script)
    time.sleep(0.3)
    dll.VBVMR_SetParameterFloat(b"Command.Restart", 1.0)
    if r != 0:
        raise RuntimeError(f"VoiceMeeter hat den Befehl abgelehnt (Code {r})")
    return "VoiceMeeter repariert 🛠️"
