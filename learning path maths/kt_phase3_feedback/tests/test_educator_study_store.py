"""Tests for the educator study response store and draft side ordering."""
import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path

from educator_study_store import (
    PostgresResponseStore,
    ResponseStore,
    open_store,
    psycopg,
    side_order,
)

# Postgres tests run only against a disposable database, e.g.
#   docker run -d -e POSTGRES_PASSWORD=pw -p 55432:5432 postgres:16
#   STUDY3_TEST_DATABASE_URL=postgresql://postgres:pw@127.0.0.1:55432/postgres
PG_TEST_URL = os.environ.get("STUDY3_TEST_DATABASE_URL")

PACKET = "packet-test"
CODE = "REV-test"


class SideOrderTests(unittest.TestCase):
    def test_alternates_with_priority(self):
        orders = [side_order(CODE, priority) for priority in range(1, 7)]
        for first, second in zip(orders, orders[1:]):
            self.assertNotEqual(first, second)
            self.assertEqual(first, second[::-1])

    def test_returns_only_known_modes(self):
        for code in ("REV-1", "reviewer_2", "abc"):
            for priority in (1, 2, 53, 54):
                order = side_order(code, priority)
                self.assertEqual(sorted(order),
                                 ["deterministic", "hosted"])

    def test_named_reviewers_have_opposite_order(self):
        self.assertEqual(side_order("Antti", 1), ("hosted", "deterministic"))
        self.assertEqual(side_order("Jo", 1), ("deterministic", "hosted"))
        self.assertEqual(side_order("Prince", 1), ("hosted", "deterministic"))

    def test_codes_cover_both_parities(self):
        seen = {side_order(code, 1) for code in
                ("a", "b", "c", "d", "e", "f", "g", "h")}
        self.assertEqual(len(seen), 2)


class ResponseStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "responses.sqlite3"

    def test_persists_across_instances(self):
        store = ResponseStore(self.db)
        store.save(PACKET, CODE, "case-1", 1, {"pair.preference": "a"})
        reopened = ResponseStore(self.db)
        loaded = reopened.load(PACKET, CODE)
        self.assertEqual(list(loaded), ["case-1"])
        payload = loaded["case-1"]
        self.assertEqual(payload["priority"], 1)
        self.assertEqual(payload["answers"], {"pair.preference": "a"})
        self.assertEqual(payload["side_order"],
                         dict(zip(("a", "b"), side_order(CODE, 1))))
        self.assertTrue(payload["saved_at"])

    def test_update_replaces_answers(self):
        store = ResponseStore(self.db)
        store.save(PACKET, CODE, "case-1", 1, {"pair.preference": "a"})
        store.save(PACKET, CODE, "case-1", 1, {"pair.preference": "b"})
        loaded = store.load(PACKET, CODE)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded["case-1"]["answers"]["pair.preference"], "b")

    def test_packets_and_codes_are_separate(self):
        store = ResponseStore(self.db)
        store.save(PACKET, CODE, "case-1", 1, {"pair.preference": "a"})
        store.save(PACKET, "OTHER", "case-1", 1, {"pair.preference": "b"})
        store.save("packet-2", CODE, "case-1", 1, {"pair.preference": "tie"})
        self.assertEqual(
            store.load(PACKET, CODE)["case-1"]["answers"]
            ["pair.preference"], "a")
        self.assertEqual(
            store.load(PACKET, "OTHER")["case-1"]["answers"]
            ["pair.preference"], "b")
        self.assertEqual(
            store.load("packet-2", CODE)["case-1"]["answers"]
            ["pair.preference"], "tie")
        self.assertEqual(store.load("packet-3", CODE), {})

    def test_rejects_db_inside_git_checkout(self):
        repo_dir = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError):
            ResponseStore(repo_dir / "responses-test.sqlite3")
        with self.assertRaises(ValueError):
            ResponseStore(repo_dir / "nested" / "responses-test.sqlite3")
        self.assertFalse((repo_dir / "responses-test.sqlite3").exists())
        self.assertFalse((repo_dir / "nested").exists())

    def test_load_all_groups_by_reviewer(self):
        store = ResponseStore(self.db)
        store.save(PACKET, CODE, "case-1", 1, {"pair.preference": "a"})
        store.save(PACKET, "OTHER", "case-2", 2, {"pair.preference": "b"})
        store.save("packet-2", CODE, "case-1", 1, {"pair.preference": "tie"})
        everything = store.load_all(PACKET)
        self.assertEqual(sorted(everything), sorted([CODE, "OTHER"]))
        self.assertEqual(list(everything["OTHER"]), ["case-2"])
        self.assertEqual(store.load_all("packet-3"), {})

    def test_open_store_defaults_to_sqlite(self):
        self.assertIsInstance(open_store(None, self.db), ResponseStore)
        self.assertIsInstance(open_store("", self.db), ResponseStore)

    def test_payload_is_sorted_exportable_json(self):
        store = ResponseStore(self.db)
        store.save(PACKET, CODE, "case-9", 9, {"pair.preference": "a"})
        store.save(PACKET, CODE, "case-3", 3, {"pair.preference": "b"})
        rows = store.load(PACKET, CODE)
        ordered = sorted(rows.values(), key=lambda row: row["priority"])
        self.assertEqual([row["case_id"] for row in ordered],
                         ["case-3", "case-9"])
        json.dumps(ordered)  # payload stays JSON-serialisable


@unittest.skipUnless(PG_TEST_URL and psycopg is not None,
                     "set STUDY3_TEST_DATABASE_URL to a disposable Postgres")
class PostgresResponseStoreTests(unittest.TestCase):
    def setUp(self):
        self.store = PostgresResponseStore(PG_TEST_URL)
        self.addCleanup(self.store.close)
        self.packet = f"packet-{uuid.uuid4().hex}"

    def test_round_trip_update_and_separation(self):
        store = self.store
        store.save(self.packet, CODE, "case-1", 1, {"pair.preference": "a"})
        store.save(self.packet, CODE, "case-1", 1, {"pair.preference": "b"})
        store.save(self.packet, "OTHER", "case-1", 1,
                   {"pair.preference": "tie", "note": "ä ö ✓"})
        reopened = PostgresResponseStore(PG_TEST_URL)
        self.addCleanup(reopened.close)
        mine = reopened.load(self.packet, CODE)
        self.assertEqual(list(mine), ["case-1"])
        self.assertEqual(mine["case-1"]["answers"], {"pair.preference": "b"})
        self.assertEqual(mine["case-1"]["side_order"],
                         dict(zip(("a", "b"), side_order(CODE, 1))))
        everything = reopened.load_all(self.packet)
        self.assertEqual(sorted(everything), sorted([CODE, "OTHER"]))
        self.assertEqual(everything["OTHER"]["case-1"]["answers"]["note"],
                         "ä ö ✓")
        self.assertEqual(reopened.load(f"{self.packet}-x", CODE), {})

    def test_reconnects_after_dropped_connection(self):
        self.store.save(self.packet, CODE, "case-1", 1, {"x": 1})
        self.store._conn.close()  # simulate the pooler dropping us
        self.assertEqual(list(self.store.load(self.packet, CODE)),
                         ["case-1"])

    def test_open_store_selects_postgres(self):
        store = open_store(PG_TEST_URL, Path("unused.sqlite3"))
        self.addCleanup(store.close)
        self.assertIsInstance(store, PostgresResponseStore)


if __name__ == "__main__":
    unittest.main()
