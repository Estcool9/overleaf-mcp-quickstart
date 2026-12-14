import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from auto_link import provision_or_login, validate_return_to

IDENTITY = "a" * 24
OTHER = "b" * 24
SECRET = "synthetic-identity-derivation-key-not-production"
KEY = b"x" * 32
ORIGIN = "https://hub.example.invalid"


def good(id=IDENTITY):
    return 200, {"success": True, "token": "synthetic-token",
                 "user": {"username": "ol_" + id, "isAdmin": False,
                          "allowStdioInstall": False}}


class AutoLinkTests(unittest.TestCase):
    def link(self, transport, checker=None, identity=IDENTITY):
        return provision_or_login(identity, transport,
                                  checker or Mock(return_value="ol_" + identity),
                                  SECRET, KEY, now_ms=1700000000000, nonce="c"*32)

    def test_existing_user_does_not_provision(self):
        hub = Mock(return_value=good())
        self.assertEqual(self.link(hub), ("ol_" + IDENTITY, "synthetic-token"))
        self.assertEqual(hub.call_count, 1)
        self.assertEqual(hub.call_args.args[0], "/api/auth/login")

    def test_new_user_uses_only_trusted_endpoint(self):
        hub = Mock(side_effect=[(401, {}), (201, {}), good()])
        self.assertEqual(self.link(hub)[0], "ol_" + IDENTITY)
        self.assertEqual([x.args[0] for x in hub.call_args_list],
                         ["/api/auth/login", "/internal/v1/overleaf/provision", "/api/auth/login"])
        payload = hub.call_args_list[1].kwargs
        self.assertEqual(payload["payload"]["id"], IDENTITY)
        self.assertEqual(len(payload["assertion"]), 64)

    def test_collision_never_adopted(self):
        hub = Mock(side_effect=[(401, {}), (409, {}), (401, {})])
        with self.assertRaises(RuntimeError):
            self.link(hub)

    def test_auth_failure_does_not_trigger_registration(self):
        hub = Mock(return_value=(403, {}))
        with self.assertRaises(RuntimeError):
            self.link(hub)
        self.assertEqual(hub.call_count, 1)

    def test_wrong_identity_or_privilege_refused(self):
        for result in (good(OTHER), (200, {"success": True, "token": "test",
                        "user": {"username": "ol_" + IDENTITY, "isAdmin": True,
                                 "allowStdioInstall": False}})):
            with self.subTest(result=result[1]["user"]):
                with self.assertRaises(RuntimeError):
                    self.link(Mock(return_value=result))
        with self.assertRaises(RuntimeError):
            self.link(Mock(return_value=good()), Mock(return_value="ol_" + OTHER))

    def test_invalid_identity_never_contacts_host(self):
        hub = Mock()
        with self.assertRaises(ValueError):
            self.link(hub, identity="admin")
        hub.assert_not_called()

    def test_return_resource_is_exact_and_no_tokens_in_url(self):
        url = ORIGIN + "/oauth/authorize?client_id=test&redirect_uri=https%3A%2F%2Fclient.example.invalid%2Fcallback&response_type=code&resource=" + ORIGIN + "/mcp/overleaf"
        self.assertEqual(validate_return_to(url, ORIGIN), url)
        for bad in (url + "&token=bad", url + "&client_id=duplicate",
                    url.replace("/mcp/overleaf", "/mcp/nextcloud"),
                    url.replace("https://hub.", "https://untrusted.", 1),
                    url + "#fragment"):
            self.assertEqual(validate_return_to(bad, ORIGIN), "")

    def test_return_resource_accepts_one_trailing_slash_only(self):
        base = ORIGIN + "/oauth/authorize?client_id=test&redirect_uri=https%3A%2F%2Fclient.example.invalid%2Fcallback&response_type=code&resource=" + ORIGIN + "/mcp/overleaf"
        self.assertEqual(validate_return_to(base + "/", ORIGIN), base + "/")
        for bad in (base + "//", base + "x", base + "/x"):
            self.assertEqual(validate_return_to(bad, ORIGIN), "")


if __name__ == "__main__":
    unittest.main()
