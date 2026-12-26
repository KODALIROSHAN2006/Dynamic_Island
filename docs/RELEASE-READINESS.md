# Release readiness - Dynamic Island v1.0

## Current public asset

- Dynamic-Island-v1.0.exe, 160,519,711 bytes
- SHA-256: a565af9667d9c1703ca07726df4bddb36a3dcf23bb998c707f2b98d52e6f671e
- 147 source tests passed; the exact packaged EXE passed startup and fresh-profile checks. Packaged fullscreen, speech-worker and UI modules match tested source. The restarted local Python app was observed hiding during an actual embedded YouTube fullscreen video. Live packaged fullscreen, physical microphone, VM and Defender retests were not performed on this EXE.
- Microsoft Defender completed a scan of the preceding executable with no matching detections; the latest EXE has not been scanned. This is not independent clearance.
- The matching application-source ZIP and TAR.GZ are source-only snapshots; the automatic archives refer to the original v1.0 tag. No tag was rewritten.

## Remaining checks

- Retest real-time startup, restart/resume, browser playback and sensor behavior on a second Windows PC.
- Verify distribution rights and complete corresponding-source/relink materials. All 133 bundled Qt/PySide and Shiboken runtime files match verified official wheels; four official source archives also matched checksums. The uploaded one-file candidate embeds a private-review notice, and usable recipient rebuild/relink materials, complete LGPL license notices, native dependency and artwork clearance are outstanding. The maintainer uploaded it before clearance. Retain Apache, legacy MIT and third-party terms.
- Complete full-package update: validate release version and SHA-256, verify a trusted publisher signature, stage complete files, preserve the current installation and its credentials, then verify startup and rollback before activation. No partial EXE replacement.
- Trusted signing: the maintainer reported submitting an eligibility application with current local-build and rights-review limitations disclosed. No approval/certificate has been verified. Complete rights review and exact automated build provenance before trusted signing. Do not claim trusted publisher status or disable antivirus.

The current public download remains unsigned and should be treated as a test build. The K7 quarantine report for an earlier build remains unresolved.