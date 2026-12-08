import importlib.util
import os
import unittest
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
