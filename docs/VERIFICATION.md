# Windows verification

## Current v1.0 asset (27 December 2026 IST)

- [Download Dynamic-Island-v1.0.exe](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/download/v1.0/Dynamic-Island-v1.0.exe) — 160,519,711 bytes.
- SHA-256: `a565af9667d9c1703ca07726df4bddb36a3dcf23bb998c707f2b98d52e6f671e`.
- 147 source tests passed; the exact packaged EXE passed startup and fresh-profile checks. Packaged fullscreen, speech-worker and UI modules match tested source. The restarted local Python app was observed hiding during an actual embedded YouTube fullscreen video. Live packaged fullscreen, physical microphone, VM and Defender retests were not performed on this EXE.
- Matching application-source ZIP and TAR.GZ are attached to the release. They are source-only, not a complete rebuild/relink package. The v1.0 tag is unchanged and main is a separate development checkout.

## Historical verification record

The following describes older assets only, not the current download.

**Hold the v1.0 replacement.** The supplied candidate, the public download and a local development build are distinct. Keep the existing tag at `96e8c0c4ea958e8d1654494628e571238e65e62f`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Public Dynamic_Island_v1.0.exe | 87,781,434 | `2abd0de5991c98a424d20548a79e8a792acb6b45f4362f30aaf593a55ab07850` |
| Supplied candidate | 153,041,852 | `c453443e04a700b7390a3f8fe755e30841c3467045a3807e067d4dd3fb294341` |
| Local development build of 951eb93 | 94,120,028 | `bfbe0ee9b0867464e63acd32c0845800689ec03dab3c4be3c564655e18d2d175` |

## Evidence

| Status | Check | Result |
| --- | --- | --- |
| Passed | Integrity | A fresh release download matches the public record. The supplied file matches its separate expected digest. |
| Passed | Source tests | 201 tests passed with offscreen Qt and Python 3.13.17 on Windows 11. Run `python -m unittest discover` from the root. Using `-s tests` loaded a second Qt application and failed discovery. |
| Passed | Development packaging | PyInstaller 6.22.3 and PySide6 Essentials 6.12.1 produced dist/DynamicIsland.exe using build.py. No runtime equivalence established. |
| Failed | Candidate source match | Of 63 entry, hook and island code objects inspected, 13 compared equal to locally compiled code for each of 951eb93 and v1.0. Missing files count as mismatches. Compiler settings and line metadata can affect equality. No exact local source set identified. |
| Partially verified | Candidate privacy | No embedded PE certificate table. Selected provider token and private path patterns yielded no hits in inspected Python string constants. This excludes native code and other resources. Profile migration and credential reuse remain unverified. Current source can import a prior location and supports automatic location. |
| Failed | Distribution clearance | Candidate assets/Earbuds.png matches the upstream sheet in [Provenance](PROVENANCE.md) by SHA-256. Establish redistribution rights and complete the [native dependency review](THIRD-PARTY-INVENTORY.md) before publishing. |
| Hardware dependent | Live integrations | Audio, media sessions, lyrics, Bluetooth, brightness, multiple displays and battery events need device testing. |
| Not tested | Candidate runtime | No isolated Windows guest available. Clean profile, upgrade, restart, menus, toggles, AI, weather, clipboard, QR, Study Hub, monitor, timers, startup, fullscreen, updates, shutdown and display scaling at 100/125/150/175/200% remain open. |
| Not tested | Candidate visuals | No candidate screenshots, motion captures or social preview. Archived media does not establish parity. |

See the [v1.0 verification notes](WINDOWS-QA.md) for the reported checks, EXE checksum, and remaining hardware coverage.
