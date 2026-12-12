#!/usr/bin/env python3
"""Локальный сервер Amici (только 127.0.0.1): отдаёт окна интерфейса и связывает их с системой и с сервером Amici."""
import base64, json, os, re, shutil, subprocess, sys, threading, time, urllib.error, urllib.request, uuid
from urllib.parse import parse_qs, urlparse, quote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, "/usr/local/lib/amici")
try:
    import kbd
except Exception:  # без модуля раскладки остальное продолжает работать
    kbd = None
try:
    import power
except Exception:
    power = None

PORT = 8765
UI = Path("/usr/share/amici/ui")
CFG = Path.home() / ".config" / "amici"
PROFILE, TOKEN = CFG / "profile.json", CFG / "token"
HW = Path("/var/lib/amici/hw-status.json")
STICKERS = CFG / "stickers.json"
TRASH = Path.home() / ".local" / "share" / "Trash"   # общая корзина (её же использует Thunar)
TRASH_POS = CFG / "trash.json"
WALLS = {"cloud", "sky", "peach", "lilac", "mint", "dusk", "pearl", "night"}
CUSTOM_WP = CFG / "wallpaper.img"
QUICK = {"open": False, "t": 0.0}
MENU = {"open": False, "t": 0.0}
EJECT = {"open": False, "t": 0.0}
FEEDP = {"open": False}
JOBS = {}
STORE_JSON = Path("/usr/share/amici/store.json")
PAGES = {"user.html": "Профиль", "chat.html": "Чаты Amici"}
OPEN = "/usr/local/bin/amici-open"
SOUND_NAMES = ("startup", "shutdown", "click", "notify", "error", "volume")
MAX_BODY = 160 * 1024 * 1024
WEB_PATHS = {"/", "/user/friends/", "/user/groups/", "/memories/", "/travel/", "/rides/", "/vita/",
             "/classifieds/", "/finance/", "/quest/", "/radio/", "/minigames/", "/dating/", "/gallery/",
             "/karaoke/", "/polls/", "/user/profile/", "/user/about/", "/user/settings/"}
CT = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".png": "image/png", ".svg": "image/svg+xml",
      ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".woff2": "font/woff2"}
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x01\x02]")


def cmdline():
    try:
        return open("/proc/cmdline").read()
    except OSError:
        return ""


APPS = {
    "files": ["thunar"],
    "browser": ["firefox-esr"],
    "terminal": ["xfce4-terminal"],
    "wifi": [OPEN, "network.html", "Wi-Fi", "560", "620"],
    "drivers": [OPEN, "settings.html?tab=drivers", "Настройки Amici", "900", "620"],
    "updates": [OPEN, "settings.html?tab=updates", "Настройки Amici", "900", "620"],
    "bluetooth": [OPEN, "settings.html?tab=bluetooth", "Настройки Amici", "900", "620"],
    "printers": [OPEN, "settings.html?tab=printers", "Настройки Amici", "900", "620"],
    "keyboard": [OPEN, "settings.html?tab=keyboard", "Настройки Amici", "900", "620"],
    "datetime": [OPEN, "settings.html?tab=datetime", "Настройки Amici", "900", "620"],
    "displays": [OPEN, "settings.html?tab=displays", "Настройки Amici", "900", "620"],
    "chat": [OPEN, "chat.html", "Чаты Amici", "900", "600"],
    "feed": [OPEN, "feed.html", "Лента Amici", "620", "760"],
    "music": [OPEN, "music.html", "Мои коллекции", "540", "482"],
    "finance": [OPEN, "finance.html", "Финансы", "1040", "720"],
    "games": [OPEN, "games.html", "Игры Amici", "1120", "780"],
    "store": [OPEN, "store.html", "Магазин Amici", "920", "640"],
    "login": [OPEN, "login.html", "Профиль Amici", "560", "440"],
    "settings": [OPEN, "settings.html", "Настройки Amici", "900", "620"],
    "install": ["sh", "-c", "command -v calamares_polkit >/dev/null 2>&1 && exec calamares_polkit || exec sudo -E calamares"],
}


# ───────────────────────── сервер Amici ─────────────────────────
def api_base():
    try:
        return open("/etc/amici/api_url").read().strip().rstrip("/")
    except OSError:
        return "https://amici.pythonanywhere.com/api/v1"


def site_host():
    return urlparse(api_base()).hostname or ""


def _headers(json_body=True, auth=True):
    h = {"User-Agent": "AmiciOS/0.7 (Linux)"}
    if json_body:
        h["Content-Type"] = "application/json"
    if auth and TOKEN.exists():
        h["Authorization"] = "Token " + TOKEN.read_text().strip()
    return h


def _do(req, timeout):
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw or b"{}")
            except ValueError:
                return r.status, {}
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"detail": "нет связи с сервером: %s" % e}


def remote(method, path, data=None, auth=True, timeout=12):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(api_base() + path, data=body, method=method, headers=_headers(True, auth))
    return _do(req, timeout)


GAME_PATH = re.compile(r"^/(rooms/create|rooms/join|rooms/\d+|rooms/\d+/start|my|uno/\d+/(state|play|draw|uno|next-round)"
                       r"|loto/\d+/(state|mark|claim)|seabattle/\d+/(state|place|fire)"
                       r"|monopoly/(locations|unlock|\d+/(state|roll|start-round|buy|decline|build|auctions|auctions/\d+/bid)))/$")


def remote_game(method, path, data=None, timeout=25):
    """Игры (УНО, Лото, Морской бой, Монополия) живут на сервере Amici в /minigames/ (не в /api/v1)."""
    base = api_base()
    site = base.split("/api/")[0] if "/api/" in base else base
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(site + "/minigames" + path, data=body, method=method, headers=_headers(True, True))
    return _do(req, timeout)


def remote_multipart(path, fields, files, timeout=300):
    """fields: [(имя, строка)], files: [(поле, имя файла, mime, байты)]"""
    b = "----amici" + uuid.uuid4().hex
    parts = []
    for k, v in fields:
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n" % (b, k)).encode() + str(v).encode() + b"\r\n")
    for k, fn, mime, raw in files:
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (b, k, fn, mime)).encode() + raw + b"\r\n")
    parts.append(("--%s--\r\n" % b).encode())
    h = _headers(False)
    h["Content-Type"] = "multipart/form-data; boundary=" + b
    req = urllib.request.Request(api_base() + path, data=b"".join(parts), method="POST", headers=h)
    return _do(req, timeout)


def remote_all(path, max_pages=8):
    """Собирает все страницы списка DRF (count/next/results)."""
    out, page = [], 1
    while page <= max_pages:
        c, d = remote("GET", path + ("&" if "?" in path else "?") + "page=%d" % page, timeout=20)
        if c != 200:
            return c, d
        if isinstance(d, list):
            return 200, d
        out += d.get("results", [])
        if not d.get("next"):
            break
        page += 1
    return 200, out


def data_url(raw):
    m = re.match(r"data:([\w/+.-]+);base64,(.*)$", raw or "", re.S)
    if not m:
        return None, None
    try:
        return m.group(1), base64.b64decode(m.group(2))
    except Exception:
        return None, None


def apply_profile():
    try:
        subprocess.Popen(["/usr/local/bin/amici-apply-profile"])
    except OSError:
        pass


def profile_get():
    try:
        return json.loads(PROFILE.read_text())
    except Exception:
        return {}


def profile_flag(name, default=True):
    return profile_get().get(name, default) is not False


# ───────────────────────── система ─────────────────────────
ENV_C = dict(os.environ, LC_ALL="C", LANG="C")


def sh(cmd, t=1200):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t, env=ENV_C)
    except OSError as e:
        return 127, "команда недоступна: %s" % e
    except subprocess.TimeoutExpired:
        return 124, "команда не успела выполниться"
    return r.returncode, (r.stdout + r.stderr)


def audio_env():
    """Окружение для pactl/wpctl: сервер мог стартовать без переменных сессии, поэтому задаём их явно."""
    e = dict(ENV_C)
    rd = e.get("XDG_RUNTIME_DIR") or "/run/user/%d" % os.getuid()
    e["XDG_RUNTIME_DIR"] = rd
    e.setdefault("PULSE_SERVER", "unix:%s/pulse/native" % rd)
    e.setdefault("DBUS_SESSION_BUS_ADDRESS", "unix:path=%s/bus" % rd)
    return e


def _low(cmd):
    # фоновые опросы системы идут с низким приоритетом: видео и приложения важнее
    return (["nice", "-n", "15"] + list(cmd)) if shutil.which("nice") else list(cmd)


def arun(cmd, t=8):
    try:
        r = subprocess.run(_low(cmd), capture_output=True, text=True, timeout=t, env=audio_env())
        return r.returncode, r.stdout + r.stderr
    except Exception as e:
        return 1, str(e)


def run(cmd, t=8, inp=None):
    try:
        r = subprocess.run(_low(cmd), capture_output=True, text=True, timeout=t, input=inp, env=ENV_C)
        return r.returncode, r.stdout + r.stderr
    except Exception as e:
        return 1, str(e)


def wifi_list():
    code, out = sh(["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list"])
    nets, cur = {}, ""
    for line in out.splitlines():
        parts = re.split(r"(?<!\\):", line)
        if len(parts) < 4 or not parts[1]:
            continue
        ssid = parts[1].replace("\\:", ":")
        item = {"ssid": ssid, "signal": int(parts[2] or 0), "security": parts[3] not in ("", "--"), "inuse": parts[0] == "*"}
        if item["inuse"]:
            cur = ssid
        if ssid not in nets or item["signal"] > nets[ssid]["signal"]:
            nets[ssid] = item
    if not cur:
        n = get_net()
        if n["type"] == "wifi":
            cur = n["name"]
    return {"current": cur, "networks": sorted(nets.values(), key=lambda x: -x["signal"])}


def get_volume():
    c, o = arun(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
    if c == 0 and "Volume" in o:
        return {"ok": True, "volume": round(float(o.split()[1]) * 100), "muted": "MUTED" in o}
    c, o = run(["amixer", "sget", "Master"])
    m = re.search(r"\[(\d+)%\]", o)
    if c == 0 and m:
        return {"ok": True, "volume": int(m.group(1)), "muted": "[off]" in o}
    return {"ok": False, "detail": "звуковая система недоступна"}


def set_volume(v=None, mute=False):
    if mute:
        c, _ = arun(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])
        if c != 0:
            run(["amixer", "sset", "Master", "toggle"])
    else:
        v = max(0, min(100, int(v)))
        c, _ = arun(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "%.2f" % (v / 100)])
        if c != 0:
            run(["amixer", "sset", "Master", "%d%%" % v])
    return get_volume()


def get_brightness():
    c, o = run(["brightnessctl", "-m"])
    parts = o.strip().split(",")
    if c == 0 and len(parts) >= 4 and parts[3].endswith("%"):
        return {"ok": True, "brightness": int(parts[3].rstrip("%"))}
    return {"ok": False, "detail": "регулировка яркости недоступна"}


def get_battery():
    base = "/sys/class/power_supply"
    try:
        for n in sorted(os.listdir(base)):
            d = "%s/%s" % (base, n)
            try:
                typ = open(d + "/type").read().strip()
            except OSError:
                typ = ""
            if typ == "Battery" or n.upper().startswith("BAT"):
                try:
                    cap = int(open(d + "/capacity").read())
                except (OSError, ValueError):
                    continue
                try:
                    st = open(d + "/status").read().strip()
                except OSError:
                    st = ""
                return {"ok": True, "capacity": cap, "status": st}
    except OSError:
        pass
    return {"ok": False}


