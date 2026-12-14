"""Baut die englische Download-Fassung aus dem deutschen Programm.

Aufruf (in diesem Ordner):   py englisch_bauen.py
Liest   pilot_funk.py, pilot_funk_test.py
Erzeugt den Ordner "Pilot Funk English" (Programm, Startdateien, README.txt) und "Pilot Funk English.zip".

Die Rechnung bleibt unveraendert - uebersetzt werden nur Einstellungen, Meldungen und Texte.
Aendert sich ein deutscher Text im Programm, bricht das Skript mit einem Hinweis ab, statt
still etwas Unuebersetztes auszuliefern.
"""
import io, os, re, sys, tokenize, zipfile

HIER = os.path.dirname(os.path.abspath(__file__))
ZIEL = os.path.join(HIER, "Pilot Funk English")

# ---------------------------------------------------------------- Einstellungen: deutsch -> englisch
# (deutscher Name, englischer Name, englische Erklaerung)
EINSTELLUNGEN = [
    ("MIKROFON", "MICROPHONE", 'part of the device name ("" = Windows default microphone)'),
    ("AUSGABE", "OUTPUT", "the virtual cable that Discord listens to - leave as it is"),
    ("PTT_TASTE", "PTT_KEY", 'your Discord push-to-talk key, e.g. "caps_lock", "v", "mouse4", "mouse5"\n'
                             '"" = Pilot Funk finds the key by itself after two transmissions'),
    ("KLANG", "SOUND", '"radio" = full transmitter/receiver simulation (recommended). Older, simpler variants: "film", "classic"'),
    ("ROLLE", "ROLE", '"pilot" = you transmit from the aircraft, "atc" = you are the controller in the tower'),
    ("FLUGZEUG", "AIRCRAFT", '"airliner" = jet, "cessna" = small propeller aircraft'),
    ("START_PHASE", "START_PHASE", "flight phase right after starting (1-6, the list is shown in the window)"),
    ("STIMMLAGE", "PITCH", "semitones: -2 = slightly deeper, -5 = very deep, 0 = your own voice"),
    ("WAERME", "WARMTH", 'bass/chest tone (0 = off, 2 = a lot) - only for the variants "film" and "classic"'),
    ("RESONANZ", "RESONANCE", 'bright radio peak near 3 kHz (0 = off) - only for the variant "classic"'),
    ("TOENE", "BEEPS", "pilot: extra beep at the start and end of a transmission (True = on). Real aviation radios do not beep."),
    ("TON_LAUT", "BEEP_VOLUME", "volume of those beeps"),
    ("KLACK_LAUT", "CLICK_VOLUME", "key click: clear for ATC, soft for the pilot (0 = off, 0.5 = quieter)"),
    ("LERNEN", "LEARNING", "learns your microphone noise and the tone of your voice and evens out both (pilot + ATC)"),
    ("PILOT_KLANG", "PILOT_TONE", "pilot: tone colour, -2 = darker, +2 = brighter (in the window: keys b and d)"),
    ("LOTSE_KLANG", "ATC_TONE", "ATC: tone colour, -2 = darker, 0 = like a real recording, +2 = brighter (keys b and d)"),
    ("LOTSE_RAUSCHEN", "ATC_NOISE", "ATC: noise floor in dB below the speech peaks (-30 = clearly audible, -45 = almost gone; keys + and -)"),
    ("SQUELCH_LAUT", "SQUELCH_VOLUME", "noise burst when you release the key, pilot + ATC (0.5 = quieter, 1.5 = louder)"),
    ("LAUTSTAERKE", "VOLUME", "overall volume"),
    ("KOMPRESSION", "COMPRESSION", 'speech processor (0.5 - 2) - only for the variants "film" and "classic"'),
    ("VERZERRUNG", "DISTORTION", "overmodulation/clipping of the transmitter (0 = clean, 2 = strong)"),
    ("COCKPIT", "COCKPIT", "pilot: engine/cabin noise in the microphone (0 = off)"),
    ("FUNKRAUSCHEN", "RADIO_NOISE", "pilot: receiver noise (0 = off)"),
    ("SIGNAL_SCHWANKUNG", "SIGNAL_FADING", "pilot: slight fading as with distance (0 = off)"),
    ("STILLE_SCHWELLE", "SILENCE_THRESHOLD", "below this level your microphone is muted (raise it if background sounds get through)"),
]
FESTE_WERTE = {"MIKROFON": '""', "PTT_TASTE": '""'}                       # im Paket nie die eigenen Geraete des Besitzers
KLANG_WERTE = {'"neu"': '"radio"', '"film"': '"film"', '"funk"': '"classic"'}

KOPF = '''"""Pilot Funk - airline radio voice for Discord.
Microphone -> headset/cockpit -> speech processor -> AM radio link -> receiver -> CABLE Input
Discord: microphone = "CABLE Output", push-to-talk release delay 300-600 ms, noise suppression off.
Start it with "2 - Start Pilot Funk.bat". Minimize the window, do not close it. See README.txt.
"""
import sys, queue
import numpy as np
import sounddevice as sd
from scipy.signal import butter, sosfilt, sosfilt_zi

# ---------- Settings (change a value, save the file, restart Pilot Funk) ----------
%s# ---------------------------------------------------------------------------------
'''

