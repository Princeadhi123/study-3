"""SQLite persistence for the private educator study review app."""

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_DB = Path.home() / ".study3-educator" / "responses.sqlite3"
DB_ENV = "STUDY3_EDUCATOR_DB"


def side_order(reviewer_code: str, priority: int) -> tuple[str, str]:
    modes = ('deterministic', 'hosted')
    parity = hashlib.sha256(reviewer_code.encode('ascii')).digest()[0] & 1
    return modes if (priority + parity) % 2 else modes[::-1]


def _git_root(start: Path) -> Path | None:
    for ancestor in (start, *start.parents):
        if (ancestor / ".git").exists():
            return ancestor
    return None


class ResponseStore:
    """One SQLite row per (packet_id, reviewer_code, case_id)."""

    def __init__(self, path: Path):
        path = Path(path).expanduser().resolve()
        repo_root = _git_root(HERE)
        if repo_root is not None and path.is_relative_to(repo_root):
            raise ValueError(
                f"Response database must live outside the git checkout "
                f"{repo_root}: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        conn = self._connect()
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS responses ("
                "packet_id TEXT NOT NULL, "
                "reviewer_code TEXT NOT NULL, "
                "case_id TEXT NOT NULL, "
                "priority INTEGER NOT NULL, "
                "payload TEXT NOT NULL, "
                "PRIMARY KEY (packet_id, reviewer_code, case_id))")
            conn.commit()
        finally:
            conn.close()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def load(self, packet_id: str, reviewer_code: str) -> dict[str, dict]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT payload FROM responses "
                "WHERE packet_id = ? AND reviewer_code = ?",
                (packet_id, reviewer_code)).fetchall()
        finally:
            conn.close()
        payloads = (json.loads(row[0]) for row in rows)
        return {payload["case_id"]: payload for payload in payloads}

    def save(self, packet_id: str, reviewer_code: str, case_id: str,
             priority: int, answers: dict) -> None:
        order = side_order(reviewer_code, priority)
        payload = {
            "case_id": case_id,
            "priority": priority,
            "side_order": {"a": order[0], "b": order[1]},
            "answers": answers,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO responses "
                "(packet_id, reviewer_code, case_id, priority, payload) "
                "VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT (packet_id, reviewer_code, case_id) "
                "DO UPDATE SET priority = excluded.priority, "
                "payload = excluded.payload",
                (packet_id, reviewer_code, case_id, priority,
                 json.dumps(payload, ensure_ascii=False)))
            conn.commit()
        finally:
            conn.close()
