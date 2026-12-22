# Release readiness — next Windows build

The existing v1.0 release has not been replaced. The following checks concern a private candidate and recovered local source, not the downloadable public EXE.

## Verified

- Recovered the exact original Python source; fixed the startup registration and fullscreen-video behavior in the working copy. The current regression suite passed 114 tests (including simulated startup, media and update cases).
- A private candidate passed isolated clean-profile and UI rendering checks. New-profile location and API credentials are not inherited from the earlier installation.
- A private folder-mode Qt build contains 6.12.1 shared libraries separately from its launcher. Publisher wheel hashes and 34 native Qt/PySide/Shiboken files matched. Four Qt/PySide source archives matched published checksums. Replacement of QtCore with an independently obtained, byte-identical official library passed isolated packaged checks.
- Microsoft Defender reported no detections in the private folder candidate's targeted scan; this is not independent antivirus clearance.
- The working source now prevents a legacy single-file update from replacing the launcher in a folder installation. Full-package update support still needs implementation and verification.

## Before publishing a replacement

- Validate restart/sign-in, sleep/resume, real browser fullscreen video and Spotify on Windows hardware; repeat on a clean second PC.
- Complete corresponding-source and LGPL distribution documentation, native dependency and artwork rights verification, and release asset checksums. Apache-2.0 applies to maintainer-owned contributions as scoped in NOTICE; earlier MIT grants and third-party terms remain intact.
- Verify full-package installation/update and rollback; build and scan the actual final candidate.
- Trusted publisher signing is now planned. The next folder-build recipe has a validated Windows product/version metadata resource. SignPath Foundation is a potential free signing route, subject to its eligibility, build-origin verification and approval. No certificate has been issued. Any unsigned download must be labeled accurately. A previous K7 quarantine report remains unresolved. Never disable antivirus or restore a quarantined download to install the app.

No replacement binary is published by this update.
