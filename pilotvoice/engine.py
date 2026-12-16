"""Real-time radio voice engine.

Simulates the complete VHF AM aviation radio link a voice travels through:

    microphone -> adaptive front end -> transmitter (clipper, channel filter)
    -> keyed AM carrier + RF noise -> receiver (envelope detector, AGC, squelch) -> speaker

Nothing is a pasted sample: the noise floor, the optional noise burst when the key is released and the
squelch closing come out of the simulation itself, and the clack of the controller's Peiker hand
microphone is synthesised from the resonances measured in real recordings.

The sound (band width, noise colour, clack timing and level) is matched to recordings of real
transmissions. Controller: voice 230 Hz - 5.3 kHz with a soft roll-off above 2.5 kHz, noise about
30 dB below the voice. Pilot (live ATC): only about 320 Hz - 3.4 kHz with a boxy low-mid, noise
about 20 dB below the voice and still there while speaking. Both: a hard cut at the end instead
of a noise burst.

Two voices are modelled:
  * pilot - heard from the aircraft radio, with engine/cabin noise that follows the flight phase
  * atc   - the controller as heard over the radio in the cockpit

The engine works on blocks of BLOCK_SIZE mono samples at SAMPLE_RATE (float64 in, float32 out).
It is not thread-safe except for key_down()/key_up(), which may be called from any thread.
"""
import queue

import numpy as np
from scipy.signal import butter, ellip, freqz, lfilter, sosfilt, sosfilt_zi

SAMPLE_RATE = 48000
BLOCK_SIZE = 480                      # 10 ms

ROLES = ("pilot", "atc")
AIRCRAFT = ("airliner", "cessna")
FLIGHT_PHASES = (1, 2, 3, 4, 5, 6)    # gate, taxi, climb, cruise, descent, approach

NOISE_BW = 7000                       # bandwidth of the RF noise on each carrier axis
NOISE_K = 1.2533 * (NOISE_BW / (SAMPLE_RATE / 2)) ** 0.5   # mean envelope of that noise per unit of noise level

# Pilot, fitted to live ATC recordings: the aircraft transmitter only passes about 320 Hz - 3.4 kHz with a
# boxy low-mid, and the receiver noise sits about 20 dB under the voice - also while speaking.
PILOT_BW = 3400                       # audio bandwidth of the aircraft transmitter
PILOT_HP = 320
PILOT_BOX, PILOT_BOX_DB = 480, 4.5    # low-mid "box" of the cockpit microphone
PILOT_NOISE = 0.18                    # receiver noise at radio_noise = 1 (signal strength comes from the flight phase)
PILOT_DUCK = 0.3                      # how much quieter the noise gets under the voice (AGC)

# Peiker hand microphone (controller): resonances of the housing, measured from recordings.
# (frequency Hz, amplitude, ms until 20 dB quieter). The main resonance rings on quietly after the hit.
PEIKER_RELEASE = ((1505, 1.0, 5.5), (1680, 0.35, 4.3), (1860, 0.32, 8.0), (2080, 0.35, 8.0), (2375, 0.6, 9.0), (2375, 0.12, 45.0))
PEIKER_PRESS = ((2255, 1.0, 11.0), (2255, 0.06, 120.0), (1760, 0.7, 8.6), (1590, 0.25, 10.0), (2050, 0.18, 5.0))

# Airliner background per flight phase: eng = engine drone, air = airflow, whine = turbine whine,
# rumble = rolling/turbulence, signal = radio signal strength (far from the station = weaker, more noise)
AIRLINER_PHASES = {
    1: dict(eng=0.08, air=0.01, whine=0.25, rumble=0.0, signal=1.00),
    2: dict(eng=0.20, air=0.02, whine=0.45, rumble=0.35, signal=1.00),
    3: dict(eng=0.55, air=0.10, whine=0.20, rumble=0.10, signal=0.80),
    4: dict(eng=0.18, air=0.16, whine=0.05, rumble=0.0, signal=0.55),
    5: dict(eng=0.08, air=0.13, whine=0.0, rumble=0.05, signal=0.70),
    6: dict(eng=0.30, air=0.15, whine=0.10, rumble=0.30, signal=0.95),
}
# Cessna: piston engine + two-blade propeller. rpm = engine speed, eng = engine level
CESSNA_PHASES = {
    1: dict(rpm=1000, eng=0.35, air=0.00, rumble=0.05),
    2: dict(rpm=1200, eng=0.45, air=0.02, rumble=0.35),
    3: dict(rpm=2550, eng=1.00, air=0.10, rumble=0.10),
    4: dict(rpm=2350, eng=0.80, air=0.14, rumble=0.03),
    5: dict(rpm=1900, eng=0.50, air=0.14, rumble=0.05),
    6: dict(rpm=1700, eng=0.55, air=0.10, rumble=0.25),
}


