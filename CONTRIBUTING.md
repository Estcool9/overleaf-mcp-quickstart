# Contributing

This repository is an independent integration around the upstream Overleaf tools package. Keep provider code, generic runtime code and host-specific adapters separate.

1. Open a focused issue or pull request with reproduction steps, expected behavior, exact source versions and a concise test plan. For security concerns, use private reporting rather than an exploit report in a public issue.
2. Use synthetic identities and example domains in tests and documentation. Do not commit live logs, credentials, configuration databases, actual project data or private deployment inventory.
3. Run `python3 -m unittest discover -s bridge/tests -v`, Python compile checks, shell syntax checks, and Docker non-root health checks for changes affecting the bridge.
4. For OAuth changes, validate both successful and rejected flows, exact resource/redirect checks, expired state, concurrent accounts and existing sessions. State which results were simulated and which were real.
5. For deployment examples, validate the rendered Compose model with dummy values without exposing secrets. Preserve existing operator data, keys and rollback guidance.

Do not label a build stable merely because it compiles or its health endpoint responds. Follow the installation and verification guides. Preserve license and attribution for all upstream components.
