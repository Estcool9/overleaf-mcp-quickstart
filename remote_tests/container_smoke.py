"""Smoke the actual packaged Node Overleaf MCP behind the SDK.

Run only in an isolated container without any network or real credentials.
"""
import json
import datetime
import ipaddress
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error
from pathlib import Path

import jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization, hashes
from cryptography import x509
from cryptography.x509.oid import NameOID
from remote.app import binding_name, SCOPE

resource = "https://mcp.example.org/mcp/overleaf"
issuer = "https://auth.example.org/"
host = "mcp.example.org"


def request(path, payload=None, token=None):
    headers = {"Host": host, "Accept": "application/json, text/event-stream",
               "MCP-Protocol-Version": "2025-11-25"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request("http://127.0.0.1:8013" + path,
                                 data=json.dumps(payload).encode() if payload is not None else None,
                                 headers=headers)
    try:
        response = urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, json.loads(response.read())


def rpc(method, params, token=None):
    return request("/mcp/overleaf", {"jsonrpc": "2.0", "id": 1, "method": method,
                                    "params": params}, token)


class FakeOverleaf(BaseHTTPRequestHandler):
    """Only a synthetic bootstrap and read-only project list on loopback."""
    def log_message(self, *_args):
        pass

    def reply(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def label(self):
        for part in self.headers.get("Cookie", "").split(";"):
            if part.strip() in ("fixture=alpha", "fixture=beta"):
                return part.strip().split("=")[1]
        return None

    def do_GET(self):
        label = self.label()
        if self.path != "/project" or not label:
            self.send_error(403)
            return
        self.reply(("<html><meta name='ol-csrfToken' content='fixture-csrf'>"
                    "<meta name='ol-user_id' content='" + label + "'></html>").encode(), "text/html")

    def do_POST(self):
        label = self.label()
        if self.path != "/api/project" or not label:
            self.send_error(403)
            return
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.reply(json.dumps({"totalSize": 1, "projects": [{"_id": label, "name": label + "-project",
                    "accessLevel": "owner"}]}).encode(), "application/json")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    # A test-only CA/server certificate, not a bypass of TLS verification.
    tls_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic loopback Overleaf")])
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(tls_key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now_utc - datetime.timedelta(minutes=1))
            .not_valid_after(now_utc + datetime.timedelta(hours=1))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
            .sign(tls_key, hashes.SHA256()))
    (root / "fixture-ca.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (root / "fixture-tls.key").write_bytes(tls_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    (root / "fixture-tls.key").chmod(0o600)
    mock = ThreadingHTTPServer(("127.0.0.1", 0), FakeOverleaf)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(root / "fixture-ca.pem", root / "fixture-tls.key")
    mock.socket = tls.wrap_socket(mock.socket, server_side=True)
    thread = threading.Thread(target=mock.serve_forever, daemon=True)
    thread.start()
    overleaf = "https://127.0.0.1:" + str(mock.server_port)
    bind = root / "bindings"
    bind.mkdir(mode=0o700)
    key = Fernet.generate_key()
    (root / "binding.key").write_bytes(key)
    (root / "binding.key").chmod(0o600)
    signing = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    (root / "issuer.pem").write_bytes(signing.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    now = int(time.time())
    paths = {}
    tokens = {}
    for subject in ("alpha", "beta"):
        path = bind / binding_name(issuer, subject, "fixture-client")
        path.write_bytes(Fernet(key).encrypt(json.dumps({
            "issuer": issuer, "subject": subject, "client_id": "fixture-client",
            "resource": resource, "overleaf_origin": overleaf,
            "session": "fixture=" + subject, "expires_at": now + 600,
        }).encode()))
        path.chmod(0o600)
        paths[subject] = path
        tokens[subject] = jwt.encode({"iss": issuer, "aud": resource, "sub": subject,
                            "client_id": "fixture-client", "scope": SCOPE,
                            "iat": now, "exp": now + 300, "jti": "synthetic-" + subject},
                           signing, algorithm="RS256", headers={"typ": "at+jwt"})
    env = dict(os.environ, MCP_RESOURCE_URL=resource, MCP_AUTH_ISSUER=issuer,
               OVERLEAF_BASE_URL=overleaf, MCP_AUTH_PUBLIC_KEY_FILE=str(root / "issuer.pem"),
               OVERLEAF_BINDING_KEY_FILE=str(root / "binding.key"),
               OVERLEAF_BINDING_DIR=str(bind), OVERLEAF_CA_FILE=str(root / "fixture-ca.pem"))
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "remote.app:app_factory",
                          "--factory", "--host", "127.0.0.1", "--port", "8013",
                          "--no-access-log"], env=env)
    try:
        for _ in range(30):
            try:
                status, result = request("/healthz")
                if status == 200 and result["ok"]:
                    break
            except OSError:
                time.sleep(1)
        else:
            raise RuntimeError("Service not ready")
        init = {"protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "fixture", "version": "1"}}
        assert rpc("initialize", init)[0] == 401
        status, doc = request("/.well-known/oauth-protected-resource/mcp/overleaf")
        assert status == 200 and doc["resource"] == resource
        for subject in ("alpha", "beta"):
            token = tokens[subject]
            assert rpc("initialize", init, token)[0] == 200
            status, result = rpc("tools/list", {}, token)
            assert status == 200, "MCP listing HTTP status"
            tools = result.get("result", {}).get("tools", [])
            assert any(t["name"] == "auth_status" for t in tools), "Expected actual Overleaf tools"
            status, result = rpc("tools/call", {"name": "list_projects", "arguments": {}}, token)
            assert status == 200 and not result.get("result", {}).get("isError"), "Project list failed"
            serialized = json.dumps(result.get("result", {}))
            assert subject + "-project" in serialized
            assert ("beta" if subject == "alpha" else "alpha") + "-project" not in serialized
        print("Isolated packaged Overleaf tool discovery and two synthetic account project lists passed:", len(tools), "tools")
        paths["alpha"].unlink()
        assert rpc("initialize", init, tokens["alpha"])[0] == 401
        assert rpc("initialize", init, tokens["beta"])[0] == 200
        print("Local grant removal denies only the revoked identity")
    finally:
        p.terminate()
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()

    mock.shutdown()
    mock.server_close()
    thread.join(timeout=5)
