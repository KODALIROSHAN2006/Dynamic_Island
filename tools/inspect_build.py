"""Record local packaging evidence, independently of public release clearance."""

import hashlib
import io
import json
import marshal
import re
import sys
from importlib import metadata
from pathlib import Path
from types import CodeType
from zipfile import ZipFile

import pefile
from PyInstaller.archive.readers import CArchiveReader

ROOT = Path(__file__).resolve().parents[1]
LEGACY_SHEET = "4a97aa04aeb6f8c1bb66de0adf4127e5752c972acdd68d138c82a07e8a544b55"
PRIVATE = {".env", "preferences.json", "extended.json", "shelf.json", "shelf-cache",
           "desktop-v2", "study.json", "clipboard-history"}
TOKEN = re.compile(rb"AIza[\w-]{35}|sk-or-v1-[a-fA-F0-9]{64}|gh[pousr]_[a-zA-Z0-9]{36}")
NUMPY_CONFIG_SHA256 = "6f45261856e649dc5cedc0a9390f0cd32fa33e693de00508836c458316dc52f7"


def check_module(name: str, code: CodeType | None) -> None:
    data = marshal.dumps(code)
    if name == "numpy.__config__" and code is not None:
        # NumPy's published wheel records its own CI runner's OpenBLAS and
        # interpreter locations. GitHub Windows runners share that account name.
        # Match the pinned source AND the frozen code before classifying them.
        source = Path(metadata.distribution("numpy").locate_file("numpy/__config__.py")).read_bytes()
        if hashlib.sha256(source).hexdigest() != NUMPY_CONFIG_SHA256:
            raise ValueError("Review the new NumPy build configuration")
        reference = compile(source, code.co_filename, "exec", dont_inherit=True)
        if reference != code:
            raise ValueError("Unexpected frozen NumPy configuration")
        for value in reference.co_consts:
            if isinstance(value, str) and value.replace("\\", "/").startswith("C:/Users/runneradmin/AppData/Local/Temp/"):
                data = data.replace(value.encode(), b"<verified wheel build path>")
    check_payload(name, data)


def check_payload(name: str, data: bytes) -> None:
    if Path(name).name.casefold() in {"earbuds.png", "earbuds.gif"} or (
        data.startswith(b"\x89PNG") and hashlib.sha256(data).hexdigest() == LEGACY_SHEET
    ):
        raise ValueError(f"Legacy earbud asset in {name}")
    if set(name.casefold().split("/")) & PRIVATE or TOKEN.search(data):
        raise ValueError(f"Possible private content in {name}")
    profiles = (str(Path.home()), Path.home().as_posix())
    if any(profile.encode(codec) in data for profile in profiles for codec in ("utf-8", "utf-16-le")):
        raise ValueError(f"Local profile path in {name}")


def inspect(exe: Path, destination: Path) -> None:
    with pefile.PE(str(exe), fast_load=True) as pe:
        if pe.FILE_HEADER.Machine != 0x8664 or pe.OPTIONAL_HEADER.Subsystem != 2:
            raise ValueError("Expected a Windows x64 GUI application")
    archive = CArchiveReader(str(exe))
    paths = {str(f).casefold(): (d, f) for d in metadata.distributions() for f in d.files or ()}
    manifest = {}
    problems = []
    for original in sorted(archive.toc):
        name = original.replace("\\", "/")
        data = archive.extract(original)
        check_payload(name, data)
        if name.endswith(".pyz"):
            pyz = archive.open_embedded_archive(original)
            for module in pyz.toc:
                check_module(module, pyz.extract(module))
        if name == "base_library.zip":
            with ZipFile(io.BytesIO(data)) as base:
                for member in base.namelist():
                    check_payload(member, base.read(member))
        row = {"sha256": hashlib.sha256(data).hexdigest()}
        if name.startswith("notices/"):
            source = name.removeprefix("notices/")
            if source.startswith("wheels/"):
                dist, item = paths[source.removeprefix("wheels/").casefold()]
                reference = Path(dist.locate_file(item))
            elif source == "CPython/LICENSE.txt":
                reference = Path(sys.base_prefix) / "LICENSE.txt"
            else:
                reference = ROOT / source
            if not data or reference.read_bytes() != data:
                problems.append(name)
        if name.lower().endswith((".dll", ".pyd", ".exe")):
            if name.casefold() in paths:
                dist, item = paths[name.casefold()]
                if Path(dist.locate_file(item)).read_bytes() == data:
                    row["origin"] = f"{dist.name} {dist.version}"
            elif "/" not in name:
                for directory in (Path(sys.base_prefix), Path(sys.base_prefix) / "DLLs"):
                    candidate = directory / name
                    if candidate.is_file() and candidate.read_bytes() == data:
                        row["origin"] = f"CPython {sys.version.split()[0]}"
            if ("origin" not in row or Path(name).name.lower().startswith(("api-ms-win-", "ucrtbase."))
                    or Path(name).name.lower() in {"libcrypto-3-x64.dll", "libssl-3-x64.dll"}):
                problems.append(name)
        manifest[name] = row
    required = {
        "libcrypto-3.dll", "libssl-3.dll", "PySide6/plugins/tls/qschannelbackend.dll",
        "PySide6/Qt6Core.dll", "PySide6/plugins/platforms/qwindows.dll",
        "notices/CREDITS.md", "notices/CPython/LICENSE.txt",
        "notices/COPYING-GPL-3.0.txt", "notices/COPYING-LGPL-3.0.txt",
        "notices/LUCIDE-LICENSE.txt", "notices/docs/REBUILD.md",
    }
    required.update("notices/third_party/" + filename for filename in (
        "PortAudio.txt", "PyAudio-MIT.txt", "CC-BY-4.0.txt", "README.md", "qt-6.12.1/index.json",
    ))
    index = ROOT / "third_party" / "qt-6.12.1" / "index.json"
    for row in json.loads(index.read_text(encoding="utf-8"))["references"]:
        required.add(f"notices/third_party/qt-6.12.1/{row['sha256']}.txt")
    if not {"notices/LICENSE", "notices/LICENSE.md"} & manifest.keys():
        problems.append("missing project MIT license notice")
    if not {
        "notices/PYWINRT-LICENSE.txt", "notices/PYWINRT-LICENSE.md",
        "notices/third_party/PYWINRT-LICENSE.md",
    } & manifest.keys():
        problems.append("missing PyWinRT license notice")
    problems.extend(sorted(required - manifest.keys()))
    with exe.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps({"sha256": digest, "entries": manifest, "unverified": problems},
                                      indent=2), encoding="utf-8")
    print(digest, len(manifest), "entries,", sum("origin" in r for r in manifest.values()),
          "native matches,", sum(n.startswith("notices/") for n in manifest), "notice files")
    if problems:
        raise SystemExit(f"Review required for {problems}")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]), Path(sys.argv[2]))