# ---------------------------------------------------------------------------------------- filters
def _butter(kind, freq, order=4):
    sos = butter(order, freq, btype=kind, fs=SAMPLE_RATE, output="sos")
    return [sos, sosfilt_zi(sos) * 0]


def _elliptic(kind, freq, order=8, stop=60):
    sos = ellip(order, 0.3, stop, freq, btype=kind, fs=SAMPLE_RATE, output="sos")
    return [sos, sosfilt_zi(sos) * 0]


def _peaking(f0, gain_db, q):
    """RBJ peaking EQ as [b, a, state]"""
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SAMPLE_RATE; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return [b / a[0], a / a[0], np.zeros(2)]


def _high_shelf(f0, gain_db, s=0.7):
    """RBJ high shelf as [b, a, state]"""
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SAMPLE_RATE; c = np.cos(w)
    q = np.sin(w) * np.sqrt((A + 1 / A) * (1 / s - 1) + 2) * np.sqrt(A)
    b = A * np.array([(A + 1) + (A - 1) * c + q, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - q])
    a = np.array([(A + 1) - (A - 1) * c + q, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - q])
    return [b / a[0], a / a[0], np.zeros(2)]


class _Chain:
    """filters in series ([sos, state] or [b, a, state]), scaled to 0 dB at `norm` Hz"""

    def __init__(self, *parts, norm=1000.0):
        self.parts = parts; h = 1.0
        for p in parts:
            for b, a in ([(sec[:3], sec[3:]) for sec in p[0]] if len(p) == 2 else [(p[0], p[1])]):
                h *= abs(freqz(b, a, worN=[norm], fs=SAMPLE_RATE)[1][0])
        self.scale = 1.0 / h

    def __call__(self, x):
        for p in self.parts: x = _sos(p, x) if len(p) == 2 else _iir(p, x)
        return x * self.scale


def _receiver_filter():
    """audio stages of the receiver: gives the noise its colour (fitted to recordings)"""
    return _Chain(_butter("high", 259, 2), _peaking(2956, 12.0, 0.54), _elliptic("low", 7880, 6), _butter("low", 500, 1))


def _sos(f, x):
    y, f[1] = sosfilt(f[0], x, zi=f[1]); return y


def _iir(f, x):
    y, f[2] = lfilter(f[0], f[1], x, zi=f[2]); return y


def _soft_limit(y, knee=0.8):
    """output stage: linear up to the knee, then bends smoothly towards full scale instead of clipping hard"""
    a = np.abs(y); over = a > knee
    if np.any(over): y = np.where(over, np.sign(y) * (knee + (1 - knee) * np.tanh((a - knee) / (1 - knee))), y)
    return y.astype(np.float32)


def _ramp(old, new, n):
    return np.linspace(old, new, n, endpoint=False)


