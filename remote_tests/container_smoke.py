"""Smoke the actual packaged Node Overleaf MCP behind the SDK.

Run only in an isolated container without any network or real credentials.
"""
import json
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
from cryptography.hazmat.primitives import serialization
from remote.app import binding_name, SCOPE

resource = "https://mcp.example.org/mcp/overleaf"
issuer = "https://auth.example.org/"
overleaf = "https://overleaf.example.org"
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


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    bind = root / "bindings"
    bind.mkdir(mode=0o700)
    key = Fernet.generate_key()
    (root / "binding.key").write_bytes(key)
    (root / "binding.key").chmod(0o600)
    signing = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    (root / "issuer.pem").write_bytes(signing.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    path = bind / binding_name(issuer, "fixture", "fixture-client")
    now = int(time.time())
    path.write_bytes(Fernet(key).encrypt(json.dumps({
        "issuer": issuer, "subject": "fixture", "client_id": "fixture-client",
        "resource": resource, "overleaf_origin": overleaf,
        "session": "fixture=synthetic", "expires_at": now + 600,
    }).encode()))
    path.chmod(0o600)
    token = jwt.encode({"iss": issuer, "aud": resource, "sub": "fixture",
                        "client_id": "fixture-client", "scope": SCOPE,
                        "iat": now, "exp": now + 300, "jti": "synthetic-id"},
                       signing, algorithm="RS256", headers={"typ": "at+jwt"})
    env = dict(os.environ, MCP_RESOURCE_URL=resource, MCP_AUTH_ISSUER=issuer,
               OVERLEAF_BASE_URL=overleaf, MCP_AUTH_PUBLIC_KEY_FILE=str(root / "issuer.pem"),
               OVERLEAF_BINDING_KEY_FILE=str(root / "binding.key"),
               OVERLEAF_BINDING_DIR=str(bind))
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
        assert rpc("initialize", init, token)[0] == 200
        status, result = rpc("tools/list", {}, token)
        assert status == 200, "MCP listing HTTP status"
        tools = result.get("result", {}).get("tools", [])
        assert any(t["name"] == "auth_status" for t in tools), "Expected actual Overleaf tools"
        print("Isolated packaged Overleaf tool discovery passed:", len(tools), "tools")
        path.unlink()
        assert rpc("initialize", init, token)[0] == 401
        print("Local grant removal denies subsequent requests")
    finally:
        p.terminate()
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
