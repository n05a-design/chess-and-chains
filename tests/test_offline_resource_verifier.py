import hashlib
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from scripts import verify_offline_resources as verifier


class ResourcePathTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {"relative_build_root": "build/offline-resources/revision"}

    def test_manifest_declares_the_verifier_resource_environment_variable(self):
        manifest = verifier.load_manifest()
        self.assertEqual(
            manifest["resource_path_contract"]["environment_variable"],
            verifier.RESOURCE_DIR_ENV,
        )

    def test_default_resource_path_is_repository_relative(self):
        resolved = verifier.resolve_resource_dir(None, self.manifest, {})
        self.assertEqual(
            resolved,
            (verifier.REPO / self.manifest["relative_build_root"]).resolve(),
        )

    def test_environment_path_selects_shared_resource_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            resolved = verifier.resolve_resource_dir(
                None,
                self.manifest,
                {verifier.RESOURCE_DIR_ENV: directory},
            )
            self.assertEqual(resolved, Path(directory).resolve())

    def test_explicit_path_overrides_environment(self):
        with (
            tempfile.TemporaryDirectory() as environment_dir,
            tempfile.TemporaryDirectory() as explicit_dir,
        ):
            resolved = verifier.resolve_resource_dir(
                Path(explicit_dir),
                self.manifest,
                {verifier.RESOURCE_DIR_ENV: environment_dir},
            )
            self.assertEqual(resolved, Path(explicit_dir).resolve())

    def test_relative_override_is_anchored_at_repository_root(self):
        relative = Path("resources/revision")
        resolved = verifier.resolve_resource_dir(relative, self.manifest, {})
        self.assertEqual(resolved, (verifier.REPO / relative).resolve())


class ResourceChecksumTests(unittest.TestCase):
    def test_checks_manifest_hash_and_checksum_list(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            content = b"pinned resource"
            digest = hashlib.sha256(content).hexdigest()
            (root / "resource.bin").write_bytes(content)
            (root / "SHA256SUMS.txt").write_text(
                f"{digest}  resource.bin\n", encoding="utf-8"
            )
            output = StringIO()
            with redirect_stdout(output):
                verifier.verify_assets(
                    root,
                    {"resource.bin": {"bytes": len(content), "sha256": digest}},
                )
            self.assertIn(digest, output.getvalue())

    def test_rejects_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            content = b"pinned resource"
            digest = hashlib.sha256(content).hexdigest()
            (root / "resource.bin").write_bytes(content)
            (root / "SHA256SUMS.txt").write_text(
                f"{'0' * 64}  resource.bin\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "SHA256SUMS.txt"):
                verifier.verify_assets(
                    root,
                    {"resource.bin": {"bytes": len(content), "sha256": digest}},
                )

    def test_requires_exact_manifest_resource_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            sums = Path(directory) / "SHA256SUMS.txt"
            sums.write_text(f"{'0' * 64}  resource.bin\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing manifest resources"):
                verifier.read_sha256sums(sums.parent, {"resource.bin", "other.bin"})

    def test_rejects_duplicate_checksum_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            sums = Path(directory) / "SHA256SUMS.txt"
            sums.write_text(
                f"{'0' * 64}  resource.bin\n{'0' * 64}  resource.bin\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate entry"):
                verifier.read_sha256sums(sums.parent, {"resource.bin"})

    def test_rejects_missing_checksum_file(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(FileNotFoundError, "SHA256SUMS.txt"):
                verifier.read_sha256sums(Path(directory), {"resource.bin"})


if __name__ == "__main__":
    unittest.main()
