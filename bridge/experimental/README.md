# Experimental trusted provisioning for MCPHub

**Status: review only; not a production release.** This is an optional reference primitive for a host integration, not a standalone authentication server or a replacement for the existing bridge.

## Problem

The existing automatic linking flow can succeed at Overleaf login and then fail when creating the MCPHub identity. Public MCPHub registration may be intentionally disabled. Do not solve this by opening public signup, sharing an administrator account, or storing a global Overleaf cookie.

## Candidate design

The bridge verifies the Overleaf session against its configured origin and obtains its immutable account ID. It attempts existing-account login first. A missing identity may be created only by a narrowly scoped internal provisioning service with service authentication, timestamp and replay checks, and a non-admin user with no STDIO install privileges. Existing identities are never overwritten, reset or promoted. Validate the final authenticated identity exactly before storing any personal credential. OAuth account linking must use the verified Overleaf identity rather than a previously logged-in dashboard account.

The host must enforce the same Overleaf-only boundary in OAuth consent, the dashboard/API, tool discovery and invocation, resource and prompt access, and all alternate transports. Do not rely on a UI filter. Ensure credential bindings and process runtimes are isolated by principal; preserve old bindings when migrating. The host-specific controller must additionally enforce a private transport/peer check, rate limits, fail-closed persistence, and secret handling. Keep the service key outside source control and logs. A memory-backed nonce cache is suitable only for a single-instance prototype; coordinate replay prevention in a replica deployment. Review password and cookie handling before enabling the route.

## Verification

Run the synthetic primitives test:

```sh
node bridge/experimental/test.mjs
```

The test passed with synthetic fixtures in an isolated Node container. It checks signatures, replay and expiry, malformed IDs and assertions, least privilege and identity collisions. The boundary helper is a candidate for integration, not independently sufficient to establish access isolation. A candidate MCPHub image and bridge image built successfully; the isolated Hub started. Full two-account integration testing has not completed. No deployment or stable release is claimed.

Before release, run the real integration against a separate Hub with synthetic upstream fixtures: public signup remains closed; unsigned or wrong-peer provisioning fails; both distinct identities are created; own credentials are isolated; all other MCPs, API paths and OAuth resources are denied; repeated and concurrent requests are safe; old users continue working; rollback works. Finally verify two consenting real Overleaf users and a fresh ChatGPT and Claude connection. Never publish real account IDs, cookies, tokens, private topology, settings, or deployment secrets.

See [multi-user model](../../docs/MULTI-USER.md) and [verification](../../docs/VERIFICATION.md).
