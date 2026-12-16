<p align="center"><img src="pilotvoice/resources/pilotvoice.png" width="96" alt="Pilot Voice icon"></p>

<h1 align="center">Pilot Voice</h1>

<p align="center"><b>Aviation radio voice for Discord - for pilots and air traffic controllers.</b><br>
Flugfunk-Stimme für Discord - für Piloten und Fluglotsen. <a href="#deutsch">Deutsch ↓</a></p>

---

Pilot Voice sits between your microphone and Discord and makes you sound like real VHF aviation radio.
It is not a filter with recorded effects: it simulates the complete radio link - transmitter, AM carrier,
receiver with automatic gain control and squelch. Band width, noise and timing are matched to recordings
of real controller and pilot transmissions.

- **Pilot** - the narrow, boxy sound of an aircraft transmitter (about 320 Hz - 3.4 kHz) with the receiver
  noise under the voice, plus engine and cabin noise that follows the flight phase (gate, taxi, climb,
  cruise, descent, approach). Airliner or Cessna.
- **ATC** - the controller as heard over the radio in the cockpit: quiet noise floor and the typical clack of a
  Peiker hand microphone when keying and releasing (adjustable or off), then a hard cut like on real recordings.
- **Works with your Discord push-to-talk key** - Pilot Voice finds the key by itself. Without a key, your voice keys the transmitter.
- **Learns your microphone** - removes its noise between words and evens out the tone of your voice.
- **Runs in the background** - a small window and a tray icon; optionally starts with Windows.
- Windows 10/11 (64-bit). German and English.

## Install

1. Download **`PilotVoice-Setup-x.y.z.exe`** from [**Releases**](../../releases/latest) and run it.
   No administrator rights and no Python needed.
   Windows may show *"Windows protected your PC"* because the program is new and not code-signed:
   click **More info → Run anyway**.
2. At the end Pilot Voice starts and opens the **setup assistant**. It guides you through five short steps
   (*Step 1 of 5* …), shows what is already fine and does the rest when you click its button:
   - download and install the free virtual audio cable **VB-Cable** from vb-audio.com
   - set your real microphone and headphones as Windows default devices
   - allow desktop apps to use the microphone
3. In **Discord → User Settings → Voice & Video**:

   | Setting | Value |
   |---|---|
   | Input Device | **CABLE Output (VB-Audio Virtual Cable)** |
   | Input Mode | Push to Talk, release delay 300-600 ms |
   | Noise Suppression | None |
   | Echo Cancellation, Automatic Gain Control | off |

That's it. Pilot Voice keeps running in the tray (next to the clock) when you close its window.
Quit it with a right-click on the tray icon.

## Using it

| | |
|---|---|
| **Radio** (Ctrl+1) | Pilot / ATC, aircraft, flight phase, push-to-talk key |
| **Sound** (Ctrl+2) | tone, noise levels, volume, *Test my voice* (hear yourself without Discord) |
| **Settings** (Ctrl+3) | devices, start with Windows, language, setup assistant |
| Pin (Ctrl+T) | keep the window above all other windows (also in Settings → *Always on top*) |

In the game, without switching windows: **Ctrl + left Alt +** `0` Pilot · `9` ATC · `1`-`6` flight phase · `7` Airliner · `8` Cessna

## Troubleshooting

| Problem | Fix |
|---|---|
| Nobody hears me | Is Pilot Voice running (green dot)? Is *CABLE Output* the input device in Discord? |
| Status shows *Problem* | Read the message at the top of the window and click its button. Usually VB-Cable is missing (open the setup assistant) or another program uses the microphone exclusively. |
| Continuous howl | The cable is set as microphone. In Pilot Voice → Settings choose your real microphone, or let the setup assistant fix the Windows defaults. |
| No clack at the start/end | Radio tab → push-to-talk key must show your key. If not: *Teach key* and hold your Discord PTT key for 1 second. If the game runs as administrator, run Pilot Voice as administrator too. |
| Clack at the end cut off | Discord: Push to Talk release delay 300-600 ms. A noise burst after releasing can be switched on under Sound → *Noise burst on release*. |
| Others hear no hiss, or the voice pumps | Discord: Noise Suppression *None*, Echo Cancellation and Automatic Gain Control off. |
| Sounds odd right after starting | Normal - Pilot Voice learns your voice during the first sentences. |
| Antivirus warning | False alarm: to find your push-to-talk key, Pilot Voice checks which key is held while you speak. It only measures how long keys are held; what you type is never stored or sent. The complete source code is in this repository. |

