#!/usr/bin/env python3
"""Локальный сервер Amici (только 127.0.0.1): отдаёт окна интерфейса и связывает их с системой и с сервером Amici."""
import base64, json, os, re, subprocess, sys, threading, time, urllib.error, urllib.request
from urllib.parse import parse_qs, urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8765
UI = Path("/usr/share/amici/ui")
CFG = Path.home() / ".config" / "amici"
PROFILE, TOKEN = CFG / "profile.json", CFG / "token"
HW = Path("/var/lib/amici/hw-status.json")
STICKERS = CFG / "stickers.json"
WALLS = {"aurora", "sunset", "ocean", "amber", "forest", "midnight", "dawn", "graphite"}
CUSTOM_WP = CFG / "wallpaper.img"
QUICK = {"open": False, "t": 0.0}
JOBS = {}
STORE_JSON = Path("/usr/share/amici/store.json")
PAGES = {"user.html": "Профиль", "chat.html": "Чаты Amici"}
OPEN = "/usr/local/bin/amici-open"
MENU = {"open": False, "t": 0.0}
WEB_PATHS = {"/", "/user/friends/", "/user/groups/", "/memories/", "/travel/", "/rides/", "/vita/",
             "/classifieds/", "/finance/", "/quest/", "/radio/", "/minigames/", "/dating/", "/gallery/",
             "/karaoke/", "/polls/", "/user/profile/", "/user/about/", "/user/settings/"}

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
    "chat": [OPEN, "chat.html", "Чаты Amici", "900", "600"],
    "store": [OPEN, "store.html", "Магазин Amici", "920", "640"],
    "login": [OPEN, "login.html", "Профиль Amici", "560", "440"],
    "settings": [OPEN, "settings.html", "Настройки Amici", "900", "620"],
    "install": ["sh", "-c", "command -v calamares_polkit >/dev/null 2>&1 && exec calamares_polkit || exec sudo -E calamares"],
}

def api_base():
    try:
        return open("/etc/amici/api_url").read().strip().rstrip("/")
    except OSError:
        return "https://amici.pythonanywhere.com/api/v1"

def remote(method, path, data=None, auth=True):
    h = {"Content-Type": "application/json", "User-Agent": "AmiciOS/0.2.1 (Linux)"}
    if auth and TOKEN.exists():
        h["Authorization"] = "Token " + TOKEN.read_text().strip()
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(api_base() + path, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:
        return 0, {"detail": "нет связи с сервером: %s" % e}

def apply_profile():
    try:
        subprocess.Popen(["/usr/local/bin/amici-apply-profile"])
    except OSError:
        pass

def wifi_list():
    import re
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
    return {"current": cur, "networks": sorted(nets.values(), key=lambda x: -x["signal"])}

def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1200)
    return r.returncode, (r.stdout + r.stderr)

def run(cmd, t=8):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t)
        return r.returncode, r.stdout + r.stderr
    except Exception as e:
        return 1, str(e)

def get_volume():
    c, o = run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
    if c == 0 and "Volume" in o:
        return {"ok": True, "volume": round(float(o.split()[1]) * 100), "muted": "MUTED" in o}
    c, o = run(["amixer", "sget", "Master"])
    m = re.search(r"\[(\d+)%\]", o)
    if c == 0 and m:
        return {"ok": True, "volume": int(m.group(1)), "muted": "[off]" in o}
    return {"ok": False, "detail": "звуковая система недоступна"}

def set_volume(v=None, mute=False):
    if mute:
        c, _ = run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])
        if c != 0:
            run(["amixer", "sset", "Master", "toggle"])
    else:
        v = max(0, min(100, int(v)))
        c, _ = run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "%.2f" % (v / 100)])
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
            if open("%s/%s/type" % (base, n)).read().strip() == "Battery":
                cap = int(open("%s/%s/capacity" % (base, n)).read())
                st = open("%s/%s/status" % (base, n)).read().strip()
                return {"ok": True, "capacity": cap, "status": st}
    except OSError:
        pass
    return {"ok": False}

def get_net():
    c, o = run(["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"])
    for line in o.splitlines():
        if line.startswith("yes:"):
            return {"type": "wifi", "name": line[4:]}
    c, o = run(["nmcli", "-t", "-f", "TYPE,STATE", "dev"])
    if "ethernet:connected" in o:
        return {"type": "ethernet", "name": "Ethernet"}
    return {"type": "", "name": ""}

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
        other = QUICK if state is MENU else MENU
        other["open"] = False
    return {"open": state["open"]}

def pactl_json(*args):
    c, o = run(["pactl", "-f", "json"] + list(args))
    try:
        return json.loads(o) if c == 0 else []
    except ValueError:
        return []

