"""Exercise a local EXE with an empty working directory and system-only PATH."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader


def check(source: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="Island test ") as folder:
        root = Path(folder)
        exe = root / "DynamicIsland.exe"
        shutil.copyfile(source, exe)
        env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP")}
        env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"), LOCALAPPDATA=folder, APPDATA=folder)
        for args in (["--smoke-test"], ["--export-notices", "licenses"]):
            subprocess.run([str(exe), *args], cwd=root, env=env, check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW, timeout=120)
        archive = CArchiveReader(str(exe))
        entries = {n.replace("\\", "/")[8:]: n for n in archive.toc if n.startswith("notices")}
        output = root / "licenses"
        actual = {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()}
        if not entries or entries.keys() != actual:
            raise ValueError("Unexpected notice inventory")
        for path, name in entries.items():
            if (output / path).read_bytes() != archive.extract(name):
                raise ValueError(f"Notice export mismatch for {path}")
        print(f"Isolated smoke test and export of {len(entries)} embedded files passed")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
