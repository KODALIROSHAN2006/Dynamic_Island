# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for packaging Windows Dynamic Island (DynamicIsland.exe)."""

import sys
import json
import hashlib
from importlib.metadata import distribution
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

ROOT = Path(SPECPATH)

datas = [
    (str(Path(sys.base_prefix) / "LICENSE.txt"), "notices/CPython"),
    (str(ROOT / "island" / "icons.json"), "island"),
    (str(ROOT / "island" / "core" / "icons.json"), "island/core"),
    *collect_data_files("geonamescache"),
]

# Carry the actual build's metadata notices. This is only part of the
# inventory. Native and statically linked components need separate review.
for filename in ("LICENSE.md", "docs/APACHE-2.0.txt", "docs/LEGACY-MIT-LICENSE.md", "CREDITS.md", "LUCIDE-LICENSE.txt", "third_party/PYWINRT-LICENSE.md",
                 "COPYING-GPL-3.0.txt", "COPYING-LGPL-3.0.txt", "PRIVACY.md",
                 "docs/THIRD-PARTY-INVENTORY.md", "docs/PROVENANCE.md", "docs/REBUILD.md"):
    datas.append((str(ROOT / filename), str(Path("notices") / Path(filename).parent)))
for line in (ROOT / "constraints-win64.txt").read_text(encoding="utf-8").splitlines():
    if "==" not in line:
        continue
    package = distribution(line.split("==")[0])
    for item in package.files or ():
        if ".dist-info/" in str(item) and (
            "/licenses/" in str(item) or item.name.lower().startswith(("license", "copying", "notice"))
        ):
            datas.append((str(package.locate_file(item)), str(Path("notices/wheels") / item.parent)))

# Package only indexed notices. Never collect the entire working directory.
qt_dir = ROOT / "third_party" / "qt-6.12.1"
index = qt_dir / "index.json"
references = json.loads(index.read_text(encoding="utf-8"))["references"]
for digest in sorted({row["sha256"] for row in references}):
    path = qt_dir / (digest + ".txt")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Changed Qt attribution file: {path.name}")
    datas.append((str(path), "notices/third_party/qt-6.12.1"))
datas.append((str(index), "notices/third_party/qt-6.12.1"))
for filename in (
    "PortAudio.txt", "PortAudio-components.txt", "PortAudio-component-index.json",
    "PyAudio-MIT.txt", "PyAudioWPatch-Apache.txt", "CC-BY-4.0.txt", "README.md",
    "MinGW-w64-14.0.0-runtime.txt", "GCC-14.4.0-runtime-exception.txt",
):
    datas.append((str(ROOT / "third_party" / filename), "notices/third_party"))

# The maintainer confirmed redistribution of this exact approved animation.
approved_gif = ROOT / "assets" / "approved-connected-animation.gif"
if hashlib.sha256(approved_gif.read_bytes()).hexdigest() != "a2a40af2ae12579bc094b40b646654a3e7e248d775e04f3e1ffdce85d531e2a5":
    raise ValueError("Unexpected approved connected animation")
datas.append((str(approved_gif), "assets"))

# Keep the maintainer's approved originals byte-for-byte in the Windows bundle.
for preview in ('preview-compact.png', 'preview-media.png', 'preview-clock.png', 'preview-bluetooth-disconnected.png', 'preview-idle.png'):
    datas.append((str(ROOT / "docs" / "images" / preview), "docs/images"))

for device_icon in ("earbuds", "headphones", "speaker"):
    image = ROOT / "assets" / f"orbit-device-{device_icon}.png"
    datas.append((str(image), "assets"))

for weather_icon in ("sun", "moon", "cloud-sun", "cloud-moon", "cloud", "cloud-rain", "cloud-lightning", "cloud-snow", "cloud-fog"):
    datas.append((str(ROOT / "assets" / f"orbit-weather-{weather_icon}.png"), "assets"))

icon_file = ROOT / "assets" / "island.ico"
if icon_file.is_file():
    datas.append((str(icon_file), "assets"))

binaries = [*collect_dynamic_libs("winrt")]

hiddenimports = [
    *collect_submodules("winrt"),
    "winrt.system",
    "winrt.windows.media.control",
    "winrt.windows.storage.streams",
    "winrt.windows.devices.geolocation",
    "winrt.windows.devices.enumeration",
    "winrt.windows.networking.connectivity",
    "winrt.windows.foundation",
    "winrt.windows.foundation.collections",
    "pycaw",
    "pycaw.pycaw",
    "comtypes",
    "comtypes.client",
    "PySide6.QtSvg",
    "psutil",
    "zxingcpp",
    "numpy",
    "pyaudiowpatch",
    "geonamescache",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["timer_dev", "tkinter", "matplotlib", "scipy", "pandas"],
    noarchive=False,
    optimize=0,
)
# Windows 11 supplies UCRT. QtNetwork can also pick up optional OpenSSL
# libraries from unrelated tools on PATH. Use Qt's Windows Schannel plugin
# and retain CPython's own libssl-3.dll and libcrypto-3.dll for urllib.
host_libraries = {"ucrtbase.dll", "libcrypto-3-x64.dll", "libssl-3-x64.dll"}
a.binaries = [
    entry for entry in a.binaries
    if not Path(entry[0]).name.lower().startswith(("api-ms-win-crt-", "api-ms-win-core-"))
    and Path(entry[0]).name.lower() not in host_libraries
]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="DynamicIsland",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon_file) if icon_file.is_file() else None,
)
