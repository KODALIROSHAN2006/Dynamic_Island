# Third-party distribution inventory

**Status: public binary distribution blocked.** Local source runs and Windows
development builds are still supported. This is an engineering inventory,
not clearance or a claim that a format meets all license obligations.

## Evidence boundary

The current development recipe builds `DynamicIsland.exe`. [Rebuild instructions](REBUILD.md)
cover exporting embedded notices and substituting Qt. The Qt and PySide 6.12.1
reference archives were downloaded and hashed against the publisher's checksums.
The build records byte matches for native modules and wheel notices. Matching a
wheel cannot establish source completeness for its DLLs, plugins, or static libraries.
The Qt wheel metadata includes a commercial license reference. The build also
includes the GPLv3 and LGPLv3 texts. Component-specific license review remains open.
Do not distribute these test builds.

### Historical comparison

- Historical reference: release tag `v1.0`, commit
  `eb92ee99c5bd96097b5e1b71a9d513e57a296a13`.
- The inspected public portable ZIP matched the release hash
  `c57b4ac77b0ca81b78522892f4a2a338931768da38934a1716d61669b39e3457`.
  Its enclosed EXE matched the separately published standalone hash
  `f1516fd24f0f7a5b3e11dcd238f262f067b20c1811545e971d68b95fdd79435d`.
- The ZIP exposed the EXE, root license and credits, GPLv3 text, Lucide and
  PyWinRT notices, privacy notes, quick-start and checksums. It did **not**
  match the tagged recipe's documentation inventory. The source verifier
  should not be cited as evidence that those published bytes passed that recipe.
- A read-only parse of the EXE's PyInstaller index found 299 outer entries.
  This established the binary families below; it was not recursive license
  examination of the embedded standard-library ZIP, Python archive, binaries,
  or every transitive dependency. It is not an SBOM for any future build.
  The historical release inventory was hosted in the retiring repository. The hash above records the inspected archive; the current release contains a different executable.

## Desktop: observed in the v1.0 package

