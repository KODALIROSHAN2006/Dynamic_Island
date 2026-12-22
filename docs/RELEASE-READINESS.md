# Release readiness - Dynamic Island v1.0

## Current public asset

- Dynamic.Island-v1.0.exe, 179,262,683 bytes
- SHA-256: 85a6ce53aacda6b7bc811d1ae8cda5cd497f9293a2aed007cf7fd1d0e4a0aa14
- 123 source tests passed; packaged extraction, clean profile and rendering smoke tests passed locally.
- Microsoft Defender completed the exact executable scan with no matching detections. This is not independent clearance.
- The matching application-source ZIP and TAR.GZ are source-only snapshots; the automatic archives refer to the original v1.0 tag. No tag was rewritten.

## Remaining checks

- Retest real-time startup, restart/resume, browser playback and sensor behavior on a second Windows PC.
- Verify distribution rights and complete corresponding-source/relink materials. Qt/PySide shared libraries are replaceable; matching publisher wheels and four source archives were verified, but complete dependency and artwork clearance is outstanding. Retain Apache, legacy MIT and third-party terms.
- Complete full-package update: validate release version and SHA-256, verify a trusted publisher signature, stage complete files, preserve the current installation and its credentials, then verify startup and rollback before activation. No partial EXE replacement.
- Trusted signing: the maintainer reported submitting an eligibility application with current local-build and rights-review limitations disclosed. No approval/certificate has been verified. Complete rights review and exact automated build provenance before trusted signing. Do not claim trusted publisher status or disable antivirus.

The current public download remains unsigned and should be treated as a test build. The K7 quarantine report for an earlier build remains unresolved.