def sinks():
    default = run(["pactl", "get-default-sink"])[1].strip()
    out = []
    for s in pactl_json("list", "sinks"):
        ports = s.get("ports") or []
        text = ((s.get("name") or "") + " " + " ".join((p.get("name", "") + " " + p.get("description", "")) for p in ports)).lower()
        avail = (not ports) or any(p.get("availability") != "not available" for p in ports)
        out.append({"name": s.get("name"), "desc": s.get("description") or s.get("name"), "hdmi": "hdmi" in text,
                    "available": avail, "default": s.get("name") == default})
    return out

def set_sink(name):
    if name not in [x["name"] for x in sinks()]:
        return False
    run(["pactl", "set-default-sink", name])
    for line in run(["pactl", "list", "short", "sink-inputs"])[1].splitlines():
        sid = line.split("\t")[0]
        if sid.isdigit():
            run(["pactl", "move-sink-input", sid, name])
    return True

def ensure_hdmi_profiles():
    for card in pactl_json("list", "cards"):
        profs = card.get("profiles") or {}
        if isinstance(profs, dict):
            profs = [dict(v, name=k) for k, v in profs.items()]
        active = card.get("active_profile")
        for pr in profs:
            n = pr.get("name", "")
            if "hdmi" in n.lower() and n.lower().startswith(("output:", "hdmi")) and pr.get("available", True) and active != n:
                run(["pactl", "set-card-profile", card.get("name"), n])
                break

AUDIO = {"hdmi": ""}

def audio_step():
    """Один шаг слежения: при подключении HDMI звук идёт на него, при отключении возвращается."""
    try:
        if json.loads(PROFILE.read_text()).get("auto_hdmi", True) is False:
            return
    except Exception:
        pass
    ensure_hdmi_profiles()
    sk = sinks()
    hd = [x for x in sk if x["hdmi"] and x["available"]]
    if hd and AUDIO["hdmi"] != hd[0]["name"]:
        set_sink(hd[0]["name"])
        AUDIO["hdmi"] = hd[0]["name"]
    elif not hd and AUDIO["hdmi"]:
        AUDIO["hdmi"] = ""
        other = [x for x in sk if not x["hdmi"]]
        if other:
            set_sink(other[0]["name"])

def audio_loop():
    while True:
        try:
            audio_step()
        except Exception:
            pass
        time.sleep(3)

