#!/usr/bin/env python3
"""Per-user Overleaf login bridge for MCPHub.

The browser authenticates directly with Overleaf. This service never receives an
Overleaf password; it only receives the browser's Overleaf session cookie on a
short-lived, single-use callback and stores it through MCPHub's own self-service
credential-binding API for the already-authenticated MCPHub user.
"""
from __future__ import annotations

import json
import html
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import quote, parse_qs, urlparse
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

def configured_origin(name: str, *, default: str | None = None, https_only: bool = True) -> str:
    value = os.environ.get(name, default or "")
    try:
        parsed = urlparse(value)
        port = parsed.port
    except ValueError:
        raise ValueError(f"{name} must be a valid origin") from None
    if (
        parsed.scheme not in (("https",) if https_only else ("http", "https"))
        or not parsed.hostname or parsed.username is not None or parsed.password is not None
        or parsed.path not in ("", "/") or parsed.params or parsed.query or parsed.fragment
        or any(c.isspace() or ord(c) < 32 for c in value)
        or any(c in value for c in "\\<>\"'")
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise ValueError(f"{name} must be an origin with no credentials, path or query")
    return f"{parsed.scheme}://{parsed.netloc.lower()}"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, "Redirect refused", headers, fp)


OPENER = build_opener(ProxyHandler({}), NoRedirect())
HUB = configured_origin("HUB_URL", default="http://mcphub:3000", https_only=False)
OVERLEAF = configured_origin("OVERLEAF_BASE_URL")
PUBLIC_HUB_ORIGIN = configured_origin("PUBLIC_HUB_ORIGIN")
OVERLEAF_AUTHORITY = urlparse(OVERLEAF).netloc
HUB_AUTHORITY = urlparse(PUBLIC_HUB_ORIGIN).netloc
STATE_TTL = int(os.environ.get("STATE_TTL_SECONDS", "600"))
if not 60 <= STATE_TTL <= 900:
    raise ValueError("STATE_TTL_SECONDS must be between 60 and 900")

MAX_COOKIE_BYTES = 8192
PENDING: dict[str, dict] = {}
LOCK = threading.Lock()

