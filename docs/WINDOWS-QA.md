# Windows verification for Dynamic Island v1.0

## Current public download

[GitHub release assets](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) · **Dynamic-Island-v1.0.exe** · Windows 11 x64

SHA-256: `a565af9667d9c1703ca07726df4bddb36a3dcf23bb998c707f2b98d52e6f671e` · 160,519,711 bytes

147 source tests passed; the exact packaged EXE passed startup and fresh-profile checks. Packaged fullscreen, speech-worker and UI modules match tested source. The restarted local Python app was observed hiding during an actual embedded YouTube fullscreen video. Live packaged fullscreen, physical microphone, VM and Defender retests were not performed on this EXE.

## Previous public download (historical)

[GitHub release assets](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/expanded_assets/v1.0) · **Dynamic_Island_v1.0.exe** · Windows 11 x64

SHA-256: `2abd0de5991c98a424d20548a79e8a792acb6b45f4362f30aaf593a55ab07850`

GitHub lists this checksum for the previous asset; it matches the local rebuild with the updated GitHub feed. Launch and the update check were verified on the development laptop. No newer-version installation or full device compatibility is claimed for this file.

## Earlier v1.0 executable (historical)

**Dynamic.Island.exe** · SHA-256: `c00d6f66c0340584bbf5bbb64f455ca2e536b37b0bb2ff0a61674c6c664bd578`

- The earlier EXE passed an isolated launch test, exported 122 embedded notice files, and restarted on the development laptop.
- Automated Bluetooth icon and label tests used simulated events. The maintainer separately reported a successful second-laptop check covering launch, Bluetooth pop-ups, and Software Update. Those results were recorded before the current asset was listed and are not presented as verification of its checksum.
- A fresh Windows installation and full real-device matrix have not been verified. The distribution review remains open; see the [third-party inventory](THIRD-PARTY-INVENTORY.md) and [Qt rebuild notes](REBUILD.md).
