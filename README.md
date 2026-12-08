# Overleaf Remote MCP Gateway

**A reusable, per-user MCP deployment layer for Overleaf Web MCP.** Run it locally with any MCP client, package it as a standalone stdio container, or use the included MCPHub adapter as a reference multi-user deployment.

> This repository is an integration and deployment project. The underlying Overleaf tools are provided by the upstream, unofficial [`overleaf-web-mcp`](https://github.com/mhmdaskari/overleaf-web-mcp) project. This repository does not implement Overleaf's private APIs.

[![CI](https://github.com/Estcool9/overleaf-mcp-quickstart/actions/workflows/ci.yml/badge.svg)](https://github.com/Estcool9/overleaf-mcp-quickstart/actions/workflows/ci.yml)

## What it provides

- **Host-neutral stdio launcher** with a documented environment contract for MCP hosts that can start a separate process for each user.
- **Per-process session isolation**: each launcher invocation gets a private temporary home, XDG profile, cookie jar, and local sync directory. Runtime files are created with restrictive permissions and removed when the process exits.
- **Configurable Overleaf origin** for Overleaf.com and compatible self-hosted Overleaf deployments.
- **Standalone Docker image recipe** for hosts that launch MCP servers through Docker.
- **MCPHub reference adapter** with a browser-based account-linking bridge and per-user encrypted credential bindings.
- **Security and verification documentation** that distinguishes automated checks from tests requiring real Overleaf accounts.

## Independent remote service (staging)

The [remote module](remote/README.md) implements an OAuth-protected MCP HTTP resource server with the existing isolated launcher. It requires a trusted external authorization server and a provider-side consent/binding adapter. It does not yet replace the current Hub bridge for real browser login. See its tests and deployment limitations.

## Choose a deployment model

| Scenario | Recommended path | Multi-user model |
|---|---|---|
| Personal workstation | Use upstream `overleaf-web-mcp` directly | One local user and one private session |
| Another MCP host | Use `server/entrypoint.sh` or `server/Dockerfile` | The host must inject a user-scoped session and launch a separate process per authenticated user |
| Shared MCPHub deployment | Use `bridge/` and the MCPHub adapter | One encrypted Overleaf credential binding and one stdio process per MCPHub username |

**Important:** the generic launcher is transport- and host-neutral, but credential storage and browser callback are host-specific. MCPHub is the only complete shared-account adapter included today. Other shared MCP hosts must implement the integration contract in [MCP host integration](docs/MCP-HOST-INTEGRATION.md). Do not assume that a normal shared MCP process is multi-tenant safe.

## Quick start: local personal use

For a single user, the simplest and most portable setup is the upstream server itself. Node.js 20 or newer is required.

```bash
# Sign in to Overleaf using the upstream browser flow.
OVERLEAF_BASE_URL=https://www.overleaf.com npx --yes overleaf-web-mcp@1.4.1 login
```

Add the following to the MCP configuration for your client (Claude Desktop, Cursor, VS Code, Codex, Claude Code, or another stdio-capable client):

```json
{
  "mcpServers": {
    "overleaf": {
      "command": "npx",
      "args": ["--yes", "overleaf-web-mcp@1.4.1", "serve"],
      "env": {
        "OVERLEAF_BASE_URL": "https://www.overleaf.com"
      }
    }
  }
}
```

For a self-hosted instance, use the same `OVERLEAF_BASE_URL` for login and server execution:

```bash
OVERLEAF_BASE_URL=https://overleaf.example.org npx --yes overleaf-web-mcp@1.4.1 login
```

The upstream project maintains the current client-specific setup, tool reference, configuration, and troubleshooting guides: <https://mhmdaskari.github.io/overleaf-web-mcp/>.

## Generic host integration

The launcher in `server/entrypoint.sh` accepts a cookie header supplied by the MCP host's secret manager through `OVERLEAF_COOKIE_HEADER`. It converts that header into a private Netscape cookie jar, clears the environment variable before starting the MCP child process, and creates a fresh runtime directory for each process.

Build the standalone stdio image:

```bash
docker build \
  --build-arg OVERLEAF_WEB_MCP_VERSION=1.4.1 \
  -f server/Dockerfile \
  -t overleaf-web-mcp:local .
```

A stdio-capable host can launch one container per user. The example below deliberately passes the cookie through the host environment; populate that variable from a secret manager, not from a committed MCP config file:

```json
{
  "mcpServers": {
    "overleaf": {
      "command": "docker",
      "args": [
        "run", "--rm", "-i",
        "--env", "OVERLEAF_BASE_URL=https://www.overleaf.com",
        "--env", "OVERLEAF_COOKIE_HEADER",
        "overleaf-web-mcp:local"
      ]
    }
  }
}
```

The Docker image does not include a desktop browser. It expects a session to be injected by the host and disables the upstream browser sign-in effect by default. For local sign-in, use the upstream `login` command on the user's workstation. For a shared service, implement the host-specific identity and credential-store adapter described in [MCP host integration](docs/MCP-HOST-INTEGRATION.md).

## MCPHub reference deployment

The `bridge/` directory contains the reference MCPHub adapter:

1. The user authenticates to MCPHub in the browser.
2. The bridge validates the authenticated MCPHub principal and creates a short-lived, single-use state.
3. The browser authenticates directly with the configured Overleaf instance (including SSO or 2FA).
4. The callback validates the Overleaf session and stores the cookie using MCPHub's per-user encrypted credential-binding API.
5. MCPHub injects the matching binding into that user's stdio process, which is launched with a private runtime workspace.

See [bridge deployment](bridge/README.md) and [architecture](docs/ARCHITECTURE.md). The bridge is an adapter for MCPHub's API, not a universal authentication provider.

## Capabilities inherited from upstream

The upstream server can list and manage projects, browse and update files, apply revision-checked edits, optionally use tracked changes, parse and update LaTeX sections, compile projects, manage review comments, and inspect recent project history. Exact tools and availability depend on the pinned upstream release and the target Overleaf deployment.

## Security model and limitations

- Never put an Overleaf password, session cookie, credential-binding file, or encryption key in Git, an issue, a log, or an MCP config committed to source control.
- Shared deployments must authenticate each caller and resolve their identity from the host's authenticated context, never from a user-supplied username or project ID.
- Each user must receive their own credential binding and process. A shared process with one global cookie is **not** a multi-user deployment.
- The launcher isolates runtime files; it is not an operating-system sandbox. The host/container administrator remains trusted. For stronger tenant isolation, run each user's MCP process in a separate container or OS account.
- `overleaf-web-mcp` uses unofficial, browser-facing Overleaf APIs. Upstream compatibility, account entitlements, and Overleaf terms may change.

Read [SECURITY.md](SECURITY.md) before exposing the service to other users.

## Project layout

```text
server/       Host-neutral stdio launcher and standalone Dockerfile
bridge/       MCPHub reference auth/callback adapter and deployment template
docs/         Architecture, host integration, multi-user model, verification
tests/        Cookie conversion and concurrent-runtime isolation tests
.github/      CI workflow
```

## Development

```bash
node --test tests/*.test.mjs
sh -n server/entrypoint.sh bridge/overleaf-web-mcp-user.sh
python -m py_compile bridge/bridge.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for change and release guidance.

## License

The integration code in this repository is licensed under the MIT License. The upstream `overleaf-web-mcp` package is a separate project and remains subject to its own license and terms.

---

## Auteur et portfolio

Ce projet est développé et maintenu par **[Esteban Bueno](https://est1.dev/)**. Retrouvez son parcours et ses autres projets techniques sur [est1.dev](https://est1.dev/).


## Related projects

- [Open WebUI Infrastructure Helper](https://github.com/Estcool9/openwebui-infrastructure-helper) is a companion skill for safely operating the infrastructure around MCP servers (Open Terminal, Linux, Docker, Proxmox, networking and OAuth troubleshooting). It is generic and contains no personal machine inventory.
- [Estcool9 public project index](https://github.com/Estcool9/estcool9-projects) groups the public repositories and integrations.

The infrastructure skill does not replace this Overleaf-specific gateway. It complements it with operational safety procedures. The MCPHub shadow-identity variant is maintained separately and should be treated as an adapter-specific deployment, not as the default configuration in this repository.

For community distribution and optional integration recipes, see [MCPHub Integrations](https://github.com/Estcool9/mcphub-integrations). For handover and tests, read [AGENTS.md](AGENTS.md). Explicit HTTPS public origins are required by the reference bridge; see [migration notes](bridge/README.md).