The log file is in `%APPDATA%\Pilot Voice` (Settings → *Open log folder*).

## Privacy

Pilot Voice works offline. The only network access is the optional VB-Cable download in the setup
assistant. Your voice is processed live and never recorded or stored. Settings are saved in
`%APPDATA%\Pilot Voice\settings.json`.

## Development

```powershell
py -m pip install -r requirements.txt
pyw PilotVoice.pyw                 # start the app from source (no console)
py -m pilotvoice                   # start with log output in the console
py -m unittest discover tests     # run the tests
```

Build the installer (needs `pyinstaller` and [Inno Setup 6](https://jrsoftware.org/isinfo.php)):

```powershell
py -m pip install pyinstaller
py installer\build.py             # -> dist\PilotVoice-Setup-<version>.exe
```

### Project layout

```
pilotvoice/
  engine.py        radio simulation (DSP) - no UI, no devices
  audio.py         audio devices and the real-time pipeline
  keyboard.py      push-to-talk detection and game hotkeys
  settings.py      settings file
  system.py        Windows integration: autostart, single instance, devices, VB-Cable
  app.py           program start (command line, logging, single instance)
  ui/              Qt interface: main window, setup assistant, tray icon, drawn controls
  i18n.py          German and English texts
  resources/       icon, PowerShell helper for Windows audio devices
installer/         PyInstaller + Inno Setup build
tests/             engine tests
tools/             helper scripts (icon)
```

---

## Deutsch

Pilot Voice sitzt zwischen deinem Mikrofon und Discord und lässt dich klingen wie echter Flugfunk.
Simuliert wird die ganze Funkstrecke - Sender, AM-Träger, Empfänger mit Regelung und Rauschsperre.
Klang, Rauschen und Timing sind an Aufnahmen echter Funksprüche angeglichen; als Lotse hört man das typische
Klacken einer Peiker-Handsprechtaste beim Drücken und Loslassen (unter *Klang* einstellbar oder abschaltbar).
Als Pilot klingt die Stimme schmal und kastig wie ein echtes Flugzeug-Funkgerät (ca. 320 Hz - 3,4 kHz), mit Rauschen unter der Stimme.

**Installieren:** `PilotVoice-Setup-x.y.z.exe` unter [**Releases**](../../releases/latest) herunterladen und starten
(keine Administratorrechte, kein Python nötig). Zeigt Windows „Der Computer wurde durch Windows geschützt“:
**Weitere Informationen → Trotzdem ausführen**. Danach startet Pilot Voice mit dem Einrichtungs-Assistenten, der auf Wunsch
VB-Cable von vb-audio.com installiert, die Standardgeräte richtig setzt und den Mikrofonzugriff freigibt.

**Discord → Einstellungen → Sprache & Video:** Eingabegerät *CABLE Output*, Push-to-Talk mit
Loslassverzögerung 300-600 ms, Rauschunterdrückung *Keine*, Echounterdrückung und automatische Verstärkung aus.

**Bedienung:** Bereiche *Funk* (Pilot/Lotse, Flugzeug, Flugphase, Sprechtaste), *Klang* (Klang, Rauschen, Lautstärke,
*Stimme testen*), *Einstellungen* (Geräte, mit Windows starten, Sprache, Einrichtungs-Assistent). Die Stecknadel oben rechts (Strg+T) hält das Fenster immer im Vordergrund.
Im Spiel: **Strg + linkes Alt +** `0` Pilot · `9` Lotse · `1`-`6` Flugphase · `7` Airliner · `8` Cessna.
Beim Schließen läuft Pilot Voice im Infobereich neben der Uhr weiter; beenden per Rechtsklick auf das Symbol.

Bei Problemen hilft die Tabelle *Troubleshooting* oben - die Lösungen gelten genauso.

## License

[MIT](LICENSE). Bundled components: see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
VB-Cable is made by VB-Audio (www.vb-cable.com), is donationware and is not part of Pilot Voice.
