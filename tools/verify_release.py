"""Refuse distribution until reviewed evidence exists, then verify artifacts."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from zipfile import ZipFile

DISTRIBUTION_BLOCKERS = (
    (
        "QT-COMPLIANCE",
        "Exact shipped Qt/PySide/Shiboken modules and plugins, applicable license "
        "texts, corresponding source access, and an exercised recipient "
        "replacement/relink path have not been cleared for each public format.",
    ),
    (
        "NATIVE-NOTICES",
        "The resolved native and transitive dependency inventory and complete "
        "required notices for the EXE, portable ZIP and installer have not been "
        "reconciled and verified end to end.",
    ),
)

REQUIRED_PORTABLE_FILES = (
    "README.md",
    "PRIVACY.md",
    "LICENSE.md",
    "CREDITS.md",
    "LUCIDE-LICENSE.txt",
    "third_party/PYWINRT-LICENSE.md",
    "COPYING-GPL-3.0.txt",
    "COPYING-LGPL-3.0.txt",
    "docs/REBUILD.md",
    "docs/THIRD-PARTY-INVENTORY.md",
    "docs/VERIFICATION.md",
    "docs/PROVENANCE.md",
    "docs/images/earbuds-procedural.gif",
)

LEGACY_ASSET_PATHS = frozenset(
    (
        "assets/earbuds.png",
        "island/assets/earbuds.png",
        "public/assets/earbuds.png",
        "docs/images/earbuds.gif",
    )
)


class VerificationError(RuntimeError):
    """A public distribution gate or artifact verification failed."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise VerificationError(message)


def check_distribution(root: Path) -> None:
    """A doc rename or present-but-empty notice cannot lift a review block."""
    problems = [f"{code}: {message}" for code, message in DISTRIBUTION_BLOCKERS]
    for path in sorted(p for p in LEGACY_ASSET_PATHS if p != "docs/images/earbuds.gif"):
        # Existing source archives use the original mixed-case basename.
        folder = root / Path(path).parent
        if folder.is_dir() and any(entry.name.casefold() == "earbuds.png" for entry in folder.iterdir()):
            problems.append(f"LEGACY-ASSET: {folder.relative_to(root).as_posix()}/Earbuds.png")
    if (root / "docs/images/earbuds.gif").is_file():
        problems.append("LEGACY-ASSET: docs/images/earbuds.gif")
    if problems:
        raise VerificationError(
            "Public distribution blocked:\n- " + "\n- ".join(problems)
            + "\nSee docs/THIRD-PARTY-INVENTORY.md. "
            "Local source runs and build.py remain available for testing."
        )


def verify_artifacts(root: Path, version: str) -> None:
    """Only callable after the distribution gate succeeds."""
    import pefile

    dist = root / "dist"
    prefix = f"DynamicIslandPython-{version}-windows-x64"
    exe = "DynamicIsland.exe"
    setup = f"{prefix}-setup.exe"
    portable = f"{prefix}-portable.zip"
    entries = [line.split() for line in (dist / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()]
    require(all(len(entry) == 2 for entry in entries), "Invalid checksum manifest line")
    hashes = {name: digest.lower() for digest, name in entries}
    require(len(entries) == len(hashes) and set(hashes) == {exe, setup, portable},
            "Unexpected or duplicate checksum entries")
    for name, digest in hashes.items():
        with (dist / name).open("rb") as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == digest,
                    f"Checksum mismatch: {name}")
    for name in (exe, setup):
        with pefile.PE(str(dist / name), fast_load=True) as pe:
            require(pe.OPTIONAL_HEADER.Subsystem == 2, f"Not a Windows GUI executable: {name}")
            if name == exe:
                require(pe.FILE_HEADER.Machine == 0x8664, "App executable is not x64")
            require(bool(pe.get_overlay_data_start_offset()), f"Missing packaged payload: {name}")
    require(b"Inno Setup" in (dist / setup).read_bytes(), "Installer marker missing")
    with ZipFile(dist / portable) as archive:
        require(archive.testzip() is None, "ZIP CRC failed")
        paths = [name.replace("\\", "/").casefold() for name in archive.namelist()]
        require(len(paths) == len(set(paths)), "Duplicate ZIP paths")
        require(not set(paths) & LEGACY_ASSET_PATHS, "Legacy asset in the portable ZIP")
        require(all("audit" not in path and "shelf-cache" not in path for path in paths),
                "Private or audit content in the portable ZIP")
        with archive.open(exe) as stream:
            require(hashlib.file_digest(stream, "sha256").hexdigest() == hashes[exe],
                    "Portable copy differs from standalone EXE")
        for path in REQUIRED_PORTABLE_FILES:
            require(archive.read(path) == (root / path).read_bytes(),
                    f"Portable file differs from source: {path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?")
    parser.add_argument("--check-distribution", action="store_true",
                        help="Check release blockers without building or examining artifacts.")
    args = parser.parse_args(argv)
    if not args.check_distribution and not args.version:
        parser.error("provide a version or use --check-distribution")
    root = Path(__file__).resolve().parents[1]
    try:
        check_distribution(root)
        if not args.check_distribution:
            verify_artifacts(root, args.version)
    except (VerificationError, OSError, KeyError, ValueError, ImportError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print("Distribution gate passed; " + (
        "no artifacts checked" if args.check_distribution
        else "PE headers, installer, ZIP CRC and notices match the release inventory"
    ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