# ---------------------------------------------------------------- Texte im Programm: deutsch -> englisch
# (deutsch, englisch[, wie oft der deutsche Text vorkommen muss])
TEXTE = [
    # Geraete oeffnen
    ('print("ACHTUNG: Dein Windows-Standardmikrofon ist das virtuelle Kabel. Das wuerde ein Dauerpiepen erzeugen.")',
     'print("WARNING: Your Windows default microphone is the virtual cable. That would cause a continuous howl.")'),
    ('print("Gefundene echte Mikrofone:")', 'print("Real microphones found:")'),
    ('input("Kein echtes Mikrofon gefunden. Enter zum Beenden...")', 'input("No real microphone found. Press Enter to quit...")'),
    ('print(f"Benutze stattdessen: {name}")', 'print(f"Using this one instead: {name}")'),
    ('\'Falls das falsch ist: bei MIKROFON = "" einen Teil des richtigen Namens eintragen - \' + ("in der Datei \'Pilot Funk Einstellungen\' im Startmenue." if getattr(sys, "frozen", False) else "oben in pilot_funk.py.")',
     '\'If that is the wrong one: enter part of the right name at MICROPHONE = "" - \' + ("in the file \'Pilot Funk settings\' in the Start menu." if getattr(sys, "frozen", False) else "at the top of pilot_funk.py.")'),
    ("{'Mikrofon' if kind == 'in' else 'Ausgabe '}", "{'Microphone' if kind == 'in' else 'Output    '}"),
    (r'''print(f"\nKonnte '{name}' nicht öffnen:")''', r'''print(f"\nCould not open '{name}':")'''),
    ('"  Gerät nicht gefunden."', '"  Device not found."'),
    (r'print("\nTipp: Programme schließen, die das Mikrofon exklusiv nutzen (z.B. Cantabile, OBS, DAW).")',
     r'print("\nTip: close programs that use the microphone exclusively (e.g. Cantabile, OBS, a DAW).")'),
    ('input("Enter zum Beenden...")', 'input("Press Enter to quit...")'),
    # Flugphasen, Status, Fenstertitel
    ('"1": ("Am Boden / Gate", ', '"1": ("On the ground / gate", '),
    ('"3": ("Steigflug",  ', '"3": ("Climb",  '),
    ('"4": ("Reiseflughöhe",  ', '"4": ("Cruise",  '),
    ('"5": ("Sinkflug",  ', '"5": ("Descent",  '),
    ('"6": ("Anflug / Landung",', '"6": ("Approach / landing",'),
    ('return "LOTSE (Tower)"', 'return "ATC (tower)"'),
    ('f"  |  Sprechtaste: {name_von(w.vk)} ({ptt_zahl[0]}x)" if w.vk else "  |  Sprechtaste: noch unbekannt"',
     'f"  |  PTT key: {name_von(w.vk)} ({ptt_zahl[0]}x)" if w.vk else "  |  PTT key: not known yet"'),
    ('print(f">> Jetzt aktiv: {status_text()}")', 'print(f">> Now active: {status_text()}")'),
    # Tasten im Fenster
    ('print(f"   Rauschen Lotse: {lotse_rauschen:.0f} dB unter der Stimme (gemerkt)")',
     'print(f"   ATC noise: {lotse_rauschen:.0f} dB below the voice (saved)")'),
    ('if z in ("h", "H", "d", "D"):', 'if z in ("b", "B", "d", "D"):'),
    ('(0.5 if z in ("h", "H") else -0.5)', '(0.5 if z in ("b", "B") else -0.5)'),
    ('''print(f"   Klang {'Lotse' if rolle == 'atc' else 'Pilot'}: {wert:+.1f}  ({2 * wert:+.0f} dB oberhalb von 1,2 kHz, gemerkt)")''',
     '''print(f"   {'ATC' if rolle == 'atc' else 'Pilot'} tone: {wert:+.1f}  ({2 * wert:+.0f} dB above 1.2 kHz, saved)")'''),
    ('print(f"   Taste {z} gilt nur fuer den Piloten - du bleibst LOTSE. (Zurueck zum Piloten: Taste 0)")',
     'print(f"   Key {z} only applies to the pilot - you stay ATC. (Back to pilot: key 0)")'),
    # Tastennamen
    ('''VK_NAMEN = {"maus4": 0x05, "maus5": 0x06, "mausmitte": 0x04, "caps_lock": 0x14, "scroll_lock": 0x91, "pause": 0x13,
            "leertaste": 0x20, "tab": 0x09, "strg_l": 0xA2, "strg_r": 0xA3, "alt_l": 0xA4, "alt_r": 0xA5,
            "shift_l": 0xA0, "shift_r": 0xA1, "einfg": 0x2D, "entf": 0x2E, "pos1": 0x24, "ende": 0x23,
            "bild_auf": 0x21, "bild_ab": 0x22, "strg": 0x11, "ctrl": 0x11, "alt": 0x12, "shift": 0x10, "space": 0x20}''',
     '''VK_NAMEN = {"mouse4": 0x05, "mouse5": 0x06, "mouse_middle": 0x04, "caps_lock": 0x14, "scroll_lock": 0x91, "pause": 0x13,
            "space": 0x20, "tab": 0x09, "ctrl_l": 0xA2, "ctrl_r": 0xA3, "alt_l": 0xA4, "alt_r": 0xA5,
            "shift_l": 0xA0, "shift_r": 0xA1, "insert": 0x2D, "delete": 0x2E, "home": 0x24, "end": 0x23,
            "page_up": 0x21, "page_down": 0x22, "ctrl": 0x11, "alt": 0x12, "shift": 0x10}'''),
    # Sprechtaste und Gemerktes
    ('self._nimm(v, True, out, "gelernt")', 'self._nimm(v, True, out, "learned")'),
    ('self._nimm(v, False, out, "erkannt")', 'self._nimm(v, False, out, "detected")'),
    ('"pilot_funk_merker.txt"', '"pilot_funk_saved.txt"'),
    ('"einstellungen.txt"', '"settings.txt"'),
    ('print(f"Gemerkt: Rauschen Lotse {lotse_rauschen:.0f} dB, Klang Lotse {lotse_klang:+.1f}, Klang Pilot {pilot_klang:+.1f}")',
     'print(f"Saved settings: ATC noise {lotse_rauschen:.0f} dB, ATC tone {lotse_klang:+.1f}, pilot tone {pilot_klang:+.1f}")'),
    ('vk_von(PTT_TASTE), False, "eingestellt"', 'vk_von(PTT_TASTE), False, "configured"'),
    ('teile[1] == "fest", "gemerkt"', 'teile[1] == "fest", "remembered"'),
    ('print(f"Sprechtaste: {name_von(vk)} ({woher}). Benutzt du eine andere, merkt das Programm es nach zwei Funkspruechen selbst.")',
     'print(f"Push-to-talk key: {name_von(vk)} ({woher}). If you use a different one, Pilot Funk notices by itself after two transmissions.")'),
    ('print("Sprechtaste: noch unbekannt. Das Programm erkennt sie nach zwei Funkspruechen selbst (oder Taste p im Fenster).")',
     'print("Push-to-talk key: not known yet. Pilot Funk finds it by itself after two transmissions (or press p in this window).")'),
    ('''print(f"[PTT] gedrückt ({'Lotse' if rolle == 'atc' else 'Pilot'})" + ("  - ab jetzt nur noch als Zaehler im Fenstertitel" if ptt_zahl[0] == 3 else ""))''',
     '''print(f"[PTT] pressed ({'ATC' if rolle == 'atc' else 'pilot'})" + ("  - from now on only counted in the window title" if ptt_zahl[0] == 3 else ""))'''),
    ('print(f">> Sprechtaste {m[2]}: {name_von(m[1])}. Ab jetzt kommen Klacken und Rauschstoss genau mit deiner Taste.")',
     'print(f">> Push-to-talk key {m[2]}: {name_von(m[1])}. From now on the click and the end noise follow your key exactly.")'),
    ('print("   Keine Taste erkannt. Nochmal: p druecken, dann die Sprechtaste 1 Sekunde halten.")',
     'print("   No key detected. Try again: press p, then hold your push-to-talk key for 1 second.")'),
    ('print("   Tastenabfrage:", m[1])', 'print("   Key polling:", m[1])'),
    # Start
    (r'''print("\n>> Pilot Funk läuft. In Discord als Mikrofon 'CABLE Output' wählen.")''',
     r'''print("\n>> Pilot Funk is running. In Discord select 'CABLE Output' as your microphone.")'''),
    ('print("   Fenster minimieren – nicht schließen. Beenden mit Strg+C.")',
     'print("   Minimize this window - do not close it. Quit with Ctrl+C.")'),
    (r'print("\n   Tasten hier im Fenster - oder im Spiel mit Strg + linkem Alt + Ziffer:")',
     r'print("\n   Keys in this window - or in the game with Ctrl + left Alt + digit:")'),
    ('print("     9 = LOTSE (ATC)      0 = PILOT")', 'print("     9 = ATC (tower)      0 = PILOT")'),
    ('print("   Nur als Pilot:")', 'print("   Pilot only:")'),
    ('print("   Als Lotse haben die Tasten 1-8 keine Wirkung.")', 'print("   As ATC the keys 1-8 have no effect.")'),
    ('print("     + / - = Rauschen des Lotsen lauter / leiser      p = Sprechtaste neu anlernen")',
     'print("     + / - = ATC noise louder / quieter            p = teach the push-to-talk key again")'),
    (r'print("     h / d = Klang heller / dunkler (fuer die Rolle, die gerade aktiv ist)\n")',
     r'print("     b / d = tone brighter / darker (for the role that is active right now)\n")'),
    ('print("   Halte jetzt deine Discord-Sprechtaste gedrueckt (etwa 1 Sekunde) ...")',
     'print("   Now hold your Discord push-to-talk key (about 1 second) ...")'),
    # Auswahl der Klangvariante
    ('if KLANG == "neu": process = process_neu', 'if KLANG == "radio": process = process_neu'),
    # Beschreibungen der Funktionen
    ('"""Probiert WASAPI, MME, DirectSound nacheinander, bis das Gerät aufgeht."""',
     '"""Tries WASAPI, MME and DirectSound one after another until the device opens."""'),
    ('"""kurze Töne hintereinander, weich ein-/ausgeblendet"""', '"""short tones one after another, faded in and out softly"""'),
    ('"""eine Zifferntaste: im Fenster getippt oder im Spiel mit Strg + linkem Alt"""',
     '"""a digit key: typed in the window or pressed in the game with Ctrl + left Alt"""'),
    ('"""mechanisches Klacken der Sprechtaste: Kontakt + kurzes Nachprellen"""',
     '"""mechanical click of the push-to-talk switch: contact + short bounce"""'),
    ('"""Hintergrund im Pilotenmikro: blendet weich zwischen Airliner und Cessna"""',
     '"""background in the pilot\'s microphone: cross-fades smoothly between airliner and Cessna"""'),
    ('"""Sprechtaste des Piloten: ein einzelnes, weiches Knacken (geht mit durch den Sender)"""',
     '"""the pilot\'s push-to-talk switch: one single soft click (it passes through the transmitter)"""'),
    ('''"""Sprechtaste (ersatzweise die Stimme) schaltet den Traeger des Senders - fuer Pilot und Lotse gleich.
    Liefert das Sprachsignal, den Traegerverlauf (0..1) fuer diesen Block und was die Taste gerade getan hat:
    "los" = losgelassen, eine Zahl = Traeger geht mit der Taste an (ab diesem Abtastwert), None = nichts."""''',
     '''"""The push-to-talk key (or, as a fallback, the voice) switches the transmitter carrier - same for pilot and ATC.
    Returns the speech signal, the carrier level (0..1) for this block and what the key just did:
    "los" = released, a number = the carrier comes on with the key (from this sample on), None = nothing."""'''),
    ('''"""Funkempfaenger: Regelung (AGC) und Rauschsperre in 1-ms-Schritten.
    e = Huellkurve des Empfangssignals. Liefert Verstaerkung und Sperre (0..1) je Abtastwert."""''',
     '''"""Radio receiver: AGC and squelch in 1 ms steps.
    e = envelope of the received signal. Returns gain and squelch (0..1) for every sample."""'''),
]

