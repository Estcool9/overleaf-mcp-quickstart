# Handover

Community integration work makes the reference bridge portable by requiring explicit origins, refusing credential-bearing redirects, validating the configured Host and Origin, and rechecking the initiating Hub principal. Compose no longer assumes a specific host/network. See bridge/README.md for migration.

The launcher, upstream Overleaf tools and single source repository are retained. Offline tests cover configuration, redirect refusal, cookie conversion and process isolation. Live callback, expiry/revocation and two-account tests remain acceptance gates. Record CI and real test results before promoting images. No production service is modified by this repository change.

Additional tests exercise the actual local HTTP handler with mocked upstream identities and synthetic cookies, including expired and replayed state, changed principal and cross-origin denial. CI builds both images and checks their isolated runtime. Live browser authentication remains a separate requirement.
