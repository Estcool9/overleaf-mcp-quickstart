# Verification record

Last updated: 2026-12-09

This record distinguishes local automated tests, live observations and operator-reported acceptance. It is not a security certification or a promise of compatibility with all installations.

| Evidence | Result |
| --- | --- |
| Initial matching source builds | MCPHub backend compilation and both Docker builds succeeded |
| Bridge mocked tests | 12 passed |
| Initial MCPHub focused tests | 5 passed |
| MCPHub non-regression suites | 151 passed |
| Subsequent consent correction | Backend compilation and 37 targeted tests across five suites passed (including 5 new consent tests; some tests overlap earlier runs) |
| Bridge non-root packaging | Imports and isolated automatic portal HTTP 200 succeeded |
| Live deployment | Coordinated deployment and later consent update succeeded with retained backup and rollback containers |
| Live existing account | Authenticated read-only project access succeeded |
| Live first-time provisioning | Two distinct restricted identities and two personal encrypted Overleaf bindings observed; no bindings to other MCP servers for those identities |
| Live anonymous start | Automatic start returned HTTP 200 and initiation redirected to the Overleaf login; no real user session created by this check |
| Final user experience | The deploying operator reported the corrected connection worked successfully after the consent fix |

Reference code: [hub consent commit](https://github.com/Estcool9/mcphub/commit/97303544f00140b673ccdccd3c8b61dfc823c473), [bridge packaging and handoff commit](https://github.com/Estcool9/overleaf-mcp-quickstart/commit/49b706fd4466501a2eb452aa92f63403ba9d9dc7). Counts are recorded without user identifiers, cookies, infrastructure addresses or project names.

## What remains deployment-specific

- Repeat complete browser consent, MCP initialization and read-only project listing with two separately authorized users; compare private project access against the provider UI, not just stored binding counts.
- Exercise other-resource denial, token and session expiry, revocation of one user, concurrent runtime isolation, rejected consent and rollback.
- Test the new portable Compose examples and each actual reverse proxy in staging. Production success on one self-hosted installation is not an independent review of every route or proof of isolation against hostile local processes.
- Re-run all gates after relevant upstream changes. No official upstream approval, registry listing of this adapter or stable binary release is implied.

See [installation](QUICKSTART-MCPHUB.md), [multi-user model](MULTI-USER.md), and [security policy](../SECURITY.md).
