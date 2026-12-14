"""Pilot Funk – Airliner-Funkstimme für Discord.
Mikrofon -> Headset/Cockpit -> Sprachprozessor -> AM-Funkstrecke -> Empfänger -> CABLE Input
Discord: Mikrofon = "CABLE Output", PTT-Loslassverzögerung ca. 600 ms, Rauschunterdrückung aus.
Starten mit "Pilot Funk starten.bat". Fenster minimieren, nicht schließen.
"""
import sys, queue
import numpy as np
import sounddevice as sd
from scipy.signal import butter, sosfilt, sosfilt_zi

# ---------- Einstellungen ----------
MIKROFON     = ""   # Teil des Gerätenamens ("" = Windows-Standardmikrofon)
AUSGABE      = "CABLE Input"
PTT_TASTE    = ""     # deine Discord-PTT-Taste für Klick + Squelch-Rauschen, z.B. "caps_lock", "v", "maus4", "maus5"
                      # ("" = aus). In Discord "PTT-Loslassverzögerung" auf ca. 600 ms stellen!
KLANG        = "neu"  # "neu" = Sender-/Empfaenger-Simulation (Clipper, Rauschsperre), "film" = saubere, druckvolle Funkstimme (wie deine Vorlage), "funk" = technische AM-Simulation
ROLLE        = "pilot"      # "pilot" = du funkst aus dem Flugzeug, "atc" = du bist der Lotse im Tower
FLUGZEUG     = "airliner"   # "airliner" = Verkehrsjet, "cessna" = kleine Propellermaschine
START_PHASE  = "4"    # Flugphase beim Start (1-6, siehe unten)
STIMMLAGE    = 0      # Halbtöne: -3 = tiefer/kräftiger, -5 = sehr tief, 0 = original
WAERME       = 0.7    # Bass/Brustton vor dem Funkgerät (0 = aus, 2 = viel)
RESONANZ     = 1.0    # heller Funk-Peak bei ~3 kHz wie in deiner Vorlage (0 = aus)
TOENE        = False  # Pilot: zusätzlicher Quittungs-Piep am Anfang und Ende (True = an). Echte Flugfunkgeräte piepen nicht.
TON_LAUT     = 0.5    # Lautstärke der Pieptöne
KLACK_LAUT   = 1.0          # Tasten-Klacken: Lotse deutlich, Pilot nur leise (0 = aus, 0.5 = leiser)
LERNEN       = True         # lernt dein Mikrofonrauschen und den Klang deiner Stimme und gleicht beides aus (Pilot + Lotse)
PILOT_KLANG  = 0            # Pilot: Klangfarbe, -2 = dunkler, +2 = heller
LOTSE_KLANG  = 0            # Lotse: Klangfarbe, -2 = dunkler, 0 = wie die echte Vorlage, +2 = heller
LOTSE_RAUSCHEN = -36        # Lotse: Rauschteppich in dB unter den Sprachspitzen (-30 = deutlich, -45 = fast weg)
SQUELCH_LAUT = 1.0          # Rauschstoss beim Loslassen der Sprechtaste, Pilot + Lotse (0.5 = leiser, 1.5 = lauter)
LAUTSTAERKE  = 1.0    # Gesamtlautstärke
KOMPRESSION  = 1.1    # Sprachprozessor des Senders (0.5 - 2)
VERZERRUNG   = 0.4    # Übermodulation/Clipping (0 = sauber, 2 = stark)
COCKPIT      = 0.4    # Triebwerks-/Kabinenlärm im Pilotenmikro (0 = aus)
FUNKRAUSCHEN = 0.4    # Empfänger-Rauschen (0 = aus)
SIGNAL_SCHWANKUNG = 1.0  # leichtes Fading wie bei Entfernung (0 = aus)
STILLE_SCHWELLE = 0.008  # darunter wird dein Mikro stumm (Cockpit/Rauschen bleiben)
# -----------------------------------

# Installierte Fassung: gemerkte Daten im Benutzerordner, Einstellungen aus einer Textdatei dort
import os as _os
DATEN = (_os.path.join(_os.environ.get("APPDATA", "."), "Pilot Funk") if getattr(sys, "frozen", False)
         else _os.path.dirname(_os.path.abspath(globals().get("__file__", "pilot_funk.py"))))
EINST_DATEI = _os.path.join(DATEN, "einstellungen.txt")
def _lade_einstellungen():
    import ast, re
    try: zeilen = open(EINST_DATEI, encoding="utf-8-sig", errors="replace").read().splitlines()   # Windows-Editor speichert oft mit BOM
    except Exception: return
    for z in zeilen:
        m = re.match(r"^([A-Z_]+)\s*=\s*(.+)$", z.strip())
        if not m or m.group(1) not in globals(): continue
        rest = m.group(2); stellen = [len(rest)] + [i for i, c in enumerate(rest) if c == "#"]
        for k in sorted(stellen):
            try: globals()[m.group(1)] = ast.literal_eval(rest[:k].strip()); break
            except Exception: pass
if getattr(sys, "frozen", False): _lade_einstellungen()

RATE, BLOCK = 48000, 480

def open_stream(name, kind, callback):
    """Probiert WASAPI, MME, DirectSound nacheinander, bis das Gerät aufgeht."""
    key = "max_input_channels" if kind == "in" else "max_output_channels"
    Stream = sd.InputStream if kind == "in" else sd.OutputStream
    fehler = []
    if not name:                                   # leer = Windows-Standardgerät
        for h in sd.query_hostapis():
            idx = h["default_input_device" if kind == "in" else "default_output_device"]
            if "WASAPI" in h["name"] and idx >= 0: name = sd.query_devices(idx)["name"]
    def kabel(n): return "cable" in n.lower() or "vb-audio" in n.lower()
    if kind == "in" and kabel(name):               # Kabel als Mikrofon = Rückkopplung (Dauerpiepen)!
        echte = [d["name"] for d in sd.query_devices() if d["max_input_channels"] > 0 and not kabel(d["name"])
                 and "WASAPI" in sd.query_hostapis(d["hostapi"])["name"]]
        print("ACHTUNG: Dein Windows-Standardmikrofon ist das virtuelle Kabel. Das wuerde ein Dauerpiepen erzeugen.")
        print("Gefundene echte Mikrofone:"); [print("   -", n) for n in echte]
        if not echte:
            input("Kein echtes Mikrofon gefunden. Enter zum Beenden..."); sys.exit(1)
        name = echte[0]
        print(f"Benutze stattdessen: {name}")
        print('Falls das falsch ist: bei MIKROFON = "" einen Teil des richtigen Namens eintragen - ' + ("in der Datei 'Pilot Funk Einstellungen' im Startmenue." if getattr(sys, "frozen", False) else "oben in pilot_funk.py."))
        print()
    for api in ("WASAPI", "MME", "DirectSound"):
        for i, d in enumerate(sd.query_devices()):
            if name.lower() not in d["name"].lower() or d[key] == 0: continue
            if api not in sd.query_hostapis(d["hostapi"])["name"]: continue
            ex = sd.WasapiSettings(auto_convert=True) if api == "WASAPI" else None
            ch = 1 if kind == "in" else min(2, d[key])
            try:
                s = Stream(device=i, channels=ch, samplerate=RATE, blocksize=BLOCK,
                           callback=callback, extra_settings=ex)
                print(f"{'Mikrofon' if kind == 'in' else 'Ausgabe '}: {d['name']} ({api})")
                return s
            except Exception as e:
                fehler.append(f"  {api}: {e}")
    print(f"\nKonnte '{name}' nicht öffnen:"); print("\n".join(fehler) or "  Gerät nicht gefunden.")
    print("\nTipp: Programme schließen, die das Mikrofon exklusiv nutzen (z.B. Cantabile, OBS, DAW).")
    input("Enter zum Beenden..."); sys.exit(1)

def filt(kind, f, order=4):
    sos = butter(order, f, btype=kind, fs=RATE, output="sos")
    return [sos, sosfilt_zi(sos) * 0]

# Signalkette nach echtem Flugfunk (VHF-AM):
# Headset-Mikro (geräuschkompensiert) -> Sprachprozessor/Clipper -> AM-Sender (Übermodulation)
# -> Funkband ~300-3000 Hz -> Empfänger (AGC, Rauschen, Squelch)
F_MIC_HP, F_MIC_LP = filt("high", 150, 2), filt("low", 5000, 2)      # Headset-Mikro
F_HP1, F_LP1 = filt("high", 200, 2), filt("low", 4000, 2)            # vor dem Clipper
F_HP2, F_LP2 = filt("high", 220, 2), filt("low", 3100, 2)          # Kanalfilter nach Clipper
F_DS = filt("band", [2800, 3400], 2)                               # De-Esser-Detektor
C_HP, C_LP = filt("high", 300, 4), filt("low", 3000, 4)
F_ENG, F_AIR = filt("low", 200, 2), filt("band", [800, 4000], 2)   # Jet: wenig Dröhnen, viel Luftstrom
F_SQ   = filt("band", [800, 3500], 2)

