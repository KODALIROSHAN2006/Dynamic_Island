# Windows verification for Dynamic Island v1.0

[v1.0 test release](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0) · **Dynamic Island.exe** · Windows 11 x64

SHA-256: `c00d6f66c0340584bbf5bbb64f455ca2e536b37b0bb2ff0a61674c6c664bd578`

- The packaged EXE passed an isolated launch smoke test and exported 122 embedded notice files. It also restarted successfully on the development laptop.
- Automated Bluetooth icon and label tests used simulated events. The maintainer separately reported a successful second-laptop check covering app launch, Bluetooth pop-ups, and Software Update. A fresh Windows installation and a complete real-device matrix have not been verified.
- The v1.0 GitHub asset matched the local EXE checksum. The release is publicly visible, but the distribution review is not complete; see the [third-party inventory](THIRD-PARTY-INVENTORY.md) and [Qt rebuild notes](REBUILD.md).