def open_url(url):
    from urllib.parse import urlparse as up
    u = up(url)
    host = (u.hostname or "").lower()
    site = up(api_base()).hostname or ""
    ok = u.scheme in ("http", "https") and (host in ("youtu.be", "youtube.com", "www.youtube.com", "music.youtube.com", "m.youtube.com") or host == site)
    if not ok:
        return False
    subprocess.Popen(["firefox-esr", url], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True

def sound_enabled():
    try:
        return json.loads(PROFILE.read_text()).get("sounds", True) is not False
    except Exception:
        return True

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, obj, ctype="application/json"):
        raw = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype != "application/octet-stream" else ""))
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def host_ok(self):
        return self.headers.get("Host", "") in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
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
            ct = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}.get(f.suffix, "application/octet-stream")
            return self.send(200, f.read_bytes(), ct)
        if p == "/api/hw":
            if not HW.exists():
                sh(["sudo", "-n", "/usr/local/sbin/amici-hw-scan"])
            return self.send(200, json.loads(HW.read_text()) if HW.exists() else {"items": [], "unknown": []})
        if p == "/api/updates":
            _, out = sh(["sudo", "-n", "/usr/local/sbin/amici-update-status"])
            d = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
            return self.send(200, d)
        if p == "/api/profile":
            return self.send(200, json.loads(PROFILE.read_text()) if PROFILE.exists() else {})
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
        if p == "/api/menu":
            return self.send(200, {"open": MENU["open"]})
        if p == "/api/state":
            c = cmdline()
            return self.send(200, {"live": "boot=live" in c, "install": "amici.install" in c, "site": api_base().rsplit("/api/", 1)[0]})
        if p == "/api/stickers":
            return self.send(200, json.loads(STICKERS.read_text()) if STICKERS.exists() else {"items": []})
        if p == "/api/wifi":
            return self.send(200, wifi_list())
        if p == "/api/feed":
            c, d = remote("GET", "/feed/")
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/quick":
            return self.send(200, {"open": QUICK["open"]})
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
        if p == "/api/chats":
            c, d = remote("GET", "/chats/")
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/thread":
            kind = "group" if q.get("type") == "group" else "private"
            c, d = remote("GET", "/chats/%s/%d/" % (kind, int(q.get("id", 0))))
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/user":
            c, d = remote("GET", "/users/%d/" % int(q.get("id", 0)))
            return self.send(200 if c == 200 else 401, d)
        if p == "/api/userposts":
            c, d = remote("GET", "/posts/user/%d/" % int(q.get("id", 0)))
            return self.send(200 if c == 200 else 401, d)
        return self.send(404, {"detail": "not found"})

    def do_POST(self):
        # защита от запросов с чужих сайтов: нужен свой заголовок и правильный Host
        if not self.host_ok() or self.headers.get("X-Amici-Local") != "1":
            return self.send(403, {"detail": "forbidden"})
        p, b = self.path.split("?")[0], self.body()
        CFG.mkdir(parents=True, exist_ok=True)
        if p == "/api/profile":
            PROFILE.write_text(json.dumps(b, ensure_ascii=False))
            apply_profile()
            return self.send(200, {"ok": True})
        if p == "/api/hw/fix":
            sh(["sudo", "-n", "/usr/local/sbin/amici-hw-fix"])
            return self.send(200, json.loads(HW.read_text()) if HW.exists() else {})
        if p == "/api/updates/install":
            code, out = sh(["sudo", "-n", "/usr/local/sbin/amici-update-now"])
            return self.send(200, {"ok": code == 0, "log": "\n".join(out.splitlines()[-12:])})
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
            local = json.loads(PROFILE.read_text()) if PROFILE.exists() else {}
            if b.get("direction") == "pull":
                c, d = remote("GET", "/users/me/os-profile/")
                if c == 200 and d.get("data"):
                    merged = dict(d["data"])
                    # обои, выбранные на этом компьютере, остаются только здесь
                    if local.get("wallpaper_local") is not None:
                        merged["wallpaper_local"] = local["wallpaper_local"]
                    PROFILE.write_text(json.dumps(merged, ensure_ascii=False))
                    apply_profile()
                    return self.send(200, {"ok": True, "data": merged})
                return self.send(200, {"ok": False, "detail": "на сервере профиля пока нет"})
            payload = {k: v for k, v in local.items() if k != "wallpaper_local"}
            c, d = remote("PUT", "/users/me/os-profile/", {"data": payload})
            return self.send(200, {"ok": c == 200, "detail": d.get("detail", "")})
        if p == "/api/menu":
            return self.send(200, popup(MENU, b.get("action")))
        if p == "/api/quick":
            return self.send(200, popup(QUICK, b.get("action")))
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
        if p == "/api/launch":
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
                subprocess.Popen(["systemctl", b["action"]])
                return self.send(200, {"ok": True})
            return self.send(400, {"detail": "неверное действие"})
        if p == "/api/wifi/connect":
            cmd = ["nmcli", "dev", "wifi", "connect", str(b.get("ssid", ""))]
            if b.get("password"):
                cmd += ["password", str(b["password"])]
            code, out = sh(cmd)
            return self.send(200, {"ok": code == 0, "detail": "" if code == 0 else out.strip()[-200:]})
        if p == "/api/sink":
            return self.send(200, {"ok": set_sink(str(b.get("name", "")))})
        if p == "/api/openurl":
            return self.send(200, {"ok": open_url(str(b.get("url", "")))})
        if p == "/api/volume":
            if b.get("mute"):
                return self.send(200, set_volume(mute=True))
            return self.send(200, set_volume(int(b.get("volume", 50))))
        if p == "/api/brightness":
            v = max(5, min(100, int(b.get("brightness", 80))))
            run(["brightnessctl", "set", "%d%%" % v])
            return self.send(200, get_brightness())
        if p == "/api/sound":
            n = b.get("name")
            if n in ("startup", "click", "notify", "error") and sound_enabled():
                try:
                    subprocess.Popen(["/usr/local/bin/amici-sound", n], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except OSError:
                    pass
            return self.send(200, {"ok": True})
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
                data["group"] = int(b["group"])
            else:
                data["receiver"] = int(b.get("receiver", 0))
            c, d = remote("POST", "/messages/send/", data)
            return self.send(200, {"ok": c in (200, 201), "detail": d.get("error") or d.get("detail") or "", "message": d})
        if p == "/api/read":
            remote("POST", "/chats/%d/read/" % int(b.get("id", 0)), {})
            return self.send(200, {"ok": True})
        if p == "/api/window":
            page = b.get("page")
            if page not in PAGES:
                return self.send(400, {"detail": "неизвестное окно"})
            qs = "&".join("%s=%d" % (k, int(b[k])) for k in ("id", "user") if b.get(k) is not None)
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
            prof = json.loads(PROFILE.read_text()) if PROFILE.exists() else {}
            prof["wallpaper_local"], prof["wp_t"] = "custom", int(time.time())
            PROFILE.write_text(json.dumps(prof, ensure_ascii=False))
            apply_profile()
            return self.send(200, {"ok": True})
        return self.send(404, {"detail": "not found"})

if __name__ == "__main__":
    threading.Thread(target=audio_loop, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
