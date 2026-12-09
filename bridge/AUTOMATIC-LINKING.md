# Automatic Overleaf linking (candidate)

The original manual MCPHub account-linking page remains available. Automatic
linking is off by default. It requires a matching, independently reviewed host
implementation; do not enable it against a stock MCPHub or an earlier candidate
image. No public signups, administrator credentials or shared Overleaf cookies
are needed by this design.

## Operator contract

- `OVERLEAF_AUTO_PROVISION_ENABLED=1` explicitly enables the automatic portal.
- Set `OVERLEAF_BASE_URL` and `PUBLIC_HUB_ORIGIN` to the actual HTTPS origins,
  `HUB_URL` to the private host transport. This candidate supports root-mounted
  hosts. Keep callback and bridge routes behind the configured reverse proxies.
- Preserve the existing identity derivation secret (`OVERLEAF_PROVISIONING_SECRET`,
  at least 32 characters) during an upgrade; rotation is a separate migration.
- Mount the independent 32-byte assertion key at
  `OVERLEAF_PROVISION_KEY_FILE` (default `/run/secrets/overleaf-provision.key`),
  read-only in both trusted services. Never use a dashboard/admin credential here.
- The host must support POST `/internal/v1/overleaf/provision`, private-peer
  and HMAC verification, nonce/timestamp checks, collision refusal, and
  least-privilege identities. It must leave the public signup gate unchanged.
- The host must support POST `/oauth/overleaf/continue`. This is a browser form
  handoff, not consent: it validates the restricted identity, exact original
  Overleaf resource, client, redirect URI and PKCE, then renders normal consent.
  A dashboard credential must never be embedded in the redirect URL.
- Host authorization must deny all unrelated MCPs, alternate routes, keys and
  management operations to technical identities. Each binding and runtime
  must remain individual. A matching name alone does not grant authorization.

Automatic linking checks the actual upstream user ID, binds the callback to
a browser nonce on the Overleaf origin, consumes the callback once, verifies
the exact restricted host identity, and only then writes the user's personal
credential. A collision never resets an existing account. The manual path
revalidates its own host session before writing.

## Verification and release

Run `python3 -m unittest discover -s bridge/tests -v`. These tests use injected
mock responses, never real Overleaf sessions. Review and test both host and
bridge candidates together on an isolated instance, including full positive
and negative authorization cases, real user consent, cross-user isolation,
rollback and existing sessions. This branch is not evidence that production
multi-user linking works. Do not enable automatic mode until these gates pass.
