"""HTTP/stdio transport acceptance with synthetic identities, not real Overleaf."""
import json
import os
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from starlette.testclient import TestClient

from remote.app import Settings, SCOPE, binding_name, create_app

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = "https://mcp.example.org/mcp/overleaf"
ISSUER = "https://auth.example.org/"
OVERLEAF = "https://overleaf.example.org"


class RemoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.signing = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.bindings = root / "bindings"
        self.bindings.mkdir(mode=0o700)
        key = Fernet.generate_key()
        (root / "binding.key").write_bytes(key)
        (root / "binding.key").chmod(0o600)
        (root / "issuer.pem").write_bytes(self.signing.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
        self.cipher = Fernet(key)
        self.settings = Settings(RESOURCE, ISSUER, OVERLEAF, root / "issuer.pem",
                                 root / "binding.key", self.bindings,
                                 launcher=(sys.executable, str(ROOT / "remote_tests" / "fixture_stdio.py")),
                                 timeout=20)
        self.bind("alpha")
        self.bind("beta")
        self.client = TestClient(create_app(self.settings), base_url="https://mcp.example.org")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def bind(self, subject, client_id="fixture-client", **overrides):
        record = {"issuer": ISSUER, "subject": subject, "client_id": client_id,
                  "resource": RESOURCE, "overleaf_origin": OVERLEAF,
                  "session": "fixture=" + subject, "expires_at": int(time.time()) + 600}
        record.update(overrides)
        path = self.bindings / binding_name(ISSUER, subject, client_id)
        path.write_bytes(self.cipher.encrypt(json.dumps(record).encode()))
        path.chmod(0o600)
        return path

    def token(self, subject="alpha", typ="at+jwt", **overrides):
        now = int(time.time())
        claims = {"iss": ISSUER, "aud": RESOURCE, "sub": subject,
                  "client_id": "fixture-client", "scope": SCOPE,
                  "iat": now, "exp": now + 300, "jti": "synthetic-id"}
        claims.update(overrides)
        return jwt.encode(claims, self.signing, algorithm="RS256", headers={"typ": typ})

    def rpc(self, method, params, token=None):
        headers = {"Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": "2025-11-25"}
        if token:
            headers["Authorization"] = "Bearer " + token
        return self.client.post("/mcp/overleaf", headers=headers,
                                json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params})

    def initialize(self, token=None):
        return self.rpc("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                       "clientInfo": {"name": "fixture", "version": "1"}}, token)

    def test_metadata_and_anonymous_denial(self):
        response = self.initialize()
        self.assertEqual(response.status_code, 401)
        self.assertIn("resource_metadata", response.headers["WWW-Authenticate"])
        doc = self.client.get("/.well-known/oauth-protected-resource/mcp/overleaf").json()
        self.assertEqual(doc["resource"], RESOURCE)
        self.assertIn(ISSUER, doc["authorization_servers"])

    def test_authentication_and_two_real_stdio_processes(self):
        for subject in ("alpha", "beta", "alpha"):
            token = self.token(subject)
            self.assertEqual(self.initialize(token).status_code, 200)
            listing = self.rpc("tools/list", {}, token)
            self.assertEqual(listing.status_code, 200, listing.text)
            self.assertEqual(listing.json()["result"]["tools"][0]["name"], "fixture_identity")
            result = self.rpc("tools/call", {"name": "fixture_identity",
                              "arguments": {"subject": "beta" if subject == "alpha" else "alpha"}}, token)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()["result"]["content"][0]["text"], subject)

    def test_parallel_subjects(self):
        def invoke(subject):
            response = self.rpc("tools/call", {"name": "fixture_identity", "arguments": {}}, self.token(subject))
            self.assertEqual(response.status_code, 200, response.text)
            return response.json()["result"]["content"][0]["text"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(invoke, ["alpha", "beta"])), ["alpha", "beta"])

    def test_wrong_signature(self):
        now = int(time.time())
        wrong_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        bad = jwt.encode({"iss": ISSUER, "aud": RESOURCE, "sub": "alpha",
                          "client_id": "fixture-client", "scope": SCOPE,
                          "iat": now, "exp": now + 300, "jti": "synthetic-id"},
                         wrong_key, algorithm="RS256", headers={"typ": "at+jwt"})
        self.assertEqual(self.initialize(bad).status_code, 401)

    def test_invalid_claims_and_missing_grant(self):
        bad = [self.token("unknown"), self.token(client_id="another-client"),
               self.token(aud="https://other.example.org/mcp"),
               self.token(aud=[RESOURCE, "https://other.example.org/mcp"]),
               self.token(iss="https://other.example.org/"), self.token(scope="other"),
               self.token(exp=int(time.time()) - 1), self.token(typ="JWT")]
        for token in bad:
            self.assertEqual(self.initialize(token).status_code, 401)

    def test_revoke_and_binding_mismatch(self):
        path = self.bindings / binding_name(ISSUER, "alpha", "fixture-client")
        path.unlink()
        self.assertEqual(self.initialize(self.token()).status_code, 401)
        self.bind("alpha", resource="https://other.example.org/mcp")
        self.assertEqual(self.initialize(self.token()).status_code, 401)

    def test_expired_or_unsafe_binding(self):
        path = self.bind("alpha", expires_at=int(time.time()) - 1)
        self.assertEqual(self.initialize(self.token()).status_code, 401)
        path = self.bind("alpha")
        path.chmod(0o644)
        self.assertEqual(self.initialize(self.token()).status_code, 401)

    def test_health(self):
        self.assertTrue(self.client.get("/healthz").json()["ok"])


if __name__ == "__main__":
    unittest.main()
