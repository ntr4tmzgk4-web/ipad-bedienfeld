# iPad-Bedienfeld

Ein altes iPad, Tablet oder Handy wird zum Bedienfeld für deinen Windows-PC. Auf dem PC läuft ein kleiner Webserver, auf dem Tablet öffnest du einfach eine Webseite mit großen Knöpfen. Eine App musst du dort nicht installieren, ein Browser reicht.

*English: Turns an old iPad, tablet or phone into a button panel for a Windows PC. A small Python web server runs on the PC, the tablet just opens a web page. No app needed, the only extra hardware is an old tablet or phone. Buttons are set in `widgets.json`.*

## Was es kann

- Medien: Play/Pause, Weiter, Zurück
- Lautstärke lauter, leiser und stumm, beim Halten öffnet sich ein Mixer pro Programm
- Programme und Webseiten öffnen (Discord, Spotify, Browser usw.), beim Halten wieder schließen
- Mikrofon stumm schalten und Discord komplett stumm (funktioniert auch in Spielen, die simulierte Tasten blockieren)
- Alle Fenster minimieren, wiederherstellen oder schließen
- PC sperren oder ausschalten (nur wenn man den Knopf 3 Sekunden hält)
- Soundboard mit 9 Plätzen für eigene Sounds
- Zugang mit PIN, damit nicht jeder im WLAN deinen PC steuern kann

## Was du brauchst

- Windows-PC mit Python 3.10 oder neuer
- Ein altes iPad, Tablet oder Handy mit Browser
- Beide Geräte im selben WLAN bzw. Heimnetz

## Einrichten (einmalig)

- [ ] Repo herunterladen (grüner Knopf „Code“ > „Download ZIP“) und entpacken, z. B. nach `C:\Users\<Name>\ipad-bedienfeld`
- [ ] Python installieren, falls noch nicht da: PowerShell öffnen und `winget install Python.Python.3.12` eingeben
- [ ] `start.bat` doppelklicken
- [ ] Windows-Firewall fragt nach: **Private Netzwerke** erlauben
- [ ] Im schwarzen Fenster stehen Adresse und PIN, z. B. `http://<IP-deines-PCs>:8765`
- [ ] Auf dem Tablet diese Adresse im Browser öffnen und die PIN eingeben
- [ ] Auf dem iPad in Safari auf Teilen tippen und „Zum Home-Bildschirm“ wählen. Dann startet das Bedienfeld wie eine App im Vollbild

Die PIN wird beim ersten Start zufällig erzeugt und in `config.json` gespeichert. Diese Datei wird nicht mit hochgeladen.

## Automatisch mit Windows starten

`einrichten.bat` einmal doppelklicken. Das installiert die Zusatzpakete (stehen auch in `requirements.txt`), legt eine Verknüpfung im Autostart an und startet das Bedienfeld unsichtbar im Hintergrund. Unten rechts in der Taskleiste ist dann ein Symbol mit vier bunten Kacheln. Rechtsklick darauf zeigt Adresse und PIN oder beendet es.

## Wenn das Tablet den PC nicht findet

- Tablet und PC müssen im selben WLAN bzw. Heimnetz sein
- In Windows unter Einstellungen > Netzwerk das Netzwerk auf **Privat** stellen
- Wenn du `start.bat` benutzt, muss das schwarze Fenster offen bleiben

## Eigene Knöpfe

Alle Knöpfe stehen in `widgets.json`. Ein Knopf sieht so aus:

```json
{ "id": "open-spotify", "label": "Spotify öffnen", "icon": "🎵", "action": "open_app", "params": { "name": "Spotify" }, "color": "green" }
```

Welche Aktionen es gibt und welche Felder erlaubt sind, steht in `CLAUDE.md`. Am einfachsten geht es mit Claude Code: im Ordner starten und z. B. sagen:

> Füge einen Knopf hinzu, der YouTube im Browser öffnet.

Claude Code liest die `CLAUDE.md` und weiß, wie es geht. Danach auf dem Tablet „Neu laden“ tippen.

## Soundboard

Leg deine Sounds als `sounds/1.mp3` bis `sounds/9.mp3` ab und pass in `widgets.json` Name und Icon an. Im Repo sind keine Sounds dabei. Damit Sounds auch in Discord ankommen, braucht man [VoiceMeeter Banana](https://vb-audio.com/Voicemeeter/banana.htm). Ohne VoiceMeeter spielen sie nur auf den Lautsprechern.

Die Knöpfe „Mikro wechseln“ und „Discord-Audio reparieren“ sind auf ein VoiceMeeter-Setup mit zwei Mikrofonen zugeschnitten. Wenn du das nicht hast, nimm sie einfach aus `widgets.json` raus.

## Sicherheit

- Das Bedienfeld ist nur im eigenen Heimnetz gedacht. Gib den Port nicht im Router nach außen frei
- Es gibt keine Aktion, die beliebige Befehle vom Tablet ausführt. Alles, was ein Knopf tun kann, steht fest in `widgets.json` und `actions.py`

## Lizenz

MIT, siehe `LICENSE`.
