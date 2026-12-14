"""Setup assistant: shows what is already fine and, only when asked, does the Windows settings for the user."""
import logging
import os
import queue
import threading
import tkinter as tk
from tkinter import ttk

from . import system
from .audio import is_virtual_cable
from .i18n import tr

log = logging.getLogger(__name__)


def check_state():
    devices = system.windows_devices(); all_ = devices["devices"]
    names = {d["id"]: d["name"] for d in all_}
    return {
        "cable": any(d["flow"] == "render" and "cable input" in d["name"].lower() for d in all_),
        "mic": names.get(devices["default_capture"], ""), "out": names.get(devices["default_render"], ""),
        "real_mics": [d for d in all_ if d["flow"] == "capture" and not is_virtual_cable(d["name"])],
        "real_outs": [d for d in all_ if d["flow"] == "render" and not is_virtual_cable(d["name"])],
        "access": system.microphone_access(), "discord": system.discord_installed(),
    }


class SetupWizard(tk.Toplevel):
    def __init__(self, master, icon=None, on_close=None):
        super().__init__(master)
        self.title(tr("wiz_title")); self.minsize(620, 600); self.on_close = on_close
        if icon:
            try: self.iconbitmap(icon)
            except tk.TclError: pass
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._jobs = queue.Queue(); self._state = {}
        self.after(100, self._pump)

        f = ttk.Frame(self, padding=16); f.pack(fill="both", expand=True)
        ttk.Label(f, text=tr("wiz_head"), style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text=tr("wiz_intro"), wraplength=580).pack(anchor="w", pady=(2, 10))

        box = ttk.LabelFrame(f, text=tr("wiz_state"), padding=8); box.pack(fill="x")
        self.rows = {k: ttk.Label(box) for k in ("cable", "mic", "out", "access", "discord")}
        for r in self.rows.values(): r.pack(anchor="w")

        box = ttk.LabelFrame(f, text=tr("wiz_steps"), padding=8); box.pack(fill="x", pady=10)
        self.v_cable, self.v_devices, self.v_access = tk.BooleanVar(), tk.BooleanVar(), tk.BooleanVar()
        self.cb_cable = ttk.Checkbutton(box, text=tr("c_cable"), variable=self.v_cable); self.cb_cable.pack(anchor="w")
        ttk.Label(box, text=tr("c_cable_note"), style="Hint.TLabel", wraplength=560).pack(anchor="w", padx=(22, 0))
        ttk.Checkbutton(box, text=tr("c_devices"), variable=self.v_devices).pack(anchor="w", pady=(6, 0))
        grid = ttk.Frame(box); grid.pack(anchor="w", padx=22)
        ttk.Label(grid, text=tr("microphone") + ":").grid(row=0, column=0, sticky="w")
        ttk.Label(grid, text=tr("headphones") + ":").grid(row=1, column=0, sticky="w")
        self.mic_choice = ttk.Combobox(grid, state="readonly", width=50); self.mic_choice.grid(row=0, column=1, padx=6, pady=1)
        self.out_choice = ttk.Combobox(grid, state="readonly", width=50); self.out_choice.grid(row=1, column=1, padx=6, pady=1)
        self.cb_access = ttk.Checkbutton(box, text=tr("c_access"), variable=self.v_access); self.cb_access.pack(anchor="w", pady=(6, 0))

        box = ttk.LabelFrame(f, text=tr("discord"), padding=8); box.pack(fill="x")
        ttk.Label(box, text=tr("discord_steps"), justify="left").pack(anchor="w")
        ttk.Label(box, text=tr("discord_why"), style="Hint.TLabel", wraplength=580).pack(anchor="w", pady=4)
        ttk.Button(box, text=tr("discord_open"), command=self._open_discord).pack(anchor="w")

        self.log_box = tk.Text(f, height=5, state="disabled", wrap="word", relief="flat", background="#f3f3f3")
        self.log_box.pack(fill="both", expand=True, pady=8)
        buttons = ttk.Frame(f); buttons.pack(fill="x")
        self.b_run = ttk.Button(buttons, text=tr("run"), style="Accent.TButton", command=self._run); self.b_run.pack(side="left")
        ttk.Button(buttons, text=tr("close"), command=self.close).pack(side="right")
        self._refresh()

    # -------------------------------------------------------------- helpers
    def _post(self, fn, *args):
        self._jobs.put((fn, args))

    def _pump(self):
        while not self._jobs.empty():
            fn, args = self._jobs.get_nowait(); fn(*args)
        if self.winfo_exists(): self.after(100, self._pump)

    def _log(self, text):
        def write():
            self.log_box.configure(state="normal"); self.log_box.insert("end", text + "\n")
            self.log_box.see("end"); self.log_box.configure(state="disabled")
        self._post(write)

    def _open_discord(self):
        try: os.startfile("discord://")
        except OSError: self._log(tr("l_discord"))

    def close(self):
        self.destroy()
        if self.on_close: self.on_close()

    def _refresh(self):
        threading.Thread(target=lambda: self._post(self._show, check_state()), daemon=True).start()

    def _show(self, s):
        self._state = s

        def row(ok, text, soft=False):
            return "%s   %s" % ("✔" if ok else ("•" if soft else "✖"), text)
        self.rows["cable"].config(text=row(s["cable"], tr("s_cable")))
        self.rows["mic"].config(text=row(bool(s["mic"]) and not is_virtual_cable(s["mic"]), tr("s_mic").format(s["mic"] or tr("none"))))
        self.rows["out"].config(text=row(bool(s["out"]) and not is_virtual_cable(s["out"]), tr("s_out").format(s["out"] or tr("none"))))
        self.rows["access"].config(text=row(s["access"] == "allowed", tr("s_access")))
        self.rows["discord"].config(text=row(s["discord"], tr("s_discord"), soft=True))
        for combo, items, current in ((self.mic_choice, s["real_mics"], s["mic"]), (self.out_choice, s["real_outs"], s["out"])):
            names = [d["name"] for d in items]; combo["values"] = names
            if names: combo.set(current if current in names else names[0])
        # suggest only what is really missing
        self.v_cable.set(not s["cable"]); self.cb_cable.state(["disabled"] if s["cable"] else ["!disabled"])
        self.v_devices.set(is_virtual_cable(s["mic"]) or is_virtual_cable(s["out"]) or not s["mic"])
        self.v_access.set(s["access"] == "denied"); self.cb_access.state(["disabled"] if s["access"] == "policy" else ["!disabled"])

    # -------------------------------------------------------------- run
    def _run(self):
        self.b_run.state(["disabled"])
        job = dict(cable=self.v_cable.get(), devices=self.v_devices.get(), access=self.v_access.get(),
                   mic=self.mic_choice.get(), out=self.out_choice.get())

        def work():
            self._log(tr("l_start")); did = False
            try:
                if job["cable"]:
                    did = True; self._log(tr("l_cable"))
                    setup = system.download_vb_cable()
                    if not system.signed_by_vb_audio(setup): raise RuntimeError(tr("l_sig"))
                    self._log(tr("l_cable2")); system.run_vb_cable_setup(setup)
                    self._log(tr("l_cable_ok") if check_state()["cable"] else tr("l_cable_failed"))
                    job["devices"] = True                   # VB-Cable likes to make itself the default device: undo that
                if job["devices"]:
                    did = True; now = check_state()
                    for name, items, word in ((job["mic"], now["real_mics"], tr("microphone")), (job["out"], now["real_outs"], tr("headphones"))):
                        match = [d for d in items if d["name"] == name] or items[:1]
                        if match:
                            system.set_default_device(match[0]["id"]); self._log(tr("l_device").format(word, match[0]["name"]))
                if job["access"]:
                    did = True
                    if system.microphone_access() == "policy": self._log(tr("l_access_policy"))
                    else: system.allow_microphone(); self._log(tr("l_access"))
                self._log(tr("l_done") if did else tr("l_nothing"))
            except Exception as e:
                log.exception("setup step failed"); self._log(tr("l_error", detail=e))
            self._post(lambda: self.b_run.state(["!disabled"])); self._refresh()
        threading.Thread(target=work, name="SetupWizard", daemon=True).start()
