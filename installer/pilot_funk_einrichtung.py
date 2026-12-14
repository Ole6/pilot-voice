"""Pilot Funk - Einrichtungs-Assistent.

Zeigt, was auf dem PC schon passt, und erledigt auf Wunsch die Einstellungen, die man
sonst von Hand machen muesste. Nichts passiert ohne Klick auf "Ausfuehren"; jeder Schritt
ist einzeln abwaehlbar.

  pilot_funk_einrichtung.py [--sprache de|en]      Fenster
  pilot_funk_einrichtung.py --pruefen [datei]      nur pruefen, Ergebnis als JSON (aendert nichts)
"""
import json, os, queue, subprocess, sys, threading, winreg

HIER = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
PS1 = os.path.join(HIER, "audio_geraete.ps1")
VB_SEITE = "https://vb-audio.com/Cable/"
VB_ERSATZ = "https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack46.zip"
PROGRAMM = os.path.join(HIER, "Pilot Funk.exe")
OHNE_FENSTER = 0x08000000

T = {
 "de": dict(
    titel="Pilot Funk - Einrichtung",
    kopf="Pilot Funk einrichten",
    unter="Hier siehst du, was schon passt. Haken setzen, was Pilot Funk fuer dich erledigen soll, dann auf Ausfuehren klicken. Alles ist freiwillig.",
    stand="So sieht es gerade aus",
    ok="passt", nein="fehlt", warn="bitte pruefen",
    s_cable="Virtuelles Audiokabel (VB-Cable) installiert",
    s_mic="Standard-Mikrofon ist ein echtes Mikrofon: {}",
    s_lsp="Standard-Wiedergabe ist nicht das Kabel: {}",
    s_zugriff="Desktop-Apps duerfen das Mikrofon benutzen",
    s_discord="Discord ist installiert",
    schritte="Was soll Pilot Funk erledigen?",
    c_cable="VB-Cable von vb-audio.com herunterladen und installieren (braucht Administratorrechte, das Setup von VB-Audio geht auf)",
    c_cable_hinweis="VB-Cable stammt von VB-Audio (www.vb-cable.com) und ist Donationware - wer es nuetzlich findet, kann dort spenden.",
    c_geraete="Standardgeraete festlegen:",
    mic="Mikrofon", lsp="Kopfhoerer/Lautsprecher",
    c_zugriff="Mikrofonzugriff fuer Desktop-Apps erlauben (Windows-Datenschutzeinstellung, nur fuer dein Benutzerkonto)",
    c_auto="Pilot Funk beim Windows-Start automatisch starten",
    discord="Discord (muss von Hand eingestellt werden)",
    discord_warum="Pilot Funk veraendert Discord absichtlich nicht: Die Einstellungen liegen in Discords eigenen Dateien zusammen mit deinen Anmeldedaten, und Discord erlaubt keine Fremdprogramme, die daran herumschreiben.",
    discord_liste="In Discord: Einstellungen -> Sprache & Video\n  - Eingabegeraet: CABLE Output (VB-Audio Virtual Cable)\n  - Eingabemodus: Push-to-Talk, Loslassverzoegerung 300-600 ms\n  - Rauschunterdrueckung: Keine\n  - Echounterdrueckung und automatische Verstaerkung: aus",
    discord_knopf="Discord-Sprachoptionen oeffnen",
    los="Ausfuehren", zu="Schliessen", start="Pilot Funk jetzt starten",
    l_start="Los geht's ...", l_fertig="Fertig.", l_nichts="Nichts ausgewaehlt.",
    l_cable="VB-Cable wird von vb-audio.com geladen ...", l_cable2="Bitte im Fenster von VB-Audio auf 'Install Driver' klicken ...", l_sig="Die heruntergeladene Datei ist nicht gueltig von VB-Audio signiert - abgebrochen.",
    l_cable_ok="VB-Cable ist installiert. Falls es unten noch fehlt: PC neu starten.",
    l_cable_fehlt="Die VB-Cable-Installation wurde abgebrochen oder ist fehlgeschlagen.",
    l_geraet="Standard {} gesetzt: {}", l_zugriff="Mikrofonzugriff fuer Desktop-Apps erlaubt.",
    l_zugriff_rl="Mikrofonzugriff ist per Richtlinie des PCs gesperrt - das kann nur ein Administrator aendern.",
    l_auto="Autostart eingerichtet.", l_auto_weg="Autostart entfernt.",
    l_fehler="Fehler: {}", l_discord="Konnte Discord nicht oeffnen. Bitte Discord von Hand starten.",
    keins="(keins)"),
 "en": dict(
    titel="Pilot Funk - Setup",
    kopf="Set up Pilot Funk",
    unter="This shows what is already fine. Tick what Pilot Funk should do for you, then click Run. Everything is optional.",
    stand="Current state",
    ok="fine", nein="missing", warn="please check",
    s_cable="Virtual audio cable (VB-Cable) installed",
    s_mic="Default microphone is a real microphone: {}",
    s_lsp="Default playback device is not the cable: {}",
    s_zugriff="Desktop apps may use the microphone",
    s_discord="Discord is installed",
    schritte="What should Pilot Funk do?",
    c_cable="Download VB-Cable from vb-audio.com and install it (needs administrator rights, the VB-Audio setup opens)",
    c_cable_hinweis="VB-Cable is made by VB-Audio (www.vb-cable.com) and is donationware - if you find it useful, you can donate there.",
    c_geraete="Set the default devices:",
    mic="Microphone", lsp="Headphones/speakers",
    c_zugriff="Allow desktop apps to use the microphone (Windows privacy setting, for your user account only)",
    c_auto="Start Pilot Funk automatically with Windows",
    discord="Discord (has to be set by hand)",
    discord_warum="Pilot Funk deliberately does not change Discord: its settings live in Discord's own files next to your login data, and Discord does not allow other programs to modify them.",
    discord_liste="In Discord: User Settings -> Voice & Video\n  - Input Device: CABLE Output (VB-Audio Virtual Cable)\n  - Input Mode: Push to Talk, release delay 300-600 ms\n  - Noise Suppression: None\n  - Echo Cancellation and Automatic Gain Control: off",
    discord_knopf="Open Discord voice settings",
    los="Run", zu="Close", start="Start Pilot Funk now",
    l_start="Starting ...", l_fertig="Done.", l_nichts="Nothing selected.",
    l_cable="Downloading VB-Cable from vb-audio.com ...", l_cable2="Please click 'Install Driver' in the VB-Audio window ...", l_sig="The downloaded file is not validly signed by VB-Audio - cancelled.",
    l_cable_ok="VB-Cable is installed. If it is still shown as missing: restart the PC.",
    l_cable_fehlt="The VB-Cable installation was cancelled or failed.",
    l_geraet="Default {} set: {}", l_zugriff="Desktop apps may now use the microphone.",
    l_zugriff_rl="Microphone access is locked by a policy on this PC - only an administrator can change that.",
    l_auto="Autostart set up.", l_auto_weg="Autostart removed.",
    l_fehler="Error: {}", l_discord="Could not open Discord. Please start Discord by hand.",
    keins="(none)"),
}

