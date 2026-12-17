"""Import a reviewer's "Download responses JSON" export into the response DB.

Use this when a reviewer started in the offline zip version and continues
in the hosted app: their export is merged into Supabase so the hosted app
resumes where they left off.

Dry run (default) - shows what would happen, writes nothing:
    python import_reviewer_responses.py antti_responses.json

Write it:
    python import_reviewer_responses.py antti_responses.json --apply

The database URL is read from STUDY3_EDUCATOR_DATABASE_URL or from
.streamlit/secrets.toml (database_url) next to this script.

Every case is validated against the current packet and rubric. When the
database already holds an answer for the same reviewer and case, the more
recently saved one wins (use --overwrite to always take the file's).
"""

import argparse
import json
import os
import sys
import tomllib
from datetime import datetime
from pathlib import Path

from educator_study_rubric import (
    GRAPH_CASE_ID,
    PROTOCOL,
    validate_answers,
    validate_graph_answers,
)
from educator_study_store import (
    DATABASE_URL_ENV,
    REVIEWERS,
    open_store,
    side_order,
)

HERE = Path(__file__).resolve().parent
DEFAULT_PACKET = HERE / "artifacts" / "stage2_educator_packet_v7.json"
SECRETS = HERE / ".streamlit" / "secrets.toml"


def _database_url() -> str:
    url = os.environ.get(DATABASE_URL_ENV)
    if not url and SECRETS.exists():
        url = tomllib.loads(SECRETS.read_text(encoding="utf-8")).get(
            "database_url")
    if not url:
        sys.exit(f"No database URL: set {DATABASE_URL_ENV} or database_url "
                 f"in {SECRETS}")
    return url


def check_export(export: dict, packet: dict) -> tuple[str, list[dict]]:
    """Validate an export against the packet; return (reviewer, payloads)."""
    if export.get("packet_id") != packet["packet_id"]:
        raise ValueError(
            f"export is for packet {str(export.get('packet_id'))[:12]}, "
            f"the app uses {packet['packet_id'][:12]}")
    if export.get("protocol") != PROTOCOL:
        raise ValueError(f"export protocol {export.get('protocol')!r} "
                         f"is not {PROTOCOL!r}")
    reviewer = export.get("reviewer_code")
    if reviewer not in REVIEWERS:
        raise ValueError(f"unknown reviewer {reviewer!r}")
    cases = {case["id"]: case for case in packet["cases"]}
    payloads = export.get("responses")
    if not isinstance(payloads, list):
        raise ValueError("export has no responses list")
    for payload in payloads:
        case_id = payload.get("case_id")
        answers = payload.get("answers")
        if not isinstance(answers, dict):
            raise ValueError(f"{case_id}: answers missing")
        datetime.fromisoformat(payload["saved_at"])
        if case_id == GRAPH_CASE_ID:
            validate_graph_answers(answers, packet["graph_review"])
            continue
        case = cases.get(case_id)
        if case is None:
            raise ValueError(f"case {case_id} is not in the packet")
        if payload.get("priority") != case["priority"]:
            raise ValueError(f"{case_id}: priority {payload.get('priority')} "
                             f"!= packet {case['priority']}")
        order = side_order(reviewer, case["priority"])
        if payload.get("side_order") != {"a": order[0], "b": order[1]}:
            raise ValueError(f"case {case['priority']:02d}: draft order "
                             "does not match this reviewer")
        validate_answers(answers, case)
    return reviewer, payloads


def plan_import(payloads: list[dict], existing: dict[str, dict],
                overwrite: bool) -> list[tuple[str, dict]]:
    """Decide per case: ('new' | 'replace' | 'keep-db', payload)."""
    plan = []
    for payload in payloads:
        current = existing.get(payload["case_id"])
        if current is None:
            plan.append(("new", payload))
        elif overwrite or (datetime.fromisoformat(payload["saved_at"])
                           > datetime.fromisoformat(current["saved_at"])):
            plan.append(("replace", payload))
        else:
            plan.append(("keep-db", payload))
    return plan


def _label(payload: dict) -> str:
    if payload["case_id"] == GRAPH_CASE_ID:
        return "Graph"
    return f"case {payload['priority']:02d}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("export", type=Path)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    parser.add_argument("--apply", action="store_true",
                        help="write to the database (default: dry run)")
    parser.add_argument("--overwrite", action="store_true",
                        help="replace online answers even if newer")
    args = parser.parse_args()

    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    export = json.loads(args.export.read_text(encoding="utf-8"))
    try:
        reviewer, payloads = check_export(export, packet)
    except (ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Export rejected, nothing written: {exc}")

    store = open_store(_database_url(), Path("unused.sqlite3"))
    existing = store.load(packet["packet_id"], reviewer)
    plan = plan_import(payloads, existing, args.overwrite)
    print(f"Reviewer {reviewer}: {len(payloads)} saved cases in file, "
          f"{len(existing)} already online")
    for action, payload in sorted(plan, key=lambda x: x[1]["priority"]):
        print(f"  {_label(payload):8} {action:8} "
              f"(file saved {payload['saved_at'][:19]}, "
              f"{len(payload['answers'])} answers)")
    if not args.apply:
        print("Dry run: nothing written. Re-run with --apply to import.")
        return
    written = 0
    for action, payload in plan:
        if action != "keep-db":
            store.save_payload(packet["packet_id"], reviewer, payload)
            written += 1
    print(f"Imported {written} case(s) for {reviewer}.")


if __name__ == "__main__":
    main()
