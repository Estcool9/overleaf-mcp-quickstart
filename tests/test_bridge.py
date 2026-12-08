import importlib.util
import os
import unittest
import http.client
import json
import threading
import time
from urllib.parse import parse_qs, urlparse
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

with patch.dict(os.environ, {
    "HUB_URL": "http://mcphub:3000",
    "PUBLIC_HUB_ORIGIN": "https://hub.example.org",
    "OVERLEAF_BASE_URL": "https://overleaf.example.org",
    "STATE_TTL_SECONDS": "600",
}):
    spec = importlib.util.spec_from_file_location("bridge", Path("bridge/bridge.py"))
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)


class BridgeTests(unittest.TestCase):
    def test_configured_origins(self):
        for value in ("", "http://example.org", "https://x@y.example.org", "https://example.org/path", "https://example.org?q=x", "https://example.org:bad", "https://example.org/#x"):
            with patch.dict(os.environ, {"TEST_ORIGIN": value}):
                with self.assertRaises(ValueError):
                    bridge.configured_origin("TEST_ORIGIN")
        with patch.dict(os.environ, {"TEST_ORIGIN": "https://OVERLEAF.example.org:8443/"}):
            self.assertEqual(bridge.configured_origin("TEST_ORIGIN"), "https://overleaf.example.org:8443")

    def test_no_redirect(self):
        with self.assertRaises(HTTPError):
            bridge.NoRedirect().redirect_request(bridge.Request("https://hub.example.org"), None, 302, "", {}, "https://other.example.org")

    def test_cookie_header(self):
        self.assertTrue(bridge.valid_cookie_header("synthetic=one"))
        for value in ("", "a", "a=b\r\nx=y", "a=b\0", "a=" + "x" * 8192):
            self.assertFalse(bridge.valid_cookie_header(value))

    def test_configuration_not_hardcoded(self):
        self.assertEqual(bridge.OVERLEAF_AUTHORITY, "overleaf.example.org")
        self.assertEqual(bridge.HUB_AUTHORITY, "hub.example.org")
        self.assertIn("__OVERLEAF_AUTHORITY__", bridge.PAGE)


class CallbackTests(unittest.TestCase):
    def setUp(self):
        bridge.PENDING.clear()
        self.server = bridge.Server(("127.0.0.1", 0), bridge.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.identities = {"synthetic-token-a": "test-a", "synthetic-token-b": "test-b"}
        self.writes = []

        def write_binding(path, *, token="", cookie="", method="GET", payload=None):
            self.writes.append((path, token, method, payload))
            return 200, {"success": True}

        self.patches = [
            patch.object(bridge, "validate_hub_identity", side_effect=lambda token, cookie: self.identities.get(token, "")),
            patch.object(bridge, "verify_overleaf_cookie", side_effect=lambda value: value in ("synthetic=a", "synthetic=b")),
            patch.object(bridge, "hub_request", side_effect=write_binding),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        for p in reversed(self.patches):
            p.stop()
        bridge.PENDING.clear()

    def request(self, method, path, headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request(method, path, headers=headers)
            result = connection.getresponse()
            return result.status, result.read()
        finally:
            connection.close()

    def start(self, token):
        status, body = self.request("POST", "/overleaf-connect/start", {
            "Host": "hub.example.org", "Origin": "https://hub.example.org",
            "X-Auth-Token": token,
        })
        self.assertEqual(status, 200)
        auth_url = json.loads(body)["authorizationUrl"]
        self.assertEqual(urlparse(auth_url).netloc, "overleaf.example.org")
        return parse_qs(urlparse(auth_url).query)["redir"][0]

    def callback(self, path, cookie, host="overleaf.example.org"):
        return self.request("GET", path, {"Host": host, "Cookie": cookie})[0]

    def test_two_principals_keep_distinct_bindings_and_single_use_state(self):
        a = self.start("synthetic-token-a")
        b = self.start("synthetic-token-b")
        self.assertNotEqual(a, b)
        self.assertEqual(self.callback(b, "synthetic=b"), 200)
        self.assertEqual(self.callback(a, "synthetic=a"), 200)
        self.assertEqual(self.callback(a, "synthetic=a"), 410)
        self.assertEqual(self.writes, [
            ("/api/credentials/overleaf", "synthetic-token-b", "PUT",
             {"values": {"env.OVERLEAF_COOKIE_HEADER": "synthetic=b"}}),
            ("/api/credentials/overleaf", "synthetic-token-a", "PUT",
             {"values": {"env.OVERLEAF_COOKIE_HEADER": "synthetic=a"}}),
        ])

    def test_expired_or_changed_principal_does_not_store_binding(self):
        path = self.start("synthetic-token-a")
        self.identities["synthetic-token-a"] = "test-b"
        self.assertEqual(self.callback(path, "synthetic=a"), 401)
        self.assertEqual(self.writes, [])
        self.assertEqual(self.callback(path, "synthetic=a"), 410)

    def test_expired_state_is_rejected(self):
        path = self.start("synthetic-token-a")
        state = parse_qs(urlparse(path).query)["state"][0]
        with bridge.LOCK:
            bridge.PENDING[state]["expires"] = time.time() - 1
        self.assertEqual(self.callback(path, "synthetic=a"), 410)
        self.assertEqual(self.writes, [])

    def test_wrong_host_does_not_consume_state_and_invalid_cookie_fails(self):
        path = self.start("synthetic-token-a")
        self.assertEqual(self.callback(path, "synthetic=a", host="other.example.org"), 400)
        self.assertEqual(self.callback(path, "invalid"), 401)
        self.assertEqual(self.callback(path, "synthetic=a"), 410)
        self.assertEqual(self.writes, [])

    def test_unauthenticated_or_cross_origin_start_is_denied(self):
        for headers, expected in [
            ({"Host": "hub.example.org", "Origin": "https://other.example.org",
              "X-Auth-Token": "synthetic-token-a"}, 403),
            ({"Host": "hub.example.org", "Cookie": "synthetic-hub=a"}, 403),
            ({"Host": "hub.example.org"}, 401),
            ({"Host": "other.example.org", "X-Auth-Token": "synthetic-token-a"}, 403),
        ]:
            status, _ = self.request("POST", "/overleaf-connect/start", headers)
            self.assertEqual(status, expected)
        self.assertEqual(self.writes, [])
        self.assertEqual(bridge.PENDING, {})