# ---------------------------------------------------------------- Pruefungen (lesen nur)
def ist_kabel(name): return "cable" in name.lower() or "vb-audio" in name.lower()

def geraete():
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS1, "liste"],
                           capture_output=True, creationflags=OHNE_FENSTER, timeout=30)
        return json.loads(r.stdout.decode("utf-8-sig"))
    except Exception:
        return {"geraete": [], "std_wiedergabe": "", "std_aufnahme": ""}

def setze_standard(id_):
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS1, "setze", id_],
                       capture_output=True, creationflags=OHNE_FENSTER, timeout=30)
    if r.returncode != 0: raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[-300:])

def _reg(wurzel, pfad, name="Value"):
    try:
        with winreg.OpenKey(wurzel, pfad) as k: return winreg.QueryValueEx(k, name)[0]
    except OSError: return None

MIC_PFAD = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
def mikrofon_zugriff():
    """'ja', 'nein' oder 'richtlinie' (vom Administrator gesperrt)"""
    if _reg(winreg.HKEY_LOCAL_MACHINE, MIC_PFAD) == "Deny": return "richtlinie"
    if _reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\AppPrivacy", "LetAppsAccessMicrophone") == 2: return "richtlinie"
    a = _reg(winreg.HKEY_CURRENT_USER, MIC_PFAD); b = _reg(winreg.HKEY_CURRENT_USER, MIC_PFAD + r"\NonPackaged")
    return "nein" if "Deny" in (a, b) else "ja"

