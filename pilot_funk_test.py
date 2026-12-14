"""Pilot Funk TEST: nimmt 8 Sekunden von deinem Mikrofon auf, legt den Funk-Effekt drauf
und spielt dir das Ergebnis über deine normalen Lautsprecher/Kopfhörer vor (ohne Discord).
Speichert test_roh.wav (Original) und test_funk.wav (mit Effekt) in diesem Ordner.
"""
import time, numpy as np, soundfile as sf
src = open("pilot_funk.py", encoding="utf-8").read()
ns = {}; exec(src[:src.index("start_ptt()\nstart_phase_keys()")], ns)
sd, RATE = ns["sd"], ns["RATE"]
teile = []
mic = ns["open_stream"](ns["MIKROFON"], "in", lambda d, f, t, s: teile.append(d[:, 0].copy()))
for i in (3, 2, 1): print(f"Aufnahme startet in {i}..."); time.sleep(1)
print("\n>>> JETZT SPRECHEN (8 Sekunden), z.B. einen Funkspruch <<<")
with mic: sd.sleep(8000)
roh = np.concatenate(teile).astype(np.float64); n = len(roh) // 480 * 480
ns["events"].put("auf")
funk = [ns["process"](roh[i:i + 480]) for i in range(0, n, 480)]
ns["events"].put("zu"); funk += [ns["process"](np.zeros(480)) for _ in range(60)]
funk = np.concatenate(funk)
sf.write("test_roh.wav", roh, RATE); sf.write("test_funk.wav", funk, RATE)
print(f"Mikrofon-Pegel: laut {np.abs(roh).max():.3f}, mittel {np.sqrt((roh**2).mean()):.4f}")
print("Spiele das Ergebnis ab...")
sd.play(funk, RATE); sd.wait()
print("Fertig. Dateien: test_roh.wav und test_funk.wav")