def get_net():
    c, o = run(["ip", "route", "show", "default"], 4)
    m = re.search(r"\bdev (\S+)", o)
    if not m:
        return {"type": "", "name": "", "signal": 0}
    ifc = m.group(1)
    if os.path.isdir("/sys/class/net/%s/wireless" % ifc):
        sig = 0
        try:
            for l in open("/proc/net/wireless").read().splitlines():
                if l.strip().startswith(ifc + ":"):
                    q = float(l.split()[2].rstrip("."))
                    sig = int(max(0, min(100, q * 100 / 70)))
        except (OSError, ValueError, IndexError):
            pass
        name = ""
        c2, o2 = run(["nmcli", "-t", "-g", "GENERAL.CONNECTION", "dev", "show", ifc], 4)
        if c2 == 0:
            name = o2.strip().splitlines()[0] if o2.strip() else ""
        if not name:
            c3, o3 = run(["iwgetid", "-r"], 3)
            name = o3.strip() if c3 == 0 else ""
        return {"type": "wifi", "name": name, "signal": sig or 60}
    return {"type": "ethernet", "name": "Ethernet", "signal": 100}


def about():
    def rd(f):
        try:
            return open(f).read().strip()
        except OSError:
            return "?"
    mem = ""
    for l in rd("/proc/meminfo").splitlines():
        if l.startswith("MemTotal"):
            mem = "%.1f ГБ" % (int(l.split()[1]) / 1048576)
    import platform
    return {"version": rd("/etc/amici-release"), "kernel": platform.release(), "host": platform.node(),
            "model": rd("/sys/class/dmi/id/sys_vendor") + " " + rd("/sys/class/dmi/id/product_name"), "memory": mem}


def store_items():
    try:
        data = json.loads(STORE_JSON.read_text())
    except Exception:
        return []
    out = []
    for it in data:
        installed = run(["dpkg", "-s", it["pkgs"][0]])[0] == 0
        out.append(dict(it, installed=installed, job=JOBS.get(it["id"])))
    return out


def store_job(item_id, action):
    JOBS[item_id] = {"state": "running", "log": ""}
    code, out = sh(["sudo", "-n", "/usr/local/sbin/amici-pkg", action, item_id])
    JOBS[item_id] = {"state": "done" if code == 0 else "error", "log": out[-400:]}


def popup(state, action):
    now = time.time()
    if action == "close" or (action == "toggle" and state["open"]):
        state["open"], state["t"] = False, now
    elif action == "open" or (action == "toggle" and now - state["t"] > 0.5):
        state["open"] = True
        for other in (MENU, QUICK, EJECT):
            if other is not state:
                other["open"] = False
    return {"open": state["open"]}


