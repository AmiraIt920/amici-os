#!/usr/bin/env python3
"""Локальный сервер Amici (только 127.0.0.1): отдаёт окна интерфейса и связывает их с системой и с сервером Amici."""
import json, os, subprocess, sys, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8765
UI = Path("/usr/share/amici/ui")
CFG = Path.home() / ".config" / "amici"
PROFILE, TOKEN = CFG / "profile.json", CFG / "token"
HW = Path("/var/lib/amici/hw-status.json")
STICKERS = CFG / "stickers.json"
WALLS = {"aurora", "sunset", "ocean", "amber"}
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
    "drivers": [OPEN, "drivers.html", "Драйверы Amici", "760", "560"],
    "updates": [OPEN, "updates.html", "Обновления Amici", "760", "560"],
    "login": [OPEN, "login.html", "Профиль Amici", "560", "440"],
    "settings": [OPEN, "settings.html", "Настройки Amici", "640", "520"],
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
            return self.send(200, {"live": "boot=live" in c, "install": "amici.install" in c})
        if p == "/api/stickers":
            return self.send(200, json.loads(STICKERS.read_text()) if STICKERS.exists() else {"items": []})
        if p == "/api/wifi":
            return self.send(200, wifi_list())
        if p == "/api/feed":
            c, d = remote("GET", "/feed/")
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
            import time
            a = b.get("action")
            now = time.time()
            if a == "close" or (a == "toggle" and MENU["open"]):
                MENU["open"], MENU["t"] = False, now
            elif a == "open" or (a == "toggle" and now - MENU["t"] > 0.5):
                MENU["open"] = True
            return self.send(200, {"open": MENU["open"]})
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
        return self.send(404, {"detail": "not found"})

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
