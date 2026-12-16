"""Tests for the educator study response store and draft side ordering."""
import json
import tempfile
import unittest
from pathlib import Path

from educator_study_store import ResponseStore, side_order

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

    def test_payload_is_sorted_exportable_json(self):
        store = ResponseStore(self.db)
        store.save(PACKET, CODE, "case-9", 9, {"pair.preference": "a"})
        store.save(PACKET, CODE, "case-3", 3, {"pair.preference": "b"})
        rows = store.load(PACKET, CODE)
        ordered = sorted(rows.values(), key=lambda row: row["priority"])
        self.assertEqual([row["case_id"] for row in ordered],
                         ["case-3", "case-9"])
        json.dumps(ordered)  # payload stays JSON-serialisable


if __name__ == "__main__":
    unittest.main()
