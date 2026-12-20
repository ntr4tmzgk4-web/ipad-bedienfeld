"""Lautstärke-Mixer: Gesamtlautstärke und Lautstärke pro Programm, wie der Windows-Lautstärkemixer.
Braucht das Paket pycaw (wird von einrichten.bat installiert).
Programme werden nach Prozessname gruppiert (z. B. alle Chrome-Tabs zusammen)."""


def _init():
    # Jede Anfrage läuft in einem eigenen Thread, der COM selbst starten muss.
    import comtypes
    comtypes.CoInitialize()


def _endpoint():
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    speakers = AudioUtilities.GetSpeakers()
    ev = getattr(speakers, "EndpointVolume", None)  # neuere pycaw-Versionen
    if ev is not None:
        return ev
    from ctypes import POINTER, cast
    from comtypes import CLSCTX_ALL
    iface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(iface, POINTER(IAudioEndpointVolume))


def _sessions():
    from pycaw.pycaw import AudioUtilities
    groups = {}
    for s in AudioUtilities.GetAllSessions():
        try:
            key = s.Process.name() if s.Process else "Systemsounds"
        except Exception:
            continue
        groups.setdefault(key, []).append(s)
    return groups


# Bekannte Programme mit schönem Namen. Neue Spiele einfach hier ergänzen (Prozessname klein geschrieben).
NAMES = {
    "msedge.exe": "Edge",
    "chrome.exe": "Chrome",
    "firefox.exe": "Firefox",
    "spotify.exe": "Spotify",
    "discord.exe": "Discord",
    "valorant-win64-shipping.exe": "Valorant",
    "fortniteclient-win64-shipping.exe": "Fortnite",
    "javaw.exe": "Minecraft",
    "java.exe": "Minecraft",
    "minecraft.windows.exe": "Minecraft",
    "rocketleague.exe": "Rocket League",
    "robloxplayerbeta.exe": "Roblox",
    "robloxstudiobeta.exe": "Roblox Studio",
    "geoguessr.exe": "GeoGuessr",
    "riotclientservices.exe": "Riot Client",
    "steam.exe": "Steam",
    "epicgameslauncher.exe": "Epic Games",
    "medal.exe": "Medal",
    "vlc.exe": "VLC",
    "claude.exe": "Claude",
}


def _pretty(key):
    known = NAMES.get(key.lower())
    if known:
        return known
    name = key[:-4] if key.lower().endswith(".exe") else key
    for junk in ("-Win64-Shipping", "-Win32-Shipping", "Client"):
        name = name.replace(junk, "")
    return name[:1].upper() + name[1:]


def _clamp(v):
    return max(0.0, min(1.0, float(v)))


def get_state():
    _init()
    ev = _endpoint()
    apps = []
    for key, ss in _sessions().items():
        # Nur Programme anzeigen, aus denen gerade wirklich Ton kommt (State 1 = aktiv)
        if not any(getattr(s, "State", 0) == 1 for s in ss):
            continue
        vol = ss[0].SimpleAudioVolume
        apps.append({
            "id": key,
            "name": _pretty(key),
            "volume": round(vol.GetMasterVolume(), 3),
            "muted": bool(vol.GetMute()),
            "active": True,
        })
    apps.sort(key=lambda a: a["name"].lower())
    return {
        "master": {"volume": round(ev.GetMasterVolumeLevelScalar(), 3), "muted": bool(ev.GetMute())},
        "apps": apps,
    }


def set_value(target, volume=None, mute=None):
    _init()
    if target == "master":
        ev = _endpoint()
        if volume is not None:
            ev.SetMasterVolumeLevelScalar(_clamp(volume), None)
        if mute is not None:
            ev.SetMute(int(bool(mute)), None)
        return
    ss = _sessions().get(target)
    if not ss:
        raise RuntimeError(f"{_pretty(target)} spielt gerade nichts ab")
    for s in ss:
        vol = s.SimpleAudioVolume
        if volume is not None:
            vol.SetMasterVolume(_clamp(volume), None)
        if mute is not None:
            vol.SetMute(int(bool(mute)), None)
