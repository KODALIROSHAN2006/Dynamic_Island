# Release readiness - Dynamic Island v1.0

## Current public asset

- Dynamic.Island.for.Windows.exe, 160,517,781 bytes
- SHA-256: 302ea28192f555b3373e19286be9641939a82c324ce4f9c141feb6cb664f1b3b
- 143 source tests passed; the exact portable executable launched in a clean Windows 11 VM. Software Update, approved taskbar icon, clipboard, timer and Study Hub To Do checks passed.
- Microsoft Defender completed the exact executable scan with no matching detections. This is not independent clearance.
- The matching application-source ZIP and TAR.GZ are source-only snapshots; the automatic archives refer to the original v1.0 tag. No tag was rewritten.

## Remaining checks

- Retest real-time startup, restart/resume, browser playback and sensor behavior on a second Windows PC.
- Verify distribution rights and complete corresponding-source/relink materials. All 133 bundled Qt/PySide and Shiboken runtime files match verified official wheels; four official source archives also matched checksums. The uploaded one-file candidate embeds a private-review notice, and usable recipient rebuild/relink materials, complete LGPL license notices, native dependency and artwork clearance are outstanding. The maintainer uploaded it before clearance. Retain Apache, legacy MIT and third-party terms.
- Complete full-package update: validate release version and SHA-256, verify a trusted publisher signature, stage complete files, preserve the current installation and its credentials, then verify startup and rollback before activation. No partial EXE replacement.
- Trusted signing: the maintainer reported submitting an eligibility application with current local-build and rights-review limitations disclosed. No approval/certificate has been verified. Complete rights review and exact automated build provenance before trusted signing. Do not claim trusted publisher status or disable antivirus.

The current public download remains unsigned and should be treated as a test build. The K7 quarantine report for an earlier build remains unresolved.