# Kommentare: nur diese bleiben (uebersetzt), alle anderen entfallen in der englischen Fassung.
KOMMENTARE = {
    "# Signalkette nach echtem Flugfunk (VHF-AM):": "# Signal chain modelled on real aviation radio (VHF AM):",
    "# Headset-Mikro (geräuschkompensiert) -> Sprachprozessor/Clipper -> AM-Sender (Übermodulation)":
        "# headset microphone (noise cancelling) -> speech processor/clipper -> AM transmitter (overmodulation)",
    "# -> Funkband ~300-3000 Hz -> Empfänger (AGC, Rauschen, Squelch)": "# -> radio band ~300-3000 Hz -> receiver (AGC, noise, squelch)",
    "# ---------- Echtzeit-Pitch-Shifter (zwei überblendete Lesezeiger) ----------":
        "# ---------- Real-time pitch shifter (two cross-faded read pointers) ----------",
    "# ---------- Flugphasen ----------": "# ---------- Flight phases ----------",
    "# eng = Triebwerksdröhnen, air = Luftstrom, whine = Turbinen-Pfeifen, rumble = Rollgeräusch/Turbulenz,":
        "# eng = engine drone, air = airflow, whine = turbine whine, rumble = rolling noise/turbulence,",
    "# signal = Funksignal-Stärke (weit weg vom Tower = schwächer, mehr Rauschen)":
        "# signal = radio signal strength (far from the tower = weaker, more noise)",
    "# ---------- Flugzeugtyp ----------": "# ---------- Aircraft type ----------",
    "# Cessna: Kolbenmotor + Propeller. rpm = Drehzahl, eng = Motorlautstaerke, air = Fahrtwind, rumble = Rollen/Turbulenz":
        "# Cessna: piston engine + propeller. rpm = engine speed, eng = engine volume, air = airflow, rumble = rolling/turbulence",
    '# ================= KLANG "film": saubere, produzierte Funkstimme =================':
        '# ================= SOUND "film": clean, produced radio voice (older variant) =================',
    "# ================= PILOT: du klingst wie aus dem Funkempfaenger =================":
        "# ================= PILOT: you sound as if heard through a radio receiver =================",
    "# Vorstufe (lernt Mikrofonrauschen + Stimmklang, siehe Klasse Vorstufe weiter unten)":
        "# Front end (learns microphone noise + voice tone, see class Vorstufe further down)",
    "# Sender im Flugzeug: Cockpitlaerm im Mikro -> Hoehenanhebung -> Sprach-Clipper -> steiles Kanalfilter":
        "# Transmitter in the aircraft: cockpit noise in the mic -> pre-emphasis -> speech clipper -> steep channel filter",
    "# Funkstrecke: getasteter AM-Traeger + Rauschen. Empfaenger: Regelung, Rauschsperre, Lautsprecher-Resonanz.":
        "# Radio link: keyed AM carrier + noise. Receiver: AGC, squelch, loudspeaker resonance.",
    '# Anfang und Ende eines Funkspruchs sind nicht "eingespielt": Mit dem Traeger geht die Rauschsperre auf ("Pt"),':
        '# The start and end of a transmission are not played-back samples: when the carrier appears the squelch opens ("pt"),',
    '# beim Loslassen faellt der Traeger weg, das Rauschen schwillt kurz an und die Sperre schnappt zu ("Kschht").':
        '# on release the carrier drops, the noise swells briefly and the squelch snaps shut ("kshht").',
    "# ================= Gemeinsame Bausteine fuer Pilot und Lotse =================":
        "# ================= Shared building blocks for pilot and ATC =================",
    "# Lernende Vorstufe (Pilot und Lotse haben je eine eigene). Sie lernt waehrend du sprichst":
        "# Learning front end (pilot and ATC each have their own). While you speak it learns",
    "#   - dein Mikrofonrauschen: wird zwischen den Woertern weggeregelt":
        "#   - your microphone noise: it is turned down between the words",
    "#   - den Klang deiner Stimme/deines Mikros: wird langsam auf die Soll-Energieverteilung gezogen":
        "#   - the tone of your voice/microphone: slowly pulled towards the target energy distribution",
    "# und macht per Pegelautomatik jede Silbe gleich laut, ohne in Pausen Rauschen hochzuziehen.":
        "# and its level control makes every syllable equally loud without pumping up noise in the pauses.",
    "# ---------- LOTSE: komplette AM-Funkstrecke, so wie man die Flugsicherung im Cockpit hoert ----------":
        "# ---------- ATC: complete AM radio link, the way air traffic control sounds in the cockpit ----------",
    "# Arbeitsplatz (Vorstufe) -> Sender der Bodenstation (Begrenzer, 300-2700 Hz)":
        "# Controller position (front end) -> ground station transmitter (limiter, 300-2700 Hz)",
    "# -> AM-Traeger mit HF-Rauschen -> Bordfunkgeraet: Huellkurven-Demodulator, Regelung (AGC), Rauschsperre":
        "# -> AM carrier with RF noise -> airborne receiver: envelope detector, AGC, squelch",
    '# Nichts davon ist "eingespielt": Rauschteppich, das Anschwellen und Abreissen des Rauschens beim':
        "# None of it is a played-back sample: the noise floor, the swelling and cut-off of the noise on",
    "# Loslassen und das Zuschnappen der Rauschsperre entstehen aus der Simulation selbst.":
        "# release and the snap of the squelch all come out of the simulation itself.",
    "# ---------- Sprechtaste + Tasten im Spiel: direkt beim System abgefragt (kein Hook, der ausfallen kann) ----------":
        "# ---------- Push-to-talk key + in-game keys: polled directly from the system (no hook that could fail) ----------",
    "# Kennt die Sprechtaste (dein Discord-PTT) und findet sie notfalls selbst heraus:":
        "# Knows the push-to-talk key (your Discord PTT) and, if needed, finds it by itself:",
    "# Es ist die Taste, die du gedrueckt haeltst, waehrend du sprichst. Gezaehlt werden nur":
        "# it is the key you hold down while you speak. Only hold times are counted -",
    "# Haltezeiten - was du tippst, wird nirgends gespeichert.":
        "# what you type is never stored anywhere.",
}

