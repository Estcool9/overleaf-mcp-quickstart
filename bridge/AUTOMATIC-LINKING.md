# Automatic Overleaf account linking (opt-in)

The automatic mode is implemented in the matching [community MCPHub fork](https://github.com/Estcool9/mcphub) and this bridge. It is not part of an unmodified upstream MCPHub release. The manual mode remains available for pre-existing hub accounts.

**[Installation and troubleshooting guide](../docs/QUICKSTART-MCPHUB.md)** — includes the tested source pair, private networking, environment variables, personal credential configuration, reverse proxy and acceptance checks.

## Design

The bridge verifies the actual authenticated upstream identity before requesting a restricted hub principal through the private provisioning channel. The channel uses a dedicated key, an exact private peer, time-limited assertions and replay protection. Existing accounts are not reset, and public signup remains closed. Browser linking uses a short-lived, single-use state bound to the browser. The verified session is stored only in that identity's encrypted credential binding.

The handoff to OAuth consent uses a browser form POST rather than a dashboard token in a URL. The consent response permits navigation only to the validated registered client callback origin and the hub. The consent POST requires the matching restricted identity rather than an ambient dashboard session. The hub's resource and tool authorization controls remain in effect.

## Supported deployment

One root-mounted MCPHub instance in JSON/file mode, a separate self-hosted Overleaf HTTPS origin, a private trusted bridge network, and a reverse proxy controlled by the operator. This adapter does not add native OAuth to Overleaf.com and does not guarantee hostile-tenant OS isolation. Database mode and replicas require additional engineering.

Manual mode is the default in [compose.yaml](compose.yaml). Use [compose.auto.yaml](compose.auto.yaml) only after configuring the compatible hub and completing staging checks. Preserve the existing derivation secret and encryption key on upgrades. Never commit actual deployment values.

## Verification

Run `python3 -m unittest discover -s bridge/tests -v`. The tests use mock transports, not real provider sessions. Follow the [acceptance checklist](../docs/QUICKSTART-MCPHUB.md#6-verify-before-exposing-to-real-users). See the [verification record](../docs/VERIFICATION.md) for reported deployment evidence and outstanding checks.