PAGE = r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Connecter Overleaf — MCPHub</title>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#10131b;color:#f4f6fb}
body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;box-sizing:border-box}
main{max-width:540px;width:100%;background:#1a2030;border:1px solid #30394d;border-radius:18px;padding:28px;box-sizing:border-box}
h1{font-size:1.55rem;margin:0 0 10px}p{line-height:1.55;color:#c0c8d8}
label{display:block;margin:14px 0 6px;color:#dce2ee}input{width:100%;box-sizing:border-box;border-radius:9px;border:1px solid #4a5670;background:#0e1421;color:white;padding:12px;font-size:1rem}
button{margin-top:16px;background:#6b8afd;color:#081020;border:0;border-radius:10px;padding:12px 16px;font-weight:700;font-size:1rem;cursor:pointer;width:100%}
button.secondary{background:#303b52;color:#f4f6fb}button:disabled{opacity:.55;cursor:wait}
small{color:#9da9bd}.status{margin-top:18px;padding:12px;border-radius:10px;background:#111827;white-space:pre-wrap;overflow-wrap:anywhere}
.hidden{display:none}.warn{color:#f5ca74}
</style></head><body><main>
<h1>Connecter ton compte Overleaf</h1>
<p>Connecte-toi d'abord à MCPHub, puis à Overleaf sur sa propre page officielle. Ton mot de passe Overleaf ne transite jamais par MCPHub.</p>
<section id="login">
<label for="username">Compte MCPHub</label><input id="username" autocomplete="username">
<label for="password">Mot de passe MCPHub</label><input id="password" type="password" autocomplete="current-password">
<button id="loginBtn">Se connecter à MCPHub</button>
<p><small>Pas encore de compte MCPHub ? <a href="/" style="color:#9bb2ff">Créer un compte / ouvrir MCPHub</a>.</small></p>
</section>
<section id="connect" class="hidden">
<p id="identity"></p><p>La suite se passe directement sur <strong>__OVERLEAF_AUTHORITY__</strong>. Le retour est automatique après connexion.</p>
<button id="connectBtn">Continuer vers Overleaf</button>
<button id="logoutBtn" class="secondary">Changer de compte MCPHub</button>
</section>
<div id="status" class="status" role="status">Initialisation…</div>
<p class="warn"><small>Seule l'instance Overleaf configurée ici est prise en charge. Tes projets restent soumis aux permissions de ton compte Overleaf.</small></p>
</main>
<script>
const $=id=>document.getElementById(id);
let bearer=localStorage.getItem('mcphub_token')||'';
let useSessionCookie=false;
function message(s){$('status').textContent=s}
async function hubMe(){
  if(bearer){
    const r=await fetch('/api/auth/user',{headers:{'x-auth-token':bearer},credentials:'include'});
    if(r.ok){const d=await r.json();if(d.success && (d.user||d.data)){return d.user||d.data}}
  }
  bearer='';
  const r=await fetch('/api/better-auth/user',{credentials:'include'});
  if(r.ok){const d=await r.json();if(d.success && (d.user||d.data)){useSessionCookie=true;return d.user||d.data}}
  return null;
}
function showUser(user){
  $('login').classList.add('hidden');$('connect').classList.remove('hidden');
  $('identity').textContent='Connecté à MCPHub en tant que '+(user.username||user.name||'utilisateur')+'.';
  message('Prêt. Aucun identifiant Overleaf n’a encore été demandé.');
}
async function init(){
  try{const u=await hubMe();if(u){showUser(u);message('Connecté à MCPHub.');}else{message('Connecte-toi à ton compte MCPHub.');}}
  catch(e){message('Connexion MCPHub nécessaire.');}
}
$('loginBtn').onclick=async()=>{
  $('loginBtn').disabled=true;message('Connexion à MCPHub…');
  try{
    const r=await fetch('/api/auth/login',{method:'POST',headers:{'content-type':'application/json'},credentials:'include',body:JSON.stringify({username:$('username').value,password:$('password').value})});
    const d=await r.json();
    if(!r.ok||!d.success||!d.token||!d.user){throw new Error(d.message||'Identifiants MCPHub invalides.')}
    bearer=d.token;useSessionCookie=false;localStorage.setItem('mcphub_token',bearer);
    showUser(d.user);message('Connecté à MCPHub. Clique sur « Continuer vers Overleaf ».');
    $('password').value='';
  }catch(e){message(e.message||'Connexion impossible.');}
  finally{$('loginBtn').disabled=false;}
};
$('connectBtn').onclick=async()=>{
  $('connectBtn').disabled=true;message('Préparation de la connexion Overleaf…');
  try{
    const headers={};if(bearer)headers['x-auth-token']=bearer;
    const r=await fetch('/overleaf-connect/start',{method:'POST',headers,credentials:'include'});
    const d=await r.json();if(!r.ok||!d.authorizationUrl)throw new Error(d.message||'Impossible de démarrer la connexion.');
    window.location.assign(d.authorizationUrl);
  }catch(e){message(e.message||'Connexion impossible.');$('connectBtn').disabled=false;}
};
$('logoutBtn').onclick=()=>{bearer='';useSessionCookie=false;localStorage.removeItem('mcphub_token');$('connect').classList.add('hidden');$('login').classList.remove('hidden');message('Déconnecté localement de ce portail.');};
init();
</script></body></html>"""


def send_json(handler: BaseHTTPRequestHandler, code: int, value: dict) -> None:
    body = json.dumps(value, ensure_ascii=False).encode()
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Pragma", "no-cache")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("Referrer-Policy", "no-referrer")
    handler.end_headers()
    handler.wfile.write(body)


def hub_request(path: str, *, token: str = "", cookie: str = "", method: str = "GET", payload: dict | None = None):
    headers = {"Accept": "application/json"}
    if token:
        headers["x-auth-token"] = token
    if cookie:
        headers["Cookie"] = cookie
    data = json.dumps(payload).encode() if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = Request(HUB + path, data=data, headers=headers, method=method)
    try:
        with OPENER.open(req, timeout=15) as response:
            raw = response.read(1024 * 1024)
            try:
                return response.status, json.loads(raw.decode("utf-8"))
            except Exception:
                return response.status, {}
    except HTTPError as exc:
        try:
            return exc.code, json.loads(exc.read(65536).decode("utf-8"))
        except Exception:
            return exc.code, {}
    except (URLError, TimeoutError):
        return 502, {}


def username_from(data: dict) -> str:
    user = data.get("user") or data.get("data") or data
    if isinstance(user, dict):
        name = user.get("username") or user.get("name")
        if isinstance(name, str) and name and len(name) <= 128:
            return name
    return ""


def validate_hub_identity(token: str, cookie: str):
    if token:
        status, data = hub_request("/api/auth/user", token=token)
    else:
        status, data = hub_request("/api/better-auth/user", cookie=cookie)
    name = username_from(data) if status == 200 and data.get("success", True) else ""
    return name


def verify_overleaf_cookie(cookie: str) -> bool:
    req = Request(
        OVERLEAF + "/project",
        headers={
            "Cookie": cookie,
            "Accept": "text/html,application/xhtml+xml",
            "User-Agent": "Mozilla/5.0 (compatible; Overleaf-MCP-Bridge/1.0)",
        },
    )
    try:
        with OPENER.open(req, timeout=20) as response:
            if response.status != 200:
                return False
            page = response.read(2_000_000).decode("utf-8", "ignore")
    except Exception:
        return False
    return 'name="ol-csrfToken"' in page or "name='ol-csrfToken'" in page


def valid_cookie_header(value: str) -> bool:
    if not value or len(value.encode()) > MAX_COOKIE_BYTES or any(c in value for c in "\r\n\0"):
        return False
    parts = [x.strip() for x in value.split(";") if x.strip()]
    return bool(parts) and all("=" in x and x.split("=", 1)[0].strip() for x in parts)


class Handler(BaseHTTPRequestHandler):
    server_version = "OverleafMCPBridge/1.0"

    def log_message(self, fmt, *args):
        # Do not log URLs, callback state, cookies, usernames, or request headers.
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/healthz", "/overleaf-connect/healthz"):
            return send_json(self, 200, {"ok": True, "service": "overleaf-mcp-bridge"})
        if parsed.path in ("/", "/overleaf-connect", "/overleaf-connect/"):
            body = PAGE.replace("__OVERLEAF_AUTHORITY__", html.escape(OVERLEAF_AUTHORITY, quote=True)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/mcp-auth/callback":
            if self.headers.get("Host", "").lower() != OVERLEAF_AUTHORITY:
                return self.finish_page(400, "Hôte invalide", "Relance la connexion depuis le portail MCPHub.")
            return self.callback(parse_qs(parsed.query).get("state", [""])[0])
        self.send_error(404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/overleaf-connect/start":
            return send_json(self, 404, {"success": False})
        host = self.headers.get("Host", "").lower()
        if host != HUB_AUTHORITY:
            return send_json(self, 403, {"success": False, "message": "Hôte non autorisé."})
        origin = self.headers.get("Origin", "")
        if origin and origin.rstrip("/") != PUBLIC_HUB_ORIGIN:
            return send_json(self, 403, {"success": False, "message": "Origine non autorisée."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return send_json(self, 400, {"success": False, "message": "Longueur de requête invalide."})
        if length < 0:
            return send_json(self, 400, {"success": False, "message": "Longueur de requête invalide."})
        if length > 4096:
            return send_json(self, 413, {"success": False, "message": "Requête trop volumineuse."})
        if length:
            self.rfile.read(length)
        token = self.headers.get("X-Auth-Token", "")
        cookie = self.headers.get("Cookie", "")
        if len(token) > 8192 or len(cookie) > 8192:
            return send_json(self, 400, {"success": False, "message": "Session MCPHub invalide."})
        if cookie and not token and origin != PUBLIC_HUB_ORIGIN:
            return send_json(self, 403, {"success": False, "message": "Origine de session non autorisée."})
        username = validate_hub_identity(token, cookie)
        if not username:
            return send_json(self, 401, {"success": False, "message": "Connecte-toi à MCPHub avant de lier Overleaf."})
        state = secrets.token_urlsafe(32)
        with LOCK:
            now = time.time()
            for key in [k for k, v in PENDING.items() if v["expires"] < now]:
                PENDING.pop(key, None)
            if len(PENDING) >= 2000:
                return send_json(self, 429, {"success": False, "message": "Trop de connexions en attente. Réessaie dans quelques minutes."})
            PENDING[state] = {"username": username, "token": token, "hub_cookie": cookie, "expires": now + STATE_TTL}
        callback = "/mcp-auth/callback?state=" + state
        authorization_url = OVERLEAF + "/login?redir=" + quote(callback, safe="")
        return send_json(self, 200, {"success": True, "authorizationUrl": authorization_url, "expiresIn": STATE_TTL})

    def callback(self, state: str):
        if not state or len(state) > 128:
            return self.finish_page(400, "Lien de connexion invalide", "Recommence depuis MCPHub.")
        with LOCK:
            flow = PENDING.pop(state, None)
        if not flow or flow["expires"] < time.time():
            return self.finish_page(410, "Lien expiré", "Recommence la connexion depuis MCPHub.")
        cookie = self.headers.get("Cookie", "")
        if not valid_cookie_header(cookie) or not verify_overleaf_cookie(cookie):
            return self.finish_page(401, "Connexion Overleaf non vérifiée", "Retourne à MCPHub et relance la connexion. Aucun cookie n'a été enregistré.")
        if validate_hub_identity(flow["token"], flow["hub_cookie"]) != flow["username"]:
            return self.finish_page(401, "Session MCPHub expirée", "Recommence la connexion depuis MCPHub.")
        values = {"values": {"env.OVERLEAF_COOKIE_HEADER": cookie}}
        status, result = hub_request(
            "/api/credentials/overleaf",
            token=flow["token"],
            cookie=flow["hub_cookie"],
            method="PUT",
            payload=values,
        )
        if status not in (200, 201) or result.get("success") is not True:
            return self.finish_page(502, "Association impossible", "La session Overleaf est valide, mais MCPHub n'a pas pu l'enregistrer. Reconnecte-toi à MCPHub et recommence.")
        return self.finish_page(200, "Overleaf connecté", "Le compte Overleaf est lié au compte MCPHub « " + flow["username"] + " ». Tu peux fermer cet onglet et reprendre dans ChatGPT ou Claude.")

    def finish_page(self, code: int, title: str, message: str):
        safe_title = html.escape(title, quote=True)
        safe_message = html.escape(message, quote=True)
        body = ("<!doctype html><html lang='fr'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>" + safe_title + "</title><body style='font:16px system-ui;max-width:620px;margin:12vh auto;padding:24px;background:#10131b;color:#f5f7ff'><h1>" + safe_title + "</h1><p>" + safe_message + "</p><p><a style='color:#9bb2ff' href='" + html.escape(PUBLIC_HUB_ORIGIN, quote=True) + "/overleaf-connect/'>Retour au portail Overleaf MCP</a></p></body></html>").encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)


class Server(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    Server(("0.0.0.0", 8012), Handler).serve_forever()