| Component | Evidence | Distribution work still needed |
| --- | --- | --- |
| Qt / PySide6 Essentials / Shiboken6 | PySide6/Shiboken pinned at 6.12.1 in `constraints-win64.txt`. Qt Core, Gui, Network, Svg and Widgets DLLs, Python bindings, Shiboken and image/platform/network/TLS plugins were present. | Reconcile every exact module, plugin and native DLL against its upstream notices and available license. Check the applicable [Qt LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations), corresponding source access, recipient replacement/relink rights, license texts and prominent notice. Dynamic linkage alone does not establish compliance; a one-file EXE extracting Qt to a temporary directory requires particular care. |
| CPython | `python313.dll` and `base_library.zip` were present. | Verify the exact Python build and carry its [PSF and bundled-component notices](https://docs.python.org/3/license.html), not just the application's MIT text. |
| NumPy / OpenBLAS | `numpy-2.5.5.dist-info/licenses/` and a NumPy-vendored OpenBLAS DLL were present. | Retain the exact wheel notice collection and make it available to recipients. Inspect its native dependencies separately: [NumPy's official wheel licensing documentation](https://numpy.org/doc/stable/license.html). |
| PyWinRT | Runtime and WinRT bindings for media, device enumeration, location, networking, Foundation and storage streams were present; `PYWINRT-LICENSE.txt` was in the ZIP. | Keep [the pinned PyWinRT MIT notice](https://github.com/pywinrt/pywinrt/blob/v3.2.1/LICENSE); reconcile all shipped modules and native dependencies. |
| Windows native runtime DLLs | Microsoft C++ runtime DLL filenames were present under several dependency folders. | Establish exact origin and redistribution terms for the shipped copies; do not assume a third-party wheel's top-level license licenses those DLLs. |
| Audio capture | `_portaudiowpatch.cp313-win_amd64.pyd` was present. | Check the exact [PyAudioWPatch](https://github.com/s0d3s/PyAudioWPatch) wheel and its bundled [PortAudio](https://www.portaudio.com/license.html), plus WASAPI-related runtime notices. |
| QR and supporting Python runtimes | `zxingcpp.pyd` was present. Other declared runtime dependencies include Pillow, psutil, pycaw, comtypes and geonamescache. | Verify installed wheel provenance and actual output files, including native transitives. Carry applicable notices such as [ZXing-C++'s Apache-2.0 license](https://github.com/zxing-cpp/zxing-cpp/blob/master/LICENSE). A pin alone is not proof of inclusion. |
| GeoNames | `geonamescache/data/cities15000.json` and `countries.json` were present. | Preserve [GeoNames](https://www.geonames.org/export/) attribution and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) terms for data separately from the Python package's terms. Document locally added labels as modifications. |
| PyInstaller / Inno Setup | The EXE contains a PyInstaller archive; the tagged installer recipe references Inno Setup. No installer was on the inspected public v1.0 release page. | Review the exact [PyInstaller license and exceptions](https://pyinstaller.org/en/stable/license.html) and [Inno Setup license](https://jrsoftware.org/files/is/license.txt) for the distribution route. Build tools and the pieces they insert into an artifact are not the same scope. |

The input list for a new build is `requirements.txt`,
`requirements-dev.txt`, and `constraints-win64.txt`. Generate an inventory of
resolved package versions and wheel origins from that build environment, then
reconcile it against the exact final binaries, resources and archives rather
than labeling the whole package MIT. Keep runtime items separate from CI and
development tooling.

## Web, visual assets and services

- **Lucide:** The desktop ships two local icon-path JSONs and the web uses
  `lucide-react`. These are third-party icons, not maintainer-created work.
  Keep [Lucide's ISC and Feather MIT notices](https://github.com/lucide-icons/lucide/blob/main/LICENSE);
  reconcile the desktop icon paths with the exact upstream version declared
  in credits and separately record the resolved web package version.
- **Fonts:** The v1.0 package recipe and examined outer EXE index do not
  indicate a bundled SF Pro font. A system-font family name in a fallback
  stack does not redistribute the font files. The historical web HTML requested
  [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono/blob/master/OFL.txt)
  and [Plus Jakarta Sans](https://github.com/tokotype/PlusJakartaSans/blob/master/OFL.txt)
  from Google Fonts, both OFL-1.1. The current source removes those requests
  and uses operating-system fonts instead. Preserve the notices if the fonts
  are ever self-hosted or bundled again.
  Do not package SF Pro or Apple Symbol artwork based on a CSS family name.
- **Web dependencies:** `package.json` identifies React, React DOM,
  Tailwind/Vite, Express, dotenv, Google GenAI and Lucide among its direct
  dependencies; `package-lock.json` adds transitives. Audit the deployed web
  bundle and Node server independently of the Windows EXE. Neither package
  manager names nor the project's MIT notice replace bundled dependency
  notices.
- **Historical earbuds art:** v1.0 contained the previously credited
  [polyman AirPods model](https://sketchfab.com/3d-models/airpods-3e-generation-ed331e742ab944e683dcddd59ab0713e)
  rendered into a sprite sheet by
  [mihailkotovski's project](https://github.com/mihailkotovski/DynamicIsland/blob/v1.28.0/Gadgets/Earbuds.png).
  The three prior repo copies have SHA-256
  `4a97aa04aeb6f8c1bb66de0adf4127e5752c972acdd68d138c82a07e8a544b55`.
  The original credits are historical facts and must remain acknowledged.
  Replacing the asset on the current branch does not change the old tag or
  release. CC BY does not license trademarks or prove a separate agreement.
- **Device/weather PNGs, app icon, docs media:** The current artwork is generated
  by [draw_project_art.py](../tools/draw_project_art.py). The new native earbud
  preview renders the Qt code using fictional device and battery data; the
  remaining historical gallery images are not included in the package recipe.
  Individual clearance of unrelated historical media remains open. Unverified
  lineage is not evidence of copying.
- **Network services:** [Open-Meteo's terms](https://open-meteo.com/en/terms)
  distinguish data attribution from access to its hosted free endpoint,
  which is limited to noncommercial use. OpenRouter, Gemini, lyric sources
  and media artwork also retain their own terms/rights. A connector or API
  integration is not a claim that the app owns or may redistribute returned
  content.

## Removing the public packaging blockers

1. Produce a format-by-format inventory from the actual resolved build and
   final artifacts. Include native and transitive dependencies, exact
   versions, sources and notices; compare the installer and standalone EXE
   with the ZIP separately.
2. Record the chosen Qt licensing route, exact source/offer, and recipient
   instructions. Test replacement/relinking and subsequent launch without
   removing or overriding recipient rights. Record results for each
   distributed format or omit any format that has not been verified.
3. Account for packaged media as part of the same inventory. Verify generated
   documentation and screenshots do not copy banned or unapproved inputs.
   Install the full notices in the installer and deliver them accessibly
   with the ZIP and any standalone EXE.
4. Review the evidence before lifting the explicit blockers in
   `tools/verify_release.py`. Run the verifier against **the exact files**
   proposed for publication and record checksums. `package.ps1`, including
   `-Existing`, refuses public packaging until the blockers are cleared.
   This engineering check cannot prevent a manual upload or certify every
   legal issue. Do not publish a development build as a substitute.