# Woerter, die in keinem Text der englischen Fassung mehr stehen duerfen (Pruefung am Ende)
DEUTSCH = ["Taste", "Sprech", "Lotse", "Rausch", "Klang", "nicht", " und ", " oder ", "rueck", "gemerkt", "Mikro", " fuer ", "Funkspr",
           "Fenster", "halten", "Beenden", "erkannt", "gelernt", "eingestellt", "Flug", "heller", "dunkler", "leiser", "lauter", "Strg",
           " ist ", " der ", " die ", " das ", "Dein", "dein", "Ausgabe", "Geraet"]
ERLAUBT = {"lernaus", "fehler"}                                         # interne Kennwoerter, erscheinen nie auf dem Bildschirm

TEST_TEXTE = [
    ('''"""Pilot Funk TEST: nimmt 8 Sekunden von deinem Mikrofon auf, legt den Funk-Effekt drauf
und spielt dir das Ergebnis über deine normalen Lautsprecher/Kopfhörer vor (ohne Discord).
Speichert test_roh.wav (Original) und test_funk.wav (mit Effekt) in diesem Ordner.
"""''', '''"""Pilot Funk TEST: records 8 seconds from your microphone, applies the radio effect
and plays the result through your normal speakers/headphones (without Discord).
Saves test_raw.wav (original) and test_radio.wav (with effect) in this folder.
"""'''),
    ('ns["MIKROFON"]', 'ns["MICROPHONE"]'),
    ('print(f"Aufnahme startet in {i}...")', 'print(f"Recording starts in {i}...")'),
    (r'print("\n>>> JETZT SPRECHEN (8 Sekunden), z.B. einen Funkspruch <<<")', r'print("\n>>> SPEAK NOW (8 seconds), for example a radio call <<<")'),
    ('sf.write("test_roh.wav", roh, RATE); sf.write("test_funk.wav", funk, RATE)', 'sf.write("test_raw.wav", roh, RATE); sf.write("test_radio.wav", funk, RATE)'),
    ('print(f"Mikrofon-Pegel: laut {np.abs(roh).max():.3f}, mittel {np.sqrt((roh**2).mean()):.4f}")',
     'print(f"Microphone level: peak {np.abs(roh).max():.3f}, average {np.sqrt((roh**2).mean()):.4f}")'),
    ('print("Spiele das Ergebnis ab...")', 'print("Playing the result...")'),
    ('print("Fertig. Dateien: test_roh.wav und test_funk.wav")', 'print("Done. Files: test_raw.wav and test_radio.wav")'),
]

