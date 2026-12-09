import io
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bridge

STATE = "s" * 43
NONCE = "n" * 43
IDENTITY = "a" * 24


class CallbackTests(unittest.TestCase):
    def setUp(self):
        bridge.PENDING.clear()
        self.handler = object.__new__(bridge.Handler)
        self.handler.finish_page = Mock()
        self.handler.continue_oauth = Mock()
        self.handler.headers = {}
        self.handler.wfile = io.BytesIO()
        self.handler.send_response = Mock()
        self.handler.send_header = Mock()
        self.handler.end_headers = Mock()
        self.flow = {"automatic": True, "begun": True, "nonce": NONCE,
                     "expires": time.time() + 60, "return_to": "", "username": "",
                     "token": "", "hub_cookie": ""}
        bridge.PENDING[STATE] = self.flow

    def tearDown(self):
        bridge.PENDING.clear()

    def browser(self, nonce=NONCE):
        self.handler.headers = {"Cookie": "synthetic-session=example; __Secure-mcp-ol-" + STATE[:16] + "=" + nonce}

    def test_wrong_browser_never_contacts_overleaf(self):
        self.browser("wrong")
        with patch.object(bridge, "AUTO_ENABLED", True), patch.object(bridge, "verify_overleaf_identity") as verify, patch.object(bridge, "hub_request") as hub:
            self.handler.callback(STATE)
            verify.assert_not_called()
            hub.assert_not_called()
            self.assertEqual(self.handler.finish_page.call_args.args[0], 403)

    def test_failed_identity_verification_never_writes(self):
        self.browser()
        with patch.object(bridge, "AUTO_ENABLED", True), patch.object(bridge, "verify_overleaf_identity", return_value=""), patch.object(bridge, "hub_request") as hub:
            self.handler.callback(STATE)
            hub.assert_not_called()
            self.assertEqual(self.handler.finish_page.call_args.args[0], 401)
            self.assertNotIn(STATE, bridge.PENDING)

    def test_failed_provisioning_never_writes_and_state_is_consumed(self):
        self.browser()
        with patch.object(bridge, "AUTO_ENABLED", True), patch.object(bridge, "verify_overleaf_identity", return_value=IDENTITY), patch.object(bridge, "hub_request") as hub, patch("builtins.open", unittest.mock.mock_open(read_data=b"x"*32)), patch.object(bridge, "provision_or_login", side_effect=RuntimeError("test")):
            self.handler.callback(STATE)
            hub.assert_not_called()
            self.assertEqual(self.handler.finish_page.call_args.args[0], 502)
            self.handler.callback(STATE)
            self.assertEqual(self.handler.finish_page.call_args.args[0], 410)

    def test_only_own_binding_is_written_and_nonce_stripped(self):
        self.browser()
        with patch.object(bridge, "AUTO_ENABLED", True), patch.object(bridge, "verify_overleaf_identity", return_value=IDENTITY), patch.object(bridge, "hub_request", return_value=(200, {"success": True})) as hub, patch("builtins.open", unittest.mock.mock_open(read_data=b"x"*32)), patch.object(bridge, "provision_or_login", return_value=("ol_"+IDENTITY, "synthetic-principal-token")):
            self.handler.callback(STATE)
            hub.assert_called_once_with("/api/credentials/overleaf", token="synthetic-principal-token", cookie="", method="PUT", payload={"values": {"env.OVERLEAF_COOKIE_HEADER": "synthetic-session=example"}})
            self.assertEqual(self.handler.finish_page.call_args.args[0], 200)

    def test_manual_expired_hub_identity_never_writes(self):
        self.flow.update({"automatic": False, "username": "manual-user", "token": "synthetic-expired"})
        self.handler.headers = {"Cookie": "synthetic-session=example"}
        with patch.object(bridge, "verify_overleaf_cookie", return_value=True), patch.object(bridge, "validate_hub_identity", return_value=""), patch.object(bridge, "hub_request") as hub:
            self.handler.callback(STATE)
            hub.assert_not_called()
            self.assertEqual(self.handler.finish_page.call_args.args[0], 401)


if __name__ == "__main__":
    unittest.main()
