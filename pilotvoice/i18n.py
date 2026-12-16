"""User interface texts (German and English)."""
import ctypes

STRINGS = {
    "en": {
        # main window
        "role_pilot": "Pilot", "role_atc": "ATC", "role": "Role", "note": "Note", "fix_setup": "Fix", "err_not_found": "device not found",
        "err_output_hint": "Choose another output in Settings.", "in_game": "In game", "hk_combo": "Ctrl + L-Alt",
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
        "squelch": "Noise burst on release", "cockpit": "Cockpit noise (pilot)", "radio_noise": "Radio noise (pilot)", "peiker": "Peiker mic clack (ATC)",
        "volume": "Output volume", "reset_sound": "Reset to defaults",
        "devices": "Audio devices", "microphone": "Microphone", "output": "Output to Discord",
        "windows_default": "Windows default", "device_hint": "In Discord, select CABLE Output as the input device.",
        "startup": "Startup", "autostart": "Start Pilot Voice with Windows", "start_minimized": "Start minimized to the tray",
        "close_to_tray": "Closing the window keeps Pilot Voice running in the tray", "hotkeys": "Game hotkeys (Ctrl + left Alt + digit)",
        "language": "Language", "lang_auto": "Like Windows", "lang_restart": "The new language is used after restarting Pilot Voice.",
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
        "tray_show": "Show Pilot Voice", "tray_quit": "Quit", "tray_hidden": "Pilot Voice keeps running in the tray.",
        "already_running": "Pilot Voice is already running.",
        # voice test
        "test_title": "Test my voice", "test_intro": "Records 5 seconds from your microphone and plays them back with the radio effect on your normal headphones/speakers. Discord is not involved.",
        "test_start": "Record", "test_recording": "Speak now ... {s}", "test_playing": "Playing back ...", "test_done": "Done.",
        # setup assistant
        "wiz_title": "Pilot Voice - Setup", "wiz_head": "Set up Pilot Voice",
        "wiz_intro": "This shows what is already fine. Tick what Pilot Voice should do for you, then click Run. Everything is optional.",
        "wiz_state": "Current state", "ok": "OK", "missing": "Missing", "check": "Check",
        "s_cable": "Virtual audio cable (VB-Cable) installed",
        "s_mic": "Default microphone is a real microphone: {}",
        "s_out": "Default playback device is not the cable: {}",
        "s_access": "Desktop apps may use the microphone", "s_discord": "Discord is installed",
        "wiz_steps": "What should Pilot Voice do?",
        "c_cable": "Download VB-Cable from vb-audio.com and install it (needs administrator rights)",
        "c_cable_note": "VB-Cable is made by VB-Audio (www.vb-cable.com) and is donationware - if you find it useful, you can donate there.",
        "c_devices": "Set the Windows default devices:", "headphones": "Headphones/speakers",
        "c_access": "Allow desktop apps to use the microphone (Windows privacy setting, your account only)",
        "discord": "Discord (has to be set by hand)",
        "discord_steps": "User Settings -> Voice & Video:\n  - Input Device: CABLE Output (VB-Audio Virtual Cable)\n  - Input Mode: Push to Talk, release delay 300-600 ms\n  - Noise Suppression: None\n  - Echo Cancellation and Automatic Gain Control: off",
        "discord_why": "Pilot Voice does not change Discord itself: its settings live in Discord's own files next to your login data.",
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
        "squelch": "Rauschstoß beim Loslassen", "cockpit": "Cockpitlärm (Pilot)", "radio_noise": "Funkrauschen (Pilot)", "peiker": "Peiker-Klacken (Lotse)",
        "volume": "Ausgangslautstärke", "reset_sound": "Standardwerte",
        "devices": "Audiogeräte", "microphone": "Mikrofon", "output": "Ausgabe an Discord",
        "windows_default": "Windows-Standard", "device_hint": "In Discord als Eingabegerät CABLE Output wählen.",
        "startup": "Start", "autostart": "Pilot Voice mit Windows starten", "start_minimized": "Minimiert im Infobereich starten",
        "close_to_tray": "Beim Schließen im Infobereich weiterlaufen", "hotkeys": "Spiel-Tastenkürzel (Strg + linkes Alt + Ziffer)",
        "language": "Sprache", "lang_auto": "Wie Windows", "lang_restart": "Die neue Sprache gilt nach einem Neustart von Pilot Voice.",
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
        "tray_show": "Pilot Voice anzeigen", "tray_quit": "Beenden", "tray_hidden": "Pilot Voice läuft im Infobereich weiter.",
        "already_running": "Pilot Voice läuft bereits.",
        "test_title": "Stimme testen", "test_intro": "Nimmt 5 Sekunden von deinem Mikrofon auf und spielt sie mit Funkeffekt über deine normalen Kopfhörer/Lautsprecher ab. Discord ist nicht beteiligt.",
        "test_start": "Aufnehmen", "test_recording": "Jetzt sprechen ... {s}", "test_playing": "Wird abgespielt ...", "test_done": "Fertig.",
        "wiz_title": "Pilot Voice - Einrichtung", "wiz_head": "Pilot Voice einrichten",
        "wiz_intro": "Hier siehst du, was schon passt. Haken setzen, was Pilot Voice für dich erledigen soll, dann auf Ausführen klicken. Alles ist freiwillig.",
        "wiz_state": "So sieht es gerade aus", "ok": "OK", "missing": "Fehlt", "check": "Prüfen",
        "s_cable": "Virtuelles Audiokabel (VB-Cable) installiert",
        "s_mic": "Standard-Mikrofon ist ein echtes Mikrofon: {}",
        "s_out": "Standard-Wiedergabe ist nicht das Kabel: {}",
        "s_access": "Desktop-Apps dürfen das Mikrofon benutzen", "s_discord": "Discord ist installiert",
        "wiz_steps": "Was soll Pilot Voice erledigen?",
        "c_cable": "VB-Cable von vb-audio.com herunterladen und installieren (braucht Administratorrechte)",
        "c_cable_note": "VB-Cable stammt von VB-Audio (www.vb-cable.com) und ist Donationware - wer es nützlich findet, kann dort spenden.",
        "c_devices": "Windows-Standardgeräte festlegen:", "headphones": "Kopfhörer/Lautsprecher",
        "c_access": "Mikrofonzugriff für Desktop-Apps erlauben (Windows-Datenschutz, nur dein Benutzerkonto)",
        "discord": "Discord (muss von Hand eingestellt werden)",
        "discord_steps": "Einstellungen -> Sprache & Video:\n  - Eingabegerät: CABLE Output (VB-Audio Virtual Cable)\n  - Eingabemodus: Push-to-Talk, Loslassverzögerung 300-600 ms\n  - Rauschunterdrückung: Keine\n  - Echounterdrückung und automatische Verstärkung: aus",
        "discord_why": "Pilot Voice verändert Discord nicht selbst: Die Einstellungen liegen in Discords eigenen Dateien zusammen mit deinen Anmeldedaten.",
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


# texts of the Windows 11 interface and the step-by-step setup
STRINGS["en"].update({
    "tab_settings": "Settings", "on": "On", "off": "Off", "open": "Open", "back": "Back", "next": "Next",
    "pin_tip": "Always on top (Ctrl+T)", "always_on_top": "Always on top",
    "always_on_top_desc": "The window stays above all other windows, even when you click elsewhere.",
    "flight": "Flight", "ptt_key": "Push-to-talk key", "ptt_count": "pressed {n}x",
    "ptt_unknown": "Not known yet – found automatically after two transmissions",
    "in_game": "Shortcuts in game", "hk_combo": "Ctrl + L-Alt",
    "hotkeys_off": "Shortcuts are switched off in Settings.",
    "voice": "Voice", "noise": "Noise", "output_level": "Output",
    "window_start": "Start and window", "hotkeys_title": "Game shortcuts", "hotkeys_desc": "Ctrl + left Alt + digit, also while a game is focused",
    "general": "General", "setup_desc": "Step by step: cable, devices, Discord, test",
    "sub_off": "Switched off. Discord hears nothing from Pilot Voice.", "sub_error": "Pilot Voice can't start. See the message above.",
    "sub_on_air": "You are transmitting.", "running_hint": "In Discord, choose CABLE Output as your microphone.",
    "test_intro": "Records 5 seconds from your microphone and plays them back with the radio effect on your headphones. Discord isn't involved.",
    "test_get_ready": "Get ready to speak …",
    "wiz_title": "Set up Pilot Voice", "wiz_head": "Set up Pilot Voice",
    "wiz_welcome": "This takes about two minutes. You'll go through five short steps, and every change is shown before it happens.",
    "wiz_welcome_note": "You can stop at any time and continue later from Settings.",
    "wiz_later": "Later", "wiz_start": "Start", "wiz_finish": "Finish", "wiz_step": "Step {n} of {total}",
    "wiz_s1_title": "Install the virtual audio cable", "wiz_s1_lead": "Pilot Voice sends your radio voice to Discord through a virtual cable called VB-Cable. Without it, Discord can't hear Pilot Voice.",
    "wiz_s2_title": "Choose microphone and headphones", "wiz_s2_lead": "Windows should keep using your real microphone and headphones, not the virtual cable. Pilot Voice sets them as the Windows defaults when you continue.",
    "wiz_s3_title": "Allow microphone access", "wiz_s3_lead": "Windows has to let desktop apps use the microphone, or Pilot Voice hears only silence.",
    "wiz_s4_title": "Set up Discord", "wiz_s4_lead": "Discord has to be set by hand. Pilot Voice doesn't change Discord itself.",
    "wiz_s5_title": "Try it out", "wiz_s5_lead": "Hear how you sound with the radio effect. Discord isn't needed for this.",
    "c_cable_btn": "Install VB-Cable", "c_access_btn": "Allow access",
    "s_cable": "VB-Cable is installed.", "s_cable_missing": "VB-Cable isn't installed yet. Installing needs administrator rights; Windows will ask you.",
    "s_devices_ok": "Your microphone and headphones are set correctly.",
    "s_devices_fix": "Windows is using the virtual cable or a different device. Pick your devices below.",
    "wiz_devices_note": "You can change these at any time in the Windows sound settings.",
    "s_access": "Desktop apps may use the microphone.", "s_access_denied": "Desktop apps aren't allowed to use the microphone yet.",
    "d_where": "In Discord: User settings › Voice & Video", "d_input": "Input device", "d_mode": "Input mode",
    "d_mode_v": "Push to Talk", "d_delay": "Push to Talk release delay", "d_noise": "Noise suppression", "d_echo": "Echo cancellation, auto gain", "d_off": "Off",
    "wiz_test_tip_title": "Then in Discord",
    "wiz_test_tip": "Use the same push-to-talk key in Discord as in your game. Pilot Voice finds the key by itself after two transmissions.",
    "err_device_hint": "Close programs that use the microphone exclusively (OBS, DAW …).",
})
STRINGS["de"].update({
    "tab_settings": "Einstellungen", "on": "Ein", "off": "Aus", "open": "Öffnen", "back": "Zurück", "next": "Weiter",
    "pin_tip": "Immer im Vordergrund (Strg+T)", "always_on_top": "Immer im Vordergrund",
    "always_on_top_desc": "Das Fenster bleibt über allen anderen Fenstern, auch wenn du woanders klickst.",
    "flight": "Flug", "ptt_key": "Sprechtaste", "ptt_count": "{n}× gedrückt",
    "ptt_unknown": "Noch unbekannt – wird nach zwei Funksprüchen automatisch erkannt",
    "in_game": "Tastenkürzel im Spiel", "hk_combo": "Strg + L-Alt",
    "hotkeys_off": "Die Tastenkürzel sind in den Einstellungen ausgeschaltet.",
    "voice": "Stimme", "noise": "Rauschen", "output_level": "Ausgabe",
    "window_start": "Start und Fenster", "hotkeys_title": "Spiel-Tastenkürzel", "hotkeys_desc": "Strg + linkes Alt + Ziffer, auch während ein Spiel im Vordergrund ist",
    "general": "Allgemein", "setup_desc": "Schritt für Schritt: Kabel, Geräte, Discord, Test",
    "sub_off": "Ausgeschaltet. Discord hört nichts von Pilot Voice.", "sub_error": "Pilot Voice kann nicht starten. Siehe Meldung oben.",
    "sub_on_air": "Du sendest gerade.", "running_hint": "In Discord „CABLE Output“ als Mikrofon wählen.",
    "test_intro": "Nimmt 5 Sekunden von deinem Mikrofon auf und spielt sie mit Funkeffekt über deine Kopfhörer ab. Discord ist nicht beteiligt.",
    "test_get_ready": "Gleich sprechen …",
    "wiz_title": "Pilot Voice einrichten", "wiz_head": "Pilot Voice einrichten",
    "wiz_welcome": "Das dauert etwa zwei Minuten. Du gehst fünf kurze Schritte durch, und jede Änderung wird dir vorher gezeigt.",
    "wiz_welcome_note": "Du kannst jederzeit aufhören und später in den Einstellungen weitermachen.",
    "wiz_later": "Später", "wiz_start": "Los geht's", "wiz_finish": "Fertig", "wiz_step": "Schritt {n} von {total}",
    "wiz_s1_title": "Virtuelles Audiokabel installieren", "wiz_s1_lead": "Pilot Voice schickt deine Funkstimme über ein virtuelles Kabel namens VB-Cable an Discord. Ohne das Kabel hört Discord Pilot Voice nicht.",
    "wiz_s2_title": "Mikrofon und Kopfhörer wählen", "wiz_s2_lead": "Windows soll weiter dein echtes Mikrofon und deine Kopfhörer benutzen, nicht das virtuelle Kabel. Beim Weiterklicken legt Pilot Voice sie als Windows-Standard fest.",
    "wiz_s3_title": "Mikrofonzugriff erlauben", "wiz_s3_lead": "Windows muss Desktop-Apps das Mikrofon erlauben, sonst hört Pilot Voice nur Stille.",
    "wiz_s4_title": "Discord einstellen", "wiz_s4_lead": "Discord musst du selbst einstellen. Pilot Voice verändert Discord nicht.",
    "wiz_s5_title": "Ausprobieren", "wiz_s5_lead": "Hör dir an, wie du mit Funkeffekt klingst. Discord brauchst du dafür nicht.",
    "c_cable_btn": "VB-Cable installieren", "c_access_btn": "Zugriff erlauben",
    "s_cable": "VB-Cable ist installiert.", "s_cable_missing": "VB-Cable ist noch nicht installiert. Dafür braucht es Administratorrechte, Windows fragt dich danach.",
    "s_devices_ok": "Mikrofon und Kopfhörer sind richtig eingestellt.",
    "s_devices_fix": "Windows benutzt das virtuelle Kabel oder ein anderes Gerät. Wähle unten deine Geräte.",
    "wiz_devices_note": "Du kannst das jederzeit in den Windows-Soundeinstellungen ändern.",
    "s_access": "Desktop-Apps dürfen das Mikrofon benutzen.", "s_access_denied": "Desktop-Apps dürfen das Mikrofon noch nicht benutzen.",
    "d_where": "In Discord: Benutzereinstellungen › Sprache & Video", "d_input": "Eingabegerät", "d_mode": "Eingabemodus",
    "d_mode_v": "Push-to-Talk", "d_delay": "Push-to-Talk-Loslassverzögerung", "d_noise": "Rauschunterdrückung", "d_echo": "Echounterdrückung, automatische Verstärkung", "d_off": "Aus",
    "wiz_test_tip_title": "Danach in Discord",
    "wiz_test_tip": "Nimm in Discord dieselbe Sprechtaste wie im Spiel. Pilot Voice erkennt die Taste nach zwei Funksprüchen von selbst.",
    "err_device_hint": "Programme schließen, die das Mikrofon exklusiv nutzen (OBS, DAW …).",
})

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