NICHT_ENTPACKT = '''if not exist pilot_funk.py (
  echo pilot_funk.py is not in this folder.
  echo Please unzip the whole folder first: right-click the zip file, choose "Extract All",
  echo then start this file from the extracted folder.
  pause
  exit /b 1
)
'''
BAT = {
    "1 - Install.bat": '''@echo off
title Pilot Funk - Installation
cd /d "%~dp0"
''' + NICHT_ENTPACKT + '''where py >nul 2>nul
if errorlevel 1 (
  echo Python was not found.
  echo Please install Python first: https://www.python.org/downloads/
  echo In the installer tick "Add python.exe to PATH", then run this file again.
  pause
  exit /b 1
)
echo Installing the required packages, this takes 1-2 minutes...
py -m pip install --upgrade numpy scipy sounddevice soundfile
if errorlevel 1 (
  echo.
  echo ERROR during installation. Please copy the text above and look it up in README.txt, section 6.
) else (
  echo.
  echo Done! Now double-click "2 - Start Pilot Funk.bat".
)
pause
''',
    "2 - Start Pilot Funk.bat": '''@echo off
title Pilot Funk
cd /d "%~dp0"
''' + NICHT_ENTPACKT + '''set PYTHONIOENCODING=utf-8
py pilot_funk.py
pause
''',
    "3 - Test (listen without Discord).bat": '''@echo off
title Pilot Funk Test
cd /d "%~dp0"
''' + NICHT_ENTPACKT + '''set PYTHONIOENCODING=utf-8
py pilot_funk_test.py
pause
''',
}

