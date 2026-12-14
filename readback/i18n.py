"""User interface texts (German and English)."""
import ctypes

STRINGS = {
    "en": {
        # main window
        "role_pilot": "Pilot", "role_atc": "ATC", "role": "Role", "note": "Note", "fix_setup": "Fix", "err_not_found": "device not found",
        "err_output_hint": "Choose another output under Setup.", "in_game": "In game", "hk_combo": "Ctrl + L-Alt",
        "log_on": "Radio on", "log_off": "Radio off",
        "tab_radio": "Radio", "tab_sound": "Sound", "tab_settings": "Setup",
        "aircraft": "Aircraft", "airliner": "Airliner", "cessna": "Cessna",
        "phase": "Flight phase",
        "phase_1": "Gate", "phase_2": "Taxi", "phase_3": "Climb", "phase_4": "Cruise", "phase_5": "Descent", "phase_6": "Approach",
        "atc_hint": "As ATC you sound like the tower heard over the radio in the cockpit.",
        "ptt": "Push-to-talk key",
        "ptt_unknown": "not known yet - found automatically after two transmissions",
        "ptt_detected": "{key}", "ptt_count": "pressed {n}x",
        "ptt_learn": "Teach key", "ptt_learning": "Hold your Discord push-to-talk key for 1 second ...",
        "ptt_learn_failed": "No key detected. Try again.",
        "ptt_new_auto": "Push-to-talk key detected: {key}", "ptt_new_taught": "Push-to-talk key saved: {key}",
        "hotkey_hint": "In game: Ctrl + left Alt + 0 = Pilot, 9 = ATC, 1-6 = flight phase, 7/8 = Airliner/Cessna",
        "tone": "Tone", "darker": "darker", "brighter": "brighter",
        "tone_pilot": "Pilot tone", "tone_atc": "ATC tone",
        "atc_noise": "ATC noise floor", "quiet": "quiet", "loud": "loud",
        "squelch": "Noise burst on release", "cockpit": "Cockpit noise (pilot)", "radio_noise": "Radio noise (pilot)",
        "volume": "Output volume", "reset_sound": "Reset to defaults",
        "devices": "Audio devices", "microphone": "Microphone", "output": "Output to Discord",
        "windows_default": "Windows default", "device_hint": "In Discord, select CABLE Output as the input device.",
        "startup": "Startup", "autostart": "Start Readback with Windows", "start_minimized": "Start minimized to the tray",
        "close_to_tray": "Closing the window keeps Readback running in the tray", "hotkeys": "Game hotkeys (Ctrl + left Alt + digit)",
        "language": "Language", "lang_auto": "Like Windows", "lang_restart": "The new language is used after restarting Readback.",
        "setup_wizard": "Setup assistant ...", "voice_test": "Test my voice ...", "open_log": "Open log folder",
        "about": "Version {version}  -  open source (MIT)", "project_page": "Project page",
        # status
        "status_off": "Off", "status_ready": "Ready", "status_on_air": "On air", "status_error": "Problem",
        "running_hint": "Running. In Discord, use CABLE Output as microphone.",
        "power_on": "Turn on", "power_off": "Turn off",
        "input_level": "Mic level",
        # errors
        "err_no_cable": "VB-Cable was not found. Open the setup assistant to install it.",
        "err_device": "\"{name}\": {detail}.",
        "err_device_hint": "Close programs that use the microphone exclusively (OBS, DAW ...).",
        "err_cable_mic": "Your Windows default microphone is the virtual cable. Using \"{name}\" instead.",
        "err_no_mic": "No microphone found.",
        # tray
        "tray_show": "Show Readback", "tray_quit": "Quit", "tray_hidden": "Readback keeps running in the tray.",
        "already_running": "Readback is already running.",
        # voice test
        "test_title": "Test my voice", "test_intro": "Records 5 seconds from your microphone and plays them back with the radio effect on your normal headphones/speakers. Discord is not involved.",
        "test_start": "Record", "test_recording": "Speak now ... {s}", "test_playing": "Playing back ...", "test_done": "Done.",
        # setup assistant
        "wiz_title": "Readback - Setup", "wiz_head": "Set up Readback",
        "wiz_intro": "This shows what is already fine. Tick what Readback should do for you, then click Run. Everything is optional.",
        "wiz_state": "Current state", "ok": "OK", "missing": "Missing", "check": "Check",
        "s_cable": "Virtual audio cable (VB-Cable) installed",
        "s_mic": "Default microphone is a real microphone: {}",
        "s_out": "Default playback device is not the cable: {}",
        "s_access": "Desktop apps may use the microphone", "s_discord": "Discord is installed",
        "wiz_steps": "What should Readback do?",
        "c_cable": "Download VB-Cable from vb-audio.com and install it (needs administrator rights)",
        "c_cable_note": "VB-Cable is made by VB-Audio (www.vb-cable.com) and is donationware - if you find it useful, you can donate there.",
        "c_devices": "Set the Windows default devices:", "headphones": "Headphones/speakers",
        "c_access": "Allow desktop apps to use the microphone (Windows privacy setting, your account only)",
        "discord": "Discord (has to be set by hand)",
        "discord_steps": "User Settings -> Voice & Video:\n  - Input Device: CABLE Output (VB-Audio Virtual Cable)\n  - Input Mode: Push to Talk, release delay 300-600 ms\n  - Noise Suppression: None\n  - Echo Cancellation and Automatic Gain Control: off",
        "discord_why": "Readback does not change Discord itself: its settings live in Discord's own files next to your login data.",
        "discord_open": "Open Discord",
        "run": "Run", "close": "Close", "none": "(none)",
        "l_checked": "Checked - see the list above.", "l_start": "Starting ...", "l_done": "Done.", "l_nothing": "Nothing selected.",
        "l_cable": "Downloading VB-Cable from vb-audio.com ...", "l_cable2": "Please click 'Install Driver' in the VB-Audio window ...",
        "l_sig": "The downloaded file is not validly signed by VB-Audio - cancelled.",
        "l_cable_ok": "VB-Cable is installed. If it is still shown as missing, restart the PC.",
        "l_cable_failed": "The VB-Cable installation was cancelled or failed.",
        "l_device": "Default {} set: {}", "l_access": "Desktop apps may now use the microphone.",
        "l_access_policy": "Microphone access is locked by a policy on this PC - only an administrator can change that.",
        "l_error": "Error: {detail}", "l_discord": "Could not open Discord. Please start it by hand.",
    },
    "de": {
        "role_pilot": "Pilot", "role_atc": "Lotse", "role": "Rolle", "note": "Hinweis", "fix_setup": "Beheben", "err_not_found": "Gerät nicht gefunden",
        "err_output_hint": "Unter Einstellungen eine andere Ausgabe wählen.", "in_game": "Im Spiel", "hk_combo": "Strg + L-Alt",
        "log_on": "Funk an", "log_off": "Funk aus",
        "tab_radio": "Funk", "tab_sound": "Klang", "tab_settings": "Einstellungen",
        "aircraft": "Flugzeug", "airliner": "Airliner", "cessna": "Cessna",
        "phase": "Flugphase",
        "phase_1": "Gate", "phase_2": "Rollen", "phase_3": "Steigflug", "phase_4": "Reiseflug", "phase_5": "Sinkflug", "phase_6": "Anflug",
        "atc_hint": "Als Lotse klingst du wie der Tower, gehört über das Funkgerät im Cockpit.",
        "ptt": "Sprechtaste",
        "ptt_unknown": "noch unbekannt - wird nach zwei Funksprüchen automatisch erkannt",
        "ptt_detected": "{key}", "ptt_count": "{n}x gedrückt",
        "ptt_learn": "Taste anlernen", "ptt_learning": "Halte jetzt deine Discord-Sprechtaste 1 Sekunde gedrückt ...",
        "ptt_learn_failed": "Keine Taste erkannt. Bitte nochmal.",
        "ptt_new_auto": "Sprechtaste erkannt: {key}", "ptt_new_taught": "Sprechtaste gespeichert: {key}",
        "hotkey_hint": "Im Spiel: Strg + linkes Alt + 0 = Pilot, 9 = Lotse, 1-6 = Flugphase, 7/8 = Airliner/Cessna",
        "tone": "Klang", "darker": "dunkler", "brighter": "heller",
        "tone_pilot": "Klang Pilot", "tone_atc": "Klang Lotse",
        "atc_noise": "Rauschen Lotse", "quiet": "leise", "loud": "laut",
        "squelch": "Rauschstoß beim Loslassen", "cockpit": "Cockpitlärm (Pilot)", "radio_noise": "Funkrauschen (Pilot)",
        "volume": "Ausgangslautstärke", "reset_sound": "Standardwerte",
        "devices": "Audiogeräte", "microphone": "Mikrofon", "output": "Ausgabe an Discord",
        "windows_default": "Windows-Standard", "device_hint": "In Discord als Eingabegerät CABLE Output wählen.",
        "startup": "Start", "autostart": "Readback mit Windows starten", "start_minimized": "Minimiert im Infobereich starten",
        "close_to_tray": "Beim Schließen im Infobereich weiterlaufen", "hotkeys": "Spiel-Tastenkürzel (Strg + linkes Alt + Ziffer)",
        "language": "Sprache", "lang_auto": "Wie Windows", "lang_restart": "Die neue Sprache gilt nach einem Neustart von Readback.",
        "setup_wizard": "Einrichtungs-Assistent ...", "voice_test": "Stimme testen ...", "open_log": "Protokollordner öffnen",
        "about": "Version {version}  -  Open Source (MIT)", "project_page": "Projektseite",
        "status_off": "Aus", "status_ready": "Bereit", "status_on_air": "Sendet", "status_error": "Problem",
        "running_hint": "Läuft. In Discord CABLE Output als Mikrofon wählen.",
        "power_on": "Einschalten", "power_off": "Ausschalten",
        "input_level": "Pegel",
        "err_no_cable": "VB-Cable wurde nicht gefunden. Öffne den Einrichtungs-Assistenten, um es zu installieren.",
        "err_device": "\"{name}\": {detail}.",
        "err_device_hint": "Programme schließen, die das Mikrofon exklusiv nutzen (OBS, DAW ...).",
        "err_cable_mic": "Dein Windows-Standardmikrofon ist das virtuelle Kabel. Stattdessen wird \"{name}\" benutzt.",
        "err_no_mic": "Kein Mikrofon gefunden.",
        "tray_show": "Readback anzeigen", "tray_quit": "Beenden", "tray_hidden": "Readback läuft im Infobereich weiter.",
        "already_running": "Readback läuft bereits.",
        "test_title": "Stimme testen", "test_intro": "Nimmt 5 Sekunden von deinem Mikrofon auf und spielt sie mit Funkeffekt über deine normalen Kopfhörer/Lautsprecher ab. Discord ist nicht beteiligt.",
        "test_start": "Aufnehmen", "test_recording": "Jetzt sprechen ... {s}", "test_playing": "Wird abgespielt ...", "test_done": "Fertig.",
        "wiz_title": "Readback - Einrichtung", "wiz_head": "Readback einrichten",
        "wiz_intro": "Hier siehst du, was schon passt. Haken setzen, was Readback für dich erledigen soll, dann auf Ausführen klicken. Alles ist freiwillig.",
        "wiz_state": "So sieht es gerade aus", "ok": "OK", "missing": "Fehlt", "check": "Prüfen",
        "s_cable": "Virtuelles Audiokabel (VB-Cable) installiert",
        "s_mic": "Standard-Mikrofon ist ein echtes Mikrofon: {}",
        "s_out": "Standard-Wiedergabe ist nicht das Kabel: {}",
        "s_access": "Desktop-Apps dürfen das Mikrofon benutzen", "s_discord": "Discord ist installiert",
        "wiz_steps": "Was soll Readback erledigen?",
        "c_cable": "VB-Cable von vb-audio.com herunterladen und installieren (braucht Administratorrechte)",
        "c_cable_note": "VB-Cable stammt von VB-Audio (www.vb-cable.com) und ist Donationware - wer es nützlich findet, kann dort spenden.",
        "c_devices": "Windows-Standardgeräte festlegen:", "headphones": "Kopfhörer/Lautsprecher",
        "c_access": "Mikrofonzugriff für Desktop-Apps erlauben (Windows-Datenschutz, nur dein Benutzerkonto)",
        "discord": "Discord (muss von Hand eingestellt werden)",
        "discord_steps": "Einstellungen -> Sprache & Video:\n  - Eingabegerät: CABLE Output (VB-Audio Virtual Cable)\n  - Eingabemodus: Push-to-Talk, Loslassverzögerung 300-600 ms\n  - Rauschunterdrückung: Keine\n  - Echounterdrückung und automatische Verstärkung: aus",
        "discord_why": "Readback verändert Discord nicht selbst: Die Einstellungen liegen in Discords eigenen Dateien zusammen mit deinen Anmeldedaten.",
        "discord_open": "Discord öffnen",
        "run": "Ausführen", "close": "Schließen", "none": "(keins)",
        "l_checked": "Geprüft - siehe Liste oben.", "l_start": "Los geht's ...", "l_done": "Fertig.", "l_nothing": "Nichts ausgewählt.",
        "l_cable": "VB-Cable wird von vb-audio.com geladen ...", "l_cable2": "Bitte im Fenster von VB-Audio auf 'Install Driver' klicken ...",
        "l_sig": "Die heruntergeladene Datei ist nicht gültig von VB-Audio signiert - abgebrochen.",
        "l_cable_ok": "VB-Cable ist installiert. Falls es noch als fehlend angezeigt wird: PC neu starten.",
        "l_cable_failed": "Die VB-Cable-Installation wurde abgebrochen oder ist fehlgeschlagen.",
        "l_device": "Standard {} gesetzt: {}", "l_access": "Mikrofonzugriff für Desktop-Apps erlaubt.",
        "l_access_policy": "Mikrofonzugriff ist per Richtlinie gesperrt - das kann nur ein Administrator ändern.",
        "l_error": "Fehler: {detail}", "l_discord": "Konnte Discord nicht öffnen. Bitte von Hand starten.",
    },
}

