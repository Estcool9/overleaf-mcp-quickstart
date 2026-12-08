# Agent guide

Read README.md, SECURITY.md, bridge/README.md, docs/MCP-HOST-INTEGRATION.md and docs/VERIFICATION.md. Upstream MCP tools are maintained by mhmdaskari/overleaf-web-mcp; this repo owns the launcher and MCPHub reference bridge only. Keep both deployment modes in one codebase. Never include a real instance hostname, session cookie, credential binding, account name or private deployment inventory in source or tests.

Do not collect Overleaf passwords, weaken callback host/Origin/state validation, share a cookie across users, forward credentials across redirects, or bypass MCPHub binding permissions. A successful callback must be bound to the same authenticated principal at initiation and completion. Do not claim compatibility with other hosts or SSO providers without live testing.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -p 'test_*.py' -v`, `sh -n server/entrypoint.sh bridge/overleaf-web-mcp-user.sh` and `python3 -m py_compile bridge/bridge.py`. Use synthetic sessions only. Build both Docker images and smoke-test the bridge with configured example origins in isolation. Record actual test evidence; do not claim live OAuth or full account isolation from mocks alone. Use focused PRs; retain rollback images/data privately. See https://github.com/Estcool9/mcphub-integrations for distribution coordination.
