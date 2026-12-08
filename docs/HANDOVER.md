# Handover

Community integration work makes the reference bridge portable by requiring explicit origins, refusing credential-bearing redirects, validating the configured Host and Origin, and rechecking the initiating Hub principal. Compose no longer assumes a specific host/network. See bridge/README.md for migration.

The launcher, upstream Overleaf tools and single source repository are retained. Offline tests cover configuration, redirect refusal, cookie conversion and process isolation. Live callback, expiry/revocation and two-account tests remain acceptance gates. Record CI and real test results before promoting images. No production service is modified by this repository change.

Additional tests exercise the actual local HTTP handler with mocked upstream identities and synthetic cookies, including expired and replayed state, changed principal and cross-origin denial. CI builds both images and checks their isolated runtime. Live browser authentication remains a separate requirement.

## Independent remote prototype (2026-12-08)

Branch feature/standalone-remote adds official MCP SDK 2.3.0 Streamable HTTP resource server, pinned RS256 access token verification, encrypted per-issuer/subject/client bindings and isolated per-operation upstream processes. Initial commit 40d058e77e4dab13f595df66ad3a7dbc7b1060e6 passed all 6 local HTTP/stdio tests. This follow-up adds the existing /mcp/overleaf resource path, concurrent subjects, wrong-signature rejection and an actual packaged runtime smoke in CI. Verify these new results. No real provider accounts were used. The required provider-side login and consent integration is still missing; this is not a production replacement. The current live Hub bridge remains unchanged.
