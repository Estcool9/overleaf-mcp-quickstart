# Overleaf Remote MCP Gateway

**A reusable, per-user MCP deployment layer for Overleaf Web MCP.** Run it locally with any MCP client, package it as a standalone stdio container, or use the included MCPHub adapter as a reference multi-user deployment.

> This repository is an integration and deployment project. The underlying Overleaf tools are provided by the upstream, unofficial [`overleaf-web-mcp`](https://github.com/mhmdaskari/overleaf-web-mcp) project. This repository does not implement Overleaf's private APIs.

## Start here: one URL for ChatGPT and Claude

**[Self-hosted multi-user installation guide](docs/QUICKSTART-MCPHUB.md)** · [Security](SECURITY.md) · [Verification record](docs/VERIFICATION.md)

Connect an MCP client to `https://mcp.example.org/mcp/overleaf` (replace the example hostname). Each user signs in on your Overleaf instance, reviews an OAuth consent screen, and receives a personal MCP connection. No public MCPHub signup or shared Overleaf account is needed. The automatic path requires the matching [community MCPHub fork](https://github.com/Estcool9/mcphub), not an unmodified official MCPHub image.

**Status (2026-12-09):** deployed and reported working by the operator on a self-hosted instance, including the corrected OAuth consent flow. Treat this as a community-tested reference deployment; independently repeat the acceptance checks before adopting it.

## What it provides

- **Host-neutral stdio launcher** with a documented environment contract for MCP hosts that can start a separate process for each user.
- **Per-process session isolation**: each launcher invocation gets a private temporary home, XDG profile, cookie jar, and local sync directory. Runtime files are created with restrictive permissions and removed when the process exits.
- **Configurable Overleaf origin** for Overleaf.com and compatible self-hosted Overleaf deployments.
- **Standalone Docker image recipe** for hosts that launch MCP servers through Docker.
- **MCPHub reference adapter** with a browser-based account-linking bridge and per-user encrypted credential bindings.
- **Security and verification documentation** that distinguishes automated checks from tests requiring real Overleaf accounts.

## Choose a deployment model

| Scenario | Recommended path | Multi-user model |
|---|---|---|
| Personal workstation | Use upstream `overleaf-web-mcp` directly | One local user and one private session |
| Another MCP host | Use `server/entrypoint.sh` or `server/Dockerfile` | The host must inject a user-scoped session and launch a separate process per authenticated user |
| Shared MCPHub (manual account linking) | Use [the manual bridge](bridge/README.md) with a compatible MCPHub | One personal binding and process per MCPHub user |
| Shared self-hosted Overleaf (automatic sign-in) | Follow the [MCPHub quickstart](docs/QUICKSTART-MCPHUB.md) using the matching community fork | One restricted identity, encrypted binding and runtime per Overleaf account |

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

For automatic linking, the browser goes directly to your self-hosted Overleaf login; the callback verifies the signed-in identity, creates or reuses its restricted MCPHub identity, saves a personal encrypted binding, and returns to the client's OAuth consent flow. The gateway issues a resource-bound MCP token only after normal consent. Subsequent requests use that identity's isolated runtime.

Manual linking remains available for a compatible host where the operator has already created a separate MCPHub account for every user.

Start with [the step-by-step installation guide](docs/QUICKSTART-MCPHUB.md), [bridge settings](bridge/README.md), and [architecture](docs/ARCHITECTURE.md). Automatic browser linking requires control of the Overleaf HTTPS callback route; it is not supported on an arbitrary third-party or public Overleaf.com domain. Personal local Overleaf.com use is a separate option described above.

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
bridge/tests/  Mocked automatic-linking and callback tests
examples/      Example server configuration
```

## Development

```bash
python3 -m unittest discover -s bridge/tests -v
sh -n server/entrypoint.sh
sh -n bridge/overleaf-web-mcp-user.sh
python3 -m py_compile bridge/bridge.py bridge/auto_link.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for change and release guidance. Published source and local operator tests are separate from CI or a stable image release.

## License

The integration code in this repository is licensed under the MIT License. The upstream `overleaf-web-mcp` package is a separate project and remains subject to its own license and terms.

---

## Author and portfolio

Developed and maintained by **[Esteban Bueno](https://est1.dev/)**. See [the author's portfolio](https://est1.dev/) for related projects.


## Related projects

- [Open WebUI Infrastructure Helper](https://github.com/Estcool9/openwebui-infrastructure-helper) is a companion skill for safely operating the infrastructure around MCP servers (Open Terminal, Linux, Docker, Proxmox, networking and OAuth troubleshooting). It is generic and contains no personal machine inventory.
- [Estcool9 public project index](https://github.com/Estcool9/estcool9-projects) groups the public repositories and integrations.

The infrastructure skill does not replace this Overleaf-specific gateway. It complements it with operational safety procedures. The MCPHub automatic account-linking variant is an opt-in adapter-specific deployment, not the default configuration.