def erlaube_mikrofon():
    for p in (MIC_PFAD, MIC_PFAD + r"\NonPackaged"):
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, p, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "Value", 0, winreg.REG_SZ, "Allow")

def discord_da():
    l = os.environ.get("LOCALAPPDATA", "")
    return any(os.path.isdir(os.path.join(l, n)) for n in ("Discord", "DiscordPTB", "DiscordCanary"))

AUTOSTART = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup", "Pilot Funk.lnk")
def setze_autostart(an):
    if not an:
        if os.path.exists(AUTOSTART): os.remove(AUTOSTART)
        return
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:PF_LNK);$s.TargetPath=$env:PF_EXE;"
          "$s.WorkingDirectory=$env:PF_DIR;$s.WindowStyle=7;$s.Save()")
    env = dict(os.environ, PF_LNK=AUTOSTART, PF_EXE=PROGRAMM, PF_DIR=HIER)
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, check=True, creationflags=OHNE_FENSTER, timeout=30)

def lade_vbcable():
    """laedt das unveraenderte Paket von der offiziellen Seite und entpackt es in einen eigenen Temp-Ordner"""
    import re, tempfile, urllib.request, zipfile
    url = VB_ERSATZ
    try:
        seite = urllib.request.urlopen(VB_SEITE, timeout=20).read().decode("utf-8", "replace")
        pakete = re.findall(r"https://download\.vb-audio\.com/Download_CABLE/VBCABLE_Driver_Pack(\d+)\.zip", seite)
        if pakete: url = "https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack%d.zip" % max(int(x) for x in pakete)
    except Exception: pass
    ordner = tempfile.mkdtemp(prefix="pilotfunk_vbcable_"); zipdatei = os.path.join(ordner, "vbcable.zip")
    with urllib.request.urlopen(url, timeout=60) as r, open(zipdatei, "wb") as f: f.write(r.read())
    with zipfile.ZipFile(zipdatei) as z:
        for n in z.namelist():
            if os.path.isabs(n) or ".." in n.replace("\\", "/").split("/"): raise RuntimeError("zip")
        z.extractall(os.path.join(ordner, "paket"))
    return os.path.join(ordner, "paket", "VBCABLE_Setup_x64.exe")

def von_vbaudio_signiert(datei):
    ps = "$s=Get-AuthenticodeSignature -LiteralPath $env:PF_DATEI; '{0}|{1}' -f $s.Status, $s.SignerCertificate.Subject"
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=dict(os.environ, PF_DATEI=datei),
                       capture_output=True, creationflags=OHNE_FENSTER, timeout=60)
    status, _, wer = r.stdout.decode("utf-8", "replace").strip().partition("|")
    return status == "Valid" and "BUREL VINCENT" in wer.upper()

def installiere_vbcable(setup):
    """startet das Setup von VB-Audio mit Administratorrechten und wartet darauf"""
    ps = "$p=Start-Process -FilePath $env:PF_VB -WorkingDirectory (Split-Path $env:PF_VB) -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=dict(os.environ, PF_VB=setup), creationflags=OHNE_FENSTER)
    return r.returncode

def stand():
    g = geraete(); alle = g["geraete"]
    name = {x["id"]: x["name"] for x in alle}
    return {
        "cable": any(x["art"] == "wiedergabe" and "cable input" in x["name"].lower() for x in alle),
        "mic": name.get(g["std_aufnahme"], ""), "lsp": name.get(g["std_wiedergabe"], ""),
        "echte_mics": [x for x in alle if x["art"] == "aufnahme" and not ist_kabel(x["name"])],
        "echte_lsp": [x for x in alle if x["art"] == "wiedergabe" and not ist_kabel(x["name"])],
        "zugriff": mikrofon_zugriff(), "discord": discord_da(), "autostart": os.path.exists(AUTOSTART),
    }

