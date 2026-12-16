"""User settings, stored as JSON in %APPDATA%\\Pilot Voice\\settings.json."""
import json
import logging
import os
import sys
from dataclasses import asdict, dataclass, fields

from . import APP_NAME

log = logging.getLogger(__name__)


def data_dir():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_NAME)
    if not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)
        for old_name in ("Readback", "Pilot Funk"):                   # settings of earlier names
            old = os.path.join(base, old_name, "settings.json")
            if os.path.exists(old):
                import shutil
                shutil.copy2(old, os.path.join(path, "settings.json")); break
    return path


@dataclass
class Settings:
    # app
    language: str = "auto"              # "auto" (follows Windows), "de" or "en"
    start_minimized: bool = False
    close_to_tray: bool = True
    hotkeys: bool = True                # Ctrl + left Alt + digit works in games
    setup_offered: bool = False
    always_on_top: bool = False         # window stays above all others
    # radio
    role: str = "pilot"                 # "pilot" or "atc"
    aircraft: str = "airliner"          # "airliner" or "cessna"
    phase: int = 4                      # 1 gate ... 6 approach
    # devices ("" = Windows default; otherwise part of the device name)
    microphone: str = ""
    output: str = "CABLE Input"
    # push-to-talk key (Windows virtual-key code, 0 = not known yet)
    ptt_key: int = 0
    ptt_key_fixed: bool = False         # taught by hand -> never replaced automatically
    # sound
    volume: float = 1.0
    pilot_tone: float = 0.0             # -4 darker ... +4 brighter
    atc_tone: float = 0.0
    atc_noise_db: float = -36.0         # -50 almost silent ... -24 clearly audible
    squelch_volume: float = 0.0         # noise burst on release; 0 = hard cut like real recordings
    click_volume: float = 1.0
    peiker_volume: float = 1.0          # controller: Peiker hand microphone clack, 0 = off
    cockpit_noise: float = 0.4
    radio_noise: float = 0.4
    distortion: float = 0.4
    fading: float = 1.0
    pitch_semitones: float = 0.0
    adaptive: bool = True
    beeps: bool = False
    beep_volume: float = 0.5
    silence_threshold: float = 0.008
    sound_version: int = 2              # 2 = sound matched to real recordings (Peiker clack, no noise burst)

    ENGINE_FIELDS = ("volume", "cockpit_noise", "radio_noise", "distortion", "fading", "pitch_semitones",
                     "adaptive", "beeps", "beep_volume", "click_volume", "peiker_volume", "silence_threshold")

    @staticmethod
    def path():
        return os.path.join(data_dir(), "settings.json")

    @classmethod
    def load(cls):
        s = cls()
        try:
            with open(cls.path(), encoding="utf-8-sig") as f:
                stored = json.load(f)
        except FileNotFoundError:
            _import_legacy(s)
            return s
        except Exception as e:
            log.warning("settings.json unreadable, using defaults: %s", e)
            return s
        for f in fields(cls):
            if f.name in stored:
                try:
                    value = stored[f.name]
                    s.__dict__[f.name] = f.type(value) if f.type in (int, float, bool, str) and not isinstance(value, f.type) else value
                except (TypeError, ValueError):
                    log.warning("ignoring invalid setting %s=%r", f.name, stored[f.name])
        if stored.get("sound_version", 1) < 2:                 # the noise burst was on by default before
            if stored.get("squelch_volume", 1.0) == 1.0: s.squelch_volume = 0.0
            s.sound_version = 2
        s.validate()
        return s

    def validate(self):
        if self.role not in ("pilot", "atc"): self.role = "pilot"
        if self.aircraft not in ("airliner", "cessna"): self.aircraft = "airliner"
        if self.phase not in range(1, 7): self.phase = 4
        if self.language not in ("auto", "de", "en"): self.language = "auto"
        self.pilot_tone = min(max(self.pilot_tone, -4.0), 4.0)
        self.atc_tone = min(max(self.atc_tone, -4.0), 4.0)
        self.atc_noise_db = min(max(self.atc_noise_db, -70.0), -20.0)

    def save(self):
        tmp = self.path() + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(asdict(self), f, indent=2)
            os.replace(tmp, self.path())
        except OSError as e:
            log.error("could not save settings: %s", e)

    def apply_to(self, engine):
        for name in self.ENGINE_FIELDS:
            setattr(engine, name, getattr(self, name))
        engine.role = self.role; engine.aircraft = self.aircraft; engine.phase = self.phase
        engine.set_tone("pilot", self.pilot_tone); engine.set_tone("atc", self.atc_tone)
        engine.set_squelch_volume(self.squelch_volume); engine.set_atc_noise(self.atc_noise_db)


def _import_legacy(s):
    """Take over the push-to-talk key and sound values from the old script version (pilot_funk.py), if present."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[0] or ".")))
    for folder in {os.path.dirname(os.path.abspath(sys.argv[0] or ".")), root, data_dir()}:
        try:
            parts = open(os.path.join(folder, "pilot_funk_ptt.txt")).read().split()
            s.ptt_key, s.ptt_key_fixed = int(parts[0]), parts[1] == "fest"
            log.info("imported push-to-talk key from the old version")
        except (OSError, ValueError, IndexError):
            pass
        try:
            old = json.load(open(os.path.join(folder, "pilot_funk_merker.txt")))
            s.atc_noise_db = float(old.get("lotse_rauschen", s.atc_noise_db))
            s.atc_tone = float(old.get("lotse_klang", s.atc_tone)); s.pilot_tone = float(old.get("pilot_klang", s.pilot_tone))
        except (OSError, ValueError):
            pass
