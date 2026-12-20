"""Keep the public package gate separate from local test builds."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.verify_release import VerificationError, check_distribution


class DistributionProvenanceTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "Pinned Windows NumPy wheel")
    def test_publisher_paths_require_verified_unchanged_code(self) -> None:
        from importlib.metadata import distribution

        from tools.inspect_build import check_module

        source = Path(distribution("numpy").locate_file("numpy/__config__.py")).read_bytes()
        with patch.object(Path, "home", return_value=Path("C:/Users/runneradmin")):
            code = compile(source, "numpy/__config__.py", "exec", dont_inherit=True)
            check_module("numpy.__config__", code)
            with self.assertRaises(ValueError):
                check_module("another_module", code)
            with self.assertRaises(ValueError):
                check_module("numpy.__config__", compile("value = 1", "config.py", "exec"))

    def test_absent_rights_evidence_prevents_release(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs").mkdir()
            (root / "docs/THIRD-PARTY-INVENTORY.md").write_text("Inventory alone is not clearance.\n", encoding="utf-8")
            with self.assertRaises(VerificationError) as failure:
                check_distribution(root)
            self.assertIn("QT-COMPLIANCE", str(failure.exception))
            self.assertIn("NATIVE-NOTICES", str(failure.exception))

    def test_legacy_asset_case_is_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "public/assets").mkdir(parents=True)
            (root / "public/assets/eArBuDs.PnG").write_bytes(b"test fixture")
            with self.assertRaises(VerificationError) as failure:
                check_distribution(root)
            self.assertIn("public/assets/Earbuds.png", str(failure.exception))

    def test_verifier_cannot_certify_without_clearance(self) -> None:
        root = Path(__file__).resolve().parents[1]
        args = [sys.executable, "-O", str(root / "tools/verify_release.py")]
        for mode in ("--check-distribution", "1.0"):
            with self.subTest(mode=mode):
                run = subprocess.run(
                    [*args, mode], capture_output=True, check=False, text=True,
                )
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("Public distribution blocked", run.stderr)
                self.assertNotIn("Distribution gate passed", run.stdout)

    def test_packaging_guard_precedes_any_build(self) -> None:
        root = Path(__file__).resolve().parents[1]
        package = (root / "package.ps1").read_text(encoding="utf-8")
        self.assertLess(
            package.index("tools/verify_release.py --check-distribution"),
            package.index("if (!$Existing)"),
        )
        for check in ("tools/inspect_build.py", "tools/test_standalone.py"):
            self.assertLess(package.index("if (!$Existing)"), package.index(check))
            self.assertLess(package.index(check), package.index("& $Compiler"))


if __name__ == "__main__":
    unittest.main()