def _block_points(n):
    """sample positions of the ten 1-ms control steps inside a block"""
    return np.arange(10) * (n // 10) + n // 20


# ---------------------------------------------------------------------------------------- building blocks
class PitchShifter:
    """Real-time pitch shifter with two cross-faded read pointers."""
    WINDOW = int(0.045 * SAMPLE_RATE)

    def __init__(self):
        self.buf = np.zeros(SAMPLE_RATE); self.write = 0; self.phase = 0.0

    def process(self, x, semitones):
        ratio = 2 ** (semitones / 12)
        if abs(ratio - 1) < 1e-3: return x
        n = len(x); L = len(self.buf)
        idx = (self.write + np.arange(n)) % L; self.buf[idx] = x
        ph = (self.phase + np.arange(1, n + 1) * (1 - ratio) / self.WINDOW) % 1.0
        self.phase = ph[-1]; out = np.zeros(n)
        for off in (0.0, 0.5):
            p = (ph + off) % 1.0
            delay = p * self.WINDOW + 64
            pos = (self.write + np.arange(n) - delay) % L
            i0 = np.floor(pos).astype(int); fr = pos - i0
            smp = self.buf[i0] * (1 - fr) + self.buf[(i0 + 1) % L] * fr
            out += smp * np.sin(np.pi * p) ** 2
        self.write = (self.write + n) % L
        return out


class AdaptiveFrontEnd:
    """Learning front end (pilot and ATC have one each). While you speak it learns
      - your microphone noise, which is closed off between words, and
      - the tone of your voice/microphone, which is slowly pulled towards a target spectrum,
    and its level control makes every syllable equally loud without pumping up noise in pauses."""

    def __init__(self, bands, edges, target, level, attack, release, freeze, exponent, max_gain,
                 detector, mic_filter=None, room=0.5, eq_range=12.0):
        self.bands = bands; self.level = level; self.attack = attack; self.release = release
        self.freeze = freeze; self.exponent = exponent; self.max_gain = max_gain; self.detector = detector
        self.mic_filter = mic_filter; self.room = room; self.eq_range = eq_range
        target = np.array(target, float); self.target = target - 10 * np.log10(np.sum(10 ** (target / 10)))
        f = np.fft.rfftfreq(2400, 1 / SAMPLE_RATE); self.sel = (f >= edges[0]) & (f < edges[-1]); self.freqs = f[self.sel]
        self.band_masks = [(self.freqs >= a) & (self.freqs < b) for a, b in zip(edges[:-1], edges[1:])]
        self.window = np.hanning(2400)
        self.eq = [_peaking(f0, 0.0, q) for f0, q in bands]; self.eq_db = np.zeros(len(bands)); self.eq_power = np.ones(len(self.freqs))
        self.spectrum = np.zeros(len(self.freqs)); self.frames = 0; self.collect = np.zeros(2400); self.collected = 0
        self.env = 0.05; self.gain = 1.0; self.gate = 0.0; self.hold = 0; self.frozen_steps = 0; self.expand = 1.0
        self.noise = 0.0; self.open = 0.0; self.open_hold = 0
        self.active = False          # voice is being transmitted right now
        self.clear = False           # clearly above the learned noise
        self.speaking = False
        self.open_curve = np.zeros(10)

    def _eq_power(self, gains):
        H2 = np.ones(len(self.freqs))
        for (f0, q), gb in zip(self.bands, gains):
            b, a, _z = _peaking(f0, gb, q); H2 *= np.abs(freqz(b, a, worN=self.freqs, fs=SAMPLE_RATE)[1]) ** 2
        return H2

    def process(self, x, adaptive, silence_threshold):
        """one block of microphone signal -> denoised voice with even level"""
        n = len(x)
        level = np.sqrt(np.mean(x ** 2))
        if level > silence_threshold * 0.6: self.hold = 30               # keep open for 300 ms
        elif self.hold > 0: self.hold -= 1
        tgt = 1.0 if self.hold > 0 else 0.0
        g_new = self.gate + (tgt - self.gate) * (0.6 if tgt > self.gate else 0.1)
        v = _iir(self.mic_filter, x) if self.mic_filter is not None else x
        if adaptive:
            for f in self.eq: v = _iir(f, v)
        sa = np.sqrt(np.mean(_sos(self.detector, v).reshape(10, -1) ** 2, axis=1)); ga = np.empty(10)
        v = v * _ramp(self.gate, g_new, n); self.gate = g_new
        quiet = silence_threshold * 0.5
        for i in range(10):
            s = sa[i]
            # --- learn the microphone noise (average of the quiet parts) and close between words
            if self.noise == 0.0: self.noise = s
            elif s < self.noise: self.noise += (s - self.noise) * 0.05
            elif s < 3 * self.noise: self.noise += (s - self.noise) * 0.002
            else: self.noise *= 1.00002
            z = min(max((s / (self.noise + 1e-9) - 1.8) / 2.7, 0.0), 1.0)   # closed below 5 dB, open from 13 dB above the noise
            if z >= self.open:
                self.open += (z - self.open) * 0.5
                if z > 0.6: self.open_hold = 60
            elif self.open_hold > 0: self.open_hold -= 1                     # hold 60 ms so word endings stay
            else: self.open += (z - self.open) * 0.03
            # --- level control. It stands still in speech pauses.
            if s > self.env: self.env += (s - self.env) * self.attack; self.frozen_steps = 0
            elif s > self.env * self.freeze: self.env += (s - self.env) * self.release; self.frozen_steps = 0
            elif s > max(quiet, 5 * self.noise):                             # speaking more quietly for a while -> follow anyway
                self.frozen_steps += 1
                if self.frozen_steps > 400: self.env += (s - self.env) * self.release
            ex = min(s / (self.env * 0.07 + 1e-9), 1.0) ** self.room         # lower room reverb between syllables
            self.expand += (ex - self.expand) * (0.5 if ex > self.expand else 0.04)
            ga[i] = min((self.level / max(self.env, 1e-4)) ** self.exponent, self.max_gain) * self.expand * self.open
            self.open_curve[i] = self.open
        idx = _block_points(n)
        gl = np.interp(np.arange(n), idx, ga); gl[: n // 20] = np.linspace(self.gain, gl[n // 20], n // 20); self.gain = gl[-1]
        self.active = bool(self.gate > 0.9 and self.open > 0.8 and np.mean(sa) > 0.3 * self.env)
        self.clear = bool(np.mean(sa) > 6.0 * self.noise)
        self.speaking = self.active and self.clear
        return v * gl

    def learn(self, y):
        """measure the finished signal and slowly adjust the tone controls (before the level control)"""
        n = len(y)
        if not self.active or n != 480: self.collected = 0; return
        self.collect[self.collected:self.collected + n] = y; self.collected += n
        if self.collected < 2400: return                                    # average over 50 ms of continuous speech
        self.collected = 0
        P = np.abs(np.fft.rfft(self.collect * self.window))[self.sel] ** 2 / self.eq_power   # as if no EQ was applied
        P /= np.sum(P) + 1e-20
        self.frames += 1; self.spectrum += (P - self.spectrum) * max(1.0 / self.frames, 0.002)   # memory: ~25 s of speech
        if self.frames >= 40 and self.frames % 20 == 0:                     # after 2 s of speech, then every second
            g = self.eq_db.copy()
            for _ in range(4):
                S2 = self.spectrum * self._eq_power(g)
                e = np.array([np.sum(S2[m]) for m in self.band_masks]) + 1e-20
                g = g + 0.7 * (self.target - 10 * np.log10(e / np.sum(e)))
                g = np.clip(g - g[0], -self.eq_range, self.eq_range)        # lowest band is the reference
            self.eq_db += (g - self.eq_db) * 0.35
            for f, (f0, q), gb in zip(self.eq, self.bands, self.eq_db):
                f[0], f[1], _z = _peaking(f0, gb, q)
            self.eq_power = self._eq_power(self.eq_db)


# ---------------------------------------------------------------------------------------- engine
class RadioEngine:
    """All settings are plain attributes and may be changed between blocks."""

    def __init__(self, role="pilot", aircraft="airliner", phase=4, seed=None):
        # --- settings
        self.role = role if role in ROLES else "pilot"
        self.aircraft = aircraft if aircraft in AIRCRAFT else "airliner"
        self.phase = phase if phase in FLIGHT_PHASES else 4
        self.pitch_semitones = 0          # -3 = deeper, 0 = original
        self.adaptive = True              # learn microphone noise and voice tone
        self.beeps = False                # pilot: extra acknowledgement beeps (real aviation radios do not beep)
        self.beep_volume = 0.5
        self.click_volume = 1.0           # pilot key click (faint)
        self.peiker_volume = 1.0          # clack of the controller's Peiker hand microphone (0 = off)
        self.squelch_volume = 0.0         # noise burst when the key is released (0 = hard cut, like the recordings)
        self.distortion = 0.4             # transmitter overmodulation
        self.cockpit_noise = 0.4          # engine/cabin noise in the pilot microphone
        self.radio_noise = 0.4            # receiver noise (pilot)
        self.fading = 1.0                 # slight signal fading
        self.silence_threshold = 0.008
        self.volume = 1.0
        self.pilot_tone = 0.0             # -4 darker ... +4 brighter
        self.atc_tone = 0.0
        self.atc_noise_db = -36.0         # ATC noise floor below the voice peaks

        self.rng = np.random.default_rng(seed)
        self._events = queue.Queue()      # "down"/"up" from the push-to-talk key
        self._pitch = PitchShifter()
        self._t = 0
        self._fade = 1.0; self._fade_target = 1.0

        # --- background noise
        self._cur = dict(AIRLINER_PHASES[self.phase]); self._cur_c = dict(CESSNA_PHASES[self.phase])
        self._mix_cessna = 1.0 if self.aircraft == "cessna" else 0.0; self._engine_phase = 0.0
        self._mix_atc = 1.0 if self.role == "atc" else 0.0
        self._f_engine, self._f_air = _butter("low", 200, 2), _butter("band", [800, 4000], 2)
        self._f_rumble = _butter("band", [300, 700], 2)
        self._f_prop = _butter("band", [250, 2200], 2)
        self._f_room = _butter("band", [150, 900], 2)

        # --- pilot: aircraft radio
        self._p_in = _butter("band", [120, 7000], 2)
        self._p_pre = [np.array([1.0, -0.86]), np.array([1.0]), np.zeros(1)]       # pre-emphasis before the clipper
        self._p_de = [np.array([0.1852]), np.array([1.0, -0.86]), np.zeros(1)]     # undone after the clipper (0 dB at 1 kHz)
        # aircraft transmitters only pass about 300 Hz - 3 kHz (much narrower than the ground station) - fitted to live ATC
        self._p_channel = _Chain(_elliptic("high", 147, 6, 50), _butter("high", PILOT_HP, 2), _peaking(PILOT_BOX, PILOT_BOX_DB, 1.2),
                                 _peaking(1416, 4.0, 2.0), _elliptic("low", PILOT_BW, 6, 50))
        self._p_rx = _receiver_filter()
        self._p_mic = _butter("band", [200, 5000], 2)                              # cockpit noise in the microphone
        self._p_tone = _high_shelf(1200, 2.0 * self.pilot_tone)
        self._duck = 0.0
        self._pilot_fe = AdaptiveFrontEnd(
            bands=[(458, 0.9), (990, 0.9), (1750, 1.1), (2500, 1.5)], edges=[300, 700, 1400, 2200, 2900],
            target=[-1.9, -6.3, -10.2, -15.1], level=0.1, attack=0.4, release=0.012, freeze=0.2, exponent=1.0,
            max_gain=40.0, detector=_butter("band", [300, 3000], 2), eq_range=20.0)

        # --- ATC: ground station transmitter
        self._t_hp = _butter("high", 90, 2)                                        # only rumble before the front end
        self._t_tx = _Chain(_elliptic("high", 215, 6, 50), _butter("high", 600, 2), _high_shelf(1500, -3.8),
                            _peaking(2005, 3.9, 3.9), _high_shelf(3000, -9.0))                               # fitted to recordings
        self._t_limiter = _Chain(_elliptic("low", 5300, 6, 50))
        self._t_rx = _receiver_filter()
        self._t_tone = _high_shelf(1200, 2.0 * self.atc_tone)
        self._atc_fe = AdaptiveFrontEnd(
            bands=[(458, 0.9), (990, 0.9), (1750, 1.1), (2500, 1.5), (3700, 1.2)], edges=[300, 700, 1400, 2200, 2900, 4600],
            target=[-2.1, -8.0, -8.0, -13.4, -16.6], level=0.2, attack=0.35, release=0.03, freeze=0.25, exponent=0.95,
            max_gain=40.0, detector=_butter("band", [250, 3000], 2), mic_filter=_high_shelf(1500, 6.0), eq_range=22.0)

        # --- shared receiver (both carrier axes)
        self._rx_i = _butter("low", NOISE_BW, 4); self._rx_q = _butter("low", NOISE_BW, 4)
        self._carrier_alpha = 1.0 / (0.001 * SAMPLE_RATE)
        self._update_atc_levels()

        # --- keying + receiver state
        self._ptt = False; self._carrier_on = False; self._key_wait = -1; self._key_release = -1; self._vox = 0
        self._carrier_z = np.zeros(1); self._agc = self._atc_floor_noise; self._rx_gain = 1.0 / self._atc_floor
        self._squelch_level = 0.0; self._squelch_open = False; self._squelch_count = 0
        self._click = np.zeros(0); self._beep = np.zeros(0); self._silent_steps = 0; self._voice_count = 0
        self._vox_delay = []; self._vox_active_delay = []; self._fe_active = False

    # ----------------------------------------------------------------- public controls
    def key_down(self):
        """push-to-talk pressed (any thread)"""
        self._events.put("down")

    def key_up(self):
        """push-to-talk released (any thread)"""
        self._events.put("up")

    def set_tone(self, role, value):
        """tone of one role: -4 darker ... +4 brighter. Filter state is kept, so no click."""
        value = min(max(float(value), -4.0), 4.0)
        f = self._t_tone if role == "atc" else self._p_tone
        f[0], f[1], _z = _high_shelf(1200, 2.0 * value)
        if role == "atc": self.atc_tone = value
        else: self.pilot_tone = value

    def set_atc_noise(self, db):
        self.atc_noise_db = min(max(float(db), -70.0), -20.0)
        self._update_atc_levels()

    def set_squelch_volume(self, value):
        self.squelch_volume = float(value)
        self._update_atc_levels()

    @property
    def speaking(self):
        """the front end of the active role hears clear speech (used to find the push-to-talk key)"""
        return (self._atc_fe if self.role == "atc" else self._pilot_fe).speaking

    @property
    def transmitting(self):
        return self._carrier_on

    def process(self, x):
        """one block of microphone samples (float64) -> radio voice (float32)"""
        if self.role == "atc": return self._process_atc(x)
        return self._process_pilot(x)

    # ----------------------------------------------------------------- internals
    def _update_atc_levels(self):
        self._atc_rf_noise = 0.040 * 10 ** ((self.atc_noise_db + 32.0) / 20)           # strong ground station: quiet, but there
        self._atc_floor_noise = NOISE_K * self._atc_rf_noise                             # what the receiver sees without carrier
        self._atc_close = max(0.07, 3.0 * self._atc_floor_noise); self._atc_open = 1.6 * self._atc_close   # squelch thresholds
        self._atc_floor = self._atc_floor_noise * 1.9 / max(self.squelch_volume, 1.0)   # AGC limit -> loudness of the noise burst

    def _beep_tones(self, freqs, duration):
        """short tones in a row, softly faded in and out"""
        parts = []
        for f in freqs:
            m = int(duration * SAMPLE_RATE); t = np.arange(m) / SAMPLE_RATE
            h = np.minimum(1, np.minimum(t, duration - t) / 0.004)
            parts.append(np.sin(2 * np.pi * f * t) * h)
        return np.concatenate(parts) * self.beep_volume

    def _clack(self, modes, peak, length=0.09, decay=1.0):
        """Peiker hand microphone: the contact snaps, then the plastic housing rings on its resonances.
        Every clack varies a little, like a real key. `peak` = highest modulation."""
        rng = self.rng; n = int(length * SAMPLE_RATE); t = np.arange(n) / SAMPLE_RATE; y = np.zeros(n)
        for f, a, t20 in modes:
            tau = t20 / 1000 / np.log(10) * decay * (1 + 0.1 * rng.standard_normal())
            y += a * (1 + 0.12 * rng.standard_normal()) * np.exp(-t / tau) * np.sin(
                2 * np.pi * f * (1 + 0.012 * rng.standard_normal()) * t + 2 * np.pi * rng.random())
        y *= 1 - np.exp(-t / 0.0005)                        # the housing needs about a millisecond to swing up
        m = int(0.0006 * SAMPLE_RATE); y[:m] += rng.standard_normal(m) * np.hanning(m) * 0.5   # contact snap
        return y / max(np.max(np.abs(y)), 1e-9) * peak * self.peiker_volume

    def _atc_release_click(self):
        """release: a soft tick as the key lets go, 30 ms later the loud clack of the housing"""
        tick = self._clack(PEIKER_RELEASE, 0.4, 0.012, 0.25)
        gap = int((0.028 + 0.004 * self.rng.random()) * SAMPLE_RATE)
        return np.concatenate([tick, np.zeros(gap - len(tick)), self._clack(PEIKER_RELEASE, 1.95)])

    def _pilot_key_click(self, strength=1.0):
        """pilot key: a single soft click (goes through the transmitter)"""
        imp = np.zeros(int(0.02 * SAMPLE_RATE)); imp[0] = 1.0; imp[1] = -0.7
        return _sos(_butter("band", [400, 1800], 2), imp) * 13.0 * strength * 0.17 * self.click_volume

    def _background(self, t, n):
        """background in the pilot microphone: fades smoothly between airliner, Cessna and the quiet ATC room"""
        rng = self.rng
        self._mix_cessna += ((1.0 if self.aircraft == "cessna" else 0.0) - self._mix_cessna) * 0.01
        tc = CESSNA_PHASES[self.phase]
        for k in self._cur_c: self._cur_c[k] += (tc[k] - self._cur_c[k]) * 0.006
        rumble = _sos(self._f_rumble, rng.standard_normal(n)) * (1 + np.sin(2 * np.pi * 1.7 * t))
        air = _sos(self._f_air, rng.standard_normal(n)); low = _sos(self._f_engine, rng.standard_normal(n))
        out = np.zeros(n); cur = self._cur; mix_c = self._mix_cessna
        if mix_c < 0.999:                                   # jet: airflow, turbine whine, 400 Hz on-board power
            hum = np.sin(2 * np.pi * 400 * t) * 0.6 + np.sin(2 * np.pi * 800 * t) * 0.25
            whine = np.sin(2 * np.pi * (2350 + 40 * np.sin(2 * np.pi * 0.3 * t)) * t)
            out += (1 - mix_c) * (low * cur["eng"] * 1.4 + air * cur["air"] + whine * cur["whine"] * 0.006
                                  + rumble * cur["rumble"] * 1.2 + hum * 0.004)
        if mix_c > 0.001:                                   # Cessna: engine/propeller drone with harmonics
            cc = self._cur_c
            f0 = cc["rpm"] / 60 * 2                         # 4-cylinder firing rate = blade rate of a 2-blade propeller
            ph = self._engine_phase + 2 * np.pi * f0 * np.arange(1, n + 1) / SAMPLE_RATE
            self._engine_phase = ph[-1] % (2 * np.pi * 64)
            drone = sum(np.sin(k * ph + k * k) / k ** 0.6 for k in range(1, 15))
            buzz = _sos(self._f_prop, rng.standard_normal(n)) * (0.6 + 0.4 * np.sin(ph))   # the propeller chops the air
            out += mix_c * ((drone * 0.14 + buzz * 0.40 + low * 0.5) * cc["eng"]
                            + air * cc["air"] + rumble * cc["rumble"] * 1.2)
        self._mix_atc += ((1.0 if self.role == "atc" else 0.0) - self._mix_atc) * 0.01
        if self._mix_atc > 0.001:                           # tower: quiet room
            room = _sos(self._f_room, rng.standard_normal(n)) * 0.05
            out = out * (1 - self._mix_atc) + room * self._mix_atc
        return out

    def _keying(self, v, fe, release_delay=0.05):
        """The push-to-talk key (or, without a key, the voice) switches the transmitter carrier - same for both roles.
        Returns the voice, the carrier envelope (0..1) for this block and what the key just did:
        "up" = released, a number = carrier comes on with the key (from this sample on), None = nothing."""
        n = len(v); what = None; self._fe_active = fe.active
        # --- push-to-talk: wait 0.11 s after pressing until Discord transmits
        while not self._events.empty():
            ev = self._events.get_nowait(); self._ptt = True; self._silent_steps = 0
            if ev == "down": self._key_wait = int(0.11 * SAMPLE_RATE); self._key_release = -1
            else: self._key_release = int(release_delay * SAMPLE_RATE); self._key_wait = -1; what = "up"
        if self._ptt and not self._carrier_on and self._key_wait < 0 and fe.active:   # 1.5 s of speech without the key -> key not detected
            self._silent_steps += 1
            if self._silent_steps > 150: self._ptt = False
        if not self._ptt:                                   # no key: the voice keys the transmitter (VOX)
            self._voice_count = min(self._voice_count + 1, 8) if (fe.active and fe.clear) else max(self._voice_count - 1, 0)
            self._vox_delay.append(v); v = self._vox_delay.pop(0) if len(self._vox_delay) > 5 else np.zeros(n)   # 50 ms look-ahead
            self._vox_active_delay.append(fe.active)
            self._fe_active = self._vox_active_delay.pop(0) if len(self._vox_active_delay) > 5 else False
            if self._voice_count >= 4:                      # 40 ms of continuous speech - a click or noise is not enough
                self._vox = 125                             # hold for 1.2 s
                if not self._carrier_on and self._key_wait < 0:   # receiver opens at once
                    self._key_wait = 0; self._agc = 1.0; self._rx_gain = 1.0; self._squelch_open = True; self._squelch_count = 0
            elif self._vox > 0:
                self._vox -= 1
                if self._vox == 0 and self._carrier_on: self._key_release = 0   # transmitter off -> short noise burst, then silence
        elif self._vox_delay: self._vox_delay.clear(); self._vox_active_delay.clear()
        ct = np.full(n, 1.0 if self._carrier_on else 0.0)
        if self._key_wait >= 0:
            if self._key_wait < n:
                ct[self._key_wait:] = 1.0; self._carrier_on = True
                if self._ptt: what = self._key_wait
                self._key_wait = -1
            else: self._key_wait -= n
        if self._key_release >= 0:
            if self._key_release < n: ct[self._key_release:] = 0.0; self._carrier_on = False; self._key_release = -1
            else: self._key_release -= n
        a = self._carrier_alpha
        c, self._carrier_z = lfilter([a], [1.0, a - 1.0], ct, zi=self._carrier_z)
        return v, c, what

    def _receiver(self, e, close, open_, floor, attack=0.065):
        """Radio receiver: AGC and squelch in 1-ms steps. e = envelope of the received signal.
        Returns gain and squelch (0..1) per sample."""
        n = len(e)
        m = np.mean(e.reshape(10, -1), axis=1); ga = np.empty(10); sq = np.empty(10)
        for i in range(10):
            self._agc += (m[i] - self._agc) * (0.065 if self._squelch_open or m[i] < self._agc else attack)
            ga[i] = 1.0 / max(self._agc, floor)
            if self._squelch_open:
                if self._agc < close:
                    self._squelch_count += 1
                    if self._squelch_count >= 60: self._squelch_open = False; self._squelch_count = 0   # carrier gone: noise swells, then closes
                else: self._squelch_count = 0
            elif self._agc > open_:
                self._squelch_count += 1
                if self._squelch_count >= 8: self._squelch_open = True; self._squelch_count = 0     # carrier there: opens after 8 ms
            else: self._squelch_count = 0
            sq[i] = 1.0 if self._squelch_open else 0.0
        idx = _block_points(n)
        gl = np.interp(np.arange(n), idx, ga); gl[: n // 20] = np.linspace(self._rx_gain, gl[n // 20], n // 20); self._rx_gain = gl[-1]
        sl = np.interp(np.arange(n), idx, sq); sl[: n // 20] = np.linspace(self._squelch_level, sl[n // 20], n // 20); self._squelch_level = sl[-1]
        return gl, sl

    def _process_pilot(self, x):
        n = len(x); rng = self.rng; fe = self._pilot_fe
        v = fe.process(_sos(self._p_in, self._pitch.process(x, self.pitch_semitones)), self.adaptive, self.silence_threshold)
        v, c, what = self._keying(v, fe, 0.05 + (0.18 if self.beeps else 0.0))
        if what == "up":
            self._click = self._pilot_key_click(0.9)
            if self.beeps: self._beep = self._beep_tones([1400, 1000], 0.075) * 0.5
        elif what is not None:                              # the click coincides with the squelch opening
            self._click = np.concatenate([np.zeros(what + int(12 * 0.001 * SAMPLE_RATE)), self._pilot_key_click()])
            if self.beeps: self._beep = np.concatenate([np.zeros(what + int(0.06 * SAMPLE_RATE)), self._beep_tones([1750], 0.07) * 0.5])
        du = np.empty(10)
        for i in range(10):
            z = 1.0 if fe.open_curve[i] > 0.5 else 0.0      # speaking right now?
            self._duck += (z - self._duck) * (0.5 if z > self._duck else 0.012)   # noise comes up slowly in pauses
            du[i] = self._duck
        duck = np.interp(np.arange(n), np.arange(10) * (n // 10) + n // 20, du)
        # --- cockpit noise in the microphone, a little louder in pauses
        t = (self._t + np.arange(n)) / SAMPLE_RATE; self._t += n
        tg = AIRLINER_PHASES[self.phase]
        for k in self._cur: self._cur[k] += (tg[k] - self._cur[k]) * 0.004
        v = v + _sos(self._p_mic, self._background(t, n)) * self.cockpit_noise * 0.02 * (2.2 - 1.2 * duck)
        if len(self._click):                                # soft key click, goes through the transmitter
            k = min(n, len(self._click)); v[:k] += self._click[:k]; self._click = self._click[k:]
        # --- speech clipper: the dense, hard radio sound
        d = (1.5 + self.distortion * 4.0) * 1.25
        v = _iir(self._p_pre, v) * 6.0
        v = _iir(self._p_de, np.clip(np.tanh(v * d) * 1.15, -1, 1))
        if len(self._beep):
            k = min(n, len(self._beep)); v[:k] += self._beep[:k]; self._beep = self._beep[k:]
        v = self._p_channel(v)
        if rng.random() < 0.02: self._fade_target = 1.0 - rng.random() * 0.22 * self.fading
        f_new = self._fade + (self._fade_target - self._fade) * 0.05
        v = v * _ramp(self._fade, f_new, n); self._fade = f_new
        # --- radio link: keyed AM carrier + noise. The weaker the signal (flight phase), the more noise.
        sig = PILOT_NOISE * self.radio_noise * (1.7 - self._cur["signal"])
        floor_noise = NOISE_K * sig
        close = max(0.07, 3.0 * floor_noise)
        breathe = 1.0 - PILOT_DUCK * duck * c               # the noise stays under the voice (AM: the carrier does not mask it)
        rf = c * np.maximum(1.0 + v * 0.75, 0.0)
        e = np.sqrt((rf + _sos(self._rx_i, rng.standard_normal(n)) * sig * breathe) ** 2
                    + (_sos(self._rx_q, rng.standard_normal(n)) * sig * breathe) ** 2)
        # --- receiver: AGC + squelch. The click when keying and the burst when releasing come from here.
        gl, sl = self._receiver(e, close, 1.6 * close, max(floor_noise * 7.0 / max(self.squelch_volume, 1.0), 0.01), 1.0)
        y = self._p_rx(np.minimum(e * gl, 3.0)) * sl        # receiver stages cannot drive arbitrarily far
        y = y * (c + (1.0 - c) * min(self.squelch_volume, 1.0))   # without burst: hard cut
        if self.adaptive:
            fe.active = self._fe_active and self._squelch_open and self._carrier_on   # only learn what is really transmitted
            fe.learn(y)
        y = _iir(self._p_tone, y)
        y = np.tanh(y * 1.1) / np.tanh(1.1)
        return _soft_limit(y * self.volume)

    def _process_atc(self, x):
        n = len(x); rng = self.rng; fe = self._atc_fe
        v = fe.process(_sos(self._t_hp, self._pitch.process(x, self.pitch_semitones)), self.adaptive, self.silence_threshold)
        v, c, what = self._keying(v, fe, 0.052)
        if what == "up": self._click = self._atc_release_click()                      # Peiker clack on release,
        elif what is not None:                                                         # and as the squelch opens on press
            self._click = np.concatenate([np.zeros(what + int(0.012 * SAMPLE_RATE)), self._clack(PEIKER_PRESS, 1.6, 0.2)])
        # --- transmitter: band filter, limiter, then amplitude modulation
        a = self._t_limiter(np.tanh(self._t_tx(v) * 2.4 * (0.6 + self.distortion)) * 0.95)
        if len(self._click):                                # the clack is louder than the voice: it bypasses the limiter
            k = min(n, len(self._click)); a[:k] += self._click[:k]; self._click = self._click[k:]
        rf = c * np.maximum(1.0 + a, 0.0)                   # carrier cannot go below zero (overmodulation)
        # --- radio link: noise on both carrier axes; the receiver only sees the envelope
        e = np.sqrt((rf + _sos(self._rx_i, rng.standard_normal(n)) * self._atc_rf_noise) ** 2
                    + (_sos(self._rx_q, rng.standard_normal(n)) * self._atc_rf_noise) ** 2)
        gl, sl = self._receiver(e, self._atc_close, self._atc_open, self._atc_floor)
        y = self._t_rx(e * gl) * sl * (c + (1.0 - c) * min(self.squelch_volume, 1.0))   # without burst: hard cut
        if self.adaptive:
            fe.active = fe.active and self._squelch_open and self._carrier_on
            fe.learn(y)
        y = _iir(self._t_tone, y) * 0.6                   # headroom for the clack, which is louder than the voice
        return _soft_limit(np.tanh(y * 1.05) / np.tanh(1.05) * self.volume)
