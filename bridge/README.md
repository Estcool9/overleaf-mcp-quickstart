# MCPHub reference authentication bridge

This bridge is a **host-specific adapter** for MCPHub. It is not the Overleaf MCP server itself and it is not a generic OAuth server. Its responsibilities are to authenticate an MCPHub principal, run the browser-based Overleaf hand-off, validate the returned session cookie, and store that cookie in the same principal's encrypted MCPHub credential binding.

## Components

- `bridge.py` — browser portal, short-lived state management, Overleaf callback validation, and MCPHub credential-binding API calls.
- `overleaf-web-mcp-user.sh` — MCPHub stdio wrapper; configures the MCPHub-specific CLI path and invokes the host-neutral launcher.
- `overleaf-cookie-header-to-jar.mjs` — converts a cookie header into a private Netscape cookie jar scoped to `OVERLEAF_BASE_URL`.
- `../server/entrypoint.sh` — shared per-process runtime launcher.

## Configuration

The bridge reads these environment variables:

| Variable | Purpose |
|---|---|
| `HUB_URL` | Internal MCPHub origin, e.g. `http://mcphub:3000` |
| `PUBLIC_HUB_ORIGIN` | Public MCPHub origin used by the portal and host checks |
| `OVERLEAF_BASE_URL` | Public Overleaf origin used for login and callback validation |
| `STATE_TTL_SECONDS` | Lifetime of a browser-linking state; defaults to 600 seconds |

The Overleaf reverse proxy must route `/mcp-auth/callback` on the configured Overleaf host to this bridge. The MCPHub reverse proxy must route `/overleaf-connect/` to the bridge. Keep the bridge port private; expose only the required HTTPS paths through the reverse proxy.

## Deploying the reference adapter

1. Copy `.env.example` to `.env`, set your own HTTPS origins, and select an existing private Docker network shared with MCPHub. Run `docker compose config --quiet` and `docker compose up -d --build`. The bridge port binds to loopback; a containerized proxy can use the private network instead. Preserve the configured Host header.
2. Configure the reverse proxy routes described above.
3. Install `server/entrypoint.sh` into the MCPHub container data directory as `/app/data/overleaf-mcp-entrypoint.sh`.
4. Install `overleaf-cookie-header-to-jar.mjs` as `/app/data/overleaf-cookie-header-to-jar.mjs`.
5. Install `overleaf-web-mcp-user.sh` as `/app/data/overleaf-web-mcp-user.sh` and make it executable with mode `0700`.
6. Configure MCPHub's `overleaf` stdio server to launch that wrapper, explicitly set `OVERLEAF_BASE_URL` to the same supported origin, and inject the user's personal binding.

The bridge's credential-binding API is MCPHub-specific. For another host, build an adapter that follows [the host integration contract](../docs/MCP-HOST-INTEGRATION.md); do not reuse MCPHub API calls.

## Operational safety

- Do not publish the bridge port directly to the Internet.
- Do not log request URLs, callback state, cookies, MCPHub tokens, or request headers.
- Do not commit MCPHub configuration, credential databases, encryption keys, or backups.
- Treat the Docker host and MCPHub administrator as trusted operators.
- The bridge stores pending state in process memory; if it restarts during a login, the user must restart the linking flow.

## Upgrade and verification

Explicit HTTPS public origins are required. The exact configured Host (including any non-default port) is checked. Credential-bearing upstream requests reject redirects. Browser-cookie starts require matching Origin. The callback rechecks the initiating Hub principal. Review proxy Host preservation and configure the wrapper origin before upgrading. Keep the previous image and test on a separate deployment with synthetic identities, then two test accounts. The reference bridge cannot install a callback on an Overleaf instance you do not control. Live acceptance is required.
