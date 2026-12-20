"""Validate the portable executable and emit exact release hashes."""

import sys
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile


def digest(stream):
    return file_digest(stream, "sha256").hexdigest().upper()


if __name__ == "__main__":
    exe, installer, archive = map(Path, sys.argv[1:])
    hashes = {}
    for file in (exe, installer, archive):
        with file.open("rb") as data:
            hashes[file.name] = digest(data)
    with ZipFile(archive) as bundle, bundle.open(exe.name) as data:
        if digest(data) != hashes[exe.name] or bundle.testzip():
            raise ValueError("Portable archive integrity failure")
    exe.with_name("SHA256SUMS.txt").write_text(
        "".join(f"{h}  {name}\n" for name, h in hashes.items()), encoding="ascii"
    )
    print(hashes[installer.name])