README = r'''PILOT FUNK - airline radio voice for Discord
============================================

Pilot Funk makes your voice in Discord sound like aviation radio. There are two roles:

  PILOT  You transmit from the cockpit: radio voice with engine and cabin background that
         changes with the flight phase. Airliner or small Cessna.
  ATC    You are the controller in the tower, heard over the radio.

When you press your push-to-talk key, the transmitter keys up with a soft click. When you
release it, you hear the short burst of noise a real aviation radio makes before its
squelch closes. Between your transmissions there is silence.

How it is connected:
  your microphone -> Pilot Funk -> virtual audio cable (VB-Cable) -> Discord

Runs on Windows only.

Contents
  1. One-time setup
  2. Discord settings
  3. Using it
  4. Keys
  5. Fine tuning
  6. Troubleshooting
  7. Privacy and uninstalling


1. ONE-TIME SETUP
-----------------
1. Unzip the whole folder first: right-click the zip file and choose "Extract All".
   Do not start the files from inside the zip window.

2. Install Python: https://www.python.org/downloads/
   In the installer tick "Add python.exe to PATH".

3. Install VB-Cable (a free virtual audio cable): https://vb-audio.com/Cable/
   Unzip it, run "VBCABLE_Setup_x64.exe" as administrator, then restart the PC.
   IMPORTANT: afterwards check in the Windows sound settings that your real microphone
   and your headphones are still the default devices (not "CABLE").

4. Double-click "1 - Install.bat" and wait until it says "Done!".

5. Push-to-talk key: there is nothing to enter.
   Pilot Funk finds the key by itself: it is the key you hold down while you speak.
   After two transmissions the window shows ">> Push-to-talk key detected: ..." and from
   then on the click and the end noise follow your key exactly. The key is remembered
   (file pilot_funk_ptt.txt).
   To set it right away: press p in the Pilot Funk window, then hold your push-to-talk
   key for 1 second.
   The window title shows which key is used and how often it has been pressed.

6. Only if Pilot Funk should not use your Windows default microphone:
   Open pilot_funk.py with Notepad (right-click -> "Edit", or "Open with" -> Notepad) and
   enter part of the device name near the top, for example
       MICROPHONE = "Yeti"


2. DISCORD SETTINGS   (User Settings -> Voice & Video)
------------------------------------------------------
  Input Device                 CABLE Output (VB-Audio Virtual Cable)
  Output Device                your headphones, as before
  Input Mode                   Push to Talk
  Push to Talk Release Delay   300 to 600 ms (otherwise the end noise is cut off)
  Noise Suppression            None
  Echo Cancellation            off
  Automatic Gain Control       off (recommended)

If you use Voice Activity instead of Push to Talk: also switch off "Automatically
determine input sensitivity" and move the slider far to the left. Your voice then
switches the transmitter on and off, and there is no key click.


3. USING IT
-----------
- Double-click "2 - Start Pilot Funk.bat".
  The black window must show ">> Pilot Funk is running."
  Minimize the window, do NOT close it. Closing the window quits Pilot Funk.

- Talk with your Discord push-to-talk key as usual. The others hear you only while you
  hold the key. After pressing, wait a split second before you speak: the first tenth of
  a second is not transmitted, like a real radio that needs a moment to key up.

- Testing in Discord ("Mic Test"): hold your push-to-talk key while you speak. Without
  the key the transmitter is off and you hear nothing.

- The first sentences after every start do not sound finished yet. Pilot Funk learns your
  microphone noise and the tone of your voice while you speak and evens out both. After a
  few sentences the sound has settled.

- "3 - Test (listen without Discord).bat" records 8 seconds and plays the result back
  through your normal headphones or speakers. It saves test_raw.wav and test_radio.wav
  in this folder.


4. KEYS
-------
Type these in the Pilot Funk window. The digits also work while you are in the game:
hold Ctrl + LEFT Alt and press the digit (AltGr does not count).

  9 = ATC (tower)                0 = pilot

  Pilot only:
  1 = On the ground / gate       4 = Cruise
  2 = Taxi                       5 = Descent
  3 = Climb                      6 = Approach / landing
  7 = Airliner (jet)             8 = Cessna (propeller)

  b / d   tone brighter / darker, for the role that is active right now
  + / -   ATC noise louder / quieter
  p       teach the push-to-talk key again

What is active right now is shown in the window title and in the line ">> Now active: ...".
As ATC the keys 1 to 8 have no effect. Press 0 to go back to the pilot.
Tone and noise are remembered for the next start (file pilot_funk_saved.txt).


5. FINE TUNING   (top of pilot_funk.py - change a value, save, restart Pilot Funk)
-------------------------------------------------------------------------------
  ROLE, AIRCRAFT, START_PHASE   what is active right after starting
  CLICK_VOLUME        key click: clear for ATC, soft for the pilot (0 = off)
  SQUELCH_VOLUME      noise burst when you release the key (0.5 = quieter, 1.5 = louder)
  ATC_NOISE           ATC: noise floor in dB below your voice
                      (-30 = clearly audible, -45 = almost gone)
  PILOT_TONE, ATC_TONE   tone colour, -2 = darker, +2 = brighter (same as keys b and d)
  DISTORTION          0 = clean, 1 = rougher
  COCKPIT             pilot: engine and cabin noise (0 = off)
  RADIO_NOISE         pilot: receiver noise (0 = off)
  SIGNAL_FADING       pilot: slight fading as with distance (0 = off)
  PITCH               -2 = slightly deeper voice, 0 = your own voice
  BEEPS, BEEP_VOLUME  pilot: extra beep at the start and end of a transmission. Normally
                      off, because real aviation radios do not beep. BEEPS = True turns
                      it on.
  LEARNING            False = switch off the automatic noise and tone matching
  SILENCE_THRESHOLD   higher if background sounds get through,
                      lower if your voice is chopped up
  VOLUME              overall volume
  SOUND               "radio" is the full simulation described here. "film" and "classic"
                      are older, simpler variants. WARMTH, RESONANCE and COMPRESSION only
                      affect those two.


6. TROUBLESHOOTING
------------------
INSTALLING AND STARTING

* "pilot_funk.py is not in this folder."  or
  "can't open file ... pilot_funk.py: No such file or directory"
  You started a file from inside the zip. Extract the whole folder first (right-click the
  zip -> "Extract All") and start the files from the extracted folder.

* "Python was not found."
  Python is not installed, or it was installed without "Add python.exe to PATH".
  Install it from https://www.python.org/downloads/ and tick that box. If you installed
  Python from the Microsoft Store and the message stays, use the python.org installer.

* "ERROR during installation."
  Usually there is no internet connection, or a security program blocks the download.
  Check the connection and run "1 - Install.bat" again. If it still fails, send the text
  from the window to the person who gave you Pilot Funk.

* "ModuleNotFoundError: No module named ..." when starting
  "1 - Install.bat" has not been run yet, or it ended with an error. Run it again.

* Windows asks whether you really want to run the .bat file
  Windows does that with downloaded files. The .bat files are plain text - you can open
  them with Notepad and read what they do before you allow it.

* "Could not open 'CABLE Input':" ... "Device not found."
  VB-Cable is not installed, or the PC has not been restarted since installing it.

* "Could not open '...':" with your microphone's name
  Another program is using the microphone exclusively (the window names a few examples),
  or Windows blocks it: Settings -> Privacy & security -> Microphone -> "Let desktop apps
  access your microphone" must be on. If you entered a name at MICROPHONE, check the
  spelling - part of the name is enough.

* The window closes or stops with some other error text
  Copy the text from the window and send it to the person who gave you Pilot Funk.

NOBODY HEARS ME

* The input bar in Discord does not move
  - Is the Pilot Funk window still open and does it show ">> Pilot Funk is running."?
  - Is "CABLE Output" selected as Input Device in Discord?
  - Hold your push-to-talk key while you speak. Without the key the transmitter is off.
  - The line "Microphone: ..." in the window must show your real microphone. If it shows
    the wrong device, enter the right one at MICROPHONE (setup step 6).

* I hear a loud continuous howl or beep
  The virtual cable is being used as the microphone, so Pilot Funk hears itself. In the
  window the line "Microphone: ..." then shows "CABLE Output". Fix: make your real
  microphone the default input device in Windows (Settings -> System -> Sound -> Input),
  or enter part of its name at MICROPHONE (setup step 6). If only the Windows default is
  wrong, Pilot Funk notices and picks a real microphone by itself.

CLICK AND END NOISE

* No click at the start and no noise burst at the end
  Pilot Funk does not know your push-to-talk key. The window title must show
  "PTT key: ... (3x)" and the number must go up with every transmission. If it does not:
  press p in the window and hold your push-to-talk key for 1 second.
  If the game runs as administrator, start "2 - Start Pilot Funk.bat" the same way
  (right-click -> "Run as administrator"). Otherwise Windows hides your key presses from
  Pilot Funk while the game is in front.

* The click works, but the noise burst at the end is missing or cut off
  Discord stops sending too early. Set "Push to Talk Release Delay" to 300-600 ms.
  Also make sure SQUELCH_VOLUME is not 0.

* Pilot Funk picked the wrong key (for example a key you hold while moving in the game)
  Press p in the window and hold the right key for 1 second. A key taught this way is
  never replaced automatically.

* The first word of every transmission is missing
  Wait a split second after pressing the key before you speak.

* In-game Ctrl + Alt + digit does nothing
  It must be the LEFT Alt key. If the game runs as administrator, start Pilot Funk as
  administrator too. The digits always work when you type them in the Pilot Funk window.

* The keys 1 to 8 do nothing
  You are ATC. Flight phase and aircraft only exist for the pilot. Press 0.

SOUND

* It sounds dull, odd or uneven right after starting
  That is the learning phase. Speak a few sentences.

* Too bright or too dark
  Press b or d in the window while you are in that role. Every press is a small step,
  and the setting is remembered.

* Too much or too little noise as ATC
  Press + or - in the window.

* Others say there is no hiss at all, or the voice pumps and gurgles
  Discord is filtering the sound. Set Noise Suppression to "None" and switch off
  Echo Cancellation and Automatic Gain Control.

* My voice is chopped up, or quiet word endings disappear
  Speak a little louder or closer to the microphone, or raise the microphone level in
  Windows. If that does not help, lower SILENCE_THRESHOLD (for example 0.004).

* Keyboard, fan or breathing noise gets through
  Raise SILENCE_THRESHOLD (for example 0.012).

* Short dropouts or crackling
  The PC is too busy to process the sound in time. Close programs you do not need. Other
  audio tools that also change the microphone sound should be switched off.

* The click or the end noise is too loud or too quiet
  CLICK_VOLUME and SQUELCH_VOLUME at the top of pilot_funk.py.


7. PRIVACY AND UNINSTALLING
---------------------------
- Pilot Funk does not connect to the internet. Only "1 - Install.bat" downloads the
  required Python packages once.
- Your voice is processed live and passed on to the virtual cable. Nothing is recorded.
  The only exception is the test tool (file 3), which saves two WAV files in this folder.
- To find your push-to-talk key, Pilot Funk checks which key is held down while you
  speak. It only measures how long keys are held. What you type is never stored or sent.
- It writes two small text files into its own folder: pilot_funk_ptt.txt (your key) and
  pilot_funk_saved.txt (tone and noise settings). Delete them to start fresh.

Uninstalling: delete this folder. VB-Cable can be removed by running its setup again and
choosing "Remove Driver". In Discord, select your normal microphone again as Input Device.
'''


