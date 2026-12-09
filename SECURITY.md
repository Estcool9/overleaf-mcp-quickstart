# Security policy

## Scope

This repository contains an MCP runtime launcher and a reference browser callback / credential adapter. The upstream Overleaf protocol implementation is maintained separately by [`mhmdaskari/overleaf-web-mcp`](https://github.com/mhmdaskari/overleaf-web-mcp).

## Credential handling

- Users enter their Overleaf password, SSO credentials, and second factor only on their configured Overleaf origin.
- The MCPHub bridge receives the browser's session cookie only after a successful Overleaf login and validates it against the configured instance before storage.
- The reference adapter stores the cookie using MCPHub's per-user encrypted credential-binding API. Other host adapters must use an equivalent user-scoped secret store.
- The stdio launcher creates a per-process cookie jar with mode `0600`, uses a private runtime directory, and removes that directory when the process exits.
- The launcher unsets `OVERLEAF_COOKIE_HEADER` before starting the MCP server child process.
- Never commit cookies, passwords, bearer tokens, credential databases, encryption keys, browser profiles, backups, or real project content.

## Multi-user deployment requirements

A shared deployment is only suitable for multiple users when all of the following hold:

1. The MCP host authenticates the caller and derives identity from its authenticated session.
2. Credential reads and writes are bound to that identity; callers cannot select another user's binding.
3. The host launches a distinct stdio process for each user and injects only that user's credential.
4. Runtime directories, cookie jars, local sync roots, and browser profiles are not shared across users.
5. The host administrator and container/OS administrator are treated as trusted operators.

The launcher provides process-level file isolation, not a security boundary against a hostile process running under the same OS identity. Use separate containers or OS accounts for stronger tenant isolation.

## Automatic browser linking

Automatic linking is opt-in and requires the matching community MCPHub host, a controlled self-hosted Overleaf callback origin, a private provisioning network, an independent persistent assertion key and restricted non-administrator identities. Keep public signup closed. The internal provisioning route must not be forwarded publicly. Never substitute ambient dashboard credentials for an authenticated Overleaf identity or relax OAuth resource, redirect, PKCE or browser checks. Treat session cookies as sensitive bearer credentials and configure logs accordingly. See [the installation guide](docs/QUICKSTART-MCPHUB.md).

## Reporting a vulnerability

Do not open a public issue containing credentials, callback URLs with state values, private Overleaf content, or exploit details. Use GitHub's private vulnerability reporting for this repository when available, or contact the maintainer through the repository's private contact channel.
