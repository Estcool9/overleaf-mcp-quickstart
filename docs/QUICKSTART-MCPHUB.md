# Self-hosted Overleaf MCP: multi-user quickstart

Connect ChatGPT or Claude to one remote MCP URL, while every user signs in with their **own** Overleaf account. This is a community integration for an operator-controlled Overleaf deployment. It does not modify Overleaf's application code and is not an official Overleaf OAuth API.

> **Choose the right mode first.** For personal use with Overleaf.com, follow the upstream [local stdio quickstart](../README.md#quick-start-local-personal-use). For automatic browser linking in a shared installation, you must control both HTTPS domains and the Overleaf callback route. The matching MCPHub community fork is required; the official image alone does not implement this bridge contract.

## 1. Prerequisites and version selection

- A self-hosted Overleaf instance that supports the browser login and authenticated identity endpoints used by the adapter.
- MCPHub in single-instance JSON/file mode, with OAuth, password login for restricted identities and authentication enabled. Keep public signup disabled. Database mode, replicas and non-root-mounted HTTP paths are not supported by this automatic-linking implementation.
- Two distinct HTTPS origins (examples: `https://overleaf.example.org` and `https://mcp.example.org`), a reverse proxy you control, Docker Compose v2, Node.js 22+ for the runtime, and persistent MCPHub data.
- Start with the compatible source pair below rather than an unpinned latest image. Build from reviewed commits.

| Component | Reference source |
| --- | --- |
| MCPHub community fork | [97303544f00140b673ccdccd3c8b61dfc823c473](https://github.com/Estcool9/mcphub/tree/97303544f00140b673ccdccd3c8b61dfc823c473) |
| Browser bridge | [49b706fd4466501a2eb452aa92f63403ba9d9dc7](https://github.com/Estcool9/overleaf-mcp-quickstart/tree/49b706fd4466501a2eb452aa92f63403ba9d9dc7) |
| Underlying Overleaf tools | [overleaf-web-mcp](https://github.com/mhmdaskari/overleaf-web-mcp), reference package pin 1.4.1 |

The first two commits include the deployed authentication and consent fixes. This guide and the portable Compose examples are newer documentation; test the examples in your own staging environment. The upstream tools package is unofficial and has its own license and compatibility requirements.

## 2. Prepare the MCPHub runtime

Back up existing data and preserve the original JWT, credential-encryption and identity-derivation secrets during an upgrade. Never replace a complete settings file with an example.

Build the community MCPHub image from the reviewed fork commit using its standard Dockerfile. Retain your existing data volume and deployment options. Copy the following files from this adapter checkout into the mounted hub data directory (shown as paths inside the container):

| Repository file | Container destination |
| --- | --- |
| `server/entrypoint.sh` | `/app/data/overleaf-mcp-entrypoint.sh` |
| `bridge/overleaf-web-mcp-user.sh` | `/app/data/overleaf-web-mcp-user.sh` |
| `bridge/overleaf-cookie-header-to-jar.mjs` | `/app/data/overleaf-cookie-header-to-jar.mjs` |

Set owner-readable permissions for the runtime user (scripts executable, credential helper readable). Install the pinned `overleaf-web-mcp@1.4.1` package under the persistent `/app/data/overleaf-web-mcp` directory, for example with `npm install --prefix /app/data/overleaf-web-mcp --omit=dev overleaf-web-mcp@1.4.1` in a trusted build or setup environment. Check that the CLI path configured by the wrapper exists.

Add only the `overleaf` server entry from [the example JSON](../examples/mcphub-overleaf.json) using the dashboard or a reviewed configuration merge. Replace the example Overleaf origin and server owner as appropriate. Do not overwrite unrelated servers. The server is named exactly `overleaf`; its personal credential slot is `env.OVERLEAF_COOKIE_HEADER`. The example grants read-only upstream effects initially. Enable additional upstream write effects only if intended and tested. Visibility is public **to authenticated hub users**, not anonymous Internet access; verify the audience and credential boundary.

## 3. Configure the bridge and private provisioning network

Copy `bridge/.env.example` to an untracked `bridge/.env` and fill in your own values. Protect the file with mode `0600`. The [base Compose file](../bridge/compose.yaml) defaults to manual linking. For automatic mode, use the [automatic overlay](../bridge/compose.auto.yaml).

Create a dedicated internal Docker network with an unused subnet. Connect the existing hub and the bridge to it at different fixed IPs, using your container manager; the hub must retain its normal existing networks. Keep the hub's public port and the bridge port behind the intended proxy. Record the fixed bridge IP in MCPHub's trusted peer configuration.

Generate a new independent 32-byte random assertion key locally (e.g. `openssl rand -out provision.key 32` in a private directory). Store it outside source control, readable only by the two intended container users, and mount it read-only at `/run/secrets/overleaf-provision.key` in both containers. Generate a separate persistent random derivation secret of at least 32 characters for the bridge. Do not reuse the MCPHub admin password, JWT key or credential-encryption key. Keep both integration secrets across upgrades and never print them.

Set these values on the **hub** before enabling automatic mode:

| Environment variable | Value |
| --- | --- |
| `OVERLEAF_AUTO_PROVISION_ENABLED` | `1` |
| `PUBLIC_HUB_ORIGIN` | Exact public hub HTTPS origin |
| `OVERLEAF_BASE_URL` | Exact self-hosted Overleaf HTTPS origin |
| `OVERLEAF_PROVISION_PEER` | Bridge's fixed IP on the private network |
| `OVERLEAF_PROVISION_KEY_FILE` | `/run/secrets/overleaf-provision.key` |

The automatic overlay supplies the corresponding bridge settings, including the separate derivation secret and private hub address. Fill its required variables in the private environment file. If the proxy runs in another container, arrange a trusted backend network rather than exposing port 8012 to the Internet. Default bind is loopback for a same-host proxy.

For a **new staging installation**, after completing both network and hub configuration:

```sh
cd bridge
docker compose -f compose.yaml -f compose.auto.yaml config --quiet
docker compose -f compose.yaml -f compose.auto.yaml build
docker compose -f compose.yaml -f compose.auto.yaml up -d
```

The example launches only the bridge, not an entire hub or Overleaf deployment. Do not run Compose against an existing production bridge without reviewing its ports, mounts, network and rollback plan. Do not print the rendered Compose configuration: it contains environment secrets.

## 4. Configure HTTPS routing

Use your own reverse proxy (Nginx, Caddy, Traefik or equivalent). Preserve the expected Host and HTTPS origin. Forward requests only to the intended backend; do not rewrite the callback query or form body.

| Public origin and path | Backend |
| --- | --- |
| `mcp.example.org/overleaf-connect/` (including `auto` and `start`) | Bridge port 8012 |
| `overleaf.example.org/mcp-auth/callback` | Bridge port 8012 |
| `mcp.example.org/oauth/overleaf/continue`, `/oauth/authorize`, `/oauth/token`, discovery endpoints and `/mcp/overleaf` | MCPHub |
| Public `/internal/v1/overleaf/provision` (including equivalent normalized path variants) | Deny; this is private bridge-to-hub traffic only |
| All other existing Overleaf routes | Existing Overleaf backend |

Do not alter Overleaf's normal login or other routes. Disable access/body logging for login, callback and OAuth paths, and avoid forwarding any internal endpoint from an external network. The hub's configured issuer must match the public HTTPS origin exactly. Use valid TLS certificates. Retain normal resource, redirect, PKCE, origin and peer validation.

## 5. Connect from your AI client

Use a remote MCP connector in a client that supports the required OAuth flow. Availability of custom remote connectors depends on the client and account. Enter only:

```text
https://mcp.example.org/mcp/overleaf
```

Sign in on the Overleaf login page, then approve **Authorize Overleaf**. The requested permissions are restricted to the Overleaf resource and the user's own upstream permissions. Do not ask users to paste a cookie or an administrator token into an AI client.

For a standalone browser-linking check use `https://mcp.example.org/overleaf-connect/auto`. The ordinary OAuth connector flow is still required to obtain the client's own access token.

## 6. Verify before exposing to real users

- Both containers are healthy; anonymous MCP access returns 401; the internal provision endpoint is refused from the public proxy; public signup remains disabled.
- Complete OAuth from two separately authorized test accounts. Compare each account's project listing to the same user's Overleaf UI, including a private project that the other account cannot access. Start with read-only checks.
- Verify denial of other MCP resources, alternate routes, configuration changes and administrator access. Test a rejected/expired consent, a duplicate or replayed callback, reconnect and restart. Never reuse a previous user's browser session as proof of separation.
- Retain a stopped-state backup and a verified rollback plan. See [verification](VERIFICATION.md) and [security](../SECURITY.md).

## Troubleshooting

| Symptom | First checks |
| --- | --- |
| “The secure technical account could not be prepared” | Confirm both matching builds are active, auto mode is enabled, private peer routing and dedicated key mounts match, password authentication works, and the callback actually verifies the user's upstream identity. Do not open public signup. |
| Sign-in loops or wrong user | Restart in a separate browser profile; check exact HTTPS origins and callback routing. Never bypass identity verification. |
| Consent button seems inactive | Start a new connection, not the old consent page. Use the fixed MCPHub consent build above; check the validated client callback origin and browser errors. Do not disable CSP globally. |
| MCP lists no projects or session expires | Reconnect using the owning account; confirm the personal binding and the pinned tools package. Never share a global session. |
| Unsupported Overleaf.com login | Use the local upstream stdio client instead; automatic callback linking requires control of the Overleaf origin. |

## Upgrades and support

Back up the complete persistent hub data and keys; build the two reviewed source revisions and test on a separate deployment. Keep the old image, data and proxy configuration until health, authorization and two-account checks pass. Roll back the images and reconcile data carefully rather than deleting user bindings. If the identity derivation key must change, plan a separate migration.

This is a community adapter, not an official integration or a stable release channel. The public source, examples and test evidence are available for review. Report implementation defects with sanitized versions and reproducible steps. Use private security reporting for vulnerabilities, and never attach session data, callback URLs containing state, or private projects.
