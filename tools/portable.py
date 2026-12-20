"""Bundle the EXE, offline guide and notices without user profiles or audit outputs."""

import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

archive = Path(sys.argv[1])
docs = [
    Path("COPYING-LGPL-3.0.txt"),
    Path("docs/REBUILD.md"),
    Path("docs/VERIFICATION.md"),
    Path("docs/THIRD-PARTY-INVENTORY.md"),
    Path("docs/PROVENANCE.md"),
    Path("docs/images/earbuds-procedural.gif"),
]
with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=1) as bundle:
    for path in map(Path, sys.argv[2:]):
        bundle.write(path, path.name)
    for path in docs:
        bundle.write(path, path.as_posix())
with ZipFile(archive) as bundle:
    for doc in docs:
        if bundle.read(doc.as_posix()) != doc.read_bytes():
            raise ValueError(f"Unexpected file contents for {doc}")