def ersetze(text, paare, wo):
    for p in paare:
        a, b, n = (p + (1,))[:3]
        if text.count(a) != n:
            sys.exit("ABBRUCH (%s): dieser deutsche Text kommt %d-mal vor statt %d-mal:\n%s" % (wo, text.count(a), n, a))
        text = text.replace(a, b)
    return text


def kopf_bauen(src):
    ende = "# -----------------------------------\n"
    if src.count(ende) != 1: sys.exit("ABBRUCH: Ende des Einstellungsblocks nicht gefunden")
    alt, rest = src.split(ende)
    zeilen = []
    for de, en, erkl in EINSTELLUNGEN:
        m = re.search(r"(?m)^%s\s*=\s*(.*?)\s*(?:#.*)?$" % de, alt)
        if not m: sys.exit("ABBRUCH: Einstellung %s fehlt im deutschen Programm" % de)
        wert = FESTE_WERTE.get(de, m.group(1))
        if de == "KLANG":
            if wert not in KLANG_WERTE: sys.exit("ABBRUCH: unbekannter KLANG %s" % wert)
            wert = KLANG_WERTE[wert]
        erkl = erkl.split("\n")
        zeilen.append("%-17s = %-14s # %s\n" % (en, wert, erkl[0]))
        zeilen += [" " * 35 + "# " + e + "\n" for e in erkl[1:]]
    bekannt = {de for de, _, _ in EINSTELLUNGEN}
    for name in re.findall(r"(?m)^([A-Z_]+)\s*=", alt):
        if name not in bekannt: sys.exit("ABBRUCH: neue Einstellung %s hat noch keine englische Fassung" % name)
    kopf = KOPF % "".join(zeilen)
    return kopf, rest, kopf.count("\n")