from scipy.signal import lfilter

def run(f, x):
    y, f[1] = sosfilt(f[0], x, zi=f[1]); return y

def ramp(old, new, n):
    return np.linspace(old, new, n, endpoint=False)

rng = np.random.default_rng()

# ---------- Echtzeit-Pitch-Shifter (zwei überblendete Lesezeiger) ----------
_PS_WIN = int(0.045 * RATE)
_ps_buf = np.zeros(RATE); _ps_w = 0; _ps_ph = 0.0
def pitch_shift(x):
    global _ps_w, _ps_ph
    ratio = 2 ** (STIMMLAGE / 12)
    if abs(ratio - 1) < 1e-3: return x
    n = len(x); L = len(_ps_buf)
    idx = (_ps_w + np.arange(n)) % L; _ps_buf[idx] = x
    ph = (_ps_ph + np.arange(1, n + 1) * (1 - ratio) / _PS_WIN) % 1.0
    _ps_ph = ph[-1]; out = np.zeros(n)
    for off in (0.0, 0.5):
        p = (ph + off) % 1.0
        delay = p * _PS_WIN + 64
        pos = (_ps_w + np.arange(n) - delay) % L
        i0 = np.floor(pos).astype(int); fr = pos - i0
        smp = _ps_buf[i0] * (1 - fr) + _ps_buf[(i0 + 1) % L] * fr
        out += smp * np.sin(np.pi * p) ** 2
    _ps_w = (_ps_w + n) % L
    return out
F_WARM = filt("band", [120, 350], 2)


gate = 0.0; comp = 0.05; gain = 1.0; t0 = 0
fade = 1.0; fade_target = 1.0
events = queue.Queue()                 # "auf"/"zu" von der PTT-Taste
burst = np.zeros(0)                    # laufender Klick/Squelch-Sound
q = queue.Queue(maxsize=20)

