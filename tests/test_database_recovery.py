"""B2: collision-free quarantine of damaged user databases (07.12.2026).

Every test writes only inside a temporary directory and uses synthetic data.
"""
import shutil
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chess_and_chains.storage import SCHEMA_VERSION, Database, StorageError  # noqa: E402
from chess_and_chains.storage import database as database_module  # noqa: E402
from chess_and_chains.storage import unique_names  # noqa: E402

STAMP = "20261207T120000000000Z"
GARBAGE = b"this is not a database" * 100


def wal_database(path: Path, row: str) -> tuple[bytes, bytes]:
    """Return (main, wal) bytes of a WAL database whose last row lives only in the WAL."""
    scratch = Path(tempfile.mkdtemp(dir=path.parent))
    source = scratch / "source.sqlite3"
    conn = sqlite3.connect(source)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA wal_autocheckpoint=0")
        conn.execute("CREATE TABLE t(x)")
        conn.commit()
        conn.execute("INSERT INTO t VALUES (?)", (row,))
        conn.commit()
        main, wal = source.read_bytes(), Path(f"{source}-wal").read_bytes()
    finally:
        conn.close()
        shutil.rmtree(scratch)
    return main, wal


class DatabaseRecoveryTestCase(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.directory / "user.sqlite3"
        self.enterContext(patch.object(database_module, "_stamp", return_value=STAMP))
        self.base = f"user.sqlite3.corrupt-{STAMP}"

    def corrupt(self, payload: bytes = GARBAGE, **sidecars: bytes) -> None:
        self.path.write_bytes(payload)
        for suffix, data in sidecars.items():
            Path(f"{self.path}-{suffix}").write_bytes(data)

    def recover(self) -> Path:
        with Database.open(self.path) as db:
            self.assertEqual(db.schema_version, SCHEMA_VERSION)
            self.assertIsNotNone(db.recovered_from)
            return db.recovered_from

    def listing(self) -> dict[str, bytes]:
        return {p.name: p.read_bytes() for p in self.directory.iterdir()
                if p.is_file() and p.name != "user.sqlite3"}


class CollisionTests(DatabaseRecoveryTestCase):
    def test_identical_timestamps_keep_every_database_and_its_sidecars(self):
        for index in range(3):
            self.corrupt(GARBAGE + bytes([index]), wal=b"WAL-%d" % index, journal=b"J-%d" % index)
            recovered = self.recover()
            self.path.unlink()  # the next damaged file arrives within the same clock tick
        expected = {}
        for index, name in enumerate((self.base, f"{self.base}-1", f"{self.base}-2")):
            expected[name] = GARBAGE + bytes([index])
            expected[f"{name}-wal"] = b"WAL-%d" % index
            expected[f"{name}-journal"] = b"J-%d" % index
        self.assertEqual(self.listing(), expected)
        self.assertEqual(recovered.name, f"{self.base}-2")

    def test_existing_quarantine_and_sidecar_names_are_never_touched(self):
        (self.directory / self.base).write_bytes(b"earlier main")
        (self.directory / f"{self.base}-1-wal").write_bytes(b"stray earlier wal")
        (self.directory / f"{self.base}-2").mkdir()
        self.corrupt(wal=b"new wal")
        recovered = self.recover()
        self.assertEqual(recovered.name, f"{self.base}-3")
        self.assertEqual((self.directory / self.base).read_bytes(), b"earlier main")
        self.assertEqual((self.directory / f"{self.base}-1-wal").read_bytes(), b"stray earlier wal")
        self.assertFalse((self.directory / f"{self.base}-1").exists())  # released, not half-used
        self.assertTrue((self.directory / f"{self.base}-2").is_dir())
        self.assertEqual(recovered.read_bytes(), GARBAGE)
        self.assertEqual(Path(f"{recovered}-wal").read_bytes(), b"new wal")

    def test_windows_eacces_on_occupied_name_moves_on(self):
        (self.directory / self.base).mkdir()
        real_open = unique_names.os.open

        def windows_open(path, flags, mode=0o777):
            if Path(path).is_dir():
                raise PermissionError(13, "Permission denied", str(path))
            return real_open(path, flags, mode)

        self.corrupt()
        with patch.object(unique_names.os, "open", side_effect=windows_open):
            recovered = self.recover()
        self.assertEqual(recovered.name, f"{self.base}-1")

    def test_shm_and_after_check_leftovers_stay_in_the_group(self):
        self.corrupt(wal=b"garbage wal", shm=b"index")
        recovered = self.recover()
        self.assertEqual(Path(f"{recovered}-wal").read_bytes(), b"garbage wal")
        self.assertEqual(Path(f"{recovered}-shm").read_bytes(), b"index")
        for suffix in ("-journal", "-wal", "-shm"):
            self.assertFalse(Path(f"{self.path}{suffix}").exists())
        self.assertEqual(list(self.directory.glob(".*precheck*")), [])

    def test_stamped_migration_and_restore_copies_never_replace_earlier_ones(self):
        earlier = self.directory / f"user.sqlite3.pre-restore-{STAMP}.bak"
        earlier.write_bytes(b"earlier safety copy")
        backup = self.directory / "backup.sqlite3"
        with Database.open(self.path) as db:
            db.backup(backup)
            first = db.restore(backup)
            second = db.restore(backup)
        self.assertEqual(earlier.read_bytes(), b"earlier safety copy")
        self.assertEqual({first.name, second.name}, {
            f"user.sqlite3.pre-restore-{STAMP}-1.bak", f"user.sqlite3.pre-restore-{STAMP}-2.bak",
        })
        for copy in (first, second):
            with Database.open(copy) as safety:
                self.assertEqual(safety.schema_version, SCHEMA_VERSION)


class WalDataTests(DatabaseRecoveryTestCase):
    def test_check_cannot_discard_the_wal_of_a_damaged_database(self):
        # SQLite deletes a WAL it cannot use while checking; the copy taken before keeps it.
        self.corrupt(wal=b"W" * 4096)
        recovered = self.recover()
        self.assertEqual(Path(f"{recovered}-wal").read_bytes(), b"W" * 4096)

    def test_orphaned_wal_of_interrupted_recovery_returns_to_its_group(self):
        main, wal = wal_database(self.path, "only-in-wal")
        # Interrupted after the main file moved: reservations exist, WAL still at the live name.
        (self.directory / self.base).write_bytes(main)
        (self.directory / f"{self.base}-wal").write_bytes(b"")
        Path(f"{self.path}-wal").write_bytes(wal)
        with Database.open(self.path) as db:
            self.assertEqual(db.recovered_from.name, self.base)
            self.assertEqual(db.schema_version, SCHEMA_VERSION)
        group_wal = self.directory / f"{self.base}-wal"
        self.assertEqual(group_wal.read_bytes(), wal)
        # closing(): sqlite3's own context manager only commits; Windows needs the handle closed.
        with closing(sqlite3.connect(f"{(self.directory / self.base).resolve().as_uri()}?mode=ro", uri=True)) as conn:
            self.assertEqual(conn.execute("SELECT x FROM t").fetchall(), [("only-in-wal",)])

    def test_orphaned_wal_without_group_is_secured_not_deleted(self):
        _, wal = wal_database(self.path, "orphan")
        Path(f"{self.path}-wal").write_bytes(wal)
        with Database.open(self.path) as db:
            self.assertEqual(db.recovered_from.name, f"user.sqlite3.orphan-{STAMP}-wal")
        self.assertEqual(db.recovered_from.read_bytes(), wal)
        self.assertFalse(Path(f"{self.path}-wal").exists())

    def test_healthy_database_with_hot_journal_leaves_no_copies(self):
        Database.open(self.path).close()
        Path(f"{self.path}-journal").write_bytes(b"")
        with Database.open(self.path) as db:
            self.assertIsNone(db.recovered_from)
        self.assertEqual(list(self.directory.glob(".*precheck*")), [])
        self.assertEqual(list(self.directory.glob("*.corrupt-*")), [])


class FailureTests(DatabaseRecoveryTestCase):
    def test_failed_main_move_keeps_everything_in_place(self):
        self.corrupt(wal=b"wal")
        with patch.object(database_module.os, "replace", side_effect=PermissionError("locked")):
            with self.assertRaisesRegex(StorageError, "locked"):
                Database.open(self.path)
        self.assertEqual(self.path.read_bytes(), GARBAGE)
        leftovers = {p.name for p in self.directory.iterdir()} - {"user.sqlite3"}
        # Only the pre-check copy of the WAL may remain (SQLite discarded the live one).
        self.assertTrue(all(name.startswith(".user.sqlite3-wal.precheck-") for name in leftovers), leftovers)
        self.assertEqual([(self.directory / name).read_bytes() for name in leftovers], [b"wal"])
        self.assertFalse((self.directory / self.base).exists())

    def test_interrupted_sidecar_move_is_completed_on_next_open(self):
        self.corrupt(shm=b"index")
        real_replace = database_module.os.replace
        calls = []

        def interrupted(source, target):
            calls.append(target)
            if len(calls) == 2:
                raise OSError("power loss")
            return real_replace(source, target)

        with patch.object(database_module.os, "replace", side_effect=interrupted):
            with self.assertRaises(StorageError):
                Database.open(self.path)
        self.assertFalse(self.path.exists())
        self.assertEqual(Path(f"{self.path}-shm").read_bytes(), b"index")
        recovered = Database.open(self.path)
        recovered.close()
        self.assertEqual(recovered.recovered_from.name, self.base)
        self.assertEqual((self.directory / f"{self.base}-shm").read_bytes(), b"index")
        self.assertEqual((self.directory / self.base).read_bytes(), GARBAGE)

    def test_failed_fresh_database_keeps_the_quarantine(self):
        self.corrupt()
        real_connect = Database._connect_checked
        calls = []

        def second_fails(path, **kwargs):
            calls.append(path)
            if len(calls) == 2:
                raise sqlite3.OperationalError("disk I/O error")
            return real_connect(path, **kwargs)

        with patch.object(Database, "_connect_checked", side_effect=second_fails):
            with self.assertRaisesRegex(StorageError, "disk I/O error"):
                Database.open(self.path)
        self.assertEqual((self.directory / self.base).read_bytes(), GARBAGE)
        with Database.open(self.path) as db:
            self.assertIsNone(db.recovered_from)  # fresh start, quarantine untouched
        self.assertEqual((self.directory / self.base).read_bytes(), GARBAGE)

    def test_exhausted_names_leave_the_damaged_database_in_place(self):
        self.corrupt()
        with patch.object(database_module, "reserve_group", return_value=None):
            with self.assertRaisesRegex(StorageError, "No free quarantine name"):
                Database.open(self.path)
        self.assertEqual(self.path.read_bytes(), GARBAGE)
        self.assertEqual(self.listing(), {})


class ConcurrencyTests(DatabaseRecoveryTestCase):
    def test_file_replaced_during_check_is_not_quarantined(self):
        # Another process quarantined the damaged file and created a fresh one
        # between our failed check and our move: its database must stay.
        self.corrupt()
        real_connect = Database._connect_checked
        calls = []

        def other_process_recovers_first(path, **kwargs):
            calls.append(path)
            if len(calls) == 1:
                try:
                    return real_connect(path, **kwargs)
                finally:
                    path.rename(path.with_name("other-process.corrupt"))
                    Database.open(path).close()  # a healthy, migrated database now exists
            return real_connect(path, **kwargs)

        with patch.object(Database, "_connect_checked", side_effect=other_process_recovers_first):
            with Database.open(self.path) as db:
                self.assertIsNone(db.recovered_from)
                self.assertEqual(db.schema_version, SCHEMA_VERSION)
        self.assertEqual((self.directory / "other-process.corrupt").read_bytes(), GARBAGE)
        self.assertEqual(list(self.directory.glob("*.corrupt-*")), [])

    def test_two_recoveries_with_the_same_stamp_get_disjoint_groups(self):
        first = unique_names.reserve_group(self.directory / self.base, ("", "-wal", "-shm"))
        second = unique_names.reserve_group(self.directory / self.base, ("", "-wal", "-shm"))
        self.assertEqual(first[""].name, self.base)
        self.assertEqual(second[""].name, f"{self.base}-1")
        self.assertTrue(set(first.values()).isdisjoint(second.values()))
        unique_names.release([*first.values(), *second.values()])
        self.assertEqual(list(self.directory.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
