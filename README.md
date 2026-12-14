# Pilot Funk

**Aviation radio voice for Discord - for pilots and air traffic controllers.**
**Flugfunk-Stimme für Discord - für Piloten und Fluglotsen.** ([Deutsch weiter unten](#deutsch))

Pilot Funk runs between your microphone and Discord and makes you sound like real VHF aviation radio.
It is not a sound filter with recorded effects: it simulates the whole radio link - transmitter,
AM carrier, receiver with AGC and squelch. The click when you key up and the short burst of noise
when you release come out of that simulation.

- **Pilot** - radio voice with engine and cabin background that follows the flight phase
  (gate, taxi, climb, cruise, descent, approach). Airliner or Cessna.
- **ATC** - the controller as heard over the radio in the cockpit: quiet noise floor, key click, squelch tail.
- **Works with your Discord push-to-talk key** - Pilot Funk finds the key by itself.
- **Learns your microphone** - removes its noise between words and evens out the tone of your voice.
- Windows 10/11, 64 bit.

## Download and install

1. Download **`PilotFunk-Setup-x.y.z.exe`** from [**Releases**](../../releases/latest).
2. Run it. No administrator rights and no Python needed.
   Windows may show *"Windows protected your PC"* because the program is new and not signed:
   click **More info -> Run anyway**.
3. At the end the **setup assistant** opens. It shows what is already fine and can do the rest for you -
   every step is optional and only happens when you click *Run*:
   - download and install the free virtual audio cable **VB-Cable** from vb-audio.com
     (VB-Cable is made by VB-Audio, www.vb-cable.com, and is donationware)
   - set your real microphone and headphones back as Windows defaults
   - allow desktop apps to use the microphone
   - start Pilot Funk with Windows
4. In **Discord -> User Settings -> Voice & Video**:

   | Setting | Value |
   |---|---|
   | Input Device | **CABLE Output (VB-Audio Virtual Cable)** |
   | Input Mode | Push to Talk, release delay 300-600 ms |
   | Noise Suppression | None |
   | Echo Cancellation, Automatic Gain Control | off |

   Pilot Funk does not change Discord's settings itself: they live in Discord's own files next to your
   login data, and Discord does not allow other programs to modify them.

5. Start **Pilot Funk** from the Start menu. Minimize the window - do not close it.

## Keys

In the Pilot Funk window, or in the game with **Ctrl + left Alt + digit**:

| Key | | Key | |
|---|---|---|---|
| 9 | ATC | 0 | Pilot |
| 1-6 | flight phase (pilot) | 7 / 8 | Airliner / Cessna |
| b / d | tone brighter / darker | + / - | ATC noise louder / quieter |
| p | teach the push-to-talk key again | | |

All other settings: Start menu -> **Pilot Funk settings** (a text file - change a value, save, restart Pilot Funk).

## Problems?

| Problem | Fix |
|---|---|
| Nobody hears me | Is the Pilot Funk window open? Is *CABLE Output* the input device in Discord? Hold your push-to-talk key while speaking. |
| Continuous howl | The cable is being used as microphone. Run the setup assistant and set your real microphone as default. |
| No click / no noise at the end | The window title must show *PTT key: ... (3x)* counting up. If not: press **p** in the window and hold your PTT key for 1 second. If the game runs as administrator, run Pilot Funk as administrator too. |
| End noise cut off | Discord: Push to Talk release delay 300-600 ms. |
| Others hear no hiss, or the voice pumps | Discord: Noise Suppression *None*, Echo Cancellation and Automatic Gain Control off. |
| Sounds odd right after starting | Normal: Pilot Funk learns your voice during the first sentences. |
| Antivirus warning | False alarm: Pilot Funk checks which key you hold while speaking, to find your push-to-talk key. It only measures how long keys are held; what you type is never stored or sent. The full source code is in this repository. |

## Privacy

Pilot Funk does not connect to the internet (only the setup assistant, and only if you choose to
download VB-Cable). Your voice is processed live and not recorded. Settings are stored in
`%APPDATA%\Pilot Funk`.

## Build it yourself

Requirements: Python 3, `py -m pip install numpy scipy sounddevice soundfile pyinstaller`, [Inno Setup 6](https://jrsoftware.org/isinfo.php).

- Run from source: `Pilot Funk starten.bat` (settings at the top of `pilot_funk.py`)
- Build the installer: `py installer\bauen.py` -> `installer\ausgabe\PilotFunk-Setup-x.y.z.exe`

The code and comments are mostly in German; the English program version is generated from it by `englisch_bauen.py`.

---

## Deutsch

Pilot Funk sitzt zwischen deinem Mikrofon und Discord und lässt dich klingen wie echter Flugfunk.
Simuliert wird die ganze Funkstrecke - Sender, AM-Träger, Empfänger mit Regelung und Rauschsperre.
Das Klacken beim Drücken und der kurze Rauschstoß beim Loslassen entstehen daraus.

**Installieren:** `PilotFunk-Setup-x.y.z.exe` unter [**Releases**](../../releases/latest) herunterladen und starten
(keine Administratorrechte, kein Python nötig). Zeigt Windows „Der Computer wurde durch Windows geschützt“:
**Weitere Informationen -> Trotzdem ausführen**. Am Ende öffnet sich der Einrichtungs-Assistent, der auf Wunsch
VB-Cable von vb-audio.com lädt und installiert, die Standardgeräte richtig setzt und den Mikrofonzugriff freigibt.

**Discord -> Einstellungen -> Sprache & Video:** Eingabegerät *CABLE Output*, Push-to-Talk mit
Loslassverzögerung 300-600 ms, Rauschunterdrückung *Keine*, Echounterdrückung und automatische Verstärkung aus.

**Tasten** (im Fenster oder im Spiel mit Strg + linkem Alt + Ziffer): 9 = Lotse, 0 = Pilot, 1-6 = Flugphase,
7/8 = Airliner/Cessna, h/d = Klang heller/dunkler, +/- = Rauschen des Lotsen, p = Sprechtaste neu anlernen.
Weitere Einstellungen: Startmenü -> **Pilot Funk Einstellungen**.

Bei Problemen siehe die Tabelle oben - die Lösungen gelten genauso.

## License

MIT - see [LICENSE](LICENSE). VB-Cable is not part of Pilot Funk; VB-Audio's own license applies to it.
