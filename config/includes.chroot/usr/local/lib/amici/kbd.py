"""Раскладки клавиатуры для Amici: применение через setxkbmap, переключение и чтение текущей группы через X11 (XKB)."""
import ctypes, json, os, subprocess
from pathlib import Path

PROFILE = Path.home() / ".config" / "amici" / "profile.json"
ALL = [("us", "English (US)"), ("ru", "Русский"), ("ua", "Українська"), ("by", "Беларуская"), ("kz", "Қазақша"),
       ("sk", "Slovenčina"), ("cz", "Čeština"), ("pl", "Polski"), ("de", "Deutsch"), ("fr", "Français"),
       ("es", "Español"), ("it", "Italiano"), ("pt", "Português"), ("gb", "English (UK)"), ("bg", "Български"),
       ("tr", "Türkçe"), ("nl", "Nederlands"), ("ro", "Română"), ("hu", "Magyar"), ("se", "Svenska"),
       ("gr", "Ελληνικά"), ("il", "עברית"), ("ge", "ქართული"), ("am", "Հայերեն"), ("lt", "Lietuvių"),
       ("lv", "Latviešu"), ("ee", "Eesti")]
CODES = {c for c, _ in ALL}
TOGGLES = {"alt_shift": ("Alt + Shift", "grp:alt_shift_toggle"),
           "ctrl_shift": ("Ctrl + Shift", "grp:ctrl_shift_toggle"),
           "win_space": ("Win + Пробел", "grp:win_space_toggle"),
           "alt_space": ("Alt + Пробел", "grp:alt_space_toggle"),
           "caps": ("Caps Lock", "grp:caps_toggle")}
DEFAULT = {"layouts": ["us", "ru"], "toggle": "alt_shift"}


def _cfg():
    try:
        k = json.loads(PROFILE.read_text()).get("keyboard") or {}
    except Exception:
        k = {}
    lay = [c for c in (k.get("layouts") or DEFAULT["layouts"]) if c in CODES][:4] or ["us"]
    tg = k.get("toggle") if k.get("toggle") in TOGGLES else DEFAULT["toggle"]
    return {"layouts": lay, "toggle": tg}


def apply(cfg=None):
    cfg = cfg or _cfg()
    cmd = ["setxkbmap", "-layout", ",".join(cfg["layouts"]), "-option", "-option", TOGGLES[cfg["toggle"]][1]]
    try:
        subprocess.run(cmd, capture_output=True, timeout=8)
    except Exception:
        pass


def _x11():
    try:
        x = ctypes.CDLL("libX11.so.6")
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XCloseDisplay.argtypes = [ctypes.c_void_p]
        x.XkbGetState.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p]
        x.XkbLockGroup.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
        x.XFlush.argtypes = [ctypes.c_void_p]
        d = x.XOpenDisplay(None)
        return (x, d) if d else (None, None)
    except Exception:
        return None, None


def group():
    x, d = _x11()
    if not d:
        return 0
    try:
        buf = ctypes.create_string_buffer(64)
        x.XkbGetState(d, 0x100, buf)
        return buf.raw[0]
    finally:
        x.XCloseDisplay(d)


def active_layouts():
    try:
        out = subprocess.run(["setxkbmap", "-query"], capture_output=True, text=True, timeout=4).stdout
        for line in out.splitlines():
            if line.startswith("layout:"):
                return [s.strip() for s in line.split(":", 1)[1].split(",") if s.strip()]
    except Exception:
        pass
    return _cfg()["layouts"]


def next_group():
    lay = active_layouts()
    x, d = _x11()
    if not d or len(lay) < 2:
        return
    try:
        buf = ctypes.create_string_buffer(64)
        x.XkbGetState(d, 0x100, buf)
        x.XkbLockGroup(d, 0x100, (buf.raw[0] + 1) % len(lay))
        x.XFlush(d)
    finally:
        x.XCloseDisplay(d)


def state():
    lay = active_layouts()
    g = group()
    cfg = _cfg()
    return {"layouts": cfg["layouts"], "toggle": cfg["toggle"], "all": [{"code": c, "name": n} for c, n in ALL],
            "toggles": [{"id": k, "name": v[0]} for k, v in TOGGLES.items()],
            "current": lay[g] if g < len(lay) else (lay[0] if lay else "us"), "index": g}


def save(layouts, toggle):
    lay = [c for c in layouts if c in CODES][:4] or ["us"]
    tg = toggle if toggle in TOGGLES else DEFAULT["toggle"]
    try:
        p = json.loads(PROFILE.read_text())
    except Exception:
        p = {}
    p["keyboard"] = {"layouts": lay, "toggle": tg}
    PROFILE.parent.mkdir(parents=True, exist_ok=True)
    PROFILE.write_text(json.dumps(p, ensure_ascii=False))
    apply({"layouts": lay, "toggle": tg})
    return state()
