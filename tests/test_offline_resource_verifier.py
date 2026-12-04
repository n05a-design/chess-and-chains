import hashlib
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from scripts import verify_offline_resources as verifier


RESOURCE_NAMES = {f"resource-{index}.bin" for index in range(6)}
LOCAL_ARCHIVE = "chess-and-chains-source-aa3358ebb460.tar.gz"
RESOURCE_PATH_CONTRACT = {
    "local_only_checksum_entries": ["offline-resources.json"],
    "local_only_source_archive_commit_prefix": "aa3358ebb460",
    "local_only_source_archive_suffixes": [".zip", ".tar.gz", ".tgz"],
}


class ResourcePathTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {
            "relative_build_root": "build/offline-resources/revision",
            "resource_path_contract": RESOURCE_PATH_CONTRACT,
        }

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

    def test_environment_path_selects_and_verifies_resource_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets, checksums = self.write_resources(root)
            (root / "SHA256SUMS.txt").write_text(checksums, encoding="utf-8")
            resolved = verifier.resolve_resource_dir(
                None,
                self.manifest,
                {verifier.RESOURCE_DIR_ENV: directory},
            )
            output = StringIO()
            with redirect_stdout(output):
                verifier.verify_assets(resolved, assets, RESOURCE_PATH_CONTRACT)
            self.assertEqual(resolved, root.resolve())
            self.assertEqual(output.getvalue().count("OK "), 6)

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

    @staticmethod
    def write_resources(root: Path, names: set[str] = RESOURCE_NAMES):
        assets = {}
        entries = []
        for name in sorted(names):
            content = f"verified {name}".encode()
            digest = hashlib.sha256(content).hexdigest()
            (root / name).write_bytes(content)
            assets[name] = {"bytes": len(content), "sha256": digest}
            entries.append(f"{digest}  {name}")
        return assets, "\n".join(entries) + "\n"


class ResourceChecksumTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.assets, self.checksums = ResourcePathTests.write_resources(self.root)

    def write_checksums(self, checksums: str | None = None):
        (self.root / "SHA256SUMS.txt").write_text(
            self.checksums if checksums is None else checksums,
            encoding="utf-8",
        )

    def test_accepts_exactly_six_valid_manifest_resources(self):
        self.write_checksums()
        output = StringIO()
        with redirect_stdout(output):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)
        self.assertEqual(output.getvalue().count("OK "), 6)

    def test_validates_but_keeps_local_manifest_and_historical_archive_local_only(self):
        manifest_content = b"local resource manifest snapshot"
        archive_content = b"historical app source archive"
        (self.root / "offline-resources.json").write_bytes(manifest_content)
        (self.root / LOCAL_ARCHIVE).write_bytes(archive_content)
        extra_checksums = "\n".join(
            f"{hashlib.sha256(content).hexdigest()}  {name}"
            for name, content in (
                ("offline-resources.json", manifest_content),
                (LOCAL_ARCHIVE, archive_content),
            )
        )
        self.write_checksums(self.checksums + extra_checksums + "\n")

        output = StringIO()
        with redirect_stdout(output):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)
        self.assertIn("OK local-only", output.getvalue())
        self.assertEqual(output.getvalue().count("OK local-only"), 2)

    def test_rejects_missing_manifest_resource_file(self):
        (self.root / "resource-0.bin").unlink()
        self.write_checksums()
        with self.assertRaises(FileNotFoundError):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_missing_manifest_checksum_entry(self):
        self.write_checksums("\n".join(self.checksums.splitlines()[1:]) + "\n")
        with self.assertRaisesRegex(ValueError, "missing manifest resources"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_checksum_mismatch(self):
        incorrect = "0" * 64
        self.write_checksums(
            self.checksums.replace(self.assets["resource-0.bin"]["sha256"], incorrect)
        )
        with self.assertRaisesRegex(ValueError, "does not match SHA256SUMS.txt"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_duplicate_checksum_entries(self):
        first = self.checksums.splitlines()[0]
        self.write_checksums(self.checksums + first + "\n")
        with self.assertRaisesRegex(ValueError, "duplicate entry"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_invalid_digest(self):
        invalid = "not-a-sha256"
        first = self.checksums.splitlines()[0]
        self.write_checksums(self.checksums.replace(first.split()[0], invalid, 1))
        with self.assertRaisesRegex(ValueError, "invalid or unexpected entry"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_path_traversal(self):
        entry = f"{'0' * 64}  ../unexpected.bin\n"
        self.write_checksums(self.checksums + entry)
        with self.assertRaisesRegex(ValueError, "invalid or unexpected entry"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_absolute_paths(self):
        entry = f"{'0' * 64}  /tmp/unexpected.bin\n"
        self.write_checksums(self.checksums + entry)
        with self.assertRaisesRegex(ValueError, "invalid or unexpected entry"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_additional_entry_not_in_the_local_only_contract(self):
        entry = f"{'0' * 64}  unexpected.bin\n"
        self.write_checksums(self.checksums + entry)
        with self.assertRaisesRegex(ValueError, "invalid or unexpected entry"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_multiple_local_historical_archives(self):
        names = (
            "chess-and-chains-source-aa3358ebb460.tar.gz",
            "chess-and-chains-source-aa3358ebb460.zip",
        )
        entries = []
        for name in names:
            content = name.encode()
            (self.root / name).write_bytes(content)
            entries.append(f"{hashlib.sha256(content).hexdigest()}  {name}")
        self.write_checksums(self.checksums + "\n".join(entries) + "\n")
        with self.assertRaisesRegex(ValueError, "at most one local historical source archive"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_local_only_entry_with_wrong_content_hash(self):
        (self.root / "offline-resources.json").write_bytes(b"manifest")
        entry = f"{'0' * 64}  offline-resources.json\n"
        self.write_checksums(self.checksums + entry)
        with self.assertRaisesRegex(ValueError, "does not match SHA256SUMS.txt"):
            verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_rejects_local_only_symlink_outside_resource_directory(self):
        with tempfile.TemporaryDirectory() as external:
            target = Path(external) / "offline-resources.json"
            target.write_bytes(b"outside manifest")
            (self.root / "offline-resources.json").symlink_to(target)
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            self.write_checksums(self.checksums + f"{digest}  offline-resources.json\n")
            with self.assertRaisesRegex(ValueError, "resolves outside"):
                verifier.verify_assets(self.root, self.assets, RESOURCE_PATH_CONTRACT)

    def test_requires_checksum_file(self):
        with self.assertRaisesRegex(FileNotFoundError, "SHA256SUMS.txt"):
            verifier.read_sha256sums(self.root, set(self.assets))


if __name__ == "__main__":
    unittest.main()
