"""Opt-in automatic account linking for an explicitly trusted MCP host.

This module does not expose a public registration API. Only the bridge, after
verifying the user's own Overleaf session, may ask its configured host to
provision a restricted principal. Tests inject fake transports.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
from urllib.parse import parse_qsl, urlsplit

_ID = re.compile(r"[a-f0-9]{24}")
_OAUTH_FIELDS = frozenset({
    "client_id", "redirect_uri", "response_type", "scope", "state",
    "resource", "code_challenge", "code_challenge_method",
})


def validate_return_to(value: str, origin: str) -> str:
    """Accept only the configured host's Overleaf authorization request."""
    if not isinstance(value, str) or not value or len(value) > 8192:
        return ""
    try:
        parts, base = urlsplit(value), urlsplit(origin)
        if (base.scheme != "https" or base.username or base.password or
                base.path not in ("", "/") or base.query or base.fragment or
                parts.scheme != base.scheme or parts.netloc != base.netloc or
                parts.username or parts.password or parts.fragment or
                parts.path != "/oauth/authorize"):
            return ""
        pairs = parse_qsl(parts.query, keep_blank_values=True, max_num_fields=16)
        params = dict(pairs)
        if len(pairs) != len(params) or not set(params) <= _OAUTH_FIELDS:
            return ""
        if (not params.get("client_id") or not params.get("redirect_uri") or
                params.get("response_type") != "code" or
                params.get("resource") not in (origin.rstrip("/") + "/mcp/overleaf",
                                               origin.rstrip("/") + "/mcp/overleaf/")):
            return ""
        return value
    except (TypeError, ValueError):
        return ""


def provision_or_login(account_id, hub_request, validate_identity,
                       derivation_secret, assertion_key, *,
                       now_ms=None, nonce=None):
    """Return only the authenticated, non-privileged matching principal.

    Existing credentials are never reset. The host must enforce the resource
    boundary independently of this client and reject unauthenticated assertions.
    """
    if not isinstance(account_id, str) or not _ID.fullmatch(account_id):
        raise ValueError("Invalid verified account identity")
    if not isinstance(derivation_secret, str) or len(derivation_secret) < 32:
        raise RuntimeError("Identity derivation is not configured")
    name = "ol_" + account_id
    digest = hmac.new(derivation_secret.encode(), account_id.encode("ascii"),
                      hashlib.sha256).digest()
    password = "Aa9!" + base64.urlsafe_b64encode(digest).decode().rstrip("=")

    def login():
        return hub_request("/api/auth/login", method="POST",
                           payload={"username": name, "password": password})

    status, result = login()
    if status == 401:
        if not isinstance(assertion_key, bytes) or len(assertion_key) != 32:
            raise RuntimeError("Trusted provisioning is not configured")
        body = {"id": account_id, "nonce": nonce or secrets.token_hex(16),
                "ts": now_ms if now_ms is not None else int(time.time() * 1000),
                "password": password}
        signed = "\n".join(("overleaf-provision-v1", body["id"], body["nonce"],
                            str(body["ts"]), body["password"]))
        signature = hmac.new(assertion_key, signed.encode(), hashlib.sha256).hexdigest()
        status, _ = hub_request("/internal/v1/overleaf/provision", method="POST",
                                payload=body, assertion=signature)
        if status not in (201, 409):
            raise RuntimeError("Trusted provisioning rejected")
        # A concurrent creation may return 409. Never reset or adopt it:
        # only a successful login with our derived credential is accepted.
        status, result = login()
    user = result.get("user") if isinstance(result, dict) else None
    token = result.get("token") if isinstance(result, dict) else None
    if (status != 200 or result.get("success") is not True or
            not isinstance(user, dict) or user.get("username") != name or
            user.get("isAdmin") is not False or
            user.get("allowStdioInstall") is not False or
            not isinstance(token, str) or not token or len(token) > 8192 or
            validate_identity(token, "") != name):
        raise RuntimeError("Unable to authenticate the exact restricted identity")
    return name, token
