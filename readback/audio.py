"""Audio devices and the real-time pipeline: microphone -> RadioEngine -> output device (VB-Cable)."""
import logging
import queue
import threading
import time

import numpy as np
import sounddevice as sd

from .engine import BLOCK_SIZE, SAMPLE_RATE, RadioEngine

log = logging.getLogger(__name__)
HOST_APIS = ("WASAPI", "MME", "DirectSound")


class AudioError(Exception):
    pass


def is_virtual_cable(name):
    n = name.lower()
    return "cable" in n or "vb-audio" in n


def _api_name(device):
    return sd.query_hostapis(device["hostapi"])["name"]


def list_devices(kind):
    """names of the WASAPI devices of one kind ("in" or "out"); virtual cables are left out of the inputs"""
    key = "max_input_channels" if kind == "in" else "max_output_channels"
    names = []
    for d in sd.query_devices():
        if d[key] > 0 and "WASAPI" in _api_name(d) and d["name"] not in names:
            if kind == "in" and is_virtual_cable(d["name"]): continue
            names.append(d["name"])
    return names


def default_device_name(kind):
    for h in sd.query_hostapis():
        idx = h["default_input_device" if kind == "in" else "default_output_device"]
        if "WASAPI" in h["name"] and idx >= 0: return sd.query_devices(idx)["name"]
    return ""


def open_stream(name, kind, callback):
    """Open a stream on the first device whose name contains `name`, trying WASAPI, MME and DirectSound.
    Returns (stream, device name, warning or None)."""
    key = "max_input_channels" if kind == "in" else "max_output_channels"
    Stream = sd.InputStream if kind == "in" else sd.OutputStream
    warning = None
    if not name: name = default_device_name(kind)
    if kind == "in" and is_virtual_cable(name):              # the cable as microphone would create a feedback loop
        real = list_devices("in")
        if not real: raise AudioError(("err_no_mic", {}))
        name = real[0]; warning = ("err_cable_mic", {"name": name})
    if not name: raise AudioError(("err_no_mic", {}) if kind == "in" else ("err_no_cable", {}))
    errors = []
    for api in HOST_APIS:
        for i, d in enumerate(sd.query_devices()):
            if name.lower() not in d["name"].lower() or d[key] == 0 or api not in _api_name(d): continue
            extra = sd.WasapiSettings(auto_convert=True) if api == "WASAPI" else None
            channels = 1 if kind == "in" else min(2, d[key])
            try:
                s = Stream(device=i, channels=channels, samplerate=SAMPLE_RATE, blocksize=BLOCK_SIZE,
                           callback=callback, extra_settings=extra)
                log.info("%s: %s (%s)", "input" if kind == "in" else "output", d["name"], api)
                return s, d["name"], warning
            except Exception as e:
                errors.append("%s: %s" % (api, e))
    if not errors:
        raise AudioError(("err_no_cable", {}) if kind == "out" and is_virtual_cable(name) else ("err_device", {"name": name, "detail": "-"}))
    raise AudioError(("err_device", {"name": name, "detail": errors[-1]}))


class AudioPipeline:
    """Runs the engine between the microphone and the output device.

    Changes to the engine are queued with call() and applied in the audio thread between two blocks."""

    def __init__(self, engine: RadioEngine):
        self.engine = engine
        self.input_level = 0.0
        self.input_name = ""; self.output_name = ""
        self._out_q = queue.Queue(maxsize=20)
        self._calls = queue.Queue()
        self._streams = []
        self._buffering = True; self._last = np.zeros(BLOCK_SIZE, np.float32)

    @property
    def running(self):
        return bool(self._streams)

    def call(self, fn, *args):
        """run fn(*args) in the audio thread before the next block (or now, if stopped)"""
        if self.running: self._calls.put((fn, args))
        else: fn(*args)

    def start(self, microphone, output):
        """returns a warning tuple or None; raises AudioError"""
        self.stop()
        mic, self.input_name, warning = open_stream(microphone, "in", self._on_input)
        try:
            out, self.output_name, _ = open_stream(output, "out", self._on_output)
        except Exception:
            mic.close(); raise
        self._buffering = True
        out.start(); mic.start()
        self._streams = [mic, out]
        return warning

    def stop(self):
        for s in self._streams:
            try: s.stop(); s.close()
            except Exception: log.exception("closing stream failed")
        self._streams = []
        self.input_level = 0.0

    def _on_input(self, indata, frames, t, status):
        while not self._calls.empty():
            fn, args = self._calls.get_nowait()
            try: fn(*args)
            except Exception: log.exception("engine update failed")
        x = indata[:, 0].astype(np.float64)
        self.input_level = float(np.sqrt(np.mean(x ** 2)))
        try: self._out_q.put_nowait(self.engine.process(x))
        except queue.Full: pass
        except Exception: log.exception("processing failed")

    def _on_output(self, outdata, frames, t, status):
        q = self._out_q
        if self._buffering and q.qsize() >= 3: self._buffering = False      # small buffer against dropouts
        while q.qsize() > 6:                                                 # limit the delay
            try: q.get_nowait()
            except queue.Empty: break
        data = None
        if not self._buffering:
            try: data = q.get_nowait()
            except queue.Empty: self._buffering = True
        if data is None:                                                     # dropout: fade out softly instead of a click
            data = self._last[::-1] * np.linspace(1, 0, len(self._last), dtype=np.float32)
            self._last = np.zeros(BLOCK_SIZE, np.float32)
        else:
            self._last = data
        outdata[:] = np.repeat(data[:frames, None], outdata.shape[1], axis=1)


def voice_test(settings, microphone, seconds, on_progress, on_done):
    """Record `seconds` from the microphone, apply the radio effect and play it on the Windows default output.
    Runs in its own thread; on_progress(state, seconds_left) and on_done(error or None) are called from it."""
    def work():
        try:
            engine = RadioEngine(settings.role, settings.aircraft, settings.phase)
            settings.apply_to(engine)
            parts = []
            stream, _, _ = open_stream(microphone, "in", lambda d, f, t, s: parts.append(d[:, 0].copy()))
            with stream:
                for left in range(seconds, 0, -1):
                    on_progress("recording", left); time.sleep(1.0)
            raw = np.concatenate(parts).astype(np.float64) if parts else np.zeros(BLOCK_SIZE)
            n = len(raw) // BLOCK_SIZE * BLOCK_SIZE
            engine.key_down()
            out = [engine.process(raw[i:i + BLOCK_SIZE]) for i in range(0, n, BLOCK_SIZE)]
            engine.key_up()
            out += [engine.process(np.zeros(BLOCK_SIZE)) for _ in range(60)]
            on_progress("playing", 0)
            sd.play(np.concatenate(out), SAMPLE_RATE); sd.wait()
            on_done(None)
        except AudioError as e:
            on_done(e.args[0])
        except Exception as e:
            log.exception("voice test failed"); on_done(("l_error", {"detail": str(e)}))
    threading.Thread(target=work, name="VoiceTest", daemon=True).start()
