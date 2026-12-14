"""Windows integration: autostart, single instance, default audio devices, microphone privacy, VB-Cable."""
import ctypes
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
import winreg
import zipfile

from . import APP_ID, APP_NAME

log = logging.getLogger(__name__)
NO_WINDOW = 0x08000000
FROZEN = getattr(sys, "frozen", False)


def resource(name):
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "resources", name) if not FROZEN else os.path.join(base, "pilotvoice", "resources", name)


def _powershell(args, env=None, timeout=60, script=None):
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass"]
    cmd += ["-File", script] + args if script else ["-Command"] + args
    return subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW, timeout=timeout,
                          env=dict(os.environ, **(env or {})))


# ------------------------------------------------------------------------------------ autostart
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_OLD_RUN_NAMES = ("Readback", "Pilot Funk")      # autostart entries of earlier names


def launch_command(*args):
    """command line that starts this program without a console window"""
    if FROZEN:
        parts = [sys.executable]
    else:
        pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        launcher = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "PilotVoice.pyw")
        parts = [pythonw if os.path.exists(pythonw) else sys.executable, launcher]
    return " ".join('"%s"' % p for p in parts) + "".join(" " + a for a in args)


def autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
            for name in (APP_NAME,) + _OLD_RUN_NAMES:
                try: winreg.QueryValueEx(k, name); return True
                except OSError: pass
    except OSError:
        pass
    return False


def set_autostart(enabled):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        for old in _OLD_RUN_NAMES:
            try: winreg.DeleteValue(k, old)
            except FileNotFoundError: pass
        if enabled:
            winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, launch_command("--minimized"))
        else:
            try: winreg.DeleteValue(k, APP_NAME)
            except FileNotFoundError: pass
    log.info("autostart %s", "on" if enabled else "off")


# ------------------------------------------------------------------------------------ single instance
class SingleInstance:
    """First instance owns a mutex and listens for a "show" event; a second instance signals it and exits."""

    def __init__(self):
        k32 = ctypes.windll.kernel32
        k32.CreateMutexW.restype = ctypes.c_void_p; k32.CreateEventW.restype = ctypes.c_void_p
        self._k32 = k32
        self._mutex = k32.CreateMutexW(None, False, "Local\\%s.Instance" % APP_ID)
        self.first = k32.GetLastError() != 183                     # ERROR_ALREADY_EXISTS
        self._event = k32.CreateEventW(None, False, False, "Local\\%s.Show" % APP_ID)

    def signal_first(self):
        self._k32.SetEvent(ctypes.c_void_p(self._event))

    def listen(self, on_show):
        def wait():
            while True:
                if self._k32.WaitForSingleObject(ctypes.c_void_p(self._event), 0xFFFFFFFF) == 0: on_show()
        threading.Thread(target=wait, name="InstanceListener", daemon=True).start()


# ------------------------------------------------------------------------------------ Windows audio devices
def windows_devices():
    """{"devices": [{"flow": "render"|"capture", "id", "name"}], "default_render": id, "default_capture": id}"""
    try:
        r = _powershell(["list"], script=resource("windows_audio.ps1"), timeout=30)
        return json.loads(r.stdout.decode("utf-8-sig"))
    except Exception:
        log.exception("listing Windows audio devices failed")
        return {"devices": [], "default_render": "", "default_capture": ""}


def set_default_device(device_id):
    r = _powershell(["set", device_id], script=resource("windows_audio.ps1"), timeout=30)
    if r.returncode != 0: raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[-300:])


# ------------------------------------------------------------------------------------ microphone privacy
_MIC_KEY = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"


def _reg_value(root, path, name="Value"):
    try:
        with winreg.OpenKey(root, path) as k: return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def microphone_access():
    """"allowed", "denied" or "policy" (locked by an administrator)"""
    if _reg_value(winreg.HKEY_LOCAL_MACHINE, _MIC_KEY) == "Deny": return "policy"
    if _reg_value(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\AppPrivacy", "LetAppsAccessMicrophone") == 2:
        return "policy"
    values = (_reg_value(winreg.HKEY_CURRENT_USER, _MIC_KEY), _reg_value(winreg.HKEY_CURRENT_USER, _MIC_KEY + r"\NonPackaged"))
    return "denied" if "Deny" in values else "allowed"


def allow_microphone():
    for path in (_MIC_KEY, _MIC_KEY + r"\NonPackaged"):
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "Value", 0, winreg.REG_SZ, "Allow")


def discord_installed():
    base = os.environ.get("LOCALAPPDATA", "")
    return any(os.path.isdir(os.path.join(base, n)) for n in ("Discord", "DiscordPTB", "DiscordCanary"))


# ------------------------------------------------------------------------------------ VB-Cable
VB_CABLE_PAGE = "https://vb-audio.com/Cable/"
VB_CABLE_FALLBACK = "https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack46.zip"


def download_vb_cable():
    """Download the unmodified package from the official website into a new temp folder.
    Returns the path of VBCABLE_Setup_x64.exe."""
    url = VB_CABLE_FALLBACK
    try:
        page = urllib.request.urlopen(VB_CABLE_PAGE, timeout=20).read().decode("utf-8", "replace")
        packs = re.findall(r"https://download\.vb-audio\.com/Download_CABLE/VBCABLE_Driver_Pack(\d+)\.zip", page)
        if packs: url = "https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack%d.zip" % max(int(x) for x in packs)
    except Exception:
        log.warning("VB-Cable page not reachable, using the known package")
    folder = tempfile.mkdtemp(prefix="pilotvoice_vbcable_"); archive = os.path.join(folder, "vbcable.zip")
    with urllib.request.urlopen(url, timeout=60) as r, open(archive, "wb") as f: f.write(r.read())
    with zipfile.ZipFile(archive) as z:
        for n in z.namelist():
            if os.path.isabs(n) or ".." in n.replace("\\", "/").split("/"): raise RuntimeError("unsafe archive")
        z.extractall(os.path.join(folder, "package"))
    return os.path.join(folder, "package", "VBCABLE_Setup_x64.exe")


def signed_by_vb_audio(path):
    script = "$s=Get-AuthenticodeSignature -LiteralPath $env:PF_FILE; '{0}|{1}' -f $s.Status, $s.SignerCertificate.Subject"
    r = _powershell([script], env={"PF_FILE": path})
    status, _, signer = r.stdout.decode("utf-8", "replace").strip().partition("|")
    return status == "Valid" and "BUREL VINCENT" in signer.upper()


def run_vb_cable_setup(path):
    """start VB-Audio's own setup with administrator rights and wait for it"""
    script = "$p=Start-Process -FilePath $env:PF_FILE -WorkingDirectory (Split-Path $env:PF_FILE) -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
    return _powershell([script], env={"PF_FILE": path}, timeout=1800).returncode
