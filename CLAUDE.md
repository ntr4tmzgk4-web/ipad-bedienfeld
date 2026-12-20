# iPad-Bedienfeld

Kleiner Webserver auf einem Windows-11-PC. Das iPad öffnet die Seite im Heimnetz und zeigt große Knöpfe. Jeder Knopf löst auf dem PC eine Aktion aus (Medientasten, Lautstärke, Programme starten usw.).

Antworte auf Deutsch. Der Nutzer ist evtl. kein Programmierer: halte Änderungen klein und erkläre am Ende in zwei, drei Sätzen, was neu ist.

## Aufbau

| Datei | Inhalt |
|---|---|
| `widgets.json` | Liste der Knöpfe (Reihenfolge = Reihenfolge auf dem iPad) |
| `actions.py` | Python-Funktionen, die die Knöpfe auslösen |
| `server.py` | Webserver, PIN-Prüfung. Nur ändern, wenn es wirklich nötig ist |
| `static/index.html` | Oberfläche auf dem iPad |
| `config.json` | PIN und Port, wird beim ersten Start angelegt. Nicht anfassen |
| `waechter.pyw` | Startet `tray.py` und startet es nach einem Absturz neu (läuft per Autostart) |
| `tray.py` | Startet den Server unsichtbar mit Symbol in der Taskleiste |
| `einrichten.bat` / `einrichten.py` | Einmalig: Pakete, Autostart-Verknüpfung, Start im Hintergrund |
| `start.bat` | Startet den Server sichtbar im Konsolenfenster (zum Testen) |
| `log.txt` | Ausgaben und Fehler von `tray.py` (wird nicht hochgeladen) |

## Neuen Knopf hinzufügen (der häufigste Auftrag)

1. Gibt es in `actions.py` schon eine passende Aktion? Dann nur Schritt 3.
   * `open_app` mit `{"name": "Discord"}`: Programm öffnen, Name wie im Windows-Startmenü
   * `hotkey` mit `{"keys": "ctrl+shift+f9"}`: Tastenkombination drücken (für Programme mit globalen Tastenkürzeln wie Discord)
   * `open_url`, `start_program`, Medien- und Lautstärke-Aktionen
2. Sonst in `actions.py` eine neue Funktion mit `@action("name")` anlegen. Parameter kommen aus `params` in `widgets.json`.
3. In `widgets.json` einen Eintrag ergänzen:

```json
{ "id": "eindeutige-id", "label": "Text unter dem Icon", "icon": "🎵", "action": "name", "params": { }, "color": "blue" }
```

* `id`: eindeutig, nur Kleinbuchstaben, Ziffern und Bindestrich
* `icon`: ein Emoji
* `color` (optional): `blue`, `red`, `green`, `orange`, `gray` oder `alarm` (knallrot, nur für den Ausschalter)
* `long_overlay` (optional): `"mixer"` öffnet beim Halten den Lautstärke-Mixer auf dem iPad (Logik in `mixer.py`, braucht pycaw)
* `long_hint` (optional): kleiner Text oben rechts bei Knöpfen mit `long_action`
* `params` (optional): wird als Argumente an die Funktion übergeben
* `long_action` / `long_params` (optional): wird ausgelöst, wenn der Knopf gehalten wird (Standard 1,5 Sekunden, mit `hold_ms` änderbar, z. B. 3000 für PC ausschalten und PC sperren) (z. B. `close_app` mit `{"process": "Spotify.exe"}`)

Kleine Links unten rechts auf der Seite stehen in `widgets.json` unter `footer_links` (`label`, `url`). Sie öffnen sich auf dem iPad, nicht auf dem PC.

Discord-Knöpfe nutzen keine Tastenkürzel mehr (Valorant/Vanguard blockiert simulierte Tasten), sondern `discord_mic` (alle Mikrofone in Windows stumm) und `discord_deafen` (Mikrofone + Discord-Ton stumm) über pycaw.

Änderungen an `widgets.json` und `actions.py` gelten ohne Neustart. Auf dem iPad reicht „Neu laden“ unten auf der Seite. Nur Änderungen an `server.py` oder `tray.py` brauchen einen Neustart: Rechtsklick aufs Taskleisten-Symbol, „Beenden“, dann die Verknüpfung „iPad-Bedienfeld“ im Autostart-Ordner (`shell:startup`) doppelklicken. Fehler stehen in `log.txt`.

## Regeln

* Nur die Python-Standardbibliothek verwenden. Wenn ein Paket wirklich nötig ist (z. B. `pycaw` für Mikrofon oder genaue Lautstärke): in `requirements.txt` eintragen und in `start.bat` vor dem Start `py -m pip install -r requirements.txt` ergänzen.
* Aktionen sollen schnell zurückkehren. Lange Vorgänge mit `subprocess.Popen` im Hintergrund starten.
* Rückgabe einer Aktion ist optional. Ein kurzer Text (z. B. `"Lautstärke 40 %"`) erscheint oben rechts auf dem iPad.
* Keine Aktion bauen, die beliebigen Text vom iPad als Befehl ausführt. Befehle stehen fest in `widgets.json` oder `actions.py`.
* Nach jeder Änderung prüfen:
  * `py -c "import json; json.load(open('widgets.json', encoding='utf-8'))"` (JSON gültig?)
  * `py -c "import actions; print(sorted(actions.REGISTRY))"` (alle Aktionen da?)
  * Jede `action` in `widgets.json` muss in dieser Liste stehen.

## Nützliche Tastencodes für `press_key`

`0xB3` Play/Pause, `0xB0` Weiter, `0xB1` Zurück, `0xB2` Stopp, `0xAD` Ton aus/an, `0xAF` Lauter, `0xAE` Leiser.
Weitere: Microsoft-Doku „Virtual-Key Codes“.

## Soundboard

* Knöpfe `sound-1` bis `sound-9` mit `"group": "soundboard"` (eigene Reihe unten). Tippen spielt `sounds/<Nummer>.mp3`, 0,5 s halten stoppt alle Sounds
* Einen Sound belegen: Datei als `sounds/<Nummer>.mp3` ablegen und in `widgets.json` `label`/`icon` des Knopfs anpassen
* Gespielt wird auf den Lautsprechern und gleichzeitig auf `soundboard_device` aus `config.json` (Standard „VoiceMeeter Input“). In Discord ist „VoiceMeeter Output“ als Eingabegerät eingestellt, VoiceMeeter mischt dort Mikrofon und Soundboard
* Lautstärke der Sounds: `soundboard_volume` in `config.json` (1.0 = normal)
* Keine Sounds direkt von YouTube herunterladen
* PortAudio (`sd._terminate/_initialize`) darf nur neu initialisiert werden, wenn kein Stream mehr offen ist. Deshalb `_play_lock` und Warten auf alte Threads in `play_sound`