# ---------------------------------------------------------------- Fenster
def fenster(sprache):
    import tkinter as tk
    from tkinter import ttk
    t = T[sprache]
    w = tk.Tk(); w.title(t["titel"]); w.minsize(640, 560)
    auftraege = queue.Queue()                                           # Hintergrund-Threads -> Fenster (nur der Hauptthread fasst das Fenster an)
    def im_fenster(f, *a): auftraege.put((f, a))
    def abholen():
        while not auftraege.empty():
            f, a = auftraege.get_nowait(); f(*a)
        w.after(100, abholen)
    w.after(100, abholen)
    try: w.iconbitmap(os.path.join(HIER, "pilot_funk.ico"))
    except Exception: pass
    f = ttk.Frame(w, padding=16); f.pack(fill="both", expand=True)
    ttk.Label(f, text=t["kopf"], font=("Segoe UI", 15, "bold")).pack(anchor="w")
    ttk.Label(f, text=t["unter"], wraplength=600).pack(anchor="w", pady=(2, 10))

    box_stand = ttk.LabelFrame(f, text=t["stand"], padding=8); box_stand.pack(fill="x")
    zeilen = {k: ttk.Label(box_stand) for k in ("cable", "mic", "lsp", "zugriff", "discord")}
    for z in zeilen.values(): z.pack(anchor="w")

    box = ttk.LabelFrame(f, text=t["schritte"], padding=8); box.pack(fill="x", pady=10)
    v_cable, v_ger, v_zug, v_auto = tk.BooleanVar(), tk.BooleanVar(), tk.BooleanVar(), tk.BooleanVar()
    cb_cable = ttk.Checkbutton(box, text=t["c_cable"], variable=v_cable); cb_cable.pack(anchor="w")
    ttk.Label(box, text="      " + t["c_cable_hinweis"], foreground="#555", wraplength=580).pack(anchor="w")
    ttk.Checkbutton(box, text=t["c_geraete"], variable=v_ger).pack(anchor="w", pady=(6, 0))
    zg = ttk.Frame(box); zg.pack(anchor="w", padx=24)
    ttk.Label(zg, text=t["mic"] + ":").grid(row=0, column=0, sticky="w"); ttk.Label(zg, text=t["lsp"] + ":").grid(row=1, column=0, sticky="w")
    wahl_mic = ttk.Combobox(zg, state="readonly", width=52); wahl_lsp = ttk.Combobox(zg, state="readonly", width=52)
    wahl_mic.grid(row=0, column=1, padx=6, pady=1); wahl_lsp.grid(row=1, column=1, padx=6, pady=1)
    cb_zug = ttk.Checkbutton(box, text=t["c_zugriff"], variable=v_zug); cb_zug.pack(anchor="w", pady=(6, 0))
    ttk.Checkbutton(box, text=t["c_auto"], variable=v_auto).pack(anchor="w", pady=(6, 0))

    box_d = ttk.LabelFrame(f, text=t["discord"], padding=8); box_d.pack(fill="x")
    ttk.Label(box_d, text=t["discord_liste"], justify="left").pack(anchor="w")
    ttk.Label(box_d, text=t["discord_warum"], foreground="#555", wraplength=600).pack(anchor="w", pady=(4, 4))
    def discord_oeffnen():
        try: os.startfile("discord://-/settings/voice")
        except Exception: log(t["l_discord"])
    ttk.Button(box_d, text=t["discord_knopf"], command=discord_oeffnen).pack(anchor="w")

    protokoll = tk.Text(f, height=6, state="disabled", wrap="word"); protokoll.pack(fill="both", expand=True, pady=8)
    knoepfe = ttk.Frame(f); knoepfe.pack(fill="x")
    b_los = ttk.Button(knoepfe, text=t["los"]); b_los.pack(side="left")
    b_start = ttk.Button(knoepfe, text=t["start"], command=lambda: os.startfile(PROGRAMM) if os.path.exists(PROGRAMM) else None); b_start.pack(side="left", padx=8)
    ttk.Button(knoepfe, text=t["zu"], command=w.destroy).pack(side="right")

    def log(txt):
        def mach():
            protokoll.configure(state="normal"); protokoll.insert("end", txt + "\n"); protokoll.see("end"); protokoll.configure(state="disabled")
        im_fenster(mach)
    zustand = {}
    def zeige(s):
        zustand.clear(); zustand.update(s)
        def st(gut, text, mittel=False):
            return ("[%s]  " % (t["ok"] if gut else (t["warn"] if mittel else t["nein"]))) + text
        zeilen["cable"].config(text=st(s["cable"], t["s_cable"]))
        zeilen["mic"].config(text=st(bool(s["mic"]) and not ist_kabel(s["mic"]), t["s_mic"].format(s["mic"] or t["keins"])))
        zeilen["lsp"].config(text=st(bool(s["lsp"]) and not ist_kabel(s["lsp"]), t["s_lsp"].format(s["lsp"] or t["keins"])))
        zeilen["zugriff"].config(text=st(s["zugriff"] == "ja", t["s_zugriff"]))
        zeilen["discord"].config(text=st(s["discord"], t["s_discord"], mittel=True))
        for cb, wahl, liste, aktuell in ((None, wahl_mic, s["echte_mics"], s["mic"]), (None, wahl_lsp, s["echte_lsp"], s["lsp"])):
            namen = [x["name"] for x in liste]; wahl["values"] = namen
            if namen: wahl.set(aktuell if aktuell in namen else namen[0])
        # Vorschlag: nur ankreuzen, was wirklich fehlt
        v_cable.set(not s["cable"]); cb_cable.state(["!disabled"] if not s["cable"] else ["disabled"])
        v_ger.set(ist_kabel(s["mic"]) or ist_kabel(s["lsp"]) or not s["mic"])
        v_zug.set(s["zugriff"] == "nein"); cb_zug.state(["disabled"] if s["zugriff"] == "richtlinie" else ["!disabled"])
        v_auto.set(s["autostart"])
    def neu_pruefen(): threading.Thread(target=lambda: im_fenster(zeige, stand()), daemon=True).start()

    def ausfuehren():
        b_los.state(["disabled"])
        auftrag = dict(cable=v_cable.get(), ger=v_ger.get(), zug=v_zug.get(), auto=v_auto.get(),
                       mic=wahl_mic.get(), lsp=wahl_lsp.get(), vorher=dict(zustand))
        def arbeit():
            log(t["l_start"]); getan = False
            try:
                if auftrag["cable"]:
                    getan = True; log(t["l_cable"])
                    setup = lade_vbcable()
                    if not von_vbaudio_signiert(setup): raise RuntimeError(t["l_sig"])
                    log(t["l_cable2"]); installiere_vbcable(setup)
                    log(t["l_cable_ok"] if stand()["cable"] else t["l_cable_fehlt"])
                    # VB-Cable macht sich bei der Installation gern selbst zum Standardgeraet: zuruecksetzen
                    auftrag["ger"] = True
                if auftrag["ger"]:
                    getan = True; jetzt = stand()
                    for art, name, liste, wort in (("aufnahme", auftrag["mic"], jetzt["echte_mics"], t["mic"]), ("wiedergabe", auftrag["lsp"], jetzt["echte_lsp"], t["lsp"])):
                        treffer = [x for x in liste if x["name"] == name] or liste[:1]
                        if treffer: setze_standard(treffer[0]["id"]); log(t["l_geraet"].format(wort, treffer[0]["name"]))
                if auftrag["zug"]:
                    getan = True
                    if mikrofon_zugriff() == "richtlinie": log(t["l_zugriff_rl"])
                    else: erlaube_mikrofon(); log(t["l_zugriff"])
                if auftrag["auto"] != auftrag["vorher"].get("autostart"):
                    getan = True; setze_autostart(auftrag["auto"]); log(t["l_auto"] if auftrag["auto"] else t["l_auto_weg"])
                log(t["l_fertig"] if getan else t["l_nichts"])
            except Exception as e:
                log(t["l_fehler"].format(e))
            im_fenster(lambda: b_los.state(["!disabled"])); neu_pruefen()
        threading.Thread(target=arbeit, daemon=True).start()
    b_los.config(command=ausfuehren)
    neu_pruefen()
    w.mainloop()

if __name__ == "__main__":
    a = sys.argv[1:]
    if "--pruefen" in a:
        text = json.dumps(stand(), ensure_ascii=False, indent=1)
        i = a.index("--pruefen")
        if i + 1 < len(a): open(a[i + 1], "w", encoding="utf-8").write(text)   # das Fensterprogramm hat keine Konsole
        else: print(text)
        sys.exit(0)
    import ctypes
    sprache = a[a.index("--sprache") + 1] if "--sprache" in a else ("de" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x07 else "en")
    fenster(sprache if sprache in T else "en")
