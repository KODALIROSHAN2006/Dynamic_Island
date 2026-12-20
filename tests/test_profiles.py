import json
import tempfile
import unittest
from pathlib import Path

from island.model import Settings, profile_root


class ProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_profiles(self) -> None:
        self.assertEqual(profile_root(self.root), self.root)
        p = self.root / "preferences.json"
        p.write_text(json.dumps(dict(version=5, progress="Continuous \u00b7 Lift")))
        self.assertNotEqual(profile_root(self.root), self.root)
        self.assertEqual(Settings.load(p).seek_hover, "Lift")
        p.unlink()
        (self.root / "shelf.json").write_text('{"mtime_ns":1234}')
        self.assertNotEqual(profile_root(self.root), self.root)

    def test_restore_primary_or_backup(self) -> None:
        for valid, bad in [
            ("shelf.json.bak", "shelf.json"),
            ("shelf.json", "shelf.json.bak"),
        ]:
            (self.root / valid).write_bytes(b'{"version":1,"mtime":7,"items":[]}')
            (self.root / bad).write_bytes(b"{")
            self.assertEqual(profile_root(self.root), self.root)

    def test_copy_is_verified_and_idempotent(self) -> None:
        from hashlib import sha256

        from island.shelf import import_previous

        output = self.root / "windows-island"
        uid = "f" * 32
        file = self.root / "shelf-cache" / uid / "file" / "study.txt"
        file.parent.mkdir(parents=True)
        file.write_bytes(b"test")
        index = self.root / "shelf.json"
        row = dict(id=uid, name=file.name, digest="0" * 64, text="", created=1)
        data = dict(version=1, mtime_ns=3, items=[row])
        index.write_text(json.dumps(data))
        self.assertFalse(import_previous(self.root, output))
        self.assertFalse(output.exists())
        row["digest"] = sha256(b"test").hexdigest()
        index.write_text(json.dumps(data))
        self.assertTrue(import_previous(self.root, output))
        self.assertEqual(
            (output / "shelf-cache" / uid / "data" / file.name).read_bytes(),
            file.read_bytes(),
        )
        file.write_bytes(b"new")
        self.assertTrue(import_previous(self.root, output))
        self.assertEqual(
            (output / "shelf-cache" / uid / "data" / file.name).read_bytes(), b"test"
        )

    def test_sensitive_clipboard(self) -> None:
        from island.shelf import safe

        for token in ("AIza" + "a" * 35, "ghp_" + "a" * 32, "github_pat_" + "b" * 34):
            self.assertEqual(safe("my key is " + token), "")
        self.assertEqual(safe("No credentials here"), "No credentials here")
