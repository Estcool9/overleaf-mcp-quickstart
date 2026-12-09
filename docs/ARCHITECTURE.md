# Architecture

## Components

```text
MCP client
   │ MCP stdio
   ▼
MCP host / per-user process manager
   │ authenticated principal + user-scoped secret
   ▼
server/entrypoint.sh
   ├── unique private runtime directory
   ├── per-process HOME and XDG_CONFIG_HOME
   ├── per-process cookie jar (0600)
   ├── per-process local sync root
   └── upstream overleaf-web-mcp CLI
           │ HTTPS + browser-facing Overleaf APIs
           ▼
      configured Overleaf instance
```

The launcher is independent of MCPHub and starts the upstream MCP server over stdio. It does not expose a network listener or implement OAuth. The MCP host is responsible for authenticating clients and supplying the correct session secret for each process.

## Runtime contract

| Variable | Purpose |
|---|---|
| `OVERLEAF_BASE_URL` | Overleaf origin; defaults to `https://www.overleaf.com` |
| `OVERLEAF_COOKIE_HEADER` | Session cookie header injected by a trusted credential provider |
| `OVERLEAF_COOKIE_HELPER` | Path to the cookie-header conversion helper |
| `OVERLEAF_MCP_CLI` | Path to the upstream `overleaf-web-mcp` CLI entrypoint |
| `OVERLEAF_RUNTIME_ROOT` | Parent for short-lived process workspaces; defaults to `/dev/shm/overleaf-web-mcp` |
| `OVERLEAF_LOCAL_READ_ROOTS` / `OVERLEAF_LOCAL_WRITE_ROOTS` | Local sync paths visible to the upstream server |
| `OVERLEAF_ALLOWED_EFFECTS` / `OVERLEAF_TOOLSETS` | Upstream server policy and toolset controls, passed through from the host |

If no cookie is supplied, the launcher creates an empty private jar so that the MCP process can start and report an unauthenticated state. This is useful for tool discovery and initial host setup; it does not make Overleaf operations work until a valid session is injected.

## MCPHub reference adapter

The `bridge/bridge.py` service is the shared-host adapter in this repository. In manual mode it validates an existing MCPHub user; in opt-in automatic mode it verifies the upstream identity and obtains a matching restricted host principal through the private provisioning channel. It uses a short-lived browser-bound callback for automatic mode and saves only that identity's personal credential. See [automatic linking](../bridge/AUTOMATIC-LINKING.md). MCPHub encrypts that user's credential binding and starts a distinct stdio process for the `(server, username)` principal.

The MCPHub wrapper supplies the server CLI path, toolsets, and allowed effects, then invokes the shared launcher. The callback bridge and the stdio runtime are separate components: the bridge handles browser login and credential storage; the launcher handles one user's local process state.

## Isolation boundaries

For every launcher invocation:

- A random directory is created under the configured runtime root.
- The directory, `HOME`, XDG configuration, local sync area, and cookie jar are private to that process.
- Cookie-header conversion is scoped to the hostname in `OVERLEAF_BASE_URL`.
- The raw cookie environment variable is removed before the MCP server process starts.
- The runtime directory is removed on normal process exit or handled termination.

This is process-level isolation only. Processes in the same container and running under the same OS user are not protected from a malicious peer with arbitrary code execution. A multi-tenant operator needing a stronger boundary should use one container or OS account per tenant.

## Extending to another MCP host

A new host adapter must implement the requirements in [MCP host integration](MCP-HOST-INTEGRATION.md). Do not reuse the MCPHub bridge endpoints as if they were generic OAuth endpoints; they are MCPHub-specific API calls.

## Compatibility notes

- The upstream server speaks MCP over stdio. This repository does not turn it into Streamable HTTP by itself.
- The upstream project uses unofficial Overleaf browser-facing APIs; Overleaf may change them.
- The callback bridge requires the configured Overleaf reverse proxy to route the callback path to the bridge. Self-hosted deployments must configure that route explicitly.
