"""Standalone authenticated Overleaf MCP resource server (staging).

OAuth authorization is delegated to an operator-approved authorization server.
No login form, browser cookie collection endpoint, Hub API or token issuer here.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import anyio
import jwt
from cryptography.fernet import Fernet, InvalidToken
from mcp import types
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.lowlevel import Server
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.exceptions import MCPError
from starlette.responses import JSONResponse
from starlette.routing import Route

SCOPE = "overleaf:mcp"
MAX_BINDING = 32768
MAX_SESSION = 8192


def https_url(value: str, *, origin_only: bool = False) -> str:
    p = urlsplit(value)
    if (p.scheme != "https" or not p.hostname or p.username or p.password
            or p.query or p.fragment or (origin_only and p.path not in ("", "/"))):
        raise ValueError("Invalid configured HTTPS URL")
    return value


@dataclass(frozen=True)
class Settings:
    resource: str
    issuer: str
    overleaf: str
    verification_key_file: Path
    binding_key_file: Path
    binding_dir: Path
    launcher: tuple[str, ...] = ("/usr/local/bin/overleaf-mcp-entrypoint.sh",)
    timeout: int = 120
    concurrency: int = 8
    overleaf_ca_file: Path | None = None

    def __post_init__(self):
        https_url(self.resource)
        https_url(self.issuer)
        https_url(self.overleaf, origin_only=True)
        if urlsplit(self.resource).path not in ("/mcp", "/mcp/overleaf"):
            raise ValueError("Expected the configured /mcp or /mcp/overleaf resource path")
        if not (1 <= self.concurrency <= 32 and 5 <= self.timeout <= 300):
            raise ValueError("Invalid operation bounds")
        if not self.launcher or not Path(self.launcher[0]).is_absolute():
            raise ValueError("Launcher must be an absolute operator-controlled command")
        if self.overleaf_ca_file is not None and (not self.overleaf_ca_file.is_absolute() or not self.overleaf_ca_file.is_file()):
            raise ValueError("Expected an operator-controlled CA file")

    @classmethod
    def from_env(cls):
        return cls(os.environ["MCP_RESOURCE_URL"], os.environ["MCP_AUTH_ISSUER"],
                   os.environ["OVERLEAF_BASE_URL"],
                   Path(os.environ["MCP_AUTH_PUBLIC_KEY_FILE"]),
                   Path(os.environ["OVERLEAF_BINDING_KEY_FILE"]),
                   Path(os.environ["OVERLEAF_BINDING_DIR"]),
                   overleaf_ca_file=Path(os.environ["OVERLEAF_CA_FILE"]) if os.environ.get("OVERLEAF_CA_FILE") else None)


def private_read(path: Path, limit: int) -> bytes:
    # Refuse symlinks, non-regular files and group/world-accessible secrets.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        mode = os.fstat(f.fileno()).st_mode
        if not stat.S_ISREG(mode) or mode & 0o077:
            raise ValueError("Unsafe secret file permissions")
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Secret record exceeds limit")
    return data


def binding_name(issuer: str, subject: str, client_id: str) -> str:
    return hashlib.sha256(json.dumps([issuer, subject, client_id], separators=(",", ":")).encode()).hexdigest() + ".enc"


class Bindings:
    """Read-only grant boundary for a trusted provider-side credential adapter.

    Never derive identity from tool arguments. A separate authorized integration
    must establish the provider account and consent before writing a grant.
    """
    def __init__(self, settings: Settings):
        self.settings = settings
        self.cipher = Fernet(private_read(settings.binding_key_file, 1024).strip())
        st = settings.binding_dir.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_mode & 0o077:
            raise ValueError("Binding directory must be private")

    def get(self, identity: AccessToken) -> str:
        s = self.settings
        if not identity.subject or identity.resource != s.resource or SCOPE not in identity.scopes:
            raise ValueError("Invalid identity")
        path = s.binding_dir / binding_name(s.issuer, identity.subject, identity.client_id)
        value = json.loads(self.cipher.decrypt(private_read(path, MAX_BINDING)))
        if not isinstance(value, dict):
            raise ValueError("Invalid binding")
        expected = {"issuer": s.issuer, "subject": identity.subject,
                    "client_id": identity.client_id, "resource": s.resource,
                    "overleaf_origin": s.overleaf}
        if any(value.get(k) != v for k, v in expected.items()):
            raise ValueError("Binding identity mismatch")
        expiry = value.get("expires_at")
        if type(expiry) is not int or expiry <= int(time.time()):
            raise ValueError("Binding expired")
        session = value.get("session")
        if not isinstance(session, str) or not session or len(session.encode()) > MAX_SESSION or any(c in session for c in "\r\n\0"):
            raise ValueError("Invalid bound session")
        return session


class Verifier:
    """RFC 9068-style access tokens from a configured RS256 authority.

    Pin the issuer, resource audience, signing key, token type and granted scope.
    No token-controlled key URL, algorithm, identity or upstream endpoint.
    """
    def __init__(self, settings: Settings, bindings: Bindings):
        self.settings = settings
        self.bindings = bindings
        self.key = settings.verification_key_file.read_bytes()
        # Validate key on startup, rather than accepting arbitrary key material.
        from cryptography.hazmat.primitives.serialization import load_pem_public_key
        from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
        key = load_pem_public_key(self.key)
        if not isinstance(key, RSAPublicKey) or key.key_size < 2048:
            raise ValueError("Expected a trusted RSA public key (2048+ bits)")

    async def verify_token(self, token: str):
        if not token or len(token) > 16384:
            return None
        try:
            if jwt.get_unverified_header(token).get("typ") not in ("at+jwt", "application/at+jwt"):
                return None
            c = jwt.decode(token, self.key, algorithms=["RS256"],
                           audience=self.settings.resource, issuer=self.settings.issuer,
                           options={"require": ["iss", "aud", "sub", "exp", "iat", "jti", "client_id", "scope"]})
            if c["aud"] != self.settings.resource and c["aud"] != [self.settings.resource]:
                return None
            if any(not isinstance(c[k], str) or not 1 <= len(c[k]) <= 512
                   for k in ("sub", "client_id", "jti")) or not isinstance(c["scope"], str):
                return None
            if type(c["exp"]) is not int or type(c["iat"]) is not int or c["exp"] - c["iat"] > 3600:
                return None
            scopes = c["scope"].split()
            if SCOPE not in scopes:
                return None
            identity = AccessToken(token=token, client_id=c["client_id"], subject=c["sub"],
                                   resource=self.settings.resource, scopes=scopes, expires_at=c["exp"])
            self.bindings.get(identity)
            return identity
        except (jwt.PyJWTError, ValueError, TypeError, OSError, InvalidToken):
            return None


class StdioBackend:
    def __init__(self, settings: Settings, bindings: Bindings):
        self.settings = settings
        self.bindings = bindings
        self.slots = anyio.Semaphore(settings.concurrency)

    async def run(self, identity: AccessToken, operation: str, params):
        s = self.settings
        try:
            with anyio.fail_after(s.timeout):
                async with self.slots:
                    # Re-read after queueing: local revocation takes effect on the
                    # next operation. No shared process or cross-user cache.
                    if identity.expires_at is None or identity.expires_at <= time.time():
                        raise ValueError("Token expired")
                    session = self.bindings.get(identity)
                    child = StdioServerParameters(
                        command=s.launcher[0], args=list(s.launcher[1:]),
                        env={"PATH": "/usr/local/bin:/usr/bin:/bin",
                             "OVERLEAF_BASE_URL": s.overleaf,
                             "OVERLEAF_COOKIE_HEADER": session,
                             "OVERLEAF_ALLOWED_EFFECTS": "overleaf-read,overleaf-write,compile",
                             **({"NODE_EXTRA_CA_CERTS": str(s.overleaf_ca_file)} if s.overleaf_ca_file else {})},
                    )
                    # Never relay child diagnostics (they may contain credentials).
                    with open(os.devnull, "w") as err:
                        async with stdio_client(child, errlog=err) as (read, write):
                            async with ClientSession(read, write, read_timeout_seconds=s.timeout) as upstream:
                                await upstream.initialize()
                                if operation == "list":
                                    result = await upstream.list_tools(params=params)
                                    return result.model_copy(update={"ttl_ms": 0, "cache_scope": "private"})
                                if operation == "call":
                                    result = await upstream.call_tool(params.name, params.arguments)
                                    if isinstance(result, types.CallToolResult):
                                        return result
                                    raise ValueError("Unsupported upstream response")
                                raise ValueError("Unsupported operation")
        except Exception:
            # No retries of writes and no raw upstream exceptions in responses.
            raise MCPError(-32000, "Overleaf operation failed; verify authorization and session status.") from None


def create_app(settings: Settings, backend_factory=StdioBackend):
    bindings = Bindings(settings)
    verifier = Verifier(settings, bindings)
    backend = backend_factory(settings, bindings)

    def principal():
        identity = get_access_token()
        if not identity or not identity.subject or identity.resource != settings.resource or SCOPE not in identity.scopes:
            raise MCPError(-32001, "Overleaf authorization required.")
        return identity

    async def list_tools(_ctx, params):
        return await backend.run(principal(), "list", params)

    async def call_tool(_ctx, params):
        return await backend.run(principal(), "call", params)

    async def health(_request):
        return JSONResponse({"ok": True, "service": "overleaf-remote", "mode": "external-authorization"})

    server = Server("Overleaf Remote", version="0.1.0", on_list_tools=list_tools, on_call_tool=call_tool)
    origin = urlsplit(settings.resource)
    return server.streamable_http_app(
        streamable_http_path=origin.path, json_response=True, stateless_http=True,
        max_request_body_size=1024 * 1024,
        auth=AuthSettings(issuer_url=settings.issuer, resource_server_url=settings.resource,
                          required_scopes=[SCOPE], validate_token_resource=True),
        token_verifier=verifier,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[origin.netloc], allowed_origins=[origin.scheme + "://" + origin.netloc]),
        custom_starlette_routes=[Route("/healthz", health)],
    )


def app_factory():
    return create_app(Settings.from_env())
