from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from slurm_bridge.manifest import build_manifest, load_manifest, verify_manifest, write_manifest


class ManifestTests(unittest.TestCase):
    def test_build_and_verify_manifest(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_text("alpha\n", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "b.txt").write_text("bravo\n", encoding="utf-8")

            manifest = build_manifest(root)
            output = write_manifest(manifest, root / "manifest.json")
            loaded = load_manifest(output)

            issues = verify_manifest(root, loaded)
            self.assertEqual([issue.reason for issue in issues], ["unexpected file"])

            issues = verify_manifest(root, build_manifest(root, exclude=[output]), exclude=[output])
            self.assertEqual(issues, [])

    def test_verify_detects_tampering(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "result.txt"
            target.write_text("original\n", encoding="utf-8")
            manifest = build_manifest(root)

            target.write_text("changed\n", encoding="utf-8")
            issues = verify_manifest(root, manifest)

            self.assertEqual(len(issues), 1)
            self.assertEqual(issues[0].path, "result.txt")
            self.assertIn(issues[0].reason, {"size mismatch", "sha256 mismatch"})


if __name__ == "__main__":
    unittest.main()
