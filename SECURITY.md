# Security policy

This repository is an installation guide for the upstream local Overleaf MCP.

## Credential handling

- Never request, collect, store, or transmit a user's Overleaf password.
- Authentication must happen in the user's own browser on the chosen Overleaf origin.
- Overleaf session cookies must remain in the user's local MCP configuration directory.
- Never commit cookies, browser profiles, API keys, tunnel runtime keys, or .env files.
- ChatGPT Secure MCP Tunnel runtime keys and tunnel IDs are per-user configuration and must not be shared.

## Reporting

Do not open public issues containing credentials, cookies, private project content, or account identifiers. Report security concerns privately to the repository maintainer.
