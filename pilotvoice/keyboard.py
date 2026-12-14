"""Push-to-talk key and game hotkeys.

Keys are polled with GetAsyncKeyState (no keyboard hook that could be removed by Windows or flagged
by anti-cheat). Only *which* key is held and for how long is evaluated - typed text is never stored.
"""
import ctypes
import logging
import threading
import time

log = logging.getLogger(__name__)
_user32 = ctypes.windll.user32
VK_CTRL, VK_LALT, VK_RALT = 0x11, 0xA4, 0xA5


def is_down(vk):
    return bool(_user32.GetAsyncKeyState(vk) & 0x8000)


class PushToTalkDetector:
    """Knows the push-to-talk key and finds it by itself if needed: it is the key that is held down
    while you speak. Only hold times are counted."""
    CANDIDATES = [v for v in range(3, 255) if v not in (0x10, 0x11, 0x12)]   # without left/right mouse button

    def __init__(self, vk=0, fixed=False):
        self.vk = vk; self.fixed = fixed; self.down = False; self.seen = False
        self._held = {}; self._hits = {}; self._misses = {}; self._unkeyed_speech = 0.0
        self._teach_until = 0.0; self._teach_ignore = set(); self._teach_since = {}
        self._t = None; self._ts = None; self._n = 0

    @property
    def teaching(self):
        return bool(self._teach_until)

    def teach(self, now, down):
        """start teaching: the next key held for 0.4 s becomes the push-to-talk key"""
        self._teach_ignore = {v for v in self.CANDIDATES if down(v)}; self._teach_since = {}; self._teach_until = now + 12.0

    def _take(self, vk, fixed, out, how):
        if self.down: out.append(("up",)); self.down = False
        self.vk = vk; self.fixed = fixed; self.seen = False; self._unkeyed_speech = 0.0
        self._hits.clear(); self._misses.clear(); self._held.clear()
        out.append(("new_key", vk, how))

    def tick(self, now, down, speaking):
        """call ~120 times per second. Returns events: ("down",), ("up",), ("new_key", vk, how), ("teach_failed",)"""
        out = []; dt = 0.0 if self._t is None else min(now - self._t, 0.1); self._t = now; self._n += 1
        if self._teach_until:
            if now >= self._teach_until: self._teach_until = 0.0; out.append(("teach_failed",)); return out
            for v in self.CANDIDATES:
                if down(v):
                    if v not in self._teach_ignore and now - self._teach_since.setdefault(v, now) >= 0.4:
                        self._teach_until = 0.0; self._take(v, True, out, "taught"); break
                else:
                    self._teach_ignore.discard(v); self._teach_since.pop(v, None)
            return out
        if self.vk:
            d = down(self.vk)
            if d != self.down:
                self.down = d; out.append(("down",) if d else ("up",))
                if d: self.seen = True
            if speaking: self._unkeyed_speech = 0.0 if d else self._unkeyed_speech + dt
        # As long as the key matches the speech, nothing else is watched.
        if self.fixed or (self.vk and self.seen and self._unkeyed_speech < 3.0):
            self._held.clear(); self._ts = None; return out
        if self._n % 3: return out                                         # search ~40 times per second
        dts = 0.0 if self._ts is None else min(now - self._ts, 0.2); self._ts = now
        for v in self.CANDIDATES:
            if v == self.vk: continue
            if down(v):
                h = self._held.get(v)
                if h is None: h = self._held[v] = [now, 0.0]
                if speaking: h[1] += dts
            elif v in self._held:
                since, spoken = self._held.pop(v)
                if now - since < 0.5: continue
                if spoken >= 0.3: self._hits[v] = self._hits.get(v, 0) + 1
                elif spoken < 0.1: self._misses[v] = self._misses.get(v, 0) + 1
                needed = 3 if self.seen else 2                             # a working key is not replaced lightly
                if self._hits.get(v, 0) - 2 * self._misses.get(v, 0) >= needed:
                    self._take(v, False, out, "auto"); break
        return out


class KeyWatcher(threading.Thread):
    """Polls the push-to-talk key and the game hotkeys (Ctrl + left Alt + digit) in the background.

    on_ptt(down: bool), on_event(event tuple), on_hotkey(digit: str) are called from this thread.
    speaking() tells whether clear speech is heard right now."""

    def __init__(self, detector, speaking, on_ptt, on_event, on_hotkey):
        super().__init__(name="KeyWatcher", daemon=True)
        self.detector = detector; self.speaking = speaking
        self.on_ptt = on_ptt; self.on_event = on_event; self.on_hotkey = on_hotkey
        self.hotkeys_enabled = True
        self._lock = threading.Lock(); self._stop = threading.Event()

    def teach(self):
        with self._lock:
            self.detector.teach(time.time(), is_down)

    def stop(self):
        self._stop.set()

    def run(self):
        digits = [False] * 10
        while not self._stop.wait(0.008):
            try:
                with self._lock:
                    events = self.detector.tick(time.time(), is_down, self.speaking())
                for ev in events:
                    if ev[0] in ("down", "up"): self.on_ptt(ev[0] == "down")
                    else: self.on_event(ev)
                if self.hotkeys_enabled and is_down(VK_CTRL) and is_down(VK_LALT) and not is_down(VK_RALT):   # AltGr does not count
                    for i in range(10):
                        d = is_down(0x30 + i) or is_down(0x60 + i)
                        if d and not digits[i]: self.on_hotkey(str(i))
                        digits[i] = d
                else:
                    digits = [False] * 10
            except Exception:
                log.exception("key polling failed"); time.sleep(1.0)
