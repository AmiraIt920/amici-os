"""Электропитание Amici: через сколько выключать экран, засыпать компьютер и что делать при закрытии крышки."""
import json, subprocess, time
from pathlib import Path

PROFILE = Path.home() / ".config" / "amici" / "profile.json"
LID_CONF = Path("/etc/systemd/logind.conf.d/50-amici-power.conf")
DEFAULT = {"screen_off": 30, "suspend": 0, "lid": "suspend"}   # минуты, 0 = никогда
SCREEN = (1, 2, 5, 10, 15, 30, 60, 0)
SUSPEND = (0, 15, 30, 60, 120)


def cfg():
    try:
        p = json.loads(PROFILE.read_text()).get("power") or {}
    except Exception:
        p = {}
    out = dict(DEFAULT)
    if p.get("screen_off") in SCREEN:
        out["screen_off"] = p["screen_off"]
    if p.get("suspend") in SUSPEND:
        out["suspend"] = p["suspend"]
    if p.get("lid") in ("suspend", "ignore"):
        out["lid"] = p["lid"]
    return out


def lid_current():
    try:
        return "ignore" if "HandleLidSwitch=ignore" in LID_CONF.read_text() else "suspend"
    except OSError:
        return "suspend"


def apply(c=None):
    """Выставляет таймеры экрана (xset). Вызывается при запуске, при сохранении и раз в минуту."""
    c = c or cfg()
    try:
        subprocess.run(["xset", "s", "off"], capture_output=True, timeout=5)   # хранитель экрана X отключаем, работаем через DPMS
        if c["screen_off"] == 0:
            subprocess.run(["xset", "s", "noblank"], capture_output=True, timeout=5)
            subprocess.run(["xset", "-dpms"], capture_output=True, timeout=5)
        else:
            sec = str(c["screen_off"] * 60)
            subprocess.run(["xset", "+dpms"], capture_output=True, timeout=5)
            subprocess.run(["xset", "dpms", sec, sec, sec], capture_output=True, timeout=5)
    except Exception:
        pass


def idle_ms():
    try:
        r = subprocess.run(["xprintidle"], capture_output=True, text=True, timeout=3)
        return int(r.stdout.strip()) if r.returncode == 0 else None
    except Exception:
        return None


def _aenv():
    import os
    e = dict(os.environ, LC_ALL="C")
    rd = e.get("XDG_RUNTIME_DIR") or "/run/user/%d" % os.getuid()
    e["XDG_RUNTIME_DIR"] = rd
    e.setdefault("PULSE_SERVER", "unix:%s/pulse/native" % rd)
    return e


def audio_playing():
    try:
        r = subprocess.run(["pactl", "list", "sink-inputs"], capture_output=True, text=True, timeout=4,
                           env=_aenv())
        return "Corked: no" in r.stdout
    except Exception:
        return False


LAST = {"suspend": 0.0}


def suspend_step(external_display=False):
    """Усыпляет компьютер после заданного бездействия (если не играет звук и не подключён телевизор)."""
    c = cfg()
    if not c["suspend"]:
        return
    idle = idle_ms()
    if idle is None or idle < c["suspend"] * 60000:
        return
    if time.time() - LAST["suspend"] < 240 or external_display or audio_playing():
        return
    LAST["suspend"] = time.time()
    subprocess.Popen(["systemctl", "suspend"])


if __name__ == "__main__":
    apply()