def kommentare(src, ab_zeile):
    zeilen = src.split("\n"); weg = set(); benutzt = set()
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type != tokenize.COMMENT or t.start[0] <= ab_zeile: continue
        z, s = t.start[0] - 1, t.start[1]; text = t.string.rstrip()
        if text in KOMMENTARE:
            zeilen[z] = zeilen[z][:s] + KOMMENTARE[text]; benutzt.add(text)
        else:
            davor = zeilen[z][:s].rstrip()
            if davor: zeilen[z] = davor
            else: weg.add(z)
    fehlt = set(KOMMENTARE) - benutzt
    if fehlt: sys.exit("ABBRUCH: diese Kommentare gibt es im deutschen Programm nicht mehr:\n" + "\n".join(sorted(fehlt)))
    return "\n".join(l for i, l in enumerate(zeilen) if i not in weg)


def programm_bauen():
    src = open(os.path.join(HIER, "pilot_funk.py"), encoding="utf-8").read()
    kopf, rest, kopfzeilen = kopf_bauen(src)
    rest = ersetze(rest, TEXTE, "pilot_funk.py")
    en = kommentare(kopf + rest, kopfzeilen)
    for de, neu, _ in EINSTELLUNGEN:                                  # Namen der Einstellungen ueberall im Programm
        if de != neu and re.search(r"\b%s\b" % neu, src): sys.exit("ABBRUCH: der englische Name %s wird im Programm schon benutzt" % neu)
        en = re.sub(r"\b%s\b" % de, neu, en)
    # ---- Pruefungen
    compile(en, "pilot_funk.py", "exec")
    for i, l in enumerate(en.split("\n"), 1):
        if any(ord(c) > 127 for c in l): sys.exit("ABBRUCH: Zeile %d enthaelt noch Sonderzeichen (unuebersetzt?):\n%s" % (i, l))
    for t in tokenize.generate_tokens(io.StringIO(en).readline):
        if t.type == tokenize.STRING or t.type == getattr(tokenize, "FSTRING_MIDDLE", -1):
            if t.string.strip("\"'") in ERLAUBT: continue
            for w in DEUTSCH:
                if w in t.string: sys.exit("ABBRUCH: Zeile %d sieht noch deutsch aus (%r):\n%s" % (t.start[0], w, t.string))
    return en


def test_bauen():
    src = open(os.path.join(HIER, "pilot_funk_test.py"), encoding="utf-8").read()
    en = ersetze(src, TEST_TEXTE, "pilot_funk_test.py")
    compile(en, "pilot_funk_test.py", "exec")
    if any(ord(c) > 127 for c in en): sys.exit("ABBRUCH: pilot_funk_test.py enthaelt noch Sonderzeichen")
    return en


def schreibe(name, text):
    if any(ord(c) > 127 for c in text): sys.exit("ABBRUCH: %s enthaelt Sonderzeichen" % name)
    with open(os.path.join(ZIEL, name), "w", encoding="ascii", newline="\r\n") as f: f.write(text)


if __name__ == "__main__":
    dateien = {"pilot_funk.py": programm_bauen(), "pilot_funk_test.py": test_bauen(), "README.txt": README}
    dateien.update(BAT)
    os.makedirs(ZIEL, exist_ok=True)
    for alt in os.listdir(ZIEL):                                      # nur eigene Dateien, nichts Fremdes liegen lassen
        if alt not in dateien and os.path.isfile(os.path.join(ZIEL, alt)): sys.exit("ABBRUCH: unerwartete Datei im Zielordner: " + alt)
    for name, text in dateien.items(): schreibe(name, text)
    zipname = os.path.join(HIER, "Pilot Funk English.zip")
    with zipfile.ZipFile(zipname, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(dateien): z.write(os.path.join(ZIEL, name), "Pilot Funk English/" + name)
    print("Fertig: %d Dateien in 'Pilot Funk English', ZIP %d Bytes" % (len(dateien), os.path.getsize(zipname)))
