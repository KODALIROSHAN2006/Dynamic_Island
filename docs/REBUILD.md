# Inspecting a Windows development build

Public distribution remains blocked. See the [inventory](THIRD-PARTY-INVENTORY.md).
The single executable embeds project notices, CPython's license, wheel metadata
notices and the GNU license texts. This collection still needs native dependency review.

## Read the notices

In PowerShell, choose a destination that does not already exist.

```powershell
$p = Start-Process .\DynamicIsland.exe -ArgumentList '--export-notices notices' -Wait -PassThru
if ($p.ExitCode) { throw 'Notice export failed' }
Get-Content .\notices\CREDITS.md
```

## Replace Qt by rebuilding

Recipients may modify the application, replace compatible Qt, PySide and Shiboken
libraries and reverse engineer the application for debugging those modifications.
The bundled libraries are extracted at launch. Changes to that temporary directory
would be lost. Rebuild from the exact application revision instead.

Use Windows 11 x64, CPython 3.13 x64 and a fresh checkout. The example uses a
compatible wheel pair for comparison. To test your own builds, supply their
wheel paths in place of the two package names. Use a fresh environment per build.

```powershell
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt -c constraints-win64.txt
& $py -m pip install --only-binary=:all: PySide6-Essentials==6.12.0 shiboken6==6.12.0
& $py -m pip check
& $py build.py
& $py tools/inspect_build.py dist/DynamicIsland.exe build/replacement.json
& $py tools/test_standalone.py dist/DynamicIsland.exe
$p = Start-Process .\dist\DynamicIsland.exe -ArgumentList '--smoke-test' -Wait -PassThru
if ($p.ExitCode) { throw 'Smoke test failed' }
```

For a baseline omit the wheel substitution. Compare the inventories, including
the Qt plugin paths and hashes. Keep the original EXE and manifests separately.
Running a replacement does not establish delivery of complete corresponding sources.
Upstream reference archives for [Qt](https://download.qt.io/official_releases/qt/6.12/6.12.1/single/)
and [PySide and Shiboken](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/)
still require reconciliation with the shipped Windows wheel builds, modifications,
build instructions and any third-party plugin sources.

### Reference archive checksums

| File from the Qt distribution server | SHA-256 |
| --- | --- |
| qt-everywhere-src-6.12.1.tar.xz | cedb7a6dd4aec5d1c9d03df46028a523c9a274869528a6f3041667f47d14966f |
| pyside-setup-everywhere-src-6.12.1.tar.xz | 0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300 |

## Published v1.0 Qt binary check

For the GitHub asset `Dynamic.Island.exe` (SHA-256 `c00d6f66c0340584bbf5bbb64f455ca2e536b37b0bb2ff0a61674c6c664bd578`), all 42 DLL and PYD files under the bundled PySide6 and Shiboken6 paths matched their paths and bytes in the official Windows x64 PySide6 Essentials and Shiboken6 6.12.1 wheels. The wheel downloads were checked against PyPI's advertised SHA-256 digests. This check covers the Qt/Python-binding binaries in those paths, not all dependencies in the executable.

The result identifies the binary inputs. It does not establish a complete corresponding-source delivery route or a verified recipient replacement path for every bundled module in the published EXE. The distribution review remains open.

## Modified-source QtSvg exercise on Windows x64

A local verification rebuilt QtSvg from the hash-pinned Qt 6.12.1 source
archive above against the matching Windows x64 Qt 6.12.1 qtbase SDK. It used
Visual Studio 2022 Build Tools (MSVC 19.44.35229.0), CMake and Ninja. Unpack the
SDK into its own directory and the archive's qtsvg module into a separate source
directory. In a Visual Studio x64 developer shell, add that SDK's bin and the
CMake and Ninja directories to PATH. From an empty build directory run the
SDK's qt-configure-module.bat with the absolute path to the qtsvg source, then
run cmake --build . --parallel 4. The output used was bin/Qt6Svg.dll.

For the exercise, the source was given an extra exported integer probe in
src/svg/qsvgrenderer.cpp. A test-only copy of the PyInstaller spec replaced
exactly the PySide6/Qt6Svg.dll binary entry after Analysis with the rebuilt
DLL. A runtime hook on that test executable called the export through the
absolute extracted DLL path and rejected any unexpected return value. The
smoke test and notice export passed with a system-only PATH; the embedded DLL
also matched the rebuilt bytes. The test package omitted opengl32sw.dll; this
does not establish coverage for low-graphics Windows configurations.

The test-only executable is not the release candidate. This exercise does not
by itself verify complete corresponding sources, the rebuild paths for every
shipped module, native redistribution terms or a clean Windows installation.

## Public-package candidate using Microsoft's installed runtime

This is a separate distribution experiment, not a public asset or a change to
the maintainer's installed build. The test removes all packaged copies of
the Visual C++ runtime DLLs, the optional Mesa software OpenGL fallback,
and OpenBLAS. The NumPy and ZXing extensions are rebuilt from their pinned
upstream source archives and use the standard Windows runtime import names.
The original private connected GIF is not part of this package.

The clean-machine check must try an isolated Windows x64 instance both before
and after installing Microsoft's official supported x64 Visual C++ runtime.
Downloading an EXE is not an instruction to install the runtime silently.
See [Microsoft's supported x64 download and deployment notes](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170).
Record the exact executable hash and observed runtime version. An isolated
PATH test on a machine already provisioned with the runtime is not a clean
machine or graphics-fallback test. Final Qt/PySide/Shiboken source correspondence
and third-party notices still need review before distribution.
