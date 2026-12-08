# Standalone remote Overleaf resource server — staging

This is a new independent Streamable HTTP resource server using the official Python MCP SDK. It preserves the existing Overleaf Web MCP tool implementation and starts a fresh stdio process for each authenticated operation. There is no MCPHub API, shared cookie, Docker socket or provider-specific modification of the gateway.

**Not a production login solution yet.** Overleaf Web MCP uses a browser session rather than a supported Overleaf OAuth API. This service deliberately delegates authorization to a real authorization server and expects a trusted, provider-side identity/consent adapter to establish a matching session binding. That adapter must be implemented and reviewed for the operator-owned Overleaf instance before URL-only browser onboarding works. Do not copy passwords or sessions into the client or invent an identity assertion from a username. The current working MCPHub bridge is unchanged.

## Operator contract

- `MCP_RESOURCE_URL`: exact external HTTPS URL (exact path /mcp or /mcp/overleaf).
- `MCP_AUTH_ISSUER`: exact trusted OAuth issuer.
- `MCP_AUTH_PUBLIC_KEY_FILE`: pinned RSA public verification key; rotate by controlled restart.
- `OVERLEAF_BASE_URL`: trusted configured HTTPS Overleaf origin.
- `OVERLEAF_BINDING_DIR`: private, read-only mount of authorized per-client grants, directory mode 0700.
- `OVERLEAF_BINDING_KEY_FILE`: private Fernet key file (0600).
- The OAuth provider must issue short-lived RS256 access tokens of type at+jwt with exact issuer/resource audience, sub, client_id, jti, iat, exp and scope overleaf:mcp. No static shared token or ID token.
- A trusted first-party credential adapter must prove the provider account and explicit consent, and create an encrypted binding for the tuple (issuer, subject, OAuth client ID), using the exact schema in app.py. It is not a public ingestion API. Deletion disables the binding for subsequent requests. An in-flight operation may finish; no retry.
- The service supports a single configured Overleaf origin. It disables local filesystem/browser effects, and processes are recreated per operation, so local-file workflows spanning calls are intentionally unsupported. Process separation is not a strong OS tenant sandbox: keep trusted workgroups only unless the Overleaf deployment and runtime have real tenant isolation.
- SDK handles HTTP/metadata/bearer enforcement; the service never issues tokens. The authorization server must implement registration (or supported client preregistration), PKCE, consent, refresh/revocation. External token revocation requires issuer support; local binding deletion is the immediate resource-side revocation mechanism.

## Tests

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r remote/requirements.txt -r remote/requirements-test.txt
python -m unittest discover -s remote_tests -p 'test_*.py' -v
```

Tests use generated signing/encryption keys, fake identities and a real isolated stdio fixture; no real user data. The Docker recipe is a separate staging image and is not published to a stable tag. Before any public routing, test the actual provider login, two real consenting accounts, expiry/revocation, resource and issuer migration, restart, and backup/rollback. Do not change the existing production URL or issuer until acceptance.

The packaged-runtime smoke test (`remote_tests/container_smoke.py`) discovers the actual pinned upstream tools over HTTP against a synthetic HTTPS loopback fixture in a network-isolated container, using only generated credentials, then verifies revocation. It does not authenticate to Overleaf or exercise real provider operations.
 
An optional operator-controlled `OVERLEAF_CA_FILE` adds a trusted private CA to Node's trust store; TLS verification is never disabled. The fixture demonstrates two separate project lists and revocation without contacting a real Overleaf server.
