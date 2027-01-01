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

## Second-PC validation checklist

Use a separate Windows 11 x64 PC for this pass. Record the Windows version/build (run `winver`), display scaling and resolution, monitor count, and the exact executable SHA-256. Verify the hash using the [installation guide](installation.md#verify-the-download) before testing. Stop if security software blocks the unsigned executable; do not bypass protection.

| Scenario | Expected behavior | Result |
| --- | --- | --- |
| First launch | Compact island appears without requiring Python; no maintainer-specific API key or city is preconfigured. | Not run |
| Quit and relaunch | Island opens again without extraction errors; settings persist where expected. | Not run |
| Windows sign-in with startup enabled | Only one instance opens from the intended portable executable. | Not run |
| Sleep and resume | Island remains responsive and the clock refreshes after resuming. | Not run |
| Browser media, windowed to fullscreen and back | With fullscreen hiding enabled, island hides in actual video fullscreen and returns when fullscreen ends. | Not run |
| Display scaling and monitor changes | Island stays visible, usable and correctly positioned; record each tested scale and monitor arrangement. | Not run |
| Microphone and camera indicators | With indicators enabled, test actual sensor activity and check that the relevant dot appears and clears. | Not run |
| Bluetooth and media controls | A supported device connects/disconnects and available media controls respond; mark unsupported hardware separately. | Not run |

For each scenario record Pass, Fail, or Not applicable, actual behavior, approximate startup duration where relevant, and any reproducible steps. Preserve the original executable and existing user settings. Use the [support guide](../SUPPORT.md) to report sanitized results; never attach credentials, private clipboard content or personal recordings. These rows are proposed tests, not evidence that the current package has passed them.

The current public download remains unsigned and should be treated as a test build. The K7 quarantine report for an earlier build remains unresolved.