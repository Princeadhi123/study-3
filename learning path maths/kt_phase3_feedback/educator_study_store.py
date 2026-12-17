"""Response persistence for the educator study review app.

Two interchangeable backends share one interface (``load``, ``load_all``,
``save``):

* ``ResponseStore`` - a local SQLite file (default when running on a
  reviewer's own computer).
* ``PostgresResponseStore`` - a Postgres database such as Supabase, used
  when the app is hosted (for example on Streamlit Community Cloud), where
  the local disk is wiped on every restart.

``open_store`` picks the backend: a database URL selects Postgres,
otherwise SQLite is used.
"""

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

try:  # Only needed for the hosted (Postgres) backend.
    import psycopg
    from psycopg.types.json import Jsonb
except ImportError:  # pragma: no cover - depends on the environment
    psycopg = None
    Jsonb = None

HERE = Path(__file__).resolve().parent
DEFAULT_DB = Path.home() / ".study3-educator" / "responses.sqlite3"
DB_ENV = "STUDY3_EDUCATOR_DB"
DATABASE_URL_ENV = "STUDY3_EDUCATOR_DATABASE_URL"
PG_TABLE = "educator_responses"

# Draft order is counterbalanced by these exact names.
REVIEWERS = ("Antti", "Jo", "Prince")

STORE_ERRORS: tuple[type[BaseException], ...] = (OSError, sqlite3.Error)
if psycopg is not None:
    STORE_ERRORS += (psycopg.Error,)


def side_order(reviewer_code: str, priority: int) -> tuple[str, str]:
    modes = ('deterministic', 'hosted')
    parity = hashlib.sha256(reviewer_code.encode('ascii')).digest()[0] & 1
    return modes if (priority + parity) % 2 else modes[::-1]


def _payload(reviewer_code: str, case_id: str, priority: int,
             answers: dict) -> dict:
    order = side_order(reviewer_code, priority)
    return {
        "case_id": case_id,
        "priority": priority,
        "side_order": {"a": order[0], "b": order[1]},
        "answers": answers,
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }


def _git_root(start: Path) -> Path | None:
    for ancestor in (start, *start.parents):
        if (ancestor / ".git").exists():
            return ancestor
    return None


class ResponseStore:
    """SQLite backend: one row per (packet_id, reviewer_code, case_id)."""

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

    def load_all(self, packet_id: str) -> dict[str, dict[str, dict]]:
        """All reviewers' responses: {reviewer_code: {case_id: payload}}."""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT reviewer_code, payload FROM responses "
                "WHERE packet_id = ?", (packet_id,)).fetchall()
        finally:
            conn.close()
        result: dict[str, dict[str, dict]] = {}
        for reviewer_code, raw in rows:
            payload = json.loads(raw)
            result.setdefault(reviewer_code, {})[payload["case_id"]] = payload
        return result

    def save(self, packet_id: str, reviewer_code: str, case_id: str,
             priority: int, answers: dict) -> None:
        self.save_payload(packet_id, reviewer_code,
                          _payload(reviewer_code, case_id, priority, answers))

    def save_payload(self, packet_id: str, reviewer_code: str,
                     payload: dict) -> None:
        """Upsert a complete payload as-is (used when importing exports)."""
        case_id, priority = payload["case_id"], payload["priority"]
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


class PostgresResponseStore:
    """Postgres backend (e.g. Supabase), same interface as ResponseStore.

    Keeps one connection open and reconnects once if it has dropped, which
    is common behind Supabase's connection pooler. Prepared statements are
    disabled so the transaction-mode pooler (port 6543) also works.
    """

    def __init__(self, url: str, connect_timeout: int = 10):
        if psycopg is None:
            raise RuntimeError(
                "psycopg is not installed; install requirements.txt to use "
                "a Postgres database")
        if not url:
            raise ValueError("empty database URL")
        self._url = url
        self._timeout = connect_timeout
        self._lock = threading.Lock()
        self._conn = None
        self._run(lambda cur: (
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS {PG_TABLE} ("
                "packet_id TEXT NOT NULL, "
                "reviewer_code TEXT NOT NULL, "
                "case_id TEXT NOT NULL, "
                "priority INTEGER NOT NULL, "
                "payload JSONB NOT NULL, "
                "saved_at TIMESTAMPTZ NOT NULL DEFAULT now(), "
                "PRIMARY KEY (packet_id, reviewer_code, case_id))"),
            # Supabase exposes tables in the public schema through its
            # REST API. Row level security with no policies closes that
            # door; the app's database owner role is unaffected.
            cur.execute(
                f"ALTER TABLE {PG_TABLE} ENABLE ROW LEVEL SECURITY"),
        ))

    def _connection(self):
        if self._conn is None or self._conn.closed or self._conn.broken:
            self._conn = psycopg.connect(
                self._url, autocommit=True, prepare_threshold=None,
                connect_timeout=self._timeout)
        return self._conn

    def _run(self, fn):
        with self._lock:
            for attempt in (1, 2):
                try:
                    with self._connection().cursor() as cur:
                        return fn(cur)
                except psycopg.OperationalError:
                    if self._conn is not None:
                        self._conn.close()
                    self._conn = None
                    if attempt == 2:
                        raise

    def load(self, packet_id: str, reviewer_code: str) -> dict[str, dict]:
        def query(cur):
            cur.execute(
                f"SELECT payload FROM {PG_TABLE} "
                "WHERE packet_id = %s AND reviewer_code = %s",
                (packet_id, reviewer_code))
            return cur.fetchall()
        return {row[0]["case_id"]: row[0] for row in self._run(query)}

    def load_all(self, packet_id: str) -> dict[str, dict[str, dict]]:
        def query(cur):
            cur.execute(
                f"SELECT reviewer_code, payload FROM {PG_TABLE} "
                "WHERE packet_id = %s", (packet_id,))
            return cur.fetchall()
        result: dict[str, dict[str, dict]] = {}
        for reviewer_code, payload in self._run(query):
            result.setdefault(reviewer_code, {})[payload["case_id"]] = payload
        return result

    def save(self, packet_id: str, reviewer_code: str, case_id: str,
             priority: int, answers: dict) -> None:
        self.save_payload(packet_id, reviewer_code,
                          _payload(reviewer_code, case_id, priority, answers))

    def save_payload(self, packet_id: str, reviewer_code: str,
                     payload: dict) -> None:
        """Upsert a complete payload as-is (used when importing exports)."""
        self._run(lambda cur: cur.execute(
            f"INSERT INTO {PG_TABLE} "
            "(packet_id, reviewer_code, case_id, priority, payload, saved_at) "
            "VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (packet_id, reviewer_code, case_id) "
            "DO UPDATE SET priority = excluded.priority, "
            "payload = excluded.payload, saved_at = excluded.saved_at",
            (packet_id, reviewer_code, payload["case_id"],
             payload["priority"], Jsonb(payload),
             datetime.fromisoformat(payload["saved_at"]))))

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
            self._conn = None


def open_store(database_url: str | None, sqlite_path: Path):
    """Postgres when a database URL is given, otherwise local SQLite."""
    if database_url:
        return PostgresResponseStore(database_url)
    return ResponseStore(sqlite_path)