def play_sound(name):
    if name in SOUND_NAMES and profile_flag("sounds"):
        try:
            subprocess.Popen(["/usr/local/bin/amici-sound", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            pass


# ───────────────────────── звук: устройства вывода ─────────────────────────
def pactl_json(*args):
    c, o = arun(["pactl", "--format=json"] + list(args))
    if c != 0:
        c, o = arun(["pactl", "-f", "json"] + list(args))
    try:
        return json.loads(o) if c == 0 else []
    except ValueError:
        return []


# ── запасной способ: напрямую через PipeWire (pw-dump), если pactl ничего не отдаёт
def pw_dump():
    c, o = arun(["pw-dump"], 10)
    try:
        return json.loads(o) if c == 0 else []
    except ValueError:
        return []


def pw_sinks():
    objs = pw_dump()
    default = ""
    for ob in objs:
        if ob.get("type") == "PipeWire:Interface:Metadata" and (ob.get("props") or {}).get("metadata.name") == "default":
            for m in ob.get("metadata") or []:
                if m.get("key") == "default.audio.sink":
                    v = m.get("value")
                    default = (v.get("name") if isinstance(v, dict) else "") or default
    out = []
    for ob in objs:
        pr = (ob.get("info") or {}).get("props") or {}
        if ob.get("type") == "PipeWire:Interface:Node" and pr.get("media.class") == "Audio/Sink":
            name = pr.get("node.name", "")
            text = (name + " " + str(pr.get("device.profile.name", "")) + " " + str(pr.get("node.nick", ""))).lower()
            out.append({"name": name, "desc": pr.get("node.description") or name, "hdmi": "hdmi" in text, "available": False,   # PipeWire не сообщает, подключён ли телевизор: решает сигнал «видео по HDMI»
                        "default": name == default, "id": ob.get("id")})
    return out


def pw_cards():
    out = []
    for ob in pw_dump():
        pr = (ob.get("info") or {}).get("props") or {}
        if ob.get("type") == "PipeWire:Interface:Device" and pr.get("media.class") == "Audio/Device":
            params = (ob.get("info") or {}).get("params") or {}
            profs = [{"name": q.get("name", ""), "index": q.get("index"), "priority": q.get("priority", 0),
                      "available": q.get("available", "unknown") != "no"} for q in params.get("EnumProfile") or []]
            cur = (params.get("Profile") or [{}])[0]
            active = next((q["name"] for q in profs if q["index"] == cur.get("index")), cur.get("name", ""))
            out.append({"id": ob.get("id"), "name": pr.get("device.name", str(ob.get("id"))), "active": active, "profs": profs})
    return out


def sinks():
    default = arun(["pactl", "get-default-sink"])[1].strip()
    out = []
    for sk in pactl_json("list", "sinks"):
        ports = sk.get("ports") or []
        text = ((sk.get("name") or "") + " " + " ".join((p.get("name", "") + " " + p.get("description", "")) for p in ports)).lower()
        avail = (not ports) or any(p.get("availability") != "not available" for p in ports)
        out.append({"name": sk.get("name"), "desc": sk.get("description") or sk.get("name"), "hdmi": "hdmi" in text,
                    "available": avail, "default": sk.get("name") == default})
    return out or pw_sinks()


AUDIO = {"hdmi": "", "retry": 0, "manual": "", "skip": 0, "idle_ok": False}


def alog(msg):
    try:
        with open("/tmp/amici-audio.log", "a") as f:
            f.write("%s %s\n" % (time.strftime("%H:%M:%S"), msg))
    except OSError:
        pass


def set_sink(name, manual=False):
    item = next((x for x in sinks() if x["name"] == name), None)
    if not item:
        return False
    if item.get("id") is not None:
        arun(["wpctl", "set-default", str(item["id"])])
        arun(["wpctl", "set-mute", str(item["id"]), "0"])
        if manual:
            AUDIO["manual"] = name
        return True
    arun(["pactl", "set-default-sink", name])
    arun(["pactl", "set-sink-mute", name, "0"])
    for line in arun(["pactl", "list", "short", "sink-inputs"])[1].splitlines():
        sid = line.split("\t")[0]
        if sid.isdigit():
            arun(["pactl", "move-sink-input", sid, name])
    if manual:
        AUDIO["manual"] = name
    return True


def card_profiles():
    out = []
    for card in pactl_json("list", "cards"):
        profs = card.get("profiles") or {}
        if isinstance(profs, dict):
            profs = [dict(v, name=k) for k, v in profs.items()]
        out.append((card.get("name"), card.get("active_profile") or "", profs))
    if out:
        return out
    return [(c["name"], c["active"], [dict(q, available=q["available"]) for q in c["profs"]], c["id"]) for c in pw_cards()]


def switch_profile(card, profs, pname, cid=None):
    if cid is not None:
        idx = next((q.get("index") for q in profs if q["name"] == pname), None)
        if idx is not None:
            c, _o = arun(["wpctl", "set-profile", str(cid), str(idx)])
            if c != 0:
                arun(["pw-cli", "set-param", str(cid), "Profile", "{ index: %d, save: true }" % idx])
        return
    arun(["pactl", "set-card-profile", card, pname])


def _avail(p):
    return p.get("available", True) not in (False, "no")


def is_hdmi_profile(n):
    n = n.lower()
    return "hdmi" in n and n.startswith(("output:", "hdmi"))


def is_analog_profile(n):
    n = n.lower()
    return "analog" in n and n.startswith("output:")


def set_card_audio(hdmi_wanted, video_hdmi):
    """Включает у звуковой карты профиль с HDMI (или возвращает аналоговый, когда телевизор отключён)."""
    for entry in card_profiles():
        card, active, profs = entry[0], entry[1], entry[2]
        cid = entry[3] if len(entry) > 3 else None
        if hdmi_wanted:
            cand = [p for p in profs if is_hdmi_profile(p["name"])]
            ok = [p for p in cand if _avail(p)]
            pool = ok or (cand if video_hdmi else [])
            if not pool or (active and is_hdmi_profile(active) and active in [p["name"] for p in pool]):
                continue
            pick = max(pool, key=lambda p: p.get("priority", 0))
            alog("профиль карты %s: %s -> %s" % (card, active, pick["name"]))
            switch_profile(card, profs, pick["name"], cid)
        elif active and is_hdmi_profile(active) and not is_analog_profile(active):
            an = [p for p in profs if is_analog_profile(p["name"]) and _avail(p)]
            if an:
                pick = max(an, key=lambda p: p.get("priority", 0))
                alog("профиль карты %s: %s -> %s (телевизор отключён)" % (card, active, pick["name"]))
                switch_profile(card, profs, pick["name"], cid)


def audio_step():
    """HDMI подключён -> звук на телевизор; отключён -> обратно на динамики ноутбука."""
    if not profile_flag("auto_hdmi"):
        return
    now = time.time()
    if now < AUDIO.get("skip", 0):
        return
    video = bool(DISP.get("hdmi"))
    # ничего не подключено и ничего не менялось: проверяем редко (pactl и pw-dump тяжёлые для слабых процессоров)
    if not video and not AUDIO["hdmi"] and AUDIO["retry"] == 0 and AUDIO.get("idle_ok"):
        AUDIO["skip"] = now + 15
        AUDIO["idle_ok"] = False
        return
    sk = sinks()
    hd = [x for x in sk if x["hdmi"] and (x["available"] or video)]
    if hd or video:
        set_card_audio(True, video)
        sk = sinks()
        hd = sorted([x for x in sk if x["hdmi"] and (x["available"] or video)], key=lambda x: not x["available"])
    if hd:
        target = hd[0]["name"]
        if AUDIO["hdmi"] != target:
            alog("HDMI-звук найден: %s (видео по HDMI: %s)" % (target, video))
            AUDIO.update(hdmi=target, retry=3, manual="")
        default = next((x["name"] for x in sk if x["default"]), "")
        # несколько проходов подряд, затем контроль, если система вернула звук на встроенные динамики
        if AUDIO["retry"] > 0 or (not AUDIO["manual"] and default != target):
            AUDIO["retry"] = max(0, AUDIO["retry"] - 1)
            if default != target:
                alog("звук -> %s" % target)
            set_sink(target)
        elif AUDIO["retry"] == 0:
            AUDIO["skip"] = now + 12    # всё на месте: следующая проверка не скоро
    elif AUDIO["hdmi"] and not video:
        alog("HDMI отключён, возвращаю динамики")
        AUDIO.update(hdmi="", retry=0, manual="")
        set_card_audio(False, False)
        other = [x for x in sinks() if not x["hdmi"]]
        if other:
            set_sink(other[0]["name"])
    elif not video:
        AUDIO["idle_ok"] = True


# ───────────────────────── экраны (HDMI, ТВ, проектор) ─────────────────────────
def xr_query():
    c, o = run(["xrandr", "--query"], 8)
    outs, cur = [], None
    for line in o.splitlines():
        m = re.match(r"^(\S+) (connected|disconnected)(?: primary)?(?: (\d+)x(\d+)\+(-?\d+)\+(-?\d+))?", line)
        if m:
            cur = {"name": m.group(1), "connected": m.group(2) == "connected", "modes": [], "current": "", "preferred": "", "pos": ""}
            if m.group(3):
                cur["pos"] = "%s,%s" % (m.group(5), m.group(6))
            outs.append(cur)
            continue
        m = re.match(r"^\s+(\d+x\d+)i?\s+(.+)$", line)
        if m and cur:
            if m.group(1) not in cur["modes"]:
                cur["modes"].append(m.group(1))
            if "*" in m.group(2):
                cur["current"] = m.group(1)
            if "+" in m.group(2) and not cur["preferred"]:
                cur["preferred"] = m.group(1)
    return outs


def is_internal(n):
    return n.startswith(("eDP", "LVDS", "DSI"))


def split_outputs(outs):
    con = [o for o in outs if o["connected"]]
    internal = [o for o in con if is_internal(o["name"])]
    if not internal and con:
        internal = [con[0]]
    ext = [o for o in con if o not in internal]
    return (internal[0] if internal else None), ext


def area(m):
    w, h = m.split("x")
    return int(w) * int(h)


def apply_display_mode(mode):
    outs = xr_query()
    inn, ext = split_outputs(outs)
    if not inn:
        return {"ok": False, "detail": "нет подключённых экранов"}
    gone = []
    for o in outs:
        if not o["connected"] and o["current"]:
            gone += ["--output", o["name"], "--off"]
    if not ext:
        cmd = ["xrandr", "--output", inn["name"], "--auto", "--primary", "--pos", "0x0"] + gone
    else:
        e = ext[0]
        rest = []
        for x in ext[1:]:
            rest += ["--output", x["name"], "--off"]
        if mode == "mirror":
            common = [m for m in inn["modes"] if m in e["modes"]]
            if common:
                m = max(common, key=area)
                cmd = ["xrandr", "--output", inn["name"], "--mode", m, "--pos", "0x0", "--primary",
                       "--output", e["name"], "--mode", m, "--pos", "0x0"]
            else:
                im = inn["current"] or inn["preferred"] or (inn["modes"][0] if inn["modes"] else "")
                em = e["preferred"] or (e["modes"][0] if e["modes"] else "")
                cmd = ["xrandr", "--output", inn["name"], "--mode", im, "--pos", "0x0", "--primary",
                       "--output", e["name"], "--mode", em, "--scale-from", im, "--pos", "0x0"]
        elif mode == "extend-left":
            cmd = ["xrandr", "--output", e["name"], "--auto", "--pos", "0x0",
                   "--output", inn["name"], "--auto", "--primary", "--right-of", e["name"]]
        elif mode == "external":
            cmd = ["xrandr", "--output", e["name"], "--auto", "--primary", "--pos", "0x0", "--output", inn["name"], "--off"]
        elif mode == "internal":
            cmd = ["xrandr", "--output", inn["name"], "--auto", "--primary", "--pos", "0x0", "--output", e["name"], "--off"]
        else:  # extend-right
            cmd = ["xrandr", "--output", inn["name"], "--auto", "--primary", "--pos", "0x0",
                   "--output", e["name"], "--auto", "--right-of", inn["name"]]
        cmd += rest + gone
    c, o = run(cmd, 15)
    return {"ok": c == 0, "detail": "" if c == 0 else o.strip()[-200:]}


def set_resolution(name, mode):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name or "") or not re.fullmatch(r"\d+x\d+", mode or ""):
        return {"ok": False, "detail": "неверные параметры"}
    c, o = run(["xrandr", "--output", name, "--mode", mode], 15)
    return {"ok": c == 0, "detail": "" if c == 0 else o.strip()[-200:]}


def displays_info():
    outs = xr_query()
    inn, ext = split_outputs(outs)
    p = profile_get()
    return {"outputs": [dict(o, internal=bool(inn and o["name"] == inn["name"])) for o in outs if o["connected"]],
            "mode": p.get("display_mode", "mirror"), "auto": p.get("auto_display", True) is not False,
            "external": len(ext)}


DISP = {"sig": None, "hdmi": False}


def drm_sig():
    """Какие разъёмы подключены (читаем /sys/class/drm: без запуска программ). None, если узнать нельзя."""
    try:
        out = []
        for d in sorted(os.listdir("/sys/class/drm")):
            p = "/sys/class/drm/%s/status" % d
            if os.path.exists(p) and open(p).read().strip() == "connected":
                out.append(d)
        return tuple(out)
    except OSError:
        return None


def display_step():
    sig0 = drm_sig()
    if sig0 is not None and DISP["sig"] is not None and sig0 == DISP.get("drm"):
        return   # ничего не менялось: xrandr не запускаем
    DISP["drm"] = sig0
    AUDIO["skip"] = 0
    AUDIO["idle_ok"] = False
    outs = xr_query()
    DISP["hdmi"] = any(o["connected"] and o["name"].upper().startswith(("HDMI", "DP")) and not is_internal(o["name"]) for o in outs)
    sig = tuple(sorted(o["name"] for o in outs if o["connected"]))
    if DISP["sig"] is None:
        DISP["sig"] = sig
        if len(sig) > 1 and profile_flag("auto_display"):
            apply_display_mode(profile_get().get("display_mode", "mirror"))
        return
    if sig != DISP["sig"]:
        DISP["sig"] = sig
        if profile_flag("auto_display"):
            time.sleep(1.5)
            apply_display_mode(profile_get().get("display_mode", "mirror"))


# ───────────────────────── Bluetooth ─────────────────────────
BT_JOB = {"state": "idle", "msg": "", "passkey": "", "mac": ""}
BT_SCAN = {"until": 0.0}
MAC = re.compile(r"^[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}$")


def bt_available():
    return run(["bluetoothctl", "show"], 5)[0] == 0 and "Controller" in run(["bluetoothctl", "show"], 5)[1]


def bt_info(mac):
    c, o = run(["bluetoothctl", "info", mac], 5)
    d = {"mac": mac, "name": "", "paired": False, "connected": False, "trusted": False, "icon": ""}
    for l in o.splitlines():
        l = l.strip()
        if l.startswith("Name:"):
            d["name"] = l[5:].strip()
        elif l.startswith("Alias:") and not d["name"]:
            d["name"] = l[6:].strip()
        elif l.startswith("Paired:"):
            d["paired"] = l.endswith("yes")
        elif l.startswith("Connected:"):
            d["connected"] = l.endswith("yes")
        elif l.startswith("Trusted:"):
            d["trusted"] = l.endswith("yes")
        elif l.startswith("Icon:"):
            d["icon"] = l[5:].strip()
    return d


def bt_state(with_devices=True):
    c, o = run(["bluetoothctl", "show"], 5)
    if c != 0 or "Controller" not in o:
        return {"available": False, "powered": False, "devices": [], "scanning": False}
    powered = re.search(r"Powered:\s*yes", o) is not None
    st = {"available": True, "powered": powered, "scanning": time.time() < BT_SCAN["until"], "devices": []}
    if with_devices and powered:
        devs = []
        for l in run(["bluetoothctl", "devices"], 5)[1].splitlines():
            m = re.match(r"^Device ([0-9A-Fa-f:]{17}) (.*)$", l.strip())
            if m:
                devs.append((m.group(1), m.group(2)))
        for mac, nm in devs[:30]:
            i = bt_info(mac)
            i["name"] = i["name"] or nm
            if re.fullmatch(r"([0-9A-Fa-f]{2}[-:]){5}[0-9A-Fa-f]{2}", i["name"]) and not i["paired"]:
                continue  # устройства без имени не показываем
            st["devices"].append(i)
        st["devices"].sort(key=lambda d: (not d["connected"], not d["paired"], d["name"].lower()))
    return st


def bt_brief():
    c, o = run(["bluetoothctl", "show"], 4)
    if c != 0 or "Controller" not in o:
        return {"available": False, "powered": False, "connected": []}
    powered = re.search(r"Powered:\s*yes", o) is not None
    names = []
    if powered:
        for l in run(["bluetoothctl", "devices", "Connected"], 4)[1].splitlines():
            m = re.match(r"^Device ([0-9A-Fa-f:]{17}) (.*)$", l.strip())
            if m:
                names.append(m.group(2))
    return {"available": True, "powered": powered, "connected": names}


def bt_power(on):
    if on:
        run(["rfkill", "unblock", "bluetooth"], 5)
        run(["bluetoothctl", "power", "on"], 8)
    else:
        run(["bluetoothctl", "power", "off"], 8)
    return bt_state()


def bt_scan_start():
    st = bt_state(False)
    if not st["powered"]:
        bt_power(True)
    if time.time() < BT_SCAN["until"]:
        return
    BT_SCAN["until"] = time.time() + 16
    try:
        subprocess.Popen(["bluetoothctl", "--timeout", "15", "scan", "on"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        BT_SCAN["until"] = 0


def bt_pair_job(mac):
    BT_JOB.update(state="running", msg="Соединяюсь…", passkey="", mac=mac)
    try:
        p = subprocess.Popen(["bluetoothctl", "--agent", "KeyboardDisplay"], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    except OSError as e:
        BT_JOB.update(state="error", msg="bluetoothctl недоступен: %s" % e)
        return
    killer = threading.Timer(90, p.kill)
    killer.start()

    def send(s):
        try:
            p.stdin.write(s + "\n")
            p.stdin.flush()
        except Exception:
            pass

    paired = connected = failed = False
    try:
        send("default-agent")
        send("pair " + mac)
        for raw in p.stdout:
            line = ANSI.sub("", raw).strip()
            low = line.lower()
            m = re.search(r"(?:passkey|pin code):?\s*(\d{4,6})", line, re.I)
            if m and "confirm" not in low:
                BT_JOB["passkey"] = m.group(1)
                BT_JOB["msg"] = "Введи на устройстве код %s и нажми Enter" % m.group(1)
            if "confirm passkey" in low or "request confirmation" in low or "authorize service" in low or "request authorization" in low:
                m2 = re.search(r"(\d{6})", line)
                if m2:
                    BT_JOB["passkey"] = m2.group(1)
                send("yes")
            if "enter pin code" in low:
                send("0000")
            if "pairing successful" in low:
                paired = True
                BT_JOB["msg"] = "Подключаю…"
                send("trust " + mac)
                send("connect " + mac)
            if "connection successful" in low:
                connected = True
                break
            if "failed to pair" in low or "authentication failed" in low or "authentication canceled" in low or "not available" in low and "device" in low:
                failed = True
                break
            if paired and "failed to connect" in low:
                failed = True
                break
    finally:
        send("quit")
        killer.cancel()
        try:
            p.kill()
        except Exception:
            pass
    if connected:
        BT_JOB.update(state="done", msg="Устройство подключено", passkey="")
    elif paired:
        BT_JOB.update(state="done", msg="Устройство сопряжено, но подключиться не удалось. Нажми «Подключить».", passkey="")
    else:
        BT_JOB.update(state="error", msg="Не удалось соединиться. Включи режим сопряжения на устройстве и попробуй снова.", passkey="")


def bt_action(action, mac):
    if not MAC.match(mac or ""):
        return {"ok": False, "detail": "неверный адрес"}
    if action == "pair":
        if BT_JOB["state"] == "running":
            return {"ok": True}
        threading.Thread(target=bt_pair_job, args=(mac,), daemon=True).start()
        return {"ok": True}
    cmd = {"connect": ["bluetoothctl", "connect", mac], "disconnect": ["bluetoothctl", "disconnect", mac],
           "remove": ["bluetoothctl", "remove", mac], "trust": ["bluetoothctl", "trust", mac]}.get(action)
    if not cmd:
        return {"ok": False, "detail": "неизвестное действие"}
    c, o = run(cmd, 25)
    return {"ok": c == 0 and "Failed" not in o, "detail": o.strip()[-160:]}


# ───────────────────────── принтеры ─────────────────────────
PRN = "/usr/local/sbin/amici-printer"


def printers_state():
    c, o = run(["lpstat", "-p", "-d"], 8)
    if c != 0 and "scheduler" in o.lower():
        return {"available": False, "printers": [], "detail": "служба печати не запущена"}
    uris = {}
    for l in run(["lpstat", "-v"], 8)[1].splitlines():
        m = re.match(r"^device for (\S+): (.*)$", l.strip())
        if m:
            uris[m.group(1)] = m.group(2)
    jobs = {}
    for l in run(["lpstat", "-o"], 8)[1].splitlines():
        m = re.match(r"^(\S+)-\d+\s", l)
        if m:
            jobs[m.group(1)] = jobs.get(m.group(1), 0) + 1
    default = ""
    pr = []
    for l in o.splitlines():
        m = re.match(r"^system default destination: (\S+)", l.strip())
        if m:
            default = m.group(1)
        m = re.match(r"^printer (\S+) (.*)$", l.strip())
        if m:
            rest = m.group(2)
            state = "печатает" if "now printing" in rest else ("отключён" if "disabled" in rest else "готов")
            pr.append({"name": m.group(1), "state": state, "enabled": "disabled" not in rest,
                       "uri": uris.get(m.group(1), ""), "jobs": jobs.get(m.group(1), 0)})
    for p in pr:
        p["default"] = p["name"] == default
    return {"available": True, "printers": pr, "default": default}


def printer_options(name):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name or ""):
        return []
    out = []
    for l in run(["lpoptions", "-p", name, "-l"], 10)[1].splitlines():
        m = re.match(r"^([^/:]+)/([^:]*):\s*(.*)$", l)
        if not m:
            continue
        choices, cur = [], ""
        for ch in m.group(3).split():
            if ch.startswith("*"):
                ch = ch[1:]
                cur = ch
            choices.append(ch)
        if len(choices) > 1:
            out.append({"key": m.group(1), "label": m.group(2).strip() or m.group(1), "choices": choices[:40], "current": cur})
    return out[:14]


def printer_discover():
    c, o = sh(["sudo", "-n", PRN, "discover"], 60)
    found = []
    for l in o.splitlines():
        m = re.match(r"^(network|direct) (\S+)(?: \"([^\"]*)\")?", l.strip())
        if not m:
            continue
        uri = m.group(2)
        if uri in ("ipp", "ipps", "socket", "lpd", "dnssd", "usb", "hp"):
            continue
        label = uri
        mm = re.match(r"^dnssd://([^/._]+(?:%20[^/._]+)*)", uri)
        if mm:
            label = mm.group(1).replace("%20", " ")
        found.append({"uri": uri, "kind": m.group(1), "label": label})
    # убираем дубли, оставляем dnssd-адреса (они устойчивее)
    seen, res = set(), []
    for f in sorted(found, key=lambda x: (not x["uri"].startswith("dnssd"), x["label"])):
        if f["label"] in seen:
            continue
        seen.add(f["label"])
        res.append(f)
    return res[:30]


def printer_action(b):
    act = b.get("action")
    name = re.sub(r"[^A-Za-z0-9_-]", "_", str(b.get("name", "")))[:60]
    if act == "add":
        cmd = ["sudo", "-n", PRN, "add", name, str(b.get("uri", ""))]
        if b.get("model"):
            cmd.append(str(b["model"]))
    elif act in ("remove", "default", "enable", "disable", "test", "cancel"):
        cmd = ["sudo", "-n", PRN, act, name]
    elif act == "option":
        cmd = ["sudo", "-n", PRN, "option", name, str(b.get("key", "")), str(b.get("value", ""))]
    else:
        return {"ok": False, "detail": "неизвестное действие"}
    c, o = sh(cmd, 90)
    return {"ok": c == 0, "detail": "" if c == 0 else o.strip()[-240:]}


# ───────────────────────── обновления ─────────────────────────
UPD = {"t": 0.0, "data": None}


def updates_info(force=False):
    if not force and UPD["data"] is not None and time.time() - UPD["t"] < 90:
        return UPD["data"]
    c, out = sh(["sudo", "-n", "/usr/local/sbin/amici-update-status"], 400)
    try:
        d = json.loads(out.strip().splitlines()[-1])
    except Exception:
        d = {"version": "?", "updates": 0, "packages": [], "error": "не удалось проверить: %s" % out.strip()[-160:]}
    UPD["t"], UPD["data"] = time.time(), d
    return d


def update_job():
    JOBS["update"] = {"state": "running", "log": ""}
    lines = []
    try:
        p = subprocess.Popen(["sudo", "-n", "/usr/local/sbin/amici-update-now"], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1)
        for raw in p.stdout:
            lines.append(ANSI.sub("", raw).rstrip())
            lines = lines[-60:]
            JOBS["update"]["log"] = "\n".join(lines[-14:])
        p.wait()
        JOBS["update"] = {"state": "done" if p.returncode == 0 else "error", "log": "\n".join(lines[-14:])}
    except Exception as e:
        JOBS["update"] = {"state": "error", "log": str(e)}
    UPD["data"] = None


# ───────────────────────── установленные программы (для меню) ─────────────────────────
APP_DIRS = ["/usr/share/applications", "/usr/local/share/applications", str(Path.home() / ".local/share/applications")]
APP_HIDE_EXEC = {"thunar", "firefox-esr", "firefox", "xfce4-terminal", "calamares", "calamares_polkit", "onboard", "pavucontrol",
                 "nm-connection-editor", "lightdm-gtk-greeter-settings", "xdg-open"}
APP_CATS = [("AudioVideo", "Видео и музыка"), ("Audio", "Видео и музыка"), ("Video", "Видео и музыка"), ("Graphics", "Графика"),
            ("Office", "Офис"), ("Game", "Игры"), ("Network", "Интернет"), ("Development", "Разработка"),
            ("Education", "Обучение"), ("Utility", "Утилиты"), ("System", "Утилиты")]
APPS_CACHE = {"key": None, "items": []}
ICON_CACHE = {}


def _parse_desktop(path):
    ent, on = {}, False
    try:
        for line in open(path, encoding="utf8", errors="replace"):
            line = line.strip()
            if line.startswith("["):
                on = line == "[Desktop Entry]"
                continue
            if on and "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                ent[k.strip()] = v.strip()
    except OSError:
        return None
    return ent


def _exec_args(ent):
    ex = re.sub(r"%[a-zA-Z]", "", (ent.get("Exec") or "").replace("%%", "%%PCT%%")).replace("%%PCT%%", "%")
    try:
        import shlex
        args = shlex.split(ex)
    except ValueError:
        args = ex.split()
    if args and ent.get("Terminal", "").lower() == "true":
        args = ["xfce4-terminal", "-x"] + args
    return args


def desktop_apps():
    key = []
    for d in APP_DIRS:
        try:
            key.append((d, os.stat(d).st_mtime))
        except OSError:
            key.append((d, 0))
    if APPS_CACHE["key"] == key:
        return APPS_CACHE["items"]
    seen, items = set(), []
    for d in reversed(APP_DIRS):   # пользовательские записи перекрывают системные
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        for fn in names:
            if not fn.endswith(".desktop"):
                continue
            ent = _parse_desktop(os.path.join(d, fn))
            if not ent or ent.get("Type", "Application") != "Application":
                continue
            if ent.get("NoDisplay", "").lower() == "true" or ent.get("Hidden", "").lower() == "true":
                continue
            only = [x for x in ent.get("OnlyShowIn", "").split(";") if x]
            if only and "Amici" not in only:
                continue
            if "Amici" in ent.get("NotShowIn", "").split(";"):
                continue
            cats = [x for x in ent.get("Categories", "").split(";") if x]
            if "Settings" in cats or "DesktopSettings" in cats or "Screensaver" in cats:
                continue
            args = _exec_args(ent)
            if not args:
                continue
            base = os.path.basename(args[0] if args[0] != "env" and len(args) < 2 else (args[1] if args[0] == "env" else args[0]))
            if base in APP_HIDE_EXEC or base.startswith("amici-") or fn.startswith(("xfce", "org.xfce", "nm-", "amici-")):
                continue
            cat = "Другое"
            for k, v in APP_CATS:
                if k in cats:
                    cat = v
                    break
            name = ent.get("Name[ru]") or ent.get("Name") or fn[:-8]
            items.append({"id": fn, "name": name, "cat": cat, "icon_name": ent.get("Icon", ""), "args": args})
            seen.add(fn)
    items.sort(key=lambda x: (x["cat"], x["name"].lower()))
    APPS_CACHE["key"], APPS_CACHE["items"] = key, items
    return items


def app_icon_path(name):
    if not name:
        return None
    if name in ICON_CACHE:
        return ICON_CACHE[name]
    found = None
    if name.startswith("/"):
        if os.path.isfile(name) and name.startswith(("/usr/share/", "/usr/local/share/", str(Path.home()))) and name.endswith((".png", ".svg")):
            found = name
    elif re.fullmatch(r"[A-Za-z0-9._+-]+", name):
        for sz in ("64x64", "48x48", "128x128", "96x96", "256x256", "32x32", "scalable"):
            for ext in ("png", "svg"):
                for base in ("/usr/share/icons/hicolor", str(Path.home() / ".local/share/icons/hicolor")):
                    p = "%s/%s/apps/%s.%s" % (base, sz, name, ext)
                    if os.path.isfile(p):
                        found = p
                        break
                if found:
                    break
            if found:
                break
        if not found:
            for ext in ("png", "svg"):
                p = "/usr/share/pixmaps/%s.%s" % (name, ext)
                if os.path.isfile(p):
                    found = p
                    break
    ICON_CACHE[name] = found
    return found


# ───────────────────────── корзина ─────────────────────────
# Корзина стандартная (freedesktop): Thunar при удалении кладёт файлы в ~/.local/share/Trash, там их можно и восстановить.
TRASH_OK = tuple(str(Path.home()) + x for x in ("/",)) + ("/media/", "/mnt/", "/run/media/")


def trash_count():
    try:
        return len(os.listdir(TRASH / "files"))
    except OSError:
        return 0


def trash_empty():
    """Безвозвратно удаляет всё из корзины. Возвращает число удалённых объектов."""
    n = 0
    for sub in ("files", "info"):
        d = TRASH / sub
        if not d.is_dir():
            continue
        for name in os.listdir(d):
            p = d / name
            try:
                if p.is_dir() and not p.is_symlink():
                    shutil.rmtree(p)
                else:
                    p.unlink()
                if sub == "files":
                    n += 1
            except OSError:
                pass
    try:
        (TRASH / "directorysizes").unlink()
    except OSError:
        pass
    return n


def trash_put(uris):
    """Кладёт файлы в корзину (перетащили на значок). Только из домашней папки и со съёмных носителей: системные пути не трогаем."""
    from urllib.parse import unquote
    done, bad = 0, []
    for u in (uris or [])[:200]:
        u = str(u).strip()
        if not u.startswith("file://"):
            continue
        path = os.path.realpath(unquote(urlparse(u).path))
        home = str(Path.home())
        if path == home or str(TRASH) in path or not path.startswith(TRASH_OK) or not os.path.lexists(path):
            bad.append(os.path.basename(path) or path)
            continue
        code, out = sh(["gio", "trash", "--", path], 120)
        if code == 0:
            done += 1
        else:
            bad.append(os.path.basename(path))
    return {"ok": not bad, "done": done, "failed": bad, "count": trash_count()}


def trash_pos():
    try:
        d = json.loads(TRASH_POS.read_text())
        return {"x": int(d["x"]), "y": int(d["y"])}
    except (OSError, ValueError, KeyError, TypeError):
        return None


# ───────────────────────── съёмные устройства: флешки, внешние диски ─────────────────────────
# Показываем только съёмные диски (USB, SD, внешние жёсткие). Системный диск и носитель, с которого загружен live-образ,
# в список не попадают, поэтому извлечь их по ошибке нельзя.
PROTECTED_MP = ("/", "/boot", "/boot/efi", "/usr", "/var", "/home", "/etc", "[SWAP]", "/run/live", "/lib/live", "/cdrom", "/run/initramfs")
EJECTS = {}      # имя диска -> {"state": "running"|"done"|"error", "msg": "..."}
DRIVE_SEEN = set()


def _truthy(v):
    return v in (True, 1, "1", "true")


def _mounts(node):
    m = node.get("mountpoints")
    if m is None:
        m = [node.get("mountpoint")]
    return [x for x in (m or []) if x]


def _protected(node):
    for mp in _mounts(node):
        if mp == "[SWAP]" or any(mp == q or mp.startswith(q + "/") for q in PROTECTED_MP if q != "/") or mp == "/":
            return True
    return any(_protected(c) for c in node.get("children") or [])


def removable_devices():
    code, out = sh(["lsblk", "-J", "-b", "-o", "NAME,PATH,TYPE,RM,HOTPLUG,TRAN,MOUNTPOINTS,LABEL,SIZE,FSTYPE,MODEL,VENDOR,RO"], 10)
    if code != 0:
        return []
    try:
        tree = json.loads(out).get("blockdevices", [])
    except ValueError:
        return []
    res = []
    for d in tree:
        if d.get("type") != "disk" or str(d.get("name", "")).startswith(("loop", "zram", "ram", "nbd", "dm-")):
            continue
        if not (_truthy(d.get("rm")) or _truthy(d.get("hotplug")) or d.get("tran") in ("usb", "mmc")):
            continue
        if _protected(d):
            continue
        parts = []
        for c in d.get("children") or []:
            if c.get("type") not in ("part", "crypt", "lvm"):
                continue
            parts.append({"dev": c.get("path") or "/dev/" + c["name"], "label": c.get("label") or "", "fstype": c.get("fstype") or "",
                          "size": int(c.get("size") or 0), "mount": (_mounts(c) or [""])[0], "ro": _truthy(c.get("ro"))})
        whole_mount = (_mounts(d) or [""])[0]
        if not parts and (d.get("fstype") or whole_mount):   # диск без таблицы разделов, файловая система прямо на нём
            parts.append({"dev": d.get("path") or "/dev/" + d["name"], "label": d.get("label") or "", "fstype": d.get("fstype") or "",
                          "size": int(d.get("size") or 0), "mount": whole_mount, "ro": _truthy(d.get("ro"))})
        model = " ".join(x for x in ((d.get("vendor") or "").strip(), (d.get("model") or "").strip()) if x)
        label = next((x["label"] for x in parts if x["label"]), "")
        name = label or model or ("Диск " + d["name"])
        res.append({"id": d["name"], "dev": d.get("path") or "/dev/" + d["name"], "name": name, "model": model,
                    "size": int(d.get("size") or 0), "tran": d.get("tran") or "", "parts": parts,
                    "mounted": any(x["mount"] for x in parts), "eject": EJECTS.get(d["name"])})
    return res


def _ej(dev_id, state, msg, name=None):
    prev = EJECTS.get(dev_id, {})
    EJECTS[dev_id] = {"state": state, "msg": msg, "name": name or prev.get("name", dev_id), "t": time.time()}


DRV = {"sig": None, "val": []}


def drives_sig():
    """Подпись набора дисков и разделов из /sys и /proc: без запуска программ. Меняется при подключении, отключении и монтировании."""
    try:
        parts = []
        for n in sorted(os.listdir("/sys/block")):
            if n.startswith(("loop", "ram", "zram", "dm-", "nbd")):
                continue
            parts.append((n, tuple(sorted(x for x in os.listdir("/sys/block/" + n) if x.startswith(n)))))
        with open("/proc/self/mountinfo", "rb") as f:
            return (tuple(parts), hash(f.read()))
    except OSError:
        return None


def drives_brief():
    """Для верхней панели: список имён. lsblk запускается только если набор дисков или монтирования изменился. Новое устройство сопровождаем звуком."""
    now = time.time()
    for k in [k for k in EJECTS if EJECTS[k]["state"] != "running" and now - EJECTS[k].get("t", 0) > 25
              and k not in {x["id"] for x in DRV["val"]}]:
        EJECTS.pop(k, None)    # устройство вынули, подтверждение «можно вынимать» показываем ещё 25 секунд
    sig = drives_sig()
    if sig is not None and sig == DRV["sig"]:
        return DRV["val"]
    try:
        ds = removable_devices()
    except Exception:
        return DRV["val"]
    val = [{"id": x["id"], "name": x["name"], "mounted": x["mounted"]} for x in ds]
    ids = {x["id"] for x in val}
    if ids - DRIVE_SEEN:
        play_sound("notify")
    DRIVE_SEEN.clear()
    DRIVE_SEEN.update(ids)
    DRV["sig"], DRV["val"] = sig, val
    return val


def _find_drive(dev_id):
    return next((x for x in removable_devices() if x["id"] == dev_id), None)


def drive_open(dev_id):
    d = _find_drive(dev_id)
    if not d:
        return {"ok": False, "detail": "Устройство не найдено"}
    path = ""
    msgs = []
    for pt in d["parts"]:
        if pt["mount"]:
            path = path or pt["mount"]
            continue
        if not pt["fstype"] or pt["fstype"] in ("swap", "crypto_LUKS", "LVM2_member"):
            continue
        code, out = sh(["udisksctl", "mount", "-b", pt["dev"], "--no-user-interaction"], 40)
        m = re.search(r" at (/.+?)\.?\s*$", out.strip())
        if code == 0 and m:
            path = path or m.group(1)
        else:
            msgs.append(out.strip().splitlines()[-1] if out.strip() else "не удалось подключить")
    if not path:
        return {"ok": False, "detail": msgs[0] if msgs else "На устройстве нет файловой системы, которую можно открыть"}
    try:
        subprocess.Popen(["thunar", path], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        return {"ok": False, "detail": str(e)}
    return {"ok": True}


def eject_job(dev_id):
    try:
        d = _find_drive(dev_id)
        if not d:
            _ej(dev_id, "done", "Можно вынимать")
            return
        for pt in d["parts"]:
            if not pt["mount"]:
                continue
            code, out = sh(["udisksctl", "unmount", "-b", pt["dev"], "--no-user-interaction"], 300)
            if code != 0:
                busy = "busy" in out.lower()
                _ej(dev_id, "error", "Устройство занято: закройте файлы и окна, которые его используют" if busy
                    else (out.strip().splitlines()[-1] if out.strip() else "Не удалось отключить"))
                return
        sh(["sync"], 120)
        sh(["udisksctl", "power-off", "-b", d["dev"], "--no-user-interaction"], 60)
        _ej(dev_id, "done", "Можно вынимать")
        play_sound("notify")
    except Exception as e:
        _ej(dev_id, "error", str(e))


def drive_eject(dev_id):
    d = _find_drive(dev_id)
    if not d:
        return {"ok": False, "detail": "Устройство не найдено"}
    if EJECTS.get(dev_id, {}).get("state") == "running":
        return {"ok": True}
    _ej(dev_id, "running", "Отключаю…", d["name"])
    threading.Thread(target=eject_job, args=(dev_id,), daemon=True).start()
    return {"ok": True}


def drives_all():
    ds = removable_devices()
    ids = {x["id"] for x in ds}
    for k, v in EJECTS.items():   # только что извлечённые: устройства в системе уже нет, но подтверждение ещё нужно
        if k not in ids and v["state"] in ("done", "error"):
            ds.append({"id": k, "name": v.get("name", k), "model": "", "size": 0, "tran": "", "parts": [], "mounted": False, "gone": True, "eject": v})
    return ds


# ───────────────────────── статус для верхней панели ─────────────────────────
STATUS = {}
MEDIA = {"seq": 0, "action": "", "who": "", "poll": 0.0}


PLAYERS = {"vlc", "mpv", "celluloid", "totem", "smplayer", "mplayer", "ffplay", "parole", "haruna", "kodi", "kaffeine", "dragon"}
QUIET = {"on": False}


def players_running():
    """Запущен ли видеоплеер (просмотр /proc без запуска программ). Пока идёт видео, фоновые опросы почти замолкают."""
    try:
        for d in os.listdir("/proc"):
            if d.isdigit():
                try:
                    with open("/proc/%s/comm" % d) as f:
                        if f.read().strip() in PLAYERS:
                            return True
                except OSError:
                    pass
    except OSError:
        pass
    return False


def status_loop():
    n = 0
    while True:
        q = False
        try:
            q = players_running()
            QUIET["on"] = q
            st = {"battery": get_battery(), "t": time.time()}
            if not q:   # пока идёт видео, программы (wpctl, ip, bluetoothctl) не запускаем: каждый запуск мешает плееру на слабом процессоре
                if n % 2 == 0 or "volume" not in STATUS:
                    st["volume"] = get_volume()
                if n % 5 == 0 or "net" not in STATUS:   # сеть и Bluetooth: раз в 40 секунд
                    st["net"] = get_net()
                    st["bt"] = bt_brief()
            st["drives"] = drives_brief()
            STATUS.update(st)
        except Exception:
            pass
        n += 1
        time.sleep(12 if q else 8)


def kbd_current():
    if not kbd:
        return {"current": "", "layouts": []}
    try:
        lay = kbd.active_layouts()
        g = kbd.group()
        return {"current": lay[g] if g < len(lay) else (lay[0] if lay else ""), "layouts": lay}
    except Exception:
        return {"current": "", "layouts": []}


def power_loop():
    n = 0
    while True:
        try:
            if power and not QUIET["on"]:   # во время видео не трогаем X (xset, xprintidle): это даёт микрозависания
                if n % 60 == 0:  # раз в 10 минут подтверждаем таймеры экрана (на случай, если их кто-то сбросил)
                    power.apply()
                power.suspend_step(bool(DISP.get("hdmi")))
        except Exception:
            pass
        n += 1
        time.sleep(10)


def hw_loop():
    while True:
        for fn in (display_step, audio_step):
            try:
                fn()
            except Exception:
                pass
        time.sleep(3)


YTC = {}


def yt_stream(vid):
    vid = re.sub(r"[^A-Za-z0-9_-]", "", vid or "")[:20]
    if len(vid) < 6:
        return {"ok": False, "detail": "неверный id"}
    hit = YTC.get(vid)
    if hit and time.time() - hit[1] < 1500:
        return {"ok": True, "url": hit[0]}
    exe = "/usr/local/bin/yt-dlp" if os.path.exists("/usr/local/bin/yt-dlp") else "yt-dlp"
    try:
        r = subprocess.run([exe, "-f", "bestaudio[ext=m4a]/bestaudio/best", "-g", "--no-playlist", "--no-warnings",
                            "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, timeout=60, env=ENV_C)
    except FileNotFoundError:
        return {"ok": False, "detail": "yt-dlp не установлен"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "detail": "YouTube долго не отвечает"}
    url = (r.stdout.strip().splitlines() or [""])[0]
    if r.returncode == 0 and url.startswith("http"):
        YTC[vid] = (url, time.time())
        return {"ok": True, "url": url}
    err = (r.stderr.strip().splitlines() or ["ошибка"])[-1][:200]
    return {"ok": False, "detail": err}


AUD_DIR = Path("/tmp/amici-audio")
AUD_LOCKS = {}
AUD_MIME = {".m4a": "audio/mp4", ".mp4": "audio/mp4", ".webm": "audio/webm", ".opus": "audio/ogg", ".ogg": "audio/ogg", ".mp3": "audio/mpeg"}


def yt_file(vid, download=True):
    """Скачивает звук песни целиком (yt-dlp на этом компьютере) и держит копию: так трек не обрывается и по нему можно перематывать."""
    vid = re.sub(r"[^A-Za-z0-9_-]", "", vid or "")[:20]
    if len(vid) < 6:
        return None, "неверный id"
    AUD_DIR.mkdir(parents=True, exist_ok=True)

    def found():
        hits = [f for f in AUD_DIR.glob(vid + ".*") if f.suffix not in (".part", ".ytdl", ".temp") and f.stat().st_size > 10000]
        hits.sort(key=lambda f: f.suffix != ".mp3")  # готовый mp3 важнее исходного файла
        return hits[0] if hits else None
    f = found()
    if f or not download:
        return f, "" if f else "нет файла"
    lock = AUD_LOCKS.setdefault(vid, threading.Lock())
    with lock:
        f = found()
        if f:
            return f, ""
        exe = "/usr/local/bin/yt-dlp" if os.path.exists("/usr/local/bin/yt-dlp") else "yt-dlp"
        try:
            r = subprocess.run([exe, "-f", "bestaudio[ext=m4a]/bestaudio", "-o", str(AUD_DIR / "%(id)s.%(ext)s"), "--no-playlist",
                                "--no-warnings", "--http-chunk-size", "10M", "https://www.youtube.com/watch?v=" + vid],
                               capture_output=True, text=True, timeout=180, env=ENV_C)
        except FileNotFoundError:
            return None, "yt-dlp не установлен"
        except subprocess.TimeoutExpired:
            return None, "YouTube слишком медленно отдаёт трек"
        f = found()
        if f and f.suffix != ".mp3" and shutil.which("ffmpeg"):
            # исходный файл YouTube (DASH) проигрыватель иногда читает только в начале и обрывает трек: делаем обычный mp3 целиком
            tmp = AUD_DIR / (vid + ".mp3.part")
            try:
                c = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-vn", "-c:a", "libmp3lame", "-b:a", "192k", "-f", "mp3", str(tmp)],
                                   capture_output=True, text=True, timeout=240)
                if c.returncode == 0 and tmp.exists() and tmp.stat().st_size > 10000:
                    os.replace(tmp, AUD_DIR / (vid + ".mp3"))
                    f.unlink()
                    f = AUD_DIR / (vid + ".mp3")
            except (subprocess.TimeoutExpired, OSError):
                pass
            try:
                tmp.unlink()
            except OSError:
                pass
        if f:
            old = sorted(AUD_DIR.glob("*.*"), key=lambda x: x.stat().st_mtime)
            for x in old[:-40]:
                try:
                    x.unlink()
                except OSError:
                    pass
            return f, ""
        return None, (r.stderr.strip().splitlines() or ["ошибка yt-dlp"])[-1][:200]


def diag():
    out = {}
    for name, cmd in (("route", ["ip", "route", "show", "default"]), ("nmcli_dev", ["nmcli", "-t", "-f", "TYPE,STATE,CONNECTION", "dev"]),
                      ("wireless", ["cat", "/proc/net/wireless"]), ("power", ["ls", "/sys/class/power_supply"]),
                      ("rfkill", ["rfkill", "list"]), ("yt-dlp", ["yt-dlp", "--version"]), ("picom", ["pgrep", "-x", "picom"])):
        out[name] = run(cmd, 6)[1].strip()[-400:]
    out["net"] = get_net(); out["battery"] = get_battery()
    out["audio_sinks"] = [dict(name=x["name"], hdmi=x["hdmi"], available=x["available"], default=x["default"]) for x in sinks()]
    out["audio_cards"] = [dict(card=e[0], active=e[1], profiles=[(p["name"], p.get("available"), p.get("priority")) for p in e[2] if "hdmi" in p["name"].lower() or "analog" in p["name"].lower()]) for e in card_profiles()]
    out["audio_env"] = {k: audio_env().get(k) for k in ("XDG_RUNTIME_DIR", "PULSE_SERVER", "DBUS_SESSION_BUS_ADDRESS")}
    out["pactl_info"] = arun(["pactl", "info"])[1].strip()[:300]
    out["wpctl_status"] = arun(["wpctl", "status"])[1].strip()[:500]
    out["pw_dump_bytes"] = len(arun(["pw-dump"], 10)[1])
    out["audio_state"] = dict(AUDIO, video_hdmi=DISP.get("hdmi"))
    try:
        out["audio_log"] = open("/tmp/amici-audio.log").read()[-800:]
    except OSError:
        out["audio_log"] = ""
    return out


def open_url(url):
    u = urlparse(url)
    host = (u.hostname or "").lower()
    ok = u.scheme in ("http", "https") and (host in ("youtu.be", "youtube.com", "www.youtube.com", "music.youtube.com", "m.youtube.com") or host == site_host())
    if not ok:
        return False
    subprocess.Popen(["firefox-esr", url], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def play_video(url):
    u = urlparse(url)
    if u.scheme not in ("http", "https") or (u.hostname or "").lower() != site_host():
        return False
    try:
        subprocess.Popen(["mpv", "--force-window=immediate", "--keep-open=yes", "--ontop", "--title=Amici", "--", url],
                         start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True


def time_info(with_zones=False):
    c, o = run(["timedatectl", "show"], 5)
    d = dict(l.split("=", 1) for l in o.splitlines() if "=" in l)
    now = time.time()
    lt = time.localtime(now)
    info = {"epoch": int(now), "offset": lt.tm_gmtoff or 0, "tz": d.get("Timezone", ""), "ntp": d.get("NTP") == "yes",
            "synced": d.get("NTPSynchronized") == "yes", "ntp_available": d.get("CanNTP") == "yes"}
    p = profile_get()
    info["clock24"] = p.get("clock24", True) is not False
    info["clock_date"] = p.get("clock_date", True) is not False
    if with_zones:
        zc, zo = run(["timedatectl", "list-timezones"], 8)
        info["zones"] = [z for z in zo.split() if re.fullmatch(r"[A-Za-z0-9_+/-]+", z)] if zc == 0 else []
    return info


def time_action(b):
    act = b.get("action")
    if act == "set-time":
        cmd = ["sudo", "-n", "/usr/local/sbin/amici-time", "set-time", "%s %s" % (str(b.get("date", "")), str(b.get("time", "")))]
    elif act == "set-ntp":
        cmd = ["sudo", "-n", "/usr/local/sbin/amici-time", "set-ntp", "on" if b.get("on") else "off"]
    elif act == "set-timezone":
        cmd = ["sudo", "-n", "/usr/local/sbin/amici-time", "set-timezone", str(b.get("tz", ""))]
    else:
        return {"ok": False, "detail": "неизвестное действие"}
    c, o = sh(cmd, 40)
    return dict(time_info(), ok=c == 0, detail="" if c == 0 else o.strip()[-200:])


def power_info():
    if not power:
        return {"ok": False}
    c = power.cfg()
    c["lid"] = power.lid_current()
    c["idle_ok"] = power.idle_ms() is not None
    c["ok"] = True
    return c


def power_save(b):
    if not power:
        return {"ok": False}
    old = power.cfg()
    new = dict(old)
    if to_int(b.get("screen_off"), -1) in power.SCREEN:
        new["screen_off"] = to_int(b["screen_off"])
    if to_int(b.get("suspend"), -1) in power.SUSPEND:
        new["suspend"] = to_int(b["suspend"])
    err = ""
    if b.get("lid") in ("suspend", "ignore"):
        new["lid"] = b["lid"]
        if b["lid"] != power.lid_current():
            c, o = sh(["sudo", "-n", "/usr/local/sbin/amici-power", "lid", b["lid"]], 30)
            if c != 0:
                err = "не удалось изменить действие крышки: %s" % o.strip()[-120:]
                new["lid"] = old["lid"]
    pr = profile_get()
    pr["power"] = {k: new[k] for k in ("screen_off", "suspend", "lid")}
    CFG.mkdir(parents=True, exist_ok=True)
    PROFILE.write_text(json.dumps(pr, ensure_ascii=False))
    power.apply(new)
    r = power_info()
    r["detail"] = err
    return r


def to_int(v, d=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return d


OSK = {"visible": False}


def kbd_count():
    """Сколько физических клавиатур подключено (по /proc/bus/input/devices): у настоящей есть светодиоды и EV=120013."""
    try:
        txt = open("/proc/bus/input/devices", encoding="utf8", errors="replace").read()
    except Exception:
        return None
    n = 0
    for blk in txt.strip().split("\n\n"):
        h = re.search(r"H: Handlers=(.*)", blk)
        b = re.search(r"B: EV=(\w+)", blk)
        if h and b and " kbd" in " " + h.group(1) and "leds" in h.group(1) and b.group(1).lower() == "120013":
            n += 1
    return n


def osk_watch():
    """Клавиатуру отсоединили: показываем экранную. Подключили обратно: прячем."""
    last = kbd_count()
    while True:
        time.sleep(2)
        n = kbd_count()
        if n is None:
            continue
        try:
            auto = profile_get().get("osk_auto") is not False
        except Exception:
            auto = True
        if last is not None and auto:
            if last > 0 and n == 0:
                OSK["visible"] = True
            elif last == 0 and n > 0:
                OSK["visible"] = False
        last = n


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, obj, ctype="application/json"):
        raw = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text/") or ctype == "application/json" else ""))
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def send_file(self, f):
        size = f.stat().st_size
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            try:
                start = int(a) if a else max(0, size - int(b))
                end = min(size - 1, int(b)) if (a and b) else size - 1
                code = 206
            except ValueError:
                start, end, code = 0, size - 1, 200
        if start > end or start >= size:
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % size)
            self.end_headers()
            return
        self.send_response(code)
        self.send_header("Content-Type", AUD_MIME.get(f.suffix, "application/octet-stream"))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(end - start + 1))
        if code == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()
        try:
            with open(f, "rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def host_ok(self):
        return self.headers.get("Host", "") in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            return {"_too_big": True}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def do_GET(self):
        if not self.host_ok():
            return self.send(403, {"detail": "forbidden"})
        p = self.path.split("?")[0]
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        if p == "/ping":
            return self.send(200, {"ok": True})
        if p.startswith("/ui/"):
            f = (UI / p[4:]).resolve()
            if UI.resolve() not in f.parents or not f.is_file():
                return self.send(404, {"detail": "not found"})
            return self.send(200, f.read_bytes(), CT.get(f.suffix, "application/octet-stream"))
        if p == "/api/osk":
            return self.send(200, {"visible": OSK["visible"], "auto": profile_get().get("osk_auto") is not False,
                                   "keys": shutil.which("xdotool") is not None})
        if p == "/api/glass":
            pr = profile_get()
            try:
                apps = Path("/tmp/amici-glass-apps").read_text().strip() == "1"
            except Exception:
                apps = False
            running = subprocess.run(["pgrep", "-x", "picom"], capture_output=True).returncode == 0
            return self.send(200, {"enabled": pr.get("glass") is not False, "blur": int(pr.get("glass_blur") or 2), "active": running, "apps": apps,
                                   "available": shutil.which("picom") is not None, "forced_off": (CFG / "noglass").exists()})
        if p == "/api/hw":
            if not HW.exists():
                sh(["sudo", "-n", "/usr/local/sbin/amici-hw-scan"])
            return self.send(200, json.loads(HW.read_text()) if HW.exists() else {"items": [], "unknown": []})
        if p == "/api/updates":
            return self.send(200, updates_info(q.get("force") == "1"))
        if p == "/api/updates/job":
            return self.send(200, JOBS.get("update", {"state": "idle", "log": ""}))
        if p == "/api/profile":
            return self.send(200, profile_get())
        if p == "/api/me":
            c, d = remote("GET", "/users/me/")
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/friends":
            c, d = remote("GET", "/friends/")
            return self.send(200 if c == 200 else 401, d)
        if p == "/wp/custom.png":
            if CUSTOM_WP.is_file():
                b = CUSTOM_WP.read_bytes()
                return self.send(200, b, "image/png" if b[:4] == b"\x89PNG" else "image/jpeg")
            return self.send(404, {"detail": "not found"})
        if p.startswith("/wp/"):
            n = p[4:].replace(".png", "")
            f = Path("/usr/share/backgrounds/amici/%s.png" % n)
            if n in WALLS and f.is_file():
                return self.send(200, f.read_bytes(), "image/png")
            return self.send(404, {"detail": "not found"})
        if p == "/api/feedpanel":
            return self.send(200, dict(FEEDP))
        if p == "/api/menu":
            return self.send(200, {"open": MENU["open"]})
        if p == "/api/quick":
            return self.send(200, {"open": QUICK["open"]})
        if p == "/api/eject":
            return self.send(200, {"open": EJECT["open"]})
        if p == "/api/trash":
            return self.send(200, {"count": trash_count(), "pos": trash_pos()})
        if p == "/api/drives":
            return self.send(200, {"drives": drives_all()})
        if p == "/api/state":
            c = cmdline()
            return self.send(200, {"live": "boot=live" in c, "install": "amici.install" in c, "site": api_base().rsplit("/api/", 1)[0],
                                   "compositor": subprocess.run(["pgrep", "-x", "picom"], capture_output=True).returncode == 0})
        if p == "/api/status":
            d = dict(STATUS)
            d["kbd"] = kbd_current()
            d["osk"] = OSK["visible"]
            d["quiet"] = QUIET["on"]
            d["trash"] = trash_count()
            return self.send(200, d)
        if p == "/api/stickers":
            return self.send(200, json.loads(STICKERS.read_text()) if STICKERS.exists() else {"items": []})
        if p == "/api/wifi":
            return self.send(200, wifi_list())
        if p == "/api/feed":
            c, d = remote("GET", "/feed/?page=%d" % max(1, to_int(q.get("page"), 1)), timeout=20)
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/post/comments":
            c, d = remote("GET", "/posts/%d/comments/?page=%d&page_size=30" % (to_int(q.get("id")), max(1, to_int(q.get("page"), 1))))
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/sinks":
            return self.send(200, {"sinks": sinks()})
        if p == "/api/volume":
            return self.send(200, get_volume())
        if p == "/api/brightness":
            return self.send(200, get_brightness())
        if p == "/api/battery":
            return self.send(200, get_battery())
        if p == "/api/net":
            return self.send(200, get_net())
        if p == "/api/about":
            return self.send(200, about())
        if p == "/api/store":
            return self.send(200, {"items": store_items()})
        if p == "/api/apps":
            return self.send(200, {"items": [{"id": x["id"], "name": x["name"], "cat": x["cat"], "icon": bool(app_icon_path(x["icon_name"]))}
                                             for x in desktop_apps()]})
        if p == "/api/appicon":
            it = next((x for x in desktop_apps() if x["id"] == q.get("id")), None)
            f = app_icon_path(it["icon_name"]) if it else None
            if not f:
                return self.send(404, {"detail": "not found"})
            return self.send(200, Path(f).read_bytes(), CT.get(Path(f).suffix, "application/octet-stream"))
        if p == "/api/chats":
            c, d = remote("GET", "/chats/")
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/thread":
            kind = "group" if q.get("type") == "group" else "private"
            c, d = remote("GET", "/chats/%s/%d/" % (kind, to_int(q.get("id"))))
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/user":
            c, d = remote("GET", "/users/%d/" % to_int(q.get("id")))
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/userposts":
            c, d = remote("GET", "/posts/user/%d/" % to_int(q.get("id")))
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/playlists":
            c, d = remote_all("/playlists/my/")
            return self.send(200 if c == 200 else 401, {"results": d} if c == 200 else d)
        if p == "/api/music/audio":
            vid = re.sub(r"[^A-Za-z0-9_-]", "", q.get("video_id", ""))[:20]
            c, d = remote("GET", "/music/audio-url/?video_id=" + quote(vid), timeout=45)
            return self.send(200 if c == 200 else (c or 502), d)
        if p == "/api/music/prepare":
            f, err = yt_file(q.get("video_id", ""))
            return self.send(200, {"ok": bool(f), "detail": err})
        if p == "/api/music/file":
            f, err = yt_file(q.get("video_id", ""))
            if not f:
                return self.send(404, {"detail": err})
            return self.send_file(f)
        if p == "/api/music/stream":
            return self.send(200, yt_stream(q.get("video_id", "")))
        if p == "/api/time":
            return self.send(200, time_info(q.get("zones") == "1"))
        if p == "/api/powercfg":
            return self.send(200, power_info())
        if p == "/api/diag":
            return self.send(200, diag())
        if p == "/api/media":
            MEDIA["poll"] = time.time()
            return self.send(200, {"seq": MEDIA["seq"], "action": MEDIA["action"], "who": MEDIA["who"]})
        if p == "/api/kbd":
            return self.send(200, kbd.state() if kbd else {"layouts": [], "all": [], "toggles": []})
        if p == "/api/displays":
            return self.send(200, displays_info())
        if p == "/api/bt":
            return self.send(200, bt_state())
        if p == "/api/bt/job":
            return self.send(200, BT_JOB)
        if p == "/api/printers":
            return self.send(200, printers_state())
        if p == "/api/printers/options":
            return self.send(200, {"options": printer_options(q.get("name", ""))})
        if p == "/api/printers/discover":
            return self.send(200, {"found": printer_discover()})
        if p == "/api/printers/models":
            qq = re.sub(r"[^A-Za-z0-9 ._+-]", "", q.get("q", ""))[:60]
            if len(qq) < 2:
                return self.send(200, {"models": []})
            c, o = sh(["sudo", "-n", PRN, "models", qq], 70)
            ms = []
            for l in o.splitlines():
                parts = l.split(None, 1)
                if len(parts) == 2:
                    ms.append({"id": parts[0], "name": parts[1]})
            return self.send(200, {"models": ms})
        return self.send(404, {"detail": "not found"})

    def do_POST(self):
        # защита от запросов с чужих сайтов: нужен свой заголовок и правильный Host
        if not self.host_ok() or self.headers.get("X-Amici-Local") != "1":
            return self.send(403, {"detail": "forbidden"})
        p, b = self.path.split("?")[0], self.body()
        if b.get("_too_big"):
            return self.send(413, {"ok": False, "detail": "файл слишком большой"})
        CFG.mkdir(parents=True, exist_ok=True)
        if p == "/api/profile":
            old = profile_get()
            for k in ("keyboard", "clock24", "clock_date", "power", "glass", "glass_blur", "ui_scale", "osk_auto"):  # служебные поля не затираем окнами, которые о них не знают
                if k not in b and k in old:
                    b[k] = old[k]
            PROFILE.write_text(json.dumps(b, ensure_ascii=False))
            apply_profile()
            if b.get("dock_hide") != old.get("dock_hide"):
                subprocess.Popen(["sh", "-c", "/usr/local/bin/amici-openbox-setup; openbox --reconfigure"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return self.send(200, {"ok": True})
        if p == "/api/hw/fix":
            sh(["sudo", "-n", "/usr/local/sbin/amici-hw-fix"])
            return self.send(200, json.loads(HW.read_text()) if HW.exists() else {})
        if p == "/api/updates/install":
            if JOBS.get("update", {}).get("state") != "running":
                threading.Thread(target=update_job, daemon=True).start()
            return self.send(200, {"ok": True})
        if p == "/api/login":
            c, d = remote("POST", "/auth/login/", {"username": b.get("username", ""), "password": b.get("password", "")}, auth=False)
            if c == 200 and d.get("token"):
                TOKEN.write_text(d["token"]); os.chmod(TOKEN, 0o600)
                return self.send(200, {"ok": True, "user": d.get("user", {})})
            return self.send(401, {"ok": False, "detail": d.get("detail") or d.get("error") or "не удалось войти"})
        if p == "/api/register":
            data = {k: b.get(k, "") for k in ("username", "email", "password", "password2")}
            data["first_name"] = data["last_name"] = ""
            c, d = remote("POST", "/auth/register/", data, auth=False)
            if c == 201 and d.get("token"):
                TOKEN.write_text(d["token"]); os.chmod(TOKEN, 0o600)
                return self.send(200, {"ok": True, "user": d.get("user", {})})
            if c == 0:
                return self.send(200, {"ok": False, "errors": {"detail": [d.get("detail", "нет связи с сервером")]}})
            return self.send(200, {"ok": False, "errors": d})
        if p == "/api/logout":
            TOKEN.unlink(missing_ok=True)
            return self.send(200, {"ok": True})
        if p == "/api/sync":
            local = profile_get()
            if b.get("direction") == "pull":
                c, d = remote("GET", "/users/me/os-profile/")
                if c == 200 and d.get("data"):
                    merged = dict(d["data"])
                    # обои, выбранные на этом компьютере, и раскладка остаются только здесь
                    for k in ("wallpaper_local", "keyboard", "display_mode", "auto_display", "dock_hide", "power", "glass", "glass_blur", "ui_scale", "osk_auto"):
                        if local.get(k) is not None:
                            merged[k] = local[k]
                    PROFILE.write_text(json.dumps(merged, ensure_ascii=False))
                    apply_profile()
                    return self.send(200, {"ok": True, "data": merged})
                return self.send(200, {"ok": False, "detail": "на сервере профиля пока нет"})
            payload = {k: v for k, v in local.items() if k not in ("wallpaper_local", "keyboard", "display_mode", "auto_display", "dock_hide", "power", "glass", "glass_blur", "ui_scale", "osk_auto")}
            c, d = remote("PUT", "/users/me/os-profile/", {"data": payload})
            return self.send(200, {"ok": c == 200, "detail": d.get("detail", "")})
        if p == "/api/osk":
            act = b.get("action")
            OSK["visible"] = (not OSK["visible"]) if act == "toggle" else (act == "show")
            return self.send(200, {"visible": OSK["visible"]})
        if p == "/api/osk/key":
            k = str(b.get("key", ""))
            if not re.match(r"^[A-Za-z0-9_]{1,24}$", k) or not shutil.which("xdotool"):
                return self.send(400, {"ok": False})
            subprocess.Popen(["xdotool", "key", k], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return self.send(200, {"ok": True})
        if p == "/api/scale":
            subprocess.Popen(["/usr/local/bin/amici-scale-apply"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return self.send(200, {"ok": True})
        if p == "/api/glass":
            # настройки стекла уже записаны в профиль окном настроек: применяем (picom и при необходимости оболочка)
            subprocess.Popen(["/usr/local/bin/amici-glass-apply"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return self.send(200, {"ok": True})
        if p == "/api/feedpanel":
            act = b.get("action")
            if act == "rect":
                r = b.get("rect") or {}
                try:
                    FEEDP["rect"] = {k: float(r[k]) for k in ("x", "y", "w", "h", "iw")}
                except Exception:
                    pass
                return self.send(200, dict(FEEDP))
            FEEDP["open"] = (not FEEDP["open"]) if act == "toggle" else (act == "open")
            return self.send(200, dict(FEEDP))
        if p == "/api/menu":
            return self.send(200, popup(MENU, b.get("action")))
        if p == "/api/quick":
            return self.send(200, popup(QUICK, b.get("action")))
        if p == "/api/eject":
            return self.send(200, popup(EJECT, b.get("action")))
        if p == "/api/trash":
            act = b.get("action")
            if act == "empty":
                return self.send(200, {"ok": True, "removed": trash_empty(), "count": trash_count()})
            if act == "put":
                return self.send(200, trash_put(b.get("uris")))
            if act == "pos":
                try:
                    TRASH_POS.write_text(json.dumps({"x": int(b["x"]), "y": int(b["y"])}))
                except (OSError, ValueError, KeyError, TypeError):
                    return self.send(400, {"ok": False})
                return self.send(200, {"ok": True})
            if act == "open":
                try:
                    subprocess.Popen(["thunar", "trash:///"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except OSError as e:
                    return self.send(200, {"ok": False, "detail": str(e)})
                return self.send(200, {"ok": True})
            return self.send(400, {"ok": False})
        if p == "/api/drives/open":
            return self.send(200, drive_open(str(b.get("id") or "")))
        if p == "/api/drives/eject":
            return self.send(200, drive_eject(str(b.get("id") or "")))
        if p == "/api/web":
            path = b.get("path", "/")
            if path not in WEB_PATHS:
                return self.send(400, {"detail": "неизвестный раздел"})
            base = api_base().rsplit("/api/", 1)[0]
            try:
                subprocess.Popen(["firefox-esr", base + path], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError as e:
                return self.send(200, {"ok": False, "detail": str(e)})
            return self.send(200, {"ok": True})
        if p == "/api/stickers":
            STICKERS.write_text(json.dumps({"items": b.get("items", [])[:60]}, ensure_ascii=False))
            return self.send(200, {"ok": True})
        if p == "/api/finance":
            # окно «Финансы» ходит на сервер Amici только по путям /finance/…, с токеном профиля
            path, m = str(b.get("p", "")), str(b.get("m", "GET")).upper()
            if m not in ("GET", "POST", "PATCH", "DELETE") or ".." in path or not re.match(r"^/finance/[\w/?=&.%+:,-]*$", path):
                return self.send(400, {"code": 400, "data": {"detail": "неверный запрос"}})
            c, d = remote(m, path, (b.get("b") or {}) if m in ("POST", "PATCH") else None, timeout=30)
            return self.send(200, {"code": c, "data": d})
        if p == "/api/games":
            path, m = str(b.get("p", "")), str(b.get("m", "GET")).upper()
            if m not in ("GET", "POST") or not GAME_PATH.match(path):
                return self.send(400, {"code": 400, "data": {"error": "неверный запрос"}})
            c, d = remote_game(m, path, (b.get("b") or {}) if m == "POST" else None)
            return self.send(200, {"code": c, "data": d})
        if p == "/api/launch":
            app = str(b.get("app") or "")
            if app.startswith("desk:"):
                it = next((x for x in desktop_apps() if x["id"] == app[5:]), None)
                if not it:
                    return self.send(400, {"detail": "программа не найдена"})
                try:
                    subprocess.Popen(it["args"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except OSError as e:
                    return self.send(200, {"ok": False, "detail": str(e)})
                return self.send(200, {"ok": True})
            cmd = APPS.get(b.get("app"))
            if not cmd:
                return self.send(400, {"detail": "неизвестное приложение"})
            try:
                subprocess.Popen(cmd, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError as e:
                return self.send(200, {"ok": False, "detail": str(e)})
            return self.send(200, {"ok": True})
        if p == "/api/power":
            if b.get("action") in ("reboot", "poweroff"):
                play_sound("shutdown")
                subprocess.Popen(["sh", "-c", "sleep 1.6; systemctl %s" % b["action"]])
                return self.send(200, {"ok": True})
            return self.send(400, {"detail": "неверное действие"})
        if p == "/api/wifi/connect":
            cmd = ["nmcli", "dev", "wifi", "connect", str(b.get("ssid", ""))]
            if b.get("password"):
                cmd += ["password", str(b["password"])]
            code, out = sh(cmd)
            return self.send(200, {"ok": code == 0, "detail": "" if code == 0 else out.strip()[-200:]})
        if p == "/api/sink":
            return self.send(200, {"ok": set_sink(str(b.get("name", "")), manual=True)})
        if p == "/api/openurl":
            return self.send(200, {"ok": open_url(str(b.get("url", "")))})
        if p == "/api/playvideo":
            return self.send(200, {"ok": play_video(str(b.get("url", "")))})
        if p == "/api/volume":
            if b.get("mute"):
                return self.send(200, set_volume(mute=True))
            return self.send(200, set_volume(to_int(b.get("volume"), 50)))
        if p == "/api/brightness":
            v = max(5, min(100, to_int(b.get("brightness"), 80)))
            run(["brightnessctl", "set", "%d%%" % v])
            return self.send(200, get_brightness())
        if p == "/api/sound":
            play_sound(b.get("name"))
            return self.send(200, {"ok": True})
        if p == "/api/media":
            act = b.get("action")
            if act == "claim":
                MEDIA["seq"] += 1
                MEDIA["action"], MEDIA["who"] = "claim", str(b.get("who", ""))[:12]
            elif act in ("play", "next", "prev", "stop"):
                MEDIA["seq"] += 1
                MEDIA["action"], MEDIA["who"] = act, ""
                # окно плеера не открыто: по кнопке «play» открываем его
                if act == "play" and time.time() - MEDIA["poll"] > 3:
                    try:
                        subprocess.Popen(APPS["music"], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    except OSError:
                        pass
            return self.send(200, {"ok": True})
        if p == "/api/time":
            return self.send(200, time_action(b))
        if p == "/api/powercfg":
            return self.send(200, power_save(b))
        if p == "/api/kbd":
            if not kbd:
                return self.send(200, {"ok": False})
            return self.send(200, kbd.save(b.get("layouts") or [], b.get("toggle") or ""))
        if p == "/api/kbd/next":
            if kbd:
                kbd.next_group()
            return self.send(200, kbd_current())
        if p == "/api/displays/mode":
            mode = b.get("mode") if b.get("mode") in ("mirror", "extend-right", "extend-left", "external", "internal") else "mirror"
            pr = profile_get(); pr["display_mode"] = mode; PROFILE.write_text(json.dumps(pr, ensure_ascii=False))
            r = apply_display_mode(mode)
            return self.send(200, r)
        if p == "/api/displays/auto":
            pr = profile_get(); pr["auto_display"] = bool(b.get("on", True)); PROFILE.write_text(json.dumps(pr, ensure_ascii=False))
            return self.send(200, {"ok": True})
        if p == "/api/displays/resolution":
            return self.send(200, set_resolution(str(b.get("name", "")), str(b.get("mode", ""))))
        if p == "/api/bt/power":
            return self.send(200, bt_power(bool(b.get("on"))))
        if p == "/api/bt/scan":
            bt_scan_start()
            return self.send(200, {"ok": True})
        if p == "/api/bt/action":
            return self.send(200, bt_action(b.get("action"), str(b.get("mac", ""))))
        if p == "/api/printers/action":
            return self.send(200, printer_action(b))
        if p in ("/api/store/install", "/api/store/remove"):
            sid = str(b.get("id", ""))
            if not re.fullmatch(r"[a-z0-9-]{1,40}", sid):
                return self.send(400, {"detail": "неверный id"})
            if JOBS.get(sid, {}).get("state") == "running":
                return self.send(200, {"ok": True})
            threading.Thread(target=store_job, args=(sid, "install" if p.endswith("install") else "remove"), daemon=True).start()
            return self.send(200, {"ok": True})
        if p == "/api/send":
            data = {"content": str(b.get("content", ""))[:4000], "message_type": "text"}
            if b.get("group"):
                data["group"] = to_int(b["group"])
            else:
                data["receiver"] = to_int(b.get("receiver"))
            c, d = remote("POST", "/messages/send/", data)
            return self.send(200, {"ok": c in (200, 201), "detail": d.get("error") or d.get("detail") or "", "message": d})
        if p == "/api/read":
            remote("POST", "/chats/%d/read/" % to_int(b.get("id")), {})
            return self.send(200, {"ok": True})
        # ── лента: лайки, реакции, комментарии, создание и удаление записей ──
        if p == "/api/post/like":
            c, d = remote("POST" if b.get("on", True) else "DELETE", "/posts/%d/like/" % to_int(b.get("id")))
            return self.send(200, {"ok": c in (200, 201, 204), "detail": d.get("error") or d.get("detail") or ""})
        if p == "/api/post/react":
            pid = to_int(b.get("id"))
            if b.get("type"):
                c, d = remote("POST", "/posts/%d/reaction/" % pid, {"reaction_type": str(b["type"])})
            else:
                c, d = remote("DELETE", "/posts/%d/reaction/" % pid)
            return self.send(200, {"ok": c in (200, 201, 204), "detail": d.get("error") or d.get("detail") or ""})
        if p == "/api/post/comment":
            txt = str(b.get("content", "")).strip()[:2000]
            if not txt:
                return self.send(200, {"ok": False, "detail": "пустой комментарий"})
            c, d = remote("POST", "/posts/%d/comments/" % to_int(b.get("id")), {"content": txt})
            return self.send(200, {"ok": c in (200, 201), "detail": d.get("error") or d.get("detail") or str(d.get("content") or d.get("text") or ""), "comment": d})
        if p == "/api/post/delete":
            c, d = remote("DELETE", "/posts/%d/" % to_int(b.get("id")))
            return self.send(200, {"ok": c in (200, 204), "detail": d.get("error") or d.get("detail") or ""})
        if p == "/api/post/create":
            fields, files = [("content", str(b.get("content", ""))[:5000])], []
            if b.get("group_id"):
                fields.append(("group_id", to_int(b["group_id"])))
            for i, du in enumerate((b.get("images") or [])[:10]):
                mime, raw = data_url(du)
                if not raw or not mime.startswith("image/") or len(raw) > 20 * 1024 * 1024:
                    return self.send(200, {"ok": False, "detail": "картинка %d не подходит (нужен файл до 20 МБ)" % (i + 1)})
                files.append(("images", "photo%d.%s" % (i + 1, mime.split("/")[1].replace("jpeg", "jpg")), mime, raw))
            if b.get("video"):
                mime, raw = data_url(b["video"])
                if not raw or not mime.startswith("video/"):
                    return self.send(200, {"ok": False, "detail": "не удалось прочитать видео"})
                files.append(("video", "video.%s" % ({"video/quicktime": "mov", "video/webm": "webm"}.get(mime, "mp4")), mime, raw))
            if b.get("poll_question"):
                fields.append(("poll_question", str(b["poll_question"])[:300]))
                fields.append(("poll_type", "multiple" if b.get("poll_type") == "multiple" else "single"))
                for o in (b.get("poll_options") or [])[:10]:
                    if str(o).strip():
                        fields.append(("poll_options", str(o).strip()[:120]))
            if not b.get("content") and not files and not b.get("poll_question"):
                return self.send(200, {"ok": False, "detail": "напиши текст или добавь фото, видео или опрос"})
            c, d = remote_multipart("/posts/", fields, files)
            if c in (200, 201):
                return self.send(200, {"ok": True, "post": d})
            return self.send(200, {"ok": False, "detail": d.get("error") or d.get("detail") or str(d)[:200]})
        if p == "/api/music/listen":
            remote("POST", "/songs/%d/increment-listen/" % to_int(b.get("id")), {})
            return self.send(200, {"ok": True})
        if p == "/api/window":
            page = b.get("page")
            if page not in PAGES:
                return self.send(400, {"detail": "неизвестное окно"})
            qs = "&".join("%s=%d" % (k, to_int(b[k])) for k in ("id", "user") if b.get(k) is not None)
            subprocess.Popen([OPEN, page + ("?" + qs if qs else ""), PAGES[page], "900" if page == "chat.html" else "620", "600"],
                             start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return self.send(200, {"ok": True})
        if p == "/api/wallpaper":
            raw = b.get("data", "")
            if "," in raw:
                raw = raw.split(",", 1)[1]
            try:
                img = base64.b64decode(raw)
            except Exception:
                return self.send(400, {"detail": "не удалось прочитать файл"})
            if len(img) > 12 * 1024 * 1024 or not (img[:4] == b"\x89PNG" or img[:2] == b"\xff\xd8"):
                return self.send(400, {"detail": "нужен PNG или JPEG до 12 МБ"})
            CUSTOM_WP.write_bytes(img)
            prof = profile_get()
            prof["wallpaper_local"], prof["wp_t"] = "custom", int(time.time())
            PROFILE.write_text(json.dumps(prof, ensure_ascii=False))
            apply_profile()
            return self.send(200, {"ok": True})
        return self.send(404, {"detail": "not found"})


if __name__ == "__main__":
    for fn in (hw_loop, status_loop, power_loop):
        threading.Thread(target=fn, daemon=True).start()
    import socket

    class V6(ThreadingHTTPServer):
        address_family = socket.AF_INET6

    try:
        threading.Thread(target=V6(("::1", PORT), H).serve_forever, daemon=True).start()
    except Exception:
        pass
    threading.Thread(target=osk_watch, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
