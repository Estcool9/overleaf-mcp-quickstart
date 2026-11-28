# Verification record

Last inspected: 2026-11-28

This record separates health checks and synthetic isolation tests from checks that require real Overleaf credentials.

## Live reference deployment checks

| Check | Result | Interpretation |
|---|---|---|
| MCPHub container | Running, restart count 0 | Host process healthy at inspection time |
| Auth bridge container | Running, Docker health `healthy` | Bridge health check passing |
| Bridge health endpoint on its LAN bind | HTTP 200 | Bridge process responding |
| Public account-linking portal | HTTP 200 | Portal route reaches the bridge |
| Overleaf login page | HTTP 200 | Configured Overleaf origin reachable |
| Public MCP route without authentication | HTTP 401 | Expected protected behavior; this is not an authenticated user test |
| Wrapper shell syntax | Passed | Launcher parses successfully |

The bridge's credential-binding API and a real user's `auth_status` result were not re-tested during this inspection. No Overleaf password or real session cookie was used.

## Automated repository tests

The CI suite checks:

- cookie conversion for custom HTTPS and local HTTP origins;
- cookie-jar file permissions (`0600`);
- rejection of unsafe cookie headers and non-origin base URLs;
- two concurrent synthetic identities receiving distinct home directories, XDG directories, and cookie jars;
- removal of the raw cookie environment variable before the MCP child process starts;
- cleanup of temporary runtime directories after process exit;
- startup with an empty cookie jar before a user has linked a session.

These tests prove the launcher's process-level isolation behavior. They do not prove isolation against a malicious process running under the same operating-system identity.

## Real multi-user acceptance test still required

A complete end-to-end multi-user test requires two separately authenticated MCPHub users and two Overleaf accounts (or two approved test users). Each person should link their own Overleaf account through the browser portal, then verify that:

1. `auth_status` reports an authenticated session for each user;
2. `list_projects` returns only projects visible to that user's Overleaf account;
3. edits made in one test project do not appear in the other user's project list;
4. revoking one user's binding does not affect the other user's session;
5. both users can operate concurrently without sharing a runtime directory.

No claim of a fully verified two-account Overleaf acceptance test should be made until this procedure has been completed with real, separately authorized accounts.
