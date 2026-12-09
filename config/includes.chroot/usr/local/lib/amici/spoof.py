"""Страницы Amici, которые должны открываться «с адреса сайта» (так их видит YouTube, как в веб-версии).
Страница загружается из строки с базовым адресом сайта, а связь с системой идёт через мост: страница может обращаться
только к разрешённым путям локального сервера."""
import json, os, re, threading, urllib.request
from urllib.parse import urlparse
from gi.repository import GLib

UI = "/usr/share/amici/ui"
LOCAL = "http://127.0.0.1:8765"
ALLOW = ("/api/state", "/api/profile", "/api/me", "/api/playlists", "/api/music/", "/api/sound", "/api/media", "/api/openurl",
         "/api/volume", "/api/feed", "/api/post/", "/api/playvideo")
BRIDGE_JS = ("window.__cb={};window.__n=0;"
             "window.__bridge=function(m,p,b){return new Promise(function(ok){var id=++window.__n;window.__cb[id]=ok;"
             "window.webkit.messageHandlers.amici.postMessage(JSON.stringify({id:id,m:m,p:p,b:b||null}))})};"
             "window.__reply=function(id,txt){var f=window.__cb[id];delete window.__cb[id];if(f){try{f(JSON.parse(txt))}catch(e){f({ok:false})}}};")


def site():
    try:
        u = urlparse(open("/etc/amici/api_url").read().strip())
        return "%s://%s/" % (u.scheme, u.netloc)
    except Exception:
        return "https://amici.pythonanywhere.com/"


def rd(name):
    with open(os.path.join(UI, name), encoding="utf8") as f:
        return f.read()


def build_html(page, embed=False, real=False):
    s = rd(page)

    def sc(m):
        t = rd(m.group(1))
        if m.group(1) == "theme.js":
            t = t.replace("window.api=function(m,p,b){return fetch(", "window.api=window.__bridge||function(m,p,b){return fetch(", 1)
        return "<script>" + t.replace("</script>", "<\\/script>") + "</script>"
    s = re.sub(r'<script src="/ui/([\w.-]+)"></script>', sc, s)
    s = re.sub(r'<link rel="stylesheet" href="/ui/([\w.-]+)">', lambda m: "<style>" + rd(m.group(1)) + "</style>", s)
    head = "<script>" + BRIDGE_JS + ("window.__EMBED=true;" if embed else "") + ("window.__REAL=true;" if real else "") + "</script>"
    return s.replace("<head>", "<head>" + head, 1)


def run_js(view, script):
    try:
        view.evaluate_javascript(script, -1, None, None, None, None, None)
    except Exception:
        try:
            view.run_javascript(script, None, None, None)
        except Exception:
            pass
    return False


def reply(view, id_, text):
    GLib.idle_add(run_js, view, "window.__reply(%d,%s)" % (id_, json.dumps(text)))


def on_message(ucm, msg, view):
    try:
        d = json.loads(msg.get_js_value().to_string())
        id_, m, p, b = int(d.get("id", 0)), str(d.get("m", "GET")).upper(), str(d.get("p", "")), d.get("b")
    except Exception:
        return
    path = p.split("?")[0]
    if m not in ("GET", "POST") or not p.startswith("/api/") or not any(path.startswith(a) for a in ALLOW):
        reply(view, id_, '{"ok":false,"detail":"запрещено"}')
        return

    def work():
        try:
            req = urllib.request.Request(LOCAL + p, data=(json.dumps(b or {}).encode() if m == "POST" else None), method=m,
                                         headers={"X-Amici-Local": "1", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600 if path == "/api/post/create" else 75) as r:
                txt = r.read().decode("utf8", "replace")
        except Exception as e:
            txt = json.dumps({"ok": False, "detail": str(e)})
        reply(view, id_, txt)
    threading.Thread(target=work, daemon=True).start()


def attach(view):
    ucm = view.get_user_content_manager()
    ucm.register_script_message_handler("amici")
    ucm.connect("script-message-received::amici", on_message, view)


def load(view, page, embed=False, real=False):
    attach(view)
    view.load_html(build_html(page, embed, real), site())