KEY_NAMES = {
    "en": {0x01: "Left mouse", 0x02: "Right mouse", 0x04: "Middle mouse", 0x05: "Mouse 4", 0x06: "Mouse 5",
           0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x13: "Pause", 0x14: "Caps Lock", 0x1B: "Esc", 0x20: "Space",
           0x21: "Page Up", 0x22: "Page Down", 0x23: "End", 0x24: "Home", 0x2D: "Insert", 0x2E: "Delete",
           0x91: "Scroll Lock", 0xA0: "Left Shift", 0xA1: "Right Shift", 0xA2: "Left Ctrl", 0xA3: "Right Ctrl",
           0xA4: "Left Alt", 0xA5: "Right Alt"},
    "de": {0x01: "Linke Maustaste", 0x02: "Rechte Maustaste", 0x04: "Mittlere Maustaste", 0x05: "Maustaste 4", 0x06: "Maustaste 5",
           0x08: "Rücktaste", 0x09: "Tab", 0x0D: "Enter", 0x13: "Pause", 0x14: "Feststelltaste", 0x1B: "Esc", 0x20: "Leertaste",
           0x21: "Bild auf", 0x22: "Bild ab", 0x23: "Ende", 0x24: "Pos1", 0x2D: "Einfg", 0x2E: "Entf",
           0x91: "Rollen", 0xA0: "Shift links", 0xA1: "Shift rechts", 0xA2: "Strg links", 0xA3: "Strg rechts",
           0xA4: "Alt links", 0xA5: "Alt Gr"},
}

_lang = "en"


def windows_language():
    try:
        return "de" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x07 else "en"
    except Exception:
        return "en"


def set_language(setting):
    global _lang
    _lang = windows_language() if setting == "auto" else (setting if setting in STRINGS else "en")


def language():
    return _lang


def tr(key, **kw):
    text = STRINGS[_lang].get(key) or STRINGS["en"].get(key, key)
    return text.format(**kw) if kw else text


def key_name(vk):
    if not vk: return "-"
    name = KEY_NAMES[_lang].get(vk)
    if name: return name
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A: return chr(vk)
    if 0x70 <= vk <= 0x87: return "F%d" % (vk - 0x6F)
    if 0x60 <= vk <= 0x69: return ("Num %d" if _lang == "en" else "Ziffernblock %d") % (vk - 0x60)
    return "VK %d" % vk
