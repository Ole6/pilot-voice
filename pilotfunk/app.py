"""Pilot Funk main window, tray icon and program start."""
import argparse
import logging
import logging.handlers
import math
import os
import queue
import sys
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from . import APP_NAME, PROJECT_URL, __version__, i18n, system
from .audio import AudioError, AudioPipeline, default_device_name, list_devices, voice_test
from .engine import RadioEngine
from .i18n import tr
from .keyboard import KeyWatcher, PushToTalkDetector
from .settings import Settings, data_dir

log = logging.getLogger("pilotfunk")
SOUND_DEFAULTS = Settings()

GREEN, RED, GREY, ORANGE = "#1f9d55", "#d93025", "#9aa0a6", "#e37400"


class App:
    def __init__(self, settings: Settings, minimized=False, open_setup=False):
        self.s = settings
        self.engine = RadioEngine(settings.role, settings.aircraft, settings.phase)
        settings.apply_to(self.engine)
        self.pipeline = AudioPipeline(self.engine)
        self.detector = PushToTalkDetector(settings.ptt_key, settings.ptt_key_fixed)
        self.keys = KeyWatcher(self.detector, lambda: self.engine.speaking, self._on_ptt, self._on_key_event, self._on_hotkey)
        self.keys.hotkeys_enabled = settings.hotkeys
        self._ui = queue.Queue()                  # work for the UI thread from other threads
        self._ptt_count = 0; self._message = ""; self._message_level = "info"
        self._save_pending = None; self._wizard = None; self._tray = None; self._tray_notice_shown = False

        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title(APP_NAME)
        self.icon = system.resource("pilot-funk.ico")
        try: self.root.iconbitmap(default=self.icon)
        except tk.TclError: self.icon = None
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)
        self._styles()
        self._build()
        self._create_tray()

        self.keys.start()
        self.start_audio()
        self.root.after(50, self._pump)
        self.root.after(100, self._tick)
        if minimized and self._tray: pass
        elif minimized: self.root.deiconify(); self.root.iconify()
        else: self.show()
        if open_setup or (not settings.setup_offered and self._message_key == "err_no_cable"):
            settings.setup_offered = True; settings.save()
            self.root.after(300, self.open_setup)

    # ================================================================== UI
    def _styles(self):
        st = ttk.Style(self.root)
        try: st.theme_use("vista")
        except tk.TclError: pass
        base = ("Segoe UI", 9)
        st.configure(".", font=base)
        st.configure("Title.TLabel", font=("Segoe UI Semibold", 15))
        st.configure("Status.TLabel", font=("Segoe UI Semibold", 10))
        st.configure("Hint.TLabel", foreground="#5f6368")
        st.configure("Role.Toolbutton", font=("Segoe UI Semibold", 11), padding=(10, 8), anchor="center")
        st.configure("Choice.Toolbutton", padding=(6, 5), anchor="center")
        st.configure("Accent.TButton", font=("Segoe UI Semibold", 9))
        st.configure("TNotebook.Tab", padding=(14, 5))

    def _build(self):
        r = self.root
        outer = ttk.Frame(r, padding=(16, 14, 16, 10)); outer.pack(fill="both", expand=True)

        # --- header: name, status, power switch
        head = ttk.Frame(outer); head.pack(fill="x")
        ttk.Label(head, text=APP_NAME, style="Title.TLabel").pack(side="left")
        self.b_power = ttk.Button(head, width=12, command=self.toggle_power); self.b_power.pack(side="right")
        self.status_label = ttk.Label(head, style="Status.TLabel"); self.status_label.pack(side="right", padx=(0, 10))
        self.status_dot = tk.Canvas(head, width=12, height=12, highlightthickness=0, bg=r.cget("bg"))
        self.status_dot.pack(side="right", padx=(0, 6)); self._dot = self.status_dot.create_oval(1, 1, 11, 11, fill=GREY, outline="")

        # --- role
        self.v_role = tk.StringVar(value=self.s.role)
        roles = ttk.Frame(outer); roles.pack(fill="x", pady=(12, 10)); roles.columnconfigure((0, 1), weight=1, uniform="r")
        for i, (value, key) in enumerate((("pilot", "role_pilot"), ("atc", "role_atc"))):
            ttk.Radiobutton(roles, text=tr(key), value=value, variable=self.v_role, style="Role.Toolbutton",
                            command=self._role_changed).grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 3, 3 if i == 0 else 0))

        nb = ttk.Notebook(outer); nb.pack(fill="both", expand=True)
        nb.add(self._tab_radio(nb), text=tr("tab_radio"))
        nb.add(self._tab_sound(nb), text=tr("tab_sound"))
        nb.add(self._tab_settings(nb), text=tr("tab_settings"))

        # --- footer: input level + messages
        foot = ttk.Frame(outer); foot.pack(fill="x", pady=(10, 0))
        ttk.Label(foot, text=tr("input_level")).pack(side="left")
        self.level = ttk.Progressbar(foot, length=110, maximum=1.0); self.level.pack(side="left", padx=(6, 10))
        self.message_label = ttk.Label(foot, wraplength=290, style="Hint.TLabel"); self.message_label.pack(side="left", fill="x")
        self._update_role_widgets()

    def _section(self, parent, title):
        ttk.Label(parent, text=title, font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(10, 4))

    def _tab_radio(self, nb):
        f = ttk.Frame(nb, padding=12)
        self.pilot_frame = ttk.Frame(f); self.pilot_frame.pack(fill="x")
        self._section(self.pilot_frame, tr("aircraft"))
        self.v_aircraft = tk.StringVar(value=self.s.aircraft)
        row = ttk.Frame(self.pilot_frame); row.pack(fill="x"); row.columnconfigure((0, 1), weight=1, uniform="a")
        self._choice_buttons = []
        for i, a in enumerate(("airliner", "cessna")):
            b = ttk.Radiobutton(row, text=tr(a), value=a, variable=self.v_aircraft, style="Choice.Toolbutton", command=self._aircraft_changed)
            b.grid(row=0, column=i, sticky="ew", padx=1); self._choice_buttons.append(b)
        self._section(self.pilot_frame, tr("phase"))
        self.v_phase = tk.IntVar(value=self.s.phase)
        grid = ttk.Frame(self.pilot_frame); grid.pack(fill="x"); grid.columnconfigure((0, 1, 2), weight=1, uniform="p")
        for p in range(1, 7):
            b = ttk.Radiobutton(grid, text="%d  %s" % (p, tr("phase_%d" % p)), value=p, variable=self.v_phase,
                                style="Choice.Toolbutton", command=self._phase_changed)
            b.grid(row=(p - 1) // 3, column=(p - 1) % 3, sticky="ew", padx=1, pady=1); self._choice_buttons.append(b)
        self.atc_hint = ttk.Label(f, text=tr("atc_hint"), style="Hint.TLabel", wraplength=380)
        self.atc_hint.pack(anchor="w", pady=(10, 0))

        ttk.Separator(f).pack(fill="x", pady=(14, 0))
        self._section(f, tr("ptt"))
        row = ttk.Frame(f); row.pack(fill="x")
        self.ptt_label = ttk.Label(row, wraplength=250); self.ptt_label.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text=tr("ptt_learn"), command=self.teach_key).pack(side="right")
        ttk.Label(f, text=tr("hotkey_hint"), style="Hint.TLabel", wraplength=380).pack(anchor="w", pady=(10, 0))
        return f

    def _slider(self, parent, label, lo, hi, value, on_change, left="", right=""):
        row = ttk.Frame(parent); row.pack(fill="x", pady=3)
        ttk.Label(row, text=label, width=24).pack(side="left")
        ttk.Label(row, text=left, style="Hint.TLabel", width=8, anchor="e").pack(side="left")
        var = tk.DoubleVar(value=value)
        ttk.Scale(row, from_=lo, to=hi, variable=var, length=150, command=lambda _v: on_change(var.get())).pack(side="left", padx=4)
        if right: ttk.Label(row, text=right, style="Hint.TLabel").pack(side="left")
        return var

    def _tab_sound(self, nb):
        f = ttk.Frame(nb, padding=12); s = self.s
        self.sound_vars = {
            "pilot_tone": self._slider(f, tr("tone_pilot"), -4, 4, s.pilot_tone, lambda v: self._set_tone("pilot", v), tr("darker"), tr("brighter")),
            "atc_tone": self._slider(f, tr("tone_atc"), -4, 4, s.atc_tone, lambda v: self._set_tone("atc", v), tr("darker"), tr("brighter")),
            "atc_noise_db": self._slider(f, tr("atc_noise"), -50, -24, s.atc_noise_db, self._set_atc_noise, tr("quiet"), tr("loud")),
            "squelch_volume": self._slider(f, tr("squelch"), 0, 2, s.squelch_volume, self._set_squelch, tr("quiet"), tr("loud")),
            "cockpit_noise": self._slider(f, tr("cockpit"), 0, 1, s.cockpit_noise, lambda v: self._set_engine("cockpit_noise", v), tr("quiet"), tr("loud")),
            "radio_noise": self._slider(f, tr("radio_noise"), 0, 1, s.radio_noise, lambda v: self._set_engine("radio_noise", v), tr("quiet"), tr("loud")),
            "volume": self._slider(f, tr("volume"), 0.2, 1.5, s.volume, lambda v: self._set_engine("volume", v), tr("quiet"), tr("loud")),
        }
        row = ttk.Frame(f); row.pack(fill="x", pady=(14, 0))
        ttk.Button(row, text=tr("voice_test"), command=self.open_voice_test).pack(side="left")
        ttk.Button(row, text=tr("reset_sound"), command=self._reset_sound).pack(side="right")
        return f

    def _tab_settings(self, nb):
        f = ttk.Frame(nb, padding=12)
        self._section(f, tr("devices"))
        grid = ttk.Frame(f); grid.pack(fill="x")
        ttk.Label(grid, text=tr("microphone")).grid(row=0, column=0, sticky="w", pady=2)
        ttk.Label(grid, text=tr("output")).grid(row=1, column=0, sticky="w", pady=2)
        self.mic_combo = ttk.Combobox(grid, state="readonly", width=38); self.mic_combo.grid(row=0, column=1, padx=8, pady=2)
        self.out_combo = ttk.Combobox(grid, state="readonly", width=38); self.out_combo.grid(row=1, column=1, padx=8, pady=2)
        self.mic_combo.bind("<<ComboboxSelected>>", lambda e: self._device_changed())
        self.out_combo.bind("<<ComboboxSelected>>", lambda e: self._device_changed())
        self.mic_combo.bind("<Button-1>", lambda e: self._fill_devices(), add="+")
        self.out_combo.bind("<Button-1>", lambda e: self._fill_devices(), add="+")
        ttk.Label(f, text=tr("device_hint"), style="Hint.TLabel").pack(anchor="w", pady=(2, 0))
        self._fill_devices()

        self._section(f, tr("startup"))
        self.v_autostart = tk.BooleanVar(value=system.autostart_enabled())
        self.v_minimized = tk.BooleanVar(value=self.s.start_minimized)
        self.v_tray = tk.BooleanVar(value=self.s.close_to_tray)
        self.v_hotkeys = tk.BooleanVar(value=self.s.hotkeys)
        for text, var, cmd in ((tr("autostart"), self.v_autostart, self._autostart_changed),
                               (tr("start_minimized"), self.v_minimized, self._options_changed),
                               (tr("close_to_tray"), self.v_tray, self._options_changed),
                               (tr("hotkeys"), self.v_hotkeys, self._options_changed)):
            ttk.Checkbutton(f, text=text, variable=var, command=cmd).pack(anchor="w", pady=1)

        self._section(f, tr("language"))
        self.lang_values = [("auto", tr("lang_auto")), ("de", "Deutsch"), ("en", "English")]
        self.lang_combo = ttk.Combobox(f, state="readonly", width=16, values=[t for _, t in self.lang_values])
        self.lang_combo.set(dict(self.lang_values)[self.s.language]); self.lang_combo.pack(anchor="w")
        self.lang_combo.bind("<<ComboboxSelected>>", lambda e: self._language_changed())

        row = ttk.Frame(f); row.pack(fill="x", pady=(14, 0))
        ttk.Button(row, text=tr("setup_wizard"), command=self.open_setup).pack(side="left")
        ttk.Button(row, text=tr("open_log"), command=lambda: os.startfile(data_dir())).pack(side="left", padx=6)
        about = ttk.Frame(f); about.pack(fill="x", pady=(12, 0))
        ttk.Label(about, text=tr("about", version=__version__), style="Hint.TLabel").pack(side="left")
        link = ttk.Label(about, text=tr("project_page"), foreground="#1a73e8", cursor="hand2"); link.pack(side="right")
        link.bind("<Button-1>", lambda e: webbrowser.open(PROJECT_URL))
        return f

    # ================================================================== tray
    def _create_tray(self):
        try:
            import pystray
            from PIL import Image
        except ImportError:
            log.info("pystray not available - no tray icon"); return
        try: image = Image.open(system.resource("pilot-funk.png"))
        except OSError: image = Image.new("RGB", (64, 64), "#1f6feb")
        menu = pystray.Menu(
            pystray.MenuItem(tr("tray_show"), lambda: self.post(self.show), default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(tr("role_pilot"), lambda: self.post(self.set_role, "pilot"), checked=lambda i: self.s.role == "pilot", radio=True),
            pystray.MenuItem(tr("role_atc"), lambda: self.post(self.set_role, "atc"), checked=lambda i: self.s.role == "atc", radio=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(tr("tray_quit"), lambda: self.post(self.quit)))
        self._tray = pystray.Icon("PilotFunk", image, APP_NAME, menu)
        self._tray.run_detached()

    def _tray_title(self, text):
        if self._tray:
            try: self._tray.title = text
            except Exception: pass

    # ================================================================== window actions
    def post(self, fn, *args):
        """run fn(*args) on the UI thread (safe to call from any thread)"""
        self._ui.put((fn, args))

    def show(self):
        self.root.deiconify(); self.root.lift(); self.root.focus_force()

    def close_window(self):
        if self.s.close_to_tray and self._tray:
            self.root.withdraw()
            if not self._tray_notice_shown:
                self._tray_notice_shown = True
                try: self._tray.notify(tr("tray_hidden"), APP_NAME)
                except Exception: pass
        else:
            self.quit()

    def quit(self):
        log.info("quit")
        self.keys.stop(); self.pipeline.stop(); self._save_now()
        if self._tray:
            try: self._tray.stop()
            except Exception: pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()

    # ================================================================== audio
    def start_audio(self):
        self._message_key = None
        try:
            warning = self.pipeline.start(self.s.microphone, self.s.output)
            self._set_message(tr(warning[0], **warning[1]) if warning else tr("running_hint"), "warn" if warning else "info")
        except AudioError as e:
            key, kw = e.args[0]; self._message_key = key
            text = tr(key, **kw) + ("  " + tr("err_device_hint") if key == "err_device" else "")
            self._set_message(text, "error"); log.error("audio start failed: %s", text)
        except Exception as e:
            log.exception("audio start failed"); self._set_message(tr("l_error", detail=e), "error")
        self._update_status()

    def toggle_power(self):
        if self.pipeline.running:
            self.pipeline.stop(); self._set_message("", "info"); self._update_status()
        else:
            self.start_audio()

    def _set_message(self, text, level):
        self._message = text; self._message_level = level
        self.message_label.config(text=text, foreground={"error": RED, "warn": ORANGE}.get(level, "#5f6368"))

    def _update_status(self):
        if not self.pipeline.running:
            state, color = ("status_error", ORANGE) if self._message_level == "error" else ("status_off", GREY)
        elif self.engine.transmitting:
            state, color = "status_on_air", RED
        else:
            state, color = "status_ready", GREEN
        self.status_label.config(text=tr(state)); self.status_dot.itemconfig(self._dot, fill=color)
        self.b_power.config(text=tr("power_off") if self.pipeline.running else tr("power_on"))
        self._tray_title("%s - %s" % (APP_NAME, tr(state)))

    # ================================================================== periodic work
    def _pump(self):
        while not self._ui.empty():
            fn, args = self._ui.get_nowait()
            try: fn(*args)
            except Exception: log.exception("UI task failed")
        self.root.after(50, self._pump)

    def _tick(self):
        level = self.pipeline.input_level
        self.level["value"] = max(0.0, (20 * math.log10(level + 1e-9) + 60) / 60) if self.pipeline.running else 0   # -60 ... 0 dBFS
        self._update_status()
        self._update_ptt_label()
        self.root.after(100, self._tick)

    # ================================================================== keys (called from the key thread)
    def _on_ptt(self, down):
        (self.engine.key_down if down else self.engine.key_up)()
        if down: self.post(self._count_ptt)

    def _count_ptt(self):
        self._ptt_count += 1

    def _on_key_event(self, ev):
        self.post(self._handle_key_event, ev)

    def _handle_key_event(self, ev):
        if ev[0] == "new_key":
            self.s.ptt_key = ev[1]; self.s.ptt_key_fixed = self.detector.fixed; self._ptt_count = 0; self._save_soon()
            msg = "ptt_new_taught" if ev[2] == "taught" else "ptt_new_auto"
            self._set_message(tr(msg, key=i18n.key_name(ev[1])), "info"); log.info("push-to-talk key %s (%s)", ev[1], ev[2])
        elif ev[0] == "teach_failed":
            self._set_message(tr("ptt_learn_failed"), "warn")

    def _on_hotkey(self, digit):
        self.post(self._handle_hotkey, digit)

    def _handle_hotkey(self, d):
        if d == "9": self.set_role("atc")
        elif d == "0": self.set_role("pilot")
        elif self.s.role == "pilot":
            if d == "7": self.set_aircraft("airliner")
            elif d == "8": self.set_aircraft("cessna")
            elif d in "123456": self.set_phase(int(d))

    def teach_key(self):
        self.keys.teach(); self._set_message(tr("ptt_learning"), "warn")

    def _update_ptt_label(self):
        if self.detector.teaching: text = tr("ptt_learning")
        elif self.detector.vk:
            text = i18n.key_name(self.detector.vk) + ("   (" + tr("ptt_count", n=self._ptt_count) + ")" if self._ptt_count else "")
        else: text = tr("ptt_unknown")
        if self.ptt_label.cget("text") != text: self.ptt_label.config(text=text)

    # ================================================================== settings changes
    def set_role(self, role):
        self.v_role.set(role); self._role_changed()

    def set_aircraft(self, aircraft):
        self.v_aircraft.set(aircraft); self._aircraft_changed()

    def set_phase(self, phase):
        self.v_phase.set(phase); self._phase_changed()

    def _role_changed(self):
        self.s.role = self.v_role.get(); self.pipeline.call(setattr, self.engine, "role", self.s.role)
        self._update_role_widgets(); self._save_soon()
        if self._tray:
            try: self._tray.update_menu()
            except Exception: pass

    def _update_role_widgets(self):
        pilot = self.s.role == "pilot"
        for b in self._choice_buttons: b.state(["!disabled"] if pilot else ["disabled"])
        if pilot: self.atc_hint.pack_forget()
        else: self.atc_hint.pack(anchor="w", pady=(10, 0), after=self.pilot_frame)

    def _aircraft_changed(self):
        self.s.aircraft = self.v_aircraft.get(); self.pipeline.call(setattr, self.engine, "aircraft", self.s.aircraft); self._save_soon()

    def _phase_changed(self):
        self.s.phase = int(self.v_phase.get()); self.pipeline.call(setattr, self.engine, "phase", self.s.phase); self._save_soon()

    def _set_engine(self, name, value):
        setattr(self.s, name, float(value)); self.pipeline.call(setattr, self.engine, name, float(value)); self._save_soon()

    def _set_tone(self, role, value):
        value = round(float(value) * 2) / 2
        setattr(self.s, "atc_tone" if role == "atc" else "pilot_tone", value)
        self.pipeline.call(self.engine.set_tone, role, value); self._save_soon()

    def _set_atc_noise(self, value):
        self.s.atc_noise_db = float(value); self.pipeline.call(self.engine.set_atc_noise, self.s.atc_noise_db); self._save_soon()

    def _set_squelch(self, value):
        self.s.squelch_volume = float(value); self.pipeline.call(self.engine.set_squelch_volume, self.s.squelch_volume); self._save_soon()

    def _reset_sound(self):
        for name, var in self.sound_vars.items():
            setattr(self.s, name, getattr(SOUND_DEFAULTS, name)); var.set(getattr(SOUND_DEFAULTS, name))
        self.pipeline.call(self.s.apply_to, self.engine); self._save_soon()

    def _fill_devices(self):
        try:
            self._mics = list_devices("in"); self._outs = list_devices("out")
        except Exception:
            log.exception("listing devices failed"); self._mics, self._outs = [], []
        default = tr("windows_default")
        self.mic_combo["values"] = [default] + self._mics; self.out_combo["values"] = [default] + self._outs

        def current(setting, names):
            if not setting: return default
            return next((n for n in names if setting.lower() in n.lower()), setting)
        self.mic_combo.set(current(self.s.microphone, self._mics)); self.out_combo.set(current(self.s.output, self._outs))

    def _device_changed(self):
        default = tr("windows_default")
        mic, out = self.mic_combo.get(), self.out_combo.get()
        self.s.microphone = "" if mic == default else mic
        self.s.output = "" if out == default else out
        self._save_now(); self.start_audio()

    def _autostart_changed(self):
        try: system.set_autostart(self.v_autostart.get())
        except OSError as e:
            log.exception("autostart"); self._set_message(tr("l_error", detail=e), "error")
            self.v_autostart.set(system.autostart_enabled())

    def _options_changed(self):
        self.s.start_minimized = self.v_minimized.get(); self.s.close_to_tray = self.v_tray.get()
        self.s.hotkeys = self.v_hotkeys.get(); self.keys.hotkeys_enabled = self.s.hotkeys; self._save_soon()

    def _language_changed(self):
        self.s.language = next(k for k, t in self.lang_values if t == self.lang_combo.get()); self._save_now()
        self._set_message(tr("lang_restart"), "info")

    def _save_soon(self):
        if self._save_pending: self.root.after_cancel(self._save_pending)
        self._save_pending = self.root.after(600, self._save_now)

    def _save_now(self):
        self._save_pending = None; self.s.save()

    # ================================================================== dialogs
    def open_setup(self):
        from .setup_wizard import SetupWizard
        if self._wizard and self._wizard.winfo_exists():
            self._wizard.lift(); return
        self.show()
        self._wizard = SetupWizard(self.root, self.icon, on_close=lambda: (self._fill_devices(), self.start_audio()))

    def open_voice_test(self):
        w = tk.Toplevel(self.root); w.title(tr("test_title")); w.resizable(False, False); w.transient(self.root)
        f = ttk.Frame(w, padding=16); f.pack(fill="both")
        ttk.Label(f, text=tr("test_intro"), wraplength=340).pack(anchor="w")
        status = ttk.Label(f, style="Status.TLabel"); status.pack(anchor="w", pady=10)
        button = ttk.Button(f, text=tr("test_start"))
        button.pack(anchor="w")

        def progress(state, left):
            self.post(lambda: w.winfo_exists() and status.config(text=tr("test_recording", s=left) if state == "recording" else tr("test_playing")))

        def done(err):
            def show():
                if not w.winfo_exists(): return
                status.config(text=tr(err[0], **err[1]) if err else tr("test_done")); button.state(["!disabled"])
            self.post(show)

        def start():
            button.state(["disabled"]); voice_test(self.s, self.s.microphone, 5, progress, done)
        button.config(command=start)


# ====================================================================== start
def _setup_logging():
    handler = logging.handlers.RotatingFileHandler(os.path.join(data_dir(), "pilot-funk.log"), maxBytes=512_000,
                                                   backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger(); root.setLevel(logging.INFO); root.addHandler(handler)
    if sys.stderr and not system.FROZEN: root.addHandler(logging.StreamHandler())


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pilotfunk", description="Aviation radio voice for Discord.")
    parser.add_argument("--minimized", action="store_true", help="start in the tray (used by autostart)")
    parser.add_argument("--setup", action="store_true", help="open the setup assistant")
    parser.add_argument("--version", action="version", version="%s %s" % (APP_NAME, __version__))
    args = parser.parse_args(argv)

    _setup_logging()
    settings = Settings.load()
    i18n.set_language(settings.language)
    log.info("%s %s starting", APP_NAME, __version__)
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)               # sharp text on high-DPI screens
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PilotFunk.App")
    except Exception:
        pass

    instance = system.SingleInstance()
    if not instance.first:
        instance.signal_first(); return 0

    try:
        app = App(settings, minimized=args.minimized or settings.start_minimized, open_setup=args.setup)
    except Exception as e:
        log.exception("start failed")
        messagebox.showerror(APP_NAME, str(e)); return 1
    instance.listen(lambda: app.post(app.show))
    app.run()
    return 0
