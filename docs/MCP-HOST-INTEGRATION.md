# MCP host integration contract

The shared launcher is reusable across MCP hosts, but multi-user authentication is not automatic. A host adapter must provide the following behavior.

## Required host behavior

1. Authenticate each MCP client using the host's supported identity mechanism.
2. Derive a stable principal from the authenticated session. Never accept a username, account ID, or tenant ID supplied by the MCP tool caller as the authorization source.
3. Store the Overleaf session as a secret bound to that principal.
4. On each user's MCP stdio process launch, inject only that principal's session as `OVERLEAF_COOKIE_HEADER`.
5. Start a distinct launcher process for each `(MCP server, authenticated principal)` pair.
6. Stop the process and clear its temporary runtime when the principal disconnects or the credential is revoked.
7. Provide a browser flow for the user to authenticate directly with the configured Overleaf origin. The Overleaf password must never pass through the MCP host or the bridge.

## Process launch

A host process manager should launch:

```bash
/bin/sh /path/to/server/entrypoint.sh
```

with the following environment supplied by trusted host code:

```text
OVERLEAF_BASE_URL=https://overleaf.example.org
OVERLEAF_COOKIE_HEADER=<injected from the authenticated user's secret binding>
OVERLEAF_COOKIE_HELPER=/path/to/bridge/overleaf-cookie-header-to-jar.mjs
OVERLEAF_MCP_CLI=/path/to/overleaf-web-mcp/dist/cli.js
OVERLEAF_RUNTIME_ROOT=/dev/shm/overleaf-web-mcp
```

The placeholder value above is documentation only. Never put a real cookie in source control, a shared client configuration, a URL, or a log.

## Host adapter responsibilities

- **Identity adapter:** prove which principal is connecting.
- **Credential-store adapter:** encrypt and isolate one Overleaf cookie per principal, support replacement/revocation, and never expose another user's binding.
- **Browser callback adapter:** create an opaque, single-use, short-lived state tied to the initiating principal; validate the returned Overleaf session against the configured instance; persist it only to that principal's credential store.
- **Process adapter:** inject the correct secret into a fresh stdio process and isolate runtime state.
- **Lifecycle adapter:** handle expired/revoked sessions and clean up runtime state.

## Current implementation matrix

| Host / mode | Status | Notes |
|---|---|---|
| Local personal MCP clients | Supported by upstream | Use upstream `login` and `serve`; no shared credential broker is needed |
| MCPHub shared deployment | Reference adapter included | Uses MCPHub user auth and personal credential bindings |
| Other shared MCP hosts | Integration contract only | Implement a host-specific identity, secret-store, callback, and process adapter |

An MCP server endpoint being reachable over HTTP does not, by itself, guarantee per-user authentication or isolation. Do not point multiple users at one stdio process backed by one global Overleaf cookie.
