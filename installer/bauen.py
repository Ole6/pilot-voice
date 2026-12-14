"""Baut den Windows-Installer "PilotFunk-Setup-<Version>.exe".

Voraussetzungen (einmalig):
  py -m pip install pyinstaller
  Inno Setup 6 (https://jrsoftware.org/isinfo.php)
  VB-Cable wird NICHT mitgeliefert (Lizenz): der Assistent laedt es auf Wunsch von vb-audio.com.

Aufruf:  py installer\\bauen.py
"""
import os, re, shutil, subprocess, sys

VERSION = "1.0.0"
HIER = os.path.dirname(os.path.abspath(__file__)); OBEN = os.path.dirname(HIER)
BAU = os.path.join(os.environ.get("TEMP", HIER), "pilotfunk_bau")              # kurzer Pfad: Windows scheitert sonst an ueber 260 Zeichen

def schritt(t): print("\n=== " + t)

def einstellungs_vorlage(src, de):
    """der Einstellungsblock oben im Programm, als Textdatei fuer den Benutzerordner"""
    a = src.index("# ---------- Einstellungen ----------" if de else "# ---------- Settings")
    b = src.index("\n# -----", a + 10)
    kopf = ("# Pilot Funk - Einstellungen. Wert aendern, Datei speichern, Pilot Funk neu starten.\n"
            "# Ist eine Zeile kaputt, gilt dafuer einfach der Normalwert.\n" if de else
            "# Pilot Funk - settings. Change a value, save the file, restart Pilot Funk.\n"
            "# If a line is broken, the default value is used for it.\n")
    zeilen = src[a:b].splitlines()[1:]
    return kopf + "\n".join(zeilen) + "\n"

def main():
    shutil.rmtree(BAU, ignore_errors=True); os.makedirs(BAU)
    schritt("englische Fassung erzeugen")
    subprocess.run([sys.executable, os.path.join(OBEN, "englisch_bauen.py")], check=True)
    quellen = {"de": os.path.join(OBEN, "pilot_funk.py"), "en": os.path.join(OBEN, "Pilot Funk English", "pilot_funk.py")}
    for sp, q in quellen.items():
        d = os.path.join(BAU, sp); os.makedirs(d)
        src = open(q, encoding="utf-8").read()
        if sp == "de":                                                  # nie die eigenen Geraete des Entwicklers ausliefern
            src = re.sub(r'(?m)^MIKROFON(\s*)= "[^"]*"', r'MIKROFON\1= ""', src)
            src = re.sub(r'(?m)^PTT_TASTE(\s*)= "[^"]*"', r'PTT_TASTE\1= ""', src)
            assert re.search(r'(?m)^MIKROFON\s*= ""', src) and re.search(r'(?m)^PTT_TASTE\s*= ""', src)
        open(os.path.join(d, "pilot_funk.py"), "w", encoding="utf-8").write(src)
        shutil.copy(os.path.join(HIER, "pilot_funk_einrichtung.py"), d)
        open(os.path.join(d, "einstellungen.txt" if sp == "de" else "settings.txt"), "w", encoding="utf-8").write(einstellungs_vorlage(src, sp == "de"))
        icon = os.path.join(HIER, "pilot_funk.ico"); ic = repr(icon) if os.path.exists(icon) else "None"
        open(os.path.join(d, "pilot_funk.spec"), "w", encoding="utf-8").write(f'''
a1 = Analysis(["pilot_funk.py"], excludes=["tkinter", "matplotlib", "PIL"])
a2 = Analysis(["pilot_funk_einrichtung.py"], excludes=["numpy", "scipy", "sounddevice", "soundfile"])
e1 = EXE(PYZ(a1.pure), a1.scripts, [("u", None, "OPTION")], exclude_binaries=True, name="Pilot Funk", console=True, icon={ic}, upx=False)
e2 = EXE(PYZ(a2.pure), a2.scripts, [], exclude_binaries=True, name="Pilot Funk Einrichtung", console=False, icon={ic}, upx=False)
COLLECT(e1, a1.binaries, a1.datas, e2, a2.binaries, a2.datas, name="PilotFunk", upx=False)
''')
        schritt("Programm einpacken (%s)" % sp)
        subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--distpath", os.path.join(d, "dist"),
                        "--workpath", os.path.join(d, "work"), "pilot_funk.spec"], cwd=d, check=True)
        ziel = os.path.join(d, "dist", "PilotFunk")
        shutil.copy(os.path.join(HIER, "audio_geraete.ps1"), ziel)
    schritt("Installer bauen")
    iscc = next((p for p in (shutil.which("iscc"),
                 os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Inno Setup 6", "ISCC.exe"),
                 os.path.join(os.environ.get("ProgramFiles", ""), "Inno Setup 6", "ISCC.exe"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Inno Setup 6", "ISCC.exe")) if p and os.path.exists(p)), None)
    if not iscc: sys.exit("Inno Setup 6 nicht gefunden (ISCC.exe).")
    subprocess.run([iscc, "/DVERSION=" + VERSION, "/DBAU=" + BAU, os.path.join(HIER, "PilotFunk.iss")], check=True)
    print("\nFertig:", os.path.join(HIER, "ausgabe", "PilotFunk-Setup-%s.exe" % VERSION))

if __name__ == "__main__":
    main()