# Klang-Angleichung (Mess-EQ) an deine Funk-Vorlage
from scipy.signal import firwin2
_EQ_PTS = [(0,0),(250,-6),(300,-5.9),(400,-4.9),(500,-4),(700,-0.6),(1000,-1.3),(1300,-2),(1600,-0.2),(2000,0.8),(2300,4),(2600,5.6),(2900,6),(3200,6),(3600,0),(5000,-6),(24000,-20)]   # gemessen: Sprache vs. Vorlage (Median)
_eqf = [a / 24000 for a, _ in _EQ_PTS]; _eqg = [10 ** (max(min(g, 10), -30) / 20) for _, g in _EQ_PTS]
_EQ = firwin2(255, _eqf, _eqg); _eqz = np.zeros(254)
def _peak(f0, gain_db, Q):                       # RBJ-Peaking-Filter
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / RATE; al = np.sin(w) / (2 * Q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return [b / a[0], a / a[0], np.zeros(2)]
_RES = [_peak(2950, 6 * RESONANZ, 2.0)]   # Funk-Lautsprecher-Resonanz
def resonance(x):
    for r in _RES:
        x, r[2] = lfilter(r[0], r[1], x, zi=r[2])
    return x

def match_eq(x):
    global _eqz
    y, _eqz = lfilter(_EQ, [1.0], x, zi=_eqz); return y

TRAEGER_HZ = 12000                  # interner Träger
F_IF  = filt("band", [TRAEGER_HZ - 4200, TRAEGER_HZ + 4200], 2)
F_DET = filt("low", 3800, 2)
F_DC  = filt("high", 250, 2)
F_RX_LP = filt("low", 3450, 8); F_RX_HP = filt("high", 380, 8)    # Empfänger-Band (gemessen an Vorlage)
agc = 0.3

# ---------- Flugphasen ----------
# eng = Triebwerksdröhnen, air = Luftstrom, whine = Turbinen-Pfeifen, rumble = Rollgeräusch/Turbulenz,
# signal = Funksignal-Stärke (weit weg vom Tower = schwächer, mehr Rauschen)
PHASEN = {
    "1": ("Am Boden / Gate", dict(eng=0.08, air=0.01, whine=0.25, rumble=0.0,  signal=1.00)),
    "2": ("Taxi",            dict(eng=0.20, air=0.02, whine=0.45, rumble=0.35, signal=1.00)),
    "3": ("Steigflug",       dict(eng=0.55, air=0.10, whine=0.20, rumble=0.10, signal=0.80)),
    "4": ("Reiseflughöhe",   dict(eng=0.18, air=0.16, whine=0.05, rumble=0.0,  signal=0.55)),
    "5": ("Sinkflug",        dict(eng=0.08, air=0.13, whine=0.0,  rumble=0.05, signal=0.70)),
    "6": ("Anflug / Landung",dict(eng=0.30, air=0.15, whine=0.10, rumble=0.30, signal=0.95)),
}
phase_key = START_PHASE if START_PHASE in PHASEN else "4"
cur = dict(PHASEN[phase_key][1])
F_RUM = filt("band", [300, 700], 2)

def set_phase(k):
    global phase_key
    if k in PHASEN and k != phase_key:
        phase_key = k

def _ton(freqs, dauer):
    """kurze Töne hintereinander, weich ein-/ausgeblendet"""
    teile = []
    for f in freqs:
        m = int(dauer * RATE); t = np.arange(m) / RATE
        h = np.minimum(1, np.minimum(t, dauer - t) / 0.004)
        teile.append(np.sin(2 * np.pi * f * t) * h)
    return np.concatenate(teile) * TON_LAUT

# ---------- Flugzeugtyp ----------
# Cessna: Kolbenmotor + Propeller. rpm = Drehzahl, eng = Motorlautstaerke, air = Fahrtwind, rumble = Rollen/Turbulenz
CESSNA = {
    "1": dict(rpm=1000, eng=0.35, air=0.00, rumble=0.05),
    "2": dict(rpm=1200, eng=0.45, air=0.02, rumble=0.35),
    "3": dict(rpm=2550, eng=1.00, air=0.10, rumble=0.10),
    "4": dict(rpm=2350, eng=0.80, air=0.14, rumble=0.03),
    "5": dict(rpm=1900, eng=0.50, air=0.14, rumble=0.05),
    "6": dict(rpm=1700, eng=0.55, air=0.10, rumble=0.25),
}
flugzeug = FLUGZEUG.lower() if FLUGZEUG.lower() in ("airliner", "cessna") else "airliner"
cur_c = dict(CESSNA[phase_key]); mix_c = 1.0 if flugzeug == "cessna" else 0.0; eng_ph = 0.0
F_PROP = filt("band", [250, 2200], 2)

def set_flugzeug(name):
    global flugzeug
    if name != flugzeug:
        flugzeug = name

rolle = ROLLE.lower() if ROLLE.lower() in ("pilot", "atc") else "pilot"
mix_atc = 1.0 if rolle == "atc" else 0.0
F_ROOM = filt("band", [150, 900], 2); F_KLICK = filt("band", [900, 3300], 2)

def set_rolle(name):
    global rolle
    if name != rolle:
        rolle = name

def status_text():
    if rolle == "atc": return "LOTSE (Tower)"
    return f"PILOT - {PHASEN[phase_key][0]} - {'Cessna' if flugzeug == 'cessna' else 'Airliner'}"

def setze_titel():
    try:
        w = globals().get("waechter"); taste = ""
        if w is not None: taste = f"  |  Sprechtaste: {name_von(w.vk)} ({ptt_zahl[0]}x)" if w.vk else "  |  Sprechtaste: noch unbekannt"
        import ctypes; ctypes.windll.kernel32.SetConsoleTitleW("Pilot Funk - " + status_text() + taste)
    except Exception: pass

def zeige_status():
    print(f">> Jetzt aktiv: {status_text()}")
    setze_titel()

_letzte = ["", 0.0]
def ziffer(z):
    """eine Zifferntaste: im Fenster getippt oder im Spiel mit Strg + linkem Alt"""
    import time
    if z in ("+", "-"):                                                 # Rauschteppich des Lotsen live verstellen
        setze_lotsenrauschen(lotse_rauschen + (3 if z == "+" else -3)); speichere_merker()
        print(f"   Rauschen Lotse: {lotse_rauschen:.0f} dB unter der Stimme (gemerkt)")
        return
    if z in ("h", "H", "d", "D"):                                       # Klangfarbe der aktiven Rolle: heller / dunkler
        wert = (lotse_klang if rolle == "atc" else pilot_klang) + (0.5 if z in ("h", "H") else -0.5)
        setze_klang(rolle, wert); speichere_merker()
        wert = lotse_klang if rolle == "atc" else pilot_klang
        print(f"   Klang {'Lotse' if rolle == 'atc' else 'Pilot'}: {wert:+.1f}  ({2 * wert:+.0f} dB oberhalb von 1,2 kHz, gemerkt)")
        return
    if z == _letzte[0] and time.time() - _letzte[1] < 0.4: return       # gehaltene Taste nicht mehrfach werten
    _letzte[0] = z; _letzte[1] = time.time()
    vor = (rolle, phase_key, flugzeug)
    if z == "9": set_rolle("atc")
    elif z == "0": set_rolle("pilot")
    elif z in ("1", "2", "3", "4", "5", "6", "7", "8"):
        if rolle == "atc":                                              # als Lotse gibt es keine Flugphase und kein Flugzeug
            print(f"   Taste {z} gilt nur fuer den Piloten - du bleibst LOTSE. (Zurueck zum Piloten: Taste 0)"); return
        if z == "7": set_flugzeug("airliner")
        elif z == "8": set_flugzeug("cessna")
        else: set_phase(z)
    else: return
    if (rolle, phase_key, flugzeug) != vor: zeige_status()

def _klack(staerke=1.0):
    """mechanisches Klacken der Sprechtaste: Kontakt + kurzes Nachprellen"""
    m = int(0.06 * RATE); imp = np.zeros(m)
    imp[0] = 1.0; imp[1] = -0.7
    k2 = int(0.022 * RATE); imp[k2] = 0.45; imp[k2 + 1] = -0.3
    return run(filt("band", [700, 3800], 2), imp) * 13.0 * staerke * KLACK_LAUT

def cockpit_mix(t, n):
    """Hintergrund im Pilotenmikro: blendet weich zwischen Airliner und Cessna"""
    global mix_c, eng_ph
    mix_c += ((1.0 if flugzeug == "cessna" else 0.0) - mix_c) * 0.01
    tc = CESSNA[phase_key]
    for k in cur_c: cur_c[k] += (tc[k] - cur_c[k]) * 0.006
    rumble = run(F_RUM, rng.standard_normal(n)) * (1 + np.sin(2*np.pi*1.7*t))
    air = run(F_AIR, rng.standard_normal(n)); low = run(F_ENG, rng.standard_normal(n))
    out = np.zeros(n)
    if mix_c < 0.999:                                   # Jet: Luftstrom, Turbinenpfeifen, 400-Hz-Bordnetz
        hum = np.sin(2*np.pi*400*t) * 0.6 + np.sin(2*np.pi*800*t) * 0.25
        whine = np.sin(2*np.pi*(2350 + 40*np.sin(2*np.pi*0.3*t))*t)
        out += (1 - mix_c) * (low * cur["eng"] * 1.4 + air * cur["air"] + whine * cur["whine"] * 0.006
                              + rumble * cur["rumble"] * 1.2 + hum * 0.004)
    if mix_c > 0.001:                                   # Cessna: Motor-/Propellerbrummen mit Obertoenen
        f0 = cur_c["rpm"] / 60 * 2                      # Zuendfrequenz 4-Zylinder = Blattfrequenz 2-Blatt-Propeller
        ph = eng_ph + 2 * np.pi * f0 * np.arange(1, n + 1) / RATE; eng_ph = ph[-1] % (2 * np.pi * 64)
        drone = sum(np.sin(k * ph + k * k) / k ** 0.6 for k in range(1, 15))
        buzz = run(F_PROP, rng.standard_normal(n)) * (0.6 + 0.4 * np.sin(ph))   # Propeller "zerhackt" die Luft
        out += mix_c * ((drone * 0.14 + buzz * 0.40 + low * 0.5) * cur_c["eng"]
                        + air * cur_c["air"] + rumble * cur_c["rumble"] * 1.2)
    global mix_atc
    mix_atc += ((1.0 if rolle == "atc" else 0.0) - mix_atc) * 0.01
    if mix_atc > 0.001:                                 # Tower: ruhiger Raum
        raum = run(F_ROOM, rng.standard_normal(n)) * 0.05
        out = out * (1 - mix_atc) + raum * mix_atc
    return out

def make_burst(kind):
    if rolle == "atc":                              # Lotse: Klacken + Rauschsperre des Empfaengers
        sq = filt("band", [400, 3200], 3)
        if kind == "auf":                           # verzoegert, damit Discord schon sendet
            k0 = int(0.11 * RATE); kl = _klack(); m = int(0.07 * RATE); tt = np.arange(m) / RATE
            auf = run(sq, rng.standard_normal(m)) * np.exp(-tt * 55) * 0.5 * SQUELCH_LAUT    # "Tsch"
            out = np.zeros(k0 + max(len(kl), m)); out[k0:k0 + len(kl)] += kl; out[k0:k0 + m] += auf
            return out
        m = int(0.19 * RATE); tt = np.arange(m) / RATE   # "Kschhht": volles Rauschen, dann hart weg
        huelle = np.minimum(tt / 0.004, 1) * np.minimum((tt[-1] - tt) / 0.003, 1)
        tail = run(sq, rng.standard_normal(m)) * huelle * 0.42 * SQUELCH_LAUT
        kl = _klack(0.9); k1 = int(0.015 * RATE); out = np.zeros(k1 + m + int(0.03 * RATE))
        out[:len(kl)] += kl[:len(out)]; out[k1:k1 + m] += tail
        zu = np.zeros(int(0.03 * RATE)); zu[0] = 0.5; zu[1] = -0.35      # Sperre schnappt zu
        out[k1 + m:] += run(filt("band", [600, 2500], 2), zu) * 3.0
        return out
    if kind == "auf":   # Sender tastet: verzögert, damit Discord schon sendet
        n = int(0.20 * RATE); out = np.zeros(n); k0 = int(0.11 * RATE)
        imp = np.zeros(n - k0); imp[0] = 1.0; imp[1] = -0.8; imp[2] = 0.3
        klick = run(filt("band", [700, 3000], 2), imp) * 9.0          # scharfer "Tsk"
        t = np.arange(n - k0) / RATE
        flash = run(F_SQ, rng.standard_normal(n - k0)) * np.exp(-t * 45) * 0.35
        out[k0:] = klick + flash
        if TOENE:                                   # Anfangs-Piep (kurz, hoch)
            ton = _ton([1750], 0.07); a = int(0.13 * RATE)
            out = np.concatenate([out, np.zeros(max(0, a + len(ton) - n))]); out[a:a + len(ton)] += ton
        return out
    n = int(0.28 * RATE); t = np.arange(n) / RATE   # Squelch-Schwanz beim Loslassen
    hull = np.minimum(t / 0.01, 1) * np.exp(-((t / 0.22) ** 4))
    tail = run(F_SQ, rng.standard_normal(n)) * hull * 0.3
    if TOENE:                                       # "Auflege"-Ton: zwei Töne abwärts, dann Rauschen
        ton = _ton([1400, 1000], 0.075)
        return np.concatenate([ton, np.zeros(int(0.02 * RATE)), tail])
    return tail

def process(x):
    global gate, comp, gain, t0, fade, fade_target, burst
    n = len(x)
    # --- Headset-Mikro + weiches Gate
    x = pitch_shift(x)
    x = x + run(F_WARM, x) * 0.8 * WAERME              # Brustton
    x = run(F_MIC_LP, run(F_MIC_HP, x))
    level = np.sqrt(np.mean(x ** 2)); on = level > STILLE_SCHWELLE
    g_new = gate + ((1.0 if on else 0.0) - gate) * (0.35 if on else 0.03)
    v = x * ramp(gate, g_new, n); gate = g_new
    # --- Cockpitlärm (gedämpft durch das geräuschkompensierte Mikro)
    t = (t0 + np.arange(n)) / RATE; t0 += n
    tgt = PHASEN[phase_key][1]
    for k in cur: cur[k] += (tgt[k] - cur[k]) * 0.004      # weicher Übergang (~2-3 s)
    cockpit = cockpit_mix(t, n) * COCKPIT
    # --- Sprachprozessor: Band, Kompression, Clipping (wie echte Funkgeräte)
    v = run(F_LP1, run(F_HP1, v))
    lvl = np.sqrt(np.mean(v ** 2))
    if lvl > 1e-4: comp += (lvl - comp) * (0.3 if lvl > comp else 0.02)
    g_new = min(0.3 / max(comp, 1e-4), 8.0) ** min(KOMPRESSION, 2.0)
    g_new = gain + (g_new - gain) * 0.15
    v = v * ramp(gain, g_new, n); gain = g_new
    d = 1.0 + VERZERRUNG * 2.5
    clean = v.copy()                                       # sauberer Anteil = Verständlichkeit
    v = np.tanh(v * d) / np.tanh(d)
    # AM-Übermodulation: negative Spitzen schneiden härter (Träger geht auf null)
    v = np.where(v < -0.55 * (1.2 - 0.2 * VERZERRUNG), -0.55 * (1.2 - 0.2 * VERZERRUNG) + (v + 0.55) * 0.15, v)
    # --- Kanalfilter: entfernt Clipping-Obertöne -> typischer "Funk"-Klang
    v = 0.45 * v + 0.55 * np.clip(clean, -1, 1)              # paralleles Processing: Druck + Klarheit
    v = run(F_LP2, run(F_HP2, v))
    s_lvl = np.sqrt(np.mean(run(F_DS, v) ** 2))              # De-Esser: S-Laute zähmen
    if s_lvl > 0.12: v = v * (0.12 / s_lvl) ** 0.4
    c = run(C_LP, run(C_HP, cockpit)) * 0.3
    tx = v * 0.75 + c                                         # das geht in den Sender
    # ================= ECHTE AM-FUNKSTRECKE (simuliert) =================
    # Sender: Amplitudenmodulation auf Träger, Übermodulation schneidet bei 0 ab
    # Strecke: Fading + HF-Rauschen (Stärke je nach Flugphase)
    # Empfänger: ZF-Filter -> Hüllkurven-Diodendemodulator -> AGC
    if rng.random() < 0.02: fade_target = 1.0 - rng.random() * 0.35 * SIGNAL_SCHWANKUNG
    f_new = fade + (fade_target - fade) * 0.05
    strength = ramp(fade, f_new, n) * (0.5 + 0.5 * cur['signal']); fade = f_new
    am = np.maximum(0.0, 1.0 + 0.7 * tx)                      # Modulation, Träger kann nicht < 0
    rf = am * np.cos(2*np.pi*TRAEGER_HZ*t) * strength
    rf = rf + rng.standard_normal(n) * 0.015 * FUNKRAUSCHEN * (0.4 + 1.6 * (1 - cur['signal']))    # HF-Rauschen auf dem Kanal
    rf = run(F_IF, rf)                                        # ZF-Filter (Kanalbreite)
    det = run(F_DET, np.abs(rf))                              # Diodendemodulator
    carrier = det.mean() + 1e-6
    global agc
    agc += (carrier - agc) * 0.1                              # Empfänger-AGC
    y = run(F_DC, det) / max(agc, 1e-3) * 1.15
    y = run(F_RX_LP, y)
    y = match_eq(resonance(run(F_RX_HP, y))) * (10 ** (-2 * RESONANZ / 20))
    # --- PTT-Klick / Squelch-Schwanz
    while not events.empty():
        burst = make_burst(events.get_nowait())
    if len(burst):
        k = min(n, len(burst)); y[:k] += burst[:k]; burst = burst[k:]
    y = np.tanh(y * 1.1) / np.tanh(1.1)                  # Empfänger-Lautsprecher leicht am Limit
    return np.clip(y * LAUTSTAERKE, -1, 1).astype(np.float32)

# ================= KLANG "film": saubere, produzierte Funkstimme =================
K_HP0 = filt("high", 110, 2)
K_HP, K_LP   = filt("high", 360, 4), filt("low", 3300, 6)       # Funkband vor der Sättigung
K_HP2, K_LP2 = filt("high", 330, 4), filt("low", 3400, 8)       # räumt Obertöne danach weg
K_NHP, K_NLP = filt("high", 350, 4), filt("low", 3200, 4)       # Band für den Hintergrund
K_PRES = _peak(2850, 7.0, 1.4)                                  # Präsenz: der "Funk"-Glanz
K_EQ_PTS = [(0, -12), (250, -10), (300, -8), (400, -5.7), (500, -2.9), (700, 0.7), (1000, 0.3), (1600, 0), (2300, 1.3), (2600, 1.4), (2900, 4.5), (3200, 5), (3500, 0), (4000, -8), (24000, -20)]   # gemessen: Sprache vs. Vorlage
_keq = firwin2(255, [a / 24000 for a, _ in K_EQ_PTS], [10 ** (g / 20) for _, g in K_EQ_PTS]); _keqz = np.zeros(254)
k_env = 0.0; k_gate = 0.0; k_hold = 0; k_gain = 1.0
# ================= PILOT: du klingst wie aus dem Funkempfaenger =================
# Vorstufe (lernt Mikrofonrauschen + Stimmklang, siehe Klasse Vorstufe weiter unten)
# Sender im Flugzeug: Cockpitlaerm im Mikro -> Hoehenanhebung -> Sprach-Clipper -> steiles Kanalfilter
# Funkstrecke: getasteter AM-Traeger + Rauschen. Empfaenger: Regelung, Rauschsperre, Lautsprecher-Resonanz.
# Anfang und Ende eines Funkspruchs sind nicht "eingespielt": Mit dem Traeger geht die Rauschsperre auf ("Pt"),
# beim Loslassen faellt der Traeger weg, das Rauschen schwillt kurz an und die Sperre schnappt zu ("Kschht").
from scipy.signal import ellip
def _steil(lo, hi):
    sos = ellip(6, 0.4, 60, [lo, hi], btype="band", fs=RATE, output="sos")
    return [sos, sosfilt_zi(sos) * 0]
A_IN   = filt("band", [200, 3600], 2)
A_PRE  = [np.array([1.0, -0.86]), np.array([1.0]), np.zeros(1)]       # Hoehenanhebung vor dem Clipper
A_DE   = [np.array([0.38]), np.array([1.0, -0.62]), np.zeros(1)]      # danach teilweise zurueck
A_NB   = filt("band", [350, 3000], 2)                                  # Empfaengerrauschen
P_KAN  = _steil(315, 2950); P_RX = _steil(305, 3100)                   # Bordfunkgeraet
P_LS   = _peak(1300, 3.0, 1.0); P_LS2 = _peak(2850, 6.0, 1.4)          # Funk-Lautsprecher / Headset
P_MIC  = filt("band", [300, 2600], 2)                                  # Cockpitlaerm im Mikro
P_COCKPIT = 0.02
P_NK     = 1.0                                                        # Abgleich: Rauschen unter dem Traeger wie bisher
P_BODEN  = 7.0                                                        # Regelgrenze des Empfaengers -> Lautstaerke des Rauschstosses
P_KNACK  = 0.17                                                       # Sprechtaste des Piloten: nur ein leises Knacken
P_KNACK_F1 = 400; P_KNACK_F2 = 1800; P_KNACK_MS = 12
P_AN     = 1.0                                                        # Regelung greift schnell zu, wenn der Traeger kommt
P_DECKE  = 3.0                                                        # Aussteuergrenze des Empfaengers
a_duck = 0.0

def _fir1(f, x):
    y, f[2] = lfilter(f[0], f[1], x, zi=f[2]); return y

def _knack(staerke=1.0):
    """Sprechtaste des Piloten: ein einzelnes, weiches Knacken (geht mit durch den Sender)"""
    imp = np.zeros(int(0.02 * RATE)); imp[0] = 1.0; imp[1] = -0.7
    return run(filt("band", [P_KNACK_F1, P_KNACK_F2], 2), imp) * 13.0 * staerke * P_KNACK * KLACK_LAUT

def process_neu(x):
    global a_duck, t0, fade, fade_target, f_klk, f_ton
    if rolle == "atc": return process_tower(x)
    n = len(x)
    v = P_V.vor(run(A_IN, pitch_shift(x)), LERNEN)                     # entrauscht, jede Silbe gleich laut
    v, c, was = tastung(v, P_V, 0.05 + (0.18 if TOENE else 0.0))       # Sprechtaste schaltet den Traeger
    if was == "los":
        f_klk = _knack(0.9)
        if TOENE: f_ton = _ton([1400, 1000], 0.075) * 0.5
    elif was is not None:                                              # das Knacken faellt mit dem Aufgehen der Rauschsperre zusammen
        f_klk = np.concatenate([np.zeros(was + int(P_KNACK_MS * 0.001 * RATE)), _knack()])
        if TOENE: f_ton = np.concatenate([np.zeros(was + int(0.06 * RATE)), _ton([1750], 0.07) * 0.5])
    du = np.empty(10)
    for i in range(10):
        z = 1.0 if P_V.spk[i] > 0.5 else 0.0                           # spricht gerade?
        a_duck += (z - a_duck) * (0.5 if z > a_duck else 0.012)        # Rauschen kommt in Pausen langsam hoch
        du[i] = a_duck
    duck = np.interp(np.arange(n), np.arange(10) * (n // 10) + n // 20, du)
    # --- Cockpitlaerm faellt mit ins Mikro und wird in Pausen etwas hochgeregelt
    t = (t0 + np.arange(n)) / RATE; t0 += n
    tg = PHASEN[phase_key][1]
    for k in cur: cur[k] += (tg[k] - cur[k]) * 0.004
    v = v + run(P_MIC, cockpit_mix(t, n)) * COCKPIT * P_COCKPIT * (2.2 - 1.2 * duck)
    if len(f_klk):                                                     # leises Knacken der Sprechtaste, geht mit durch den Sender
        k = min(n, len(f_klk)); v[:k] += f_klk[:k]; f_klk = f_klk[k:]
    # --- Sprach-Clipper: der dichte, harte Funkklang (Sendertechnik)
    d = (1.5 + VERZERRUNG * 4.0) * 1.25
    v = _fir1(A_PRE, v) * 6.0
    v = np.clip(np.tanh(v * d) * 1.15, -1, 1)
    if len(f_ton):                                                     # nur mit TOENE = True: Quittungston des Funkgeraets
        k = min(n, len(f_ton)); v[:k] += f_ton[:k]; f_ton = f_ton[k:]
    v = run(P_KAN, v)
    v = _fir1(A_DE, v)
    if rng.random() < 0.02: fade_target = 1.0 - rng.random() * 0.22 * SIGNAL_SCHWANKUNG
    f_new = fade + (fade_target - fade) * 0.05
    v = v * ramp(fade, f_new, n); fade = f_new
    # --- Funkstrecke: getasteter AM-Traeger + Rauschen. Je schwaecher das Signal (Flugphase), desto mehr Rauschen.
    sig = 0.036 * FUNKRAUSCHEN * 1.2 * (1.7 - cur["signal"]) * P_NK
    rau = 1.2533 * 0.387 * sig                                         # was der Empfaenger ohne Traeger sieht
    zu = max(0.07, 3.0 * rau)
    atmen = 1.0 - 0.8 * duck * c                                       # unter der Stimme leiser, in Pausen und ohne Traeger voll
    hf = c * np.maximum(1.0 + v * 0.75, 0.0)
    e = np.sqrt((hf + run(F_IFI, rng.standard_normal(n)) * sig * atmen) ** 2 + (run(F_IFQ, rng.standard_normal(n)) * sig * atmen) ** 2)
    # --- Empfaenger: Regelung + Rauschsperre. Das "Pt" beim Tasten und das "Kschht" beim Loslassen entstehen hier.
    gl, sl = empfaenger(e, zu, 1.6 * zu, max(rau * P_BODEN / max(SQUELCH_LAUT, 0.01), 0.01), P_AN)
    y = run(P_RX, np.minimum(e * gl, P_DECKE)) * sl                    # Empfaengerstufen koennen nicht beliebig weit aussteuern
    y = _fir1(P_LS, y); y = _fir1(P_LS2, y)
    if LERNEN:
        P_V.aktiv = f_akt and f_offen and f_on                         # nur lernen, was wirklich gesendet wird
        P_V.lernen(y)
    y = _fir1(P_TON, y)
    y = np.tanh(y * 1.1) / np.tanh(1.1)
    return np.clip(y * LAUTSTAERKE, -1, 1).astype(np.float32)

# ================= Gemeinsame Bausteine fuer Pilot und Lotse =================
from scipy.signal import freqz
def _ell(kind, f, order=8):
    sos = ellip(order, 0.3, 60, f, btype=kind, fs=RATE, output="sos")
    return [sos, sosfilt_zi(sos) * 0]
def _shelf(f0, gain_db, S=0.7):                                    # Hoehen-Shelf (RBJ)
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / RATE; c = np.cos(w)
    q = np.sin(w) * np.sqrt((A + 1 / A) * (1 / S - 1) + 2) * np.sqrt(A)
    b = A * np.array([(A + 1) + (A - 1) * c + q, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - q])
    a = np.array([(A + 1) - (A - 1) * c + q, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - q])
    return [b / a[0], a / a[0], np.zeros(2)]

class Vorstufe:
    # Lernende Vorstufe (Pilot und Lotse haben je eine eigene). Sie lernt waehrend du sprichst
    #   - dein Mikrofonrauschen: wird zwischen den Woertern weggeregelt
    #   - den Klang deiner Stimme/deines Mikros: wird langsam auf die Soll-Energieverteilung gezogen
    # und macht per Pegelautomatik jede Silbe gleich laut, ohne in Pausen Rauschen hochzuziehen.
    def __init__(self, mitte, kant, soll, ziel, att, rel, frz, exp, gmax, det, mic=None, raum=0.5, bereich=12.0):
        self.mitte = mitte; self.ziel = ziel; self.att = att; self.rel = rel; self.frz = frz; self.exp = exp
        self.gmax = gmax; self.det = det; self.mic = mic; self.raum = raum; self.bereich = bereich
        soll = np.array(soll, float); self.soll = soll - 10 * np.log10(np.sum(10 ** (soll / 10)))
        f = np.fft.rfftfreq(2400, 1 / RATE); self.sel = (f >= kant[0]) & (f < kant[-1]); self.fs = f[self.sel]
        self.band = [(self.fs >= a) & (self.fs < b) for a, b in zip(kant[:-1], kant[1:])]
        self.fen = np.hanning(2400)
        self.eq = [_peak(f0, 0.0, q) for f0, q in mitte]; self.gdb = np.zeros(len(mitte)); self.h2 = np.ones(len(self.fs))
        self.S = np.zeros(len(self.fs)); self.k = 0; self.sam = np.zeros(2400); self.ns = 0
        self.env = 0.05; self.gain = 1.0; self.gate = 0.0; self.hold = 0; self.nfrz = 0; self.ex = 1.0
        self.rau = 0.0; self.sp = 0.0; self.sph = 0; self.aktiv = False; self.klar = False; self.spricht = False; self.spk = np.zeros(10)

    def _h2(self, g):
        H2 = np.ones(len(self.fs))
        for (f0, q), gb in zip(self.mitte, g):
            b, a, _z = _peak(f0, gb, q); H2 *= np.abs(freqz(b, a, worN=self.fs, fs=RATE)[1]) ** 2
        return H2

    def vor(self, x, lernen=True):
        # Mikrofonsignal eines Blocks -> entrauschte, gleich laute Stimme
        n = len(x)
        level = np.sqrt(np.mean(x ** 2))
        if level > STILLE_SCHWELLE * 0.6: self.hold = 30               # 300 ms offen halten
        elif self.hold > 0: self.hold -= 1
        tgt = 1.0 if self.hold > 0 else 0.0
        g_new = self.gate + (tgt - self.gate) * (0.6 if tgt > self.gate else 0.1)
        v = _fir1(self.mic, x) if self.mic is not None else x
        if lernen:
            for f in self.eq: v = _fir1(f, v)
        sa = np.sqrt(np.mean(run(self.det, v).reshape(10, -1) ** 2, axis=1)); ga = np.empty(10)
        v = v * ramp(self.gate, g_new, n); self.gate = g_new
        leise = STILLE_SCHWELLE * 0.5
        for i in range(10):
            s = sa[i]
            # --- Mikrofonrauschen lernen (Mittelwert der leisen Stellen) und zwischen den Woertern zumachen
            if self.rau == 0.0: self.rau = s
            elif s < self.rau: self.rau += (s - self.rau) * 0.05
            elif s < 3 * self.rau: self.rau += (s - self.rau) * 0.002
            else: self.rau *= 1.00002
            z = min(max((s / (self.rau + 1e-9) - 1.8) / 2.7, 0.0), 1.0)    # zu bei < 5 dB, offen ab 13 dB ueber dem Rauschen
            if z >= self.sp:
                self.sp += (z - self.sp) * 0.5
                if z > 0.6: self.sph = 60
            elif self.sph > 0: self.sph -= 1                           # 60 ms halten, Wortenden bleiben dran
            else: self.sp += (z - self.sp) * 0.03
            # --- Pegelautomatik. In Sprechpausen bleibt die Regelung stehen.
            if s > self.env: self.env += (s - self.env) * self.att; self.nfrz = 0
            elif s > self.env * self.frz: self.env += (s - self.env) * self.rel; self.nfrz = 0
            elif s > max(leise, 5 * self.rau):                         # dauerhaft leiser gesprochen -> doch nachregeln
                self.nfrz += 1
                if self.nfrz > 400: self.env += (s - self.env) * self.rel
            ex = min(s / (self.env * 0.07 + 1e-9), 1.0) ** self.raum   # Raumhall zwischen den Silben absenken
            self.ex += (ex - self.ex) * (0.5 if ex > self.ex else 0.04)
            ga[i] = min((self.ziel / max(self.env, 1e-4)) ** self.exp, self.gmax) * self.ex * self.sp
            self.spk[i] = self.sp
        idx = np.arange(10) * (n // 10) + n // 20
        gl = np.interp(np.arange(n), idx, ga); gl[: n // 20] = np.linspace(self.gain, gl[n // 20], n // 20); self.gain = gl[-1]
        self.aktiv = bool(self.gate > 0.9 and self.sp > 0.8 and np.mean(sa) > 0.3 * self.env)
        self.klar = bool(np.mean(sa) > 6.0 * self.rau)                 # deutlich ueber dem gelernten Rauschen
        self.spricht = self.aktiv and self.klar
        return v * gl

    def lernen(self, v):
        # misst das fertige Signal und stellt die Klangregler (vor der Pegelautomatik) langsam nach
        n = len(v)
        if not self.aktiv or n != 480: self.ns = 0; return
        self.sam[self.ns:self.ns + n] = v; self.ns += n
        if self.ns < 2400: return                                      # 50 ms Sprache am Stueck -> Spektrum mitteln
        self.ns = 0; P = np.abs(np.fft.rfft(self.sam * self.fen))[self.sel] ** 2 / self.h2    # zurueckgerechnet auf "ohne Regler"
        P /= np.sum(P) + 1e-20
        self.k += 1; self.S += (P - self.S) * max(1.0 / self.k, 0.002)   # Gedaechtnis: ca. 25 s Sprache
        if self.k >= 40 and self.k % 20 == 0:                          # ab 2 s Sprache, dann jede Sekunde nachstellen
            g = self.gdb.copy()
            for _ in range(4):
                S2 = self.S * self._h2(g)
                e = np.array([np.sum(S2[m]) for m in self.band]) + 1e-20
                g = g + 0.7 * (self.soll - 10 * np.log10(e / np.sum(e)))
                g = np.clip(g - g[0], -self.bereich, self.bereich)     # unterstes Band ist der Bezug, jedes Band regelt fuer sich
            self.gdb += (g - self.gdb) * 0.35
            for f, (f0, q), gb in zip(self.eq, self.mitte, self.gdb):
                f[0], f[1], _z = _peak(f0, gb, q)
            self.h2 = self._h2(self.gdb)

# ---------- LOTSE: komplette AM-Funkstrecke, so wie man die Flugsicherung im Cockpit hoert ----------
# Arbeitsplatz (Vorstufe) -> Sender der Bodenstation (Begrenzer, 300-2700 Hz)
# -> AM-Traeger mit HF-Rauschen -> Bordfunkgeraet: Huellkurven-Demodulator, Regelung (AGC), Rauschsperre
# Nichts davon ist "eingespielt": Rauschteppich, das Anschwellen und Abreissen des Rauschens beim
# Loslassen und das Zuschnappen der Rauschsperre entstehen aus der Simulation selbst.
T_HP   = filt("high", 220, 2)
F_TX   = _steil(300, 2700)                                         # Sender-NF
F_SPL  = _ell("low", 2900, 6)                                      # Filter nach dem Begrenzer
F_IFI  = filt("low", 3600, 4); F_IFQ = filt("low", 3600, 4)        # Empfaenger-Bandbreite (beide Traegerachsen)
F_RXH  = filt("high", 300, 3); F_RXL = _ell("low", 2950, 6)        # Empfaenger-NF
T_TON  = _shelf(1200, 2.0 * LOTSE_KLANG)                           # dein Regler: dunkler / heller
T_DRV  = 3.0                                                       # Aussteuerung des Senders (Begrenzer)
T_LAUT = 0.7
lotse_rauschen = float(LOTSE_RAUSCHEN)
def setze_lotsenrauschen(db):
    global lotse_rauschen, F_SIG, F_RAU, F_ZU, F_AUF, F_BODEN
    lotse_rauschen = min(max(float(db), -70.0), -20.0)
    F_SIG   = 0.048 * 10 ** ((lotse_rauschen + 32.0) / 20)             # HF-Rauschen (starke Bodenstation: leise, aber da)
    F_RAU   = 1.2533 * 0.387 * F_SIG                                   # was der Empfaenger ohne Traeger sieht
    F_ZU    = max(0.07, 3.0 * F_RAU); F_AUF = 1.6 * F_ZU               # Schwellen der Rauschsperre
    F_BODEN = F_RAU * 1.9 / max(SQUELCH_LAUT, 0.01)                    # begrenzt die Regelung -> Lautstaerke des Rauschstosses
setze_lotsenrauschen(LOTSE_RAUSCHEN)
F_ALPHA = 1.0 / (0.001 * RATE)
# Soll-Klang: unten duenn (Funk), Mitten vorn, aber voller als der Pilot
T_V = Vorstufe(mitte=[(458, 0.9), (990, 0.9), (1750, 1.1), (2500, 1.5)], kant=[300, 700, 1400, 2200, 2900],
               soll=[-3.5, -6.5, -7.5, -11.5], ziel=0.2, att=0.35, rel=0.03, frz=0.25, exp=0.95, gmax=40.0,
               det=filt("band", [250, 3000], 2), mic=_shelf(1500, 6.0), bereich=22.0)
# Pilot: duenner und mittiger als der Lotse (Bordfunkgeraet), Soll nach deiner Funk-Vorlage
P_V = Vorstufe(mitte=[(458, 0.9), (990, 0.9), (1833, 1.1), (2800, 1.5)], kant=[300, 700, 1400, 2400, 3300],
               soll=[-4.5, -5.0, -8.0, -9.5], ziel=0.1, att=0.4, rel=0.012, frz=0.2, exp=1.0, gmax=40.0,
               det=filt("band", [300, 3000], 2), bereich=20.0)
P_TON  = _shelf(1200, 2.0 * PILOT_KLANG)
lotse_klang = float(LOTSE_KLANG); pilot_klang = float(PILOT_KLANG)
def setze_klang(wer, wert):
    global lotse_klang, pilot_klang
    wert = min(max(float(wert), -4.0), 4.0)
    f = T_TON if wer == "atc" else P_TON
    f[0], f[1], _z = _shelf(1200, 2.0 * wert)                          # Filterzustand bleibt, kein Knacken
    if wer == "atc": lotse_klang = wert
    else: pilot_klang = wert
f_ptt = False; f_on = False; f_wait = -1; f_aus = -1; f_vox = 0
f_cz = np.zeros(1); f_agc = F_RAU; f_g = 1.0 / F_BODEN; f_sq = 0.0; f_offen = False; f_cnt = 0
f_klk = np.zeros(0); f_ton = np.zeros(0); f_stumm = 0; f_spr = 0; f_vz = []; f_vza = []; f_akt = False

def tastung(v, V, nach=0.05):
    """Sprechtaste (ersatzweise die Stimme) schaltet den Traeger des Senders - fuer Pilot und Lotse gleich.
    Liefert das Sprachsignal, den Traegerverlauf (0..1) fuer diesen Block und was die Taste gerade getan hat:
    "los" = losgelassen, eine Zahl = Traeger geht mit der Taste an (ab diesem Abtastwert), None = nichts."""
    global f_ptt, f_on, f_wait, f_aus, f_vox, f_cz, f_agc, f_g, f_offen, f_cnt, f_stumm, f_spr, f_akt
    n = len(v); was = None; f_akt = V.aktiv
    # --- Sprechtaste: beim Druecken 0,11 s warten, bis Discord sendet.
    while not events.empty():
        ev = events.get_nowait(); f_ptt = True; f_stumm = 0
        if ev == "auf": f_wait = int(0.11 * RATE); f_aus = -1
        else: f_aus = int(nach * RATE); f_wait = -1; was = "los"
    if f_ptt and not f_on and f_wait < 0 and V.aktiv:              # du sprichst 1,5 s lang ohne Taste -> Taste wird wohl nicht erkannt
        f_stumm += 1
        if f_stumm > 150: f_ptt = False
    if not f_ptt:                                                  # keine Taste gedrueckt: die Stimme tastet den Sender
        f_spr = min(f_spr + 1, 8) if (V.aktiv and V.klar) else max(f_spr - 1, 0)
        f_vz.append(v); v = f_vz.pop(0) if len(f_vz) > 5 else np.zeros(n)   # 50 ms Vorlauf: der Wortanfang geht nicht verloren
        f_vza.append(V.aktiv); f_akt = f_vza.pop(0) if len(f_vza) > 5 else False   # "es wird gesprochen", passend zum verzoegerten Ton
        if f_spr >= 4:                                             # 40 ms Sprache am Stueck - ein Klick oder Rauschen reicht nicht
            f_vox = 125                                            # 1,2 s nachhalten
            if not f_on and f_wait < 0:                            # Empfaenger sofort offen
                f_wait = 0; f_agc = 1.0; f_g = 1.0; f_offen = True; f_cnt = 0
        elif f_vox > 0:
            f_vox -= 1
            if f_vox == 0 and f_on: f_aus = 0                      # Sender aus -> kurzer Rauschstoss, dann Stille
    elif f_vz: f_vz.clear(); f_vza.clear()
    ct = np.full(n, 1.0 if f_on else 0.0)
    if f_wait >= 0:
        if f_wait < n:
            ct[f_wait:] = 1.0; f_on = True
            if f_ptt: was = f_wait
            f_wait = -1
        else: f_wait -= n
    if f_aus >= 0:
        if f_aus < n: ct[f_aus:] = 0.0; f_on = False; f_aus = -1
        else: f_aus -= n
    c, f_cz = lfilter([F_ALPHA], [1.0, F_ALPHA - 1.0], ct, zi=f_cz)
    return v, c, was

def empfaenger(e, zu, auf, boden, an=0.065):
    """Funkempfaenger: Regelung (AGC) und Rauschsperre in 1-ms-Schritten.
    e = Huellkurve des Empfangssignals. Liefert Verstaerkung und Sperre (0..1) je Abtastwert."""
    global f_agc, f_g, f_sq, f_offen, f_cnt
    n = len(e)
    m = np.mean(e.reshape(10, -1), axis=1); ga = np.empty(10); sq = np.empty(10)
    for i in range(10):
        f_agc += (m[i] - f_agc) * (0.065 if f_offen or m[i] < f_agc else an)   # Traegerpegel, ca. 15 ms; "an" = Zugriff, wenn ein Traeger auftaucht
        ga[i] = 1.0 / max(f_agc, boden)
        if f_offen:
            if f_agc < zu:
                f_cnt += 1
                if f_cnt >= 60: f_offen = False; f_cnt = 0         # Traeger weg: Rauschen schwillt an, dann schnappt sie zu
            else: f_cnt = 0
        elif f_agc > auf:
            f_cnt += 1
            if f_cnt >= 8: f_offen = True; f_cnt = 0               # Traeger da: nach 8 ms auf
        else: f_cnt = 0
        sq[i] = 1.0 if f_offen else 0.0
    idx = np.arange(10) * (n // 10) + n // 20
    gl = np.interp(np.arange(n), idx, ga); gl[: n // 20] = np.linspace(f_g, gl[n // 20], n // 20); f_g = gl[-1]
    sl = np.interp(np.arange(n), idx, sq); sl[: n // 20] = np.linspace(f_sq, sl[n // 20], n // 20); f_sq = sl[-1]
    return gl, sl

def process_tower(x):
    global f_klk
    n = len(x)
    v = T_V.vor(run(T_HP, pitch_shift(x)), LERNEN)                 # entrauscht, jede Silbe gleich laut
    v, c, was = tastung(v, T_V)                                    # Sprechtaste schaltet den Traeger
    if was == "los": f_klk = _klack(0.9) * 0.8                     # Klacken der Taste: beim Loslassen sofort,
    elif was is not None: f_klk = np.concatenate([np.zeros(was + int(0.03 * RATE)), _klack() * 0.8])   # beim Druecken kurz nach dem Traeger
    # --- Sender: Bandfilter, Tasten-Klacken faellt mit ins Mikro, Begrenzer, dann Amplitudenmodulation
    a = run(F_TX, v)
    if len(f_klk):
        k = min(n, len(f_klk)); a[:k] += f_klk[:k]; f_klk = f_klk[k:]
    a = run(F_SPL, np.tanh(a * T_DRV * (0.6 + VERZERRUNG)) * 0.95)
    hf = c * np.maximum(1.0 + a, 0.0)                              # Traeger kann nicht unter null (Uebermodulation)
    # --- Funkstrecke: Rauschen auf beiden Achsen des Traegers; der Empfaenger sieht nur die Huellkurve
    e = np.sqrt((hf + run(F_IFI, rng.standard_normal(n)) * F_SIG) ** 2 + (run(F_IFQ, rng.standard_normal(n)) * F_SIG) ** 2)
    gl, sl = empfaenger(e, F_ZU, F_AUF, F_BODEN)
    y = run(F_RXL, run(F_RXH, e * gl)) * sl
    if LERNEN:
        T_V.aktiv = T_V.aktiv and f_offen and f_on
        T_V.lernen(y)
    y = _fir1(T_TON, y) * T_LAUT
    return np.clip(np.tanh(y * 1.05) / np.tanh(1.05) * LAUTSTAERKE, -1, 1).astype(np.float32)

def process_film(x):
    global k_env, k_gate, k_hold, k_gain, t0, burst, fade, fade_target, _keqz
    if rolle == "atc": return process_neu(x)
    n = len(x)
    x = run(K_HP0, pitch_shift(x))
    x = x + run(F_WARM, x) * 0.5 * WAERME
    # --- Gate mit Haltezeit: schneidet keine Wortenden ab
    level = np.sqrt(np.mean(x ** 2))
    if level > STILLE_SCHWELLE: k_hold = 35                      # 350 ms offen halten
    elif k_hold > 0: k_hold -= 1
    tgt = 1.0 if k_hold > 0 else 0.0
    g_new = k_gate + (tgt - k_gate) * (0.6 if tgt > k_gate else 0.08)
    v = x * ramp(k_gate, g_new, n); k_gate = g_new
    # --- Kompressor (1-ms-Schritte, weich): gleichmäßige, druckvolle Stimme
    sub = np.sqrt(np.mean(v.reshape(10, -1) ** 2, axis=1)) + 1e-7
    gains = np.empty(10)
    for i in range(10):
        k_env += (sub[i] - k_env) * (0.5 if sub[i] > k_env else 0.02)
        over = max(k_env / 0.02, 1.0)                            # Schwelle ca. -34 dB
        gains[i] = over ** (-(1 - 1 / (1 + 3 * KOMPRESSION)))
    gs = np.interp(np.arange(n), np.arange(10) * (n // 10) + n // 20, gains)
    gs[: n // 20] = np.linspace(k_gain, gs[n // 20], n // 20); k_gain = gs[-1]
    v = v * gs * 14.0
    # --- Funkband, Präsenz, leichte Sättigung
    v = run(K_LP, run(K_HP, v))
    v, K_PRES[2] = lfilter(K_PRES[0], K_PRES[1], v, zi=K_PRES[2])
    d = 1.0 + VERZERRUNG * 1.5
    v = np.tanh(v * d + 0.05 * VERZERRUNG) / np.tanh(d)
    v = run(K_LP2, run(K_HP2, v))
    v, _keqz = lfilter(_keq, [1.0], v, zi=_keqz)
    # --- Hintergrund je Flugphase (leise, im Funkband)
    t = (t0 + np.arange(n)) / RATE; t0 += n
    tg = PHASEN[phase_key][1]
    for k in cur: cur[k] += (tg[k] - cur[k]) * 0.004
    bg = cockpit_mix(t, n) * COCKPIT * 0.5
    hiss = rng.standard_normal(n) * 0.012 * FUNKRAUSCHEN * (1.6 - cur["signal"]) * (1 - 0.75 * mix_atc)
    y = v * 0.8 + run(K_NLP, run(K_NHP, bg + hiss))
    # --- leichtes Signal-Fading
    if rng.random() < 0.02: fade_target = 1.0 - rng.random() * 0.15 * SIGNAL_SCHWANKUNG * (1 - mix_atc)
    f_new = fade + (fade_target - fade) * 0.05
    y = y * ramp(fade, f_new, n); fade = f_new
    # --- Knack / Pieptöne / Squelch
    while not events.empty():
        burst = make_burst(events.get_nowait())
    if len(burst):
        k = min(n, len(burst)); y[:k] += burst[:k]; burst = burst[k:]
    y = np.tanh(y * 1.2) / np.tanh(1.2)
    return np.clip(y * LAUTSTAERKE, -1, 1).astype(np.float32)

process_funk = process
if KLANG == "film": process = process_film
if KLANG == "neu": process = process_neu

# ---------- Sprechtaste + Tasten im Spiel: direkt beim System abgefragt (kein Hook, der ausfallen kann) ----------
import ctypes, threading, time, os
_u32 = ctypes.windll.user32
def _unten(vk): return bool(_u32.GetAsyncKeyState(vk) & 0x8000)
VK_NAMEN = {"maus4": 0x05, "maus5": 0x06, "mausmitte": 0x04, "caps_lock": 0x14, "scroll_lock": 0x91, "pause": 0x13,
            "leertaste": 0x20, "tab": 0x09, "strg_l": 0xA2, "strg_r": 0xA3, "alt_l": 0xA4, "alt_r": 0xA5,
            "shift_l": 0xA0, "shift_r": 0xA1, "einfg": 0x2D, "entf": 0x2E, "pos1": 0x24, "ende": 0x23,
            "bild_auf": 0x21, "bild_ab": 0x22, "strg": 0x11, "ctrl": 0x11, "alt": 0x12, "shift": 0x10, "space": 0x20}
for _i in range(1, 25): VK_NAMEN["f%d" % _i] = 0x6F + _i
def vk_von(name):
    name = str(name).lower().strip()
    if not name: return 0
    if name in VK_NAMEN: return VK_NAMEN[name]
    if name.startswith("vk") and name[2:].isdigit(): return int(name[2:])
    if len(name) == 1:
        r = _u32.VkKeyScanW(ord(name))
        return r & 0xFF if r != -1 else 0
    return 0
def name_von(vk):
    for n, v in VK_NAMEN.items():
        if v == vk: return n
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A: return chr(vk).lower()
    return "vk%d" % vk

class Sprechtaste:
    # Kennt die Sprechtaste (dein Discord-PTT) und findet sie notfalls selbst heraus:
    # Es ist die Taste, die du gedrueckt haeltst, waehrend du sprichst. Gezaehlt werden nur
    # Haltezeiten - was du tippst, wird nirgends gespeichert.
    ALLE = [v for v in range(3, 255) if v not in (0x10, 0x11, 0x12)]       # ohne linke/rechte Maustaste
    def __init__(self, vk=0, fest=False):
        self.vk = vk; self.fest = fest; self.unten = False; self.gesehen = False
        self.halter = {}; self.treffer = {}; self.stumm = {}; self.ohne = 0.0
        self.lern_bis = 0.0; self.lern_ign = set(); self.lern_seit = {}
        self.t = None; self.ts = None; self.n = 0

    def lerne(self, jetzt, unten):                                        # Taste "p" im Fenster
        self.lern_ign = {v for v in self.ALLE if unten(v)}; self.lern_seit = {}; self.lern_bis = jetzt + 12.0

    def _nimm(self, vk, fest, out, wie):
        if self.unten: out.append(("zu",)); self.unten = False
        self.vk = vk; self.fest = fest; self.gesehen = False; self.ohne = 0.0
        self.treffer.clear(); self.stumm.clear(); self.halter.clear()
        out.append(("neu", vk, wie))

    def tick(self, jetzt, unten, spricht):
        out = []; dt = 0.0 if self.t is None else min(jetzt - self.t, 0.1); self.t = jetzt; self.n += 1
        if self.lern_bis:                                                 # Anlernen: die Taste, die 0,4 s gehalten wird
            if jetzt >= self.lern_bis: self.lern_bis = 0.0; out.append(("lernaus",)); return out
            for v in self.ALLE:
                if unten(v):
                    if v not in self.lern_ign and jetzt - self.lern_seit.setdefault(v, jetzt) >= 0.4:
                        self.lern_bis = 0.0; self._nimm(v, True, out, "gelernt"); break
                else:
                    self.lern_ign.discard(v); self.lern_seit.pop(v, None)
            return out
        if self.vk:
            u = unten(self.vk)
            if u != self.unten:
                self.unten = u; out.append(("auf",) if u else ("zu",))
                if u: self.gesehen = True
            if spricht: self.ohne = 0.0 if u else self.ohne + dt
        # Solange die Taste zum Sprechen passt, wird nichts weiter beobachtet.
        if self.fest or (self.vk and self.gesehen and self.ohne < 3.0):
            self.halter.clear(); self.ts = None; return out
        if self.n % 3: return out                                         # Suche ca. 30-mal pro Sekunde
        dts = 0.0 if self.ts is None else min(jetzt - self.ts, 0.2); self.ts = jetzt
        for v in self.ALLE:
            if v == self.vk: continue
            if unten(v):
                h = self.halter.get(v)
                if h is None: h = self.halter[v] = [jetzt, 0.0]
                if spricht: h[1] += dts
            elif v in self.halter:
                seit, sz = self.halter.pop(v)
                if jetzt - seit < 0.5: continue
                if sz >= 0.3: self.treffer[v] = self.treffer.get(v, 0) + 1
                elif sz < 0.1: self.stumm[v] = self.stumm.get(v, 0) + 1
                noetig = 3 if self.gesehen else 2                         # eine funktionierende Taste wird nicht leichtfertig ersetzt
                if self.treffer.get(v, 0) - 2 * self.stumm.get(v, 0) >= noetig:
                    self._nimm(v, False, out, "erkannt"); break
        return out

os.makedirs(DATEN, exist_ok=True) if getattr(sys, "frozen", False) else None
PTT_DATEI = os.path.join(DATEN, "pilot_funk_ptt.txt")
MERK_DATEI = os.path.join(os.path.dirname(PTT_DATEI), "pilot_funk_merker.txt")
def speichere_merker():
    try:
        import json
        open(MERK_DATEI, "w").write(json.dumps({"lotse_rauschen": lotse_rauschen, "lotse_klang": lotse_klang, "pilot_klang": pilot_klang}))
    except Exception: pass
def lade_merker():
    try:
        import json
        m = json.loads(open(MERK_DATEI).read())
        setze_lotsenrauschen(m.get("lotse_rauschen", lotse_rauschen))
        setze_klang("atc", m.get("lotse_klang", lotse_klang)); setze_klang("pilot", m.get("pilot_klang", pilot_klang))
        print(f"Gemerkt: Rauschen Lotse {lotse_rauschen:.0f} dB, Klang Lotse {lotse_klang:+.1f}, Klang Pilot {pilot_klang:+.1f}")
    except Exception: pass
waechter = Sprechtaste(); spricht = [False]; meldungen = queue.Queue(); befehle = queue.Queue(); ptt_zahl = [0]

def start_ptt():
    global waechter
    vk, fest, woher = vk_von(PTT_TASTE), False, "eingestellt"
    try:
        teile = open(PTT_DATEI).read().split()
        vk, fest, woher = int(teile[0]), teile[1] == "fest", "gemerkt"
    except Exception: pass
    waechter = Sprechtaste(vk, fest)
    if vk: print(f"Sprechtaste: {name_von(vk)} ({woher}). Benutzt du eine andere, merkt das Programm es nach zwei Funkspruechen selbst.")
    else:  print("Sprechtaste: noch unbekannt. Das Programm erkennt sie nach zwei Funkspruechen selbst (oder Taste p im Fenster).")

def tasten_schleife():
    zi = [False] * 10
    while True:
        time.sleep(0.008); jetzt = time.time()
        try:
            for ev in waechter.tick(jetzt, _unten, spricht[0]):
                if ev[0] in ("auf", "zu"):
                    events.put(ev[0])
                    if ev[0] == "auf": ptt_zahl[0] += 1; meldungen.put(("ptt",))
                else: meldungen.put(ev)
            if _unten(0x11) and _unten(0xA4) and not _unten(0xA5):        # Strg + linkes Alt + Ziffer (AltGr zaehlt nicht)
                for i in range(10):
                    u = _unten(0x30 + i) or _unten(0x60 + i)
                    if u and not zi[i]: befehle.put(str(i))
                    zi[i] = u
            else: zi = [False] * 10
        except Exception as e:
            meldungen.put(("fehler", repr(e))); time.sleep(1.0)

def on_in(indata, frames, t, status):
    try: q.put_nowait(process(indata[:, 0].astype(np.float64)))
    except queue.Full: pass
    spricht[0] = (T_V if rolle == "atc" else P_V).spricht

_buffering = [True]; _last = [np.zeros(BLOCK, np.float32)]
def on_out(outdata, frames, t, status):
    if _buffering[0] and q.qsize() >= 3: _buffering[0] = False     # kleiner Puffer gegen Aussetzer
    while q.qsize() > 6:                                            # Verzögerung begrenzen
        try: q.get_nowait()
        except queue.Empty: break
    data = None
    if not _buffering[0]:
        try: data = q.get_nowait()
        except queue.Empty: _buffering[0] = True
    if data is None:                                                # Aussetzer: weich ausblenden statt Knack
        data = _last[0][::-1] * np.linspace(1, 0, len(_last[0]), dtype=np.float32)
        _last[0] = np.zeros(BLOCK, np.float32)
    else:
        _last[0] = data
    outdata[:] = np.repeat(data[:frames, None], outdata.shape[1], axis=1)

def start_phase_keys():
    threading.Thread(target=tasten_schleife, daemon=True).start()

def bearbeite_meldungen():
    while not befehle.empty(): ziffer(befehle.get_nowait())               # Strg + linkes Alt + Ziffer aus dem Spiel
    while not meldungen.empty():
        m = meldungen.get_nowait()
        if m[0] == "ptt":
            if ptt_zahl[0] <= 3: print(f"[PTT] gedrückt ({'Lotse' if rolle == 'atc' else 'Pilot'})" + ("  - ab jetzt nur noch als Zaehler im Fenstertitel" if ptt_zahl[0] == 3 else ""))
            setze_titel()
        elif m[0] == "neu":
            try: open(PTT_DATEI, "w").write(f"{m[1]} {'fest' if waechter.fest else 'auto'}")
            except Exception: pass
            print(f">> Sprechtaste {m[2]}: {name_von(m[1])}. Ab jetzt kommen Klacken und Rauschstoss genau mit deiner Taste.")
            setze_titel()
        elif m[0] == "lernaus": print("   Keine Taste erkannt. Nochmal: p druecken, dann die Sprechtaste 1 Sekunde halten.")
        elif m[0] == "fehler": print("   Tastenabfrage:", m[1])

start_ptt()
start_phase_keys()
lade_merker()
mic = open_stream(MIKROFON, "in", on_in)
out = open_stream(AUSGABE, "out", on_out)
with mic, out:
    print("\n>> Pilot Funk läuft. In Discord als Mikrofon 'CABLE Output' wählen.")
    print("   Fenster minimieren – nicht schließen. Beenden mit Strg+C.")
    try:
        import msvcrt
        print("\n   Tasten hier im Fenster - oder im Spiel mit Strg + linkem Alt + Ziffer:")
        print("     9 = LOTSE (ATC)      0 = PILOT")
        print("   Nur als Pilot:")
        for k, (name, _) in PHASEN.items(): print(f"     {k} = {name}")
        print("     7 = Airliner         8 = Cessna")
        print("   Als Lotse haben die Tasten 1-8 keine Wirkung.")
        print("     + / - = Rauschen des Lotsen lauter / leiser      p = Sprechtaste neu anlernen")
        print("     h / d = Klang heller / dunkler (fuer die Rolle, die gerade aktiv ist)\n")
        zeige_status()
        while True:
            sd.sleep(100)
            bearbeite_meldungen()
            while msvcrt.kbhit():
                z = msvcrt.getwch()
                if z in ("p", "P"):
                    waechter.lerne(time.time(), _unten)
                    print("   Halte jetzt deine Discord-Sprechtaste gedrueckt (etwa 1 Sekunde) ...")
                else: ziffer(z)
    except KeyboardInterrupt:
        pass
