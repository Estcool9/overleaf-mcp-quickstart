# Multi-user model

Multi-user support is a composition of four independent controls. It is not created by adding an HTTP route to a single-user MCP process.

## Identity and credential binding

The host authenticates the caller and resolves a principal from its own session. The Overleaf session must be stored against that principal in a credential store with per-user access checks. A caller must never be able to select a different user's credential by supplying an arbitrary username.

The included MCPHub adapter follows this model by validating the MCPHub identity and using MCPHub's per-user encrypted credential binding API.

## Process isolation

The host must start a separate MCP stdio process for each authenticated principal. `server/entrypoint.sh` creates a random private directory for each start and places the cookie jar, XDG profile, home directory, and local sync directory inside it. The launcher deletes that directory when it exits.

## Concurrency and session lifecycle

Two users may connect at the same time because each process receives a different cookie header and runtime path. Expired or revoked credentials should be replaced only in the owning user's credential binding. The host should stop the corresponding process when it disconnects or when the secret is revoked.

## Trust boundary

The launcher does not isolate a malicious process running under the same OS identity. A hardened shared service should use a separate container or OS account per tenant, restrict container capabilities, keep the cookie store outside source control, and treat the machine administrator as trusted.

## Acceptance test

The bridge tests in `bridge/tests/` cover mocked linking and callback checks. A complete multi-user acceptance test needs two real, separately authorized Overleaf accounts and project-level access comparisons. See [verification](VERIFICATION.md) for reported live results and the remaining acceptance checks.
