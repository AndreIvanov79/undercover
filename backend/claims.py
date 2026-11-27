"""Moving a claim through its states. The rules that protect payments live here."""

import json
import sqlite3
from datetime import UTC, datetime

from fastapi import HTTPException

from backend.models import Decision, Step
from backend.records import Record, claim_row


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def refuse(message: str) -> HTTPException:
    return HTTPException(409, message)


def approval_limit(connection: sqlite3.Connection) -> float:
    return connection.execute("SELECT approval_limit FROM settings").fetchone()[0]


def find(connection: sqlite3.Connection, table: str, claim_id: str) -> Record | None:
    row = connection.execute(
        f"SELECT * FROM {table} WHERE claim_id = ?",  # noqa: S608
        (claim_id,),
    ).fetchone()
    return dict(row) if row else None


def set_status(connection: sqlite3.Connection, claim_id: str, status: str) -> None:
    connection.execute(
        "UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id)
    )


def outcome(connection: sqlite3.Connection, claim_id: str) -> Record:
    status = claim_row(connection, claim_id)["status"]
    sign_off = find(connection, "sign_offs", claim_id)
    if sign_off:
        handler = connection.execute(
            "SELECT record FROM handlers WHERE handler_id = ?",
            (sign_off["handler_id"],),
        ).fetchone()
        sign_off["handler_name"] = json.loads(handler["record"])["name"]
    return {
        "status": status,
        "decision": find(connection, "decisions", claim_id),
        "sign_off": sign_off,
        "payment": find(connection, "payments", claim_id),
    }


def start_run(connection: sqlite3.Connection, claim_id: str, thread_id: str) -> None:
    status = claim_row(connection, claim_id)["status"]
    if status not in ("waiting", "in_progress"):
        raise refuse(f"{claim_id} cannot be run again: it is {status}.")
    # A claim in progress has no payment, so an earlier run can be replaced.
    connection.execute("DELETE FROM decisions WHERE claim_id = ?", (claim_id,))
    connection.execute("DELETE FROM steps WHERE claim_id = ?", (claim_id,))
    connection.execute(
        "UPDATE claims SET status = 'in_progress', thread_id = ? WHERE claim_id = ?",
        (thread_id, claim_id),
    )


def add_step(connection: sqlite3.Connection, claim_id: str, step: Step) -> None:
    if claim_row(connection, claim_id)["thread_id"] != step.thread_id:
        raise refuse(f"{step.thread_id} is not the current run of {claim_id}.")
    connection.execute(
        """INSERT INTO steps (claim_id, kind, title, detail, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (claim_id, step.kind, step.title, step.detail, now()),
    )


def steps(connection: sqlite3.Connection, claim_id: str) -> list[Record]:
    claim_row(connection, claim_id)
    rows = connection.execute(
        "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", (claim_id,)
    )
    return [dict(row) for row in rows]


def record_decision(
    connection: sqlite3.Connection, claim_id: str, decision: Decision
) -> None:
    status = claim_row(connection, claim_id)["status"]
    if status != "in_progress":
        raise refuse(f"{claim_id} cannot be decided: it is {status}.")
    if find(connection, "decisions", claim_id):
        raise refuse(f"{claim_id} already has a decision.")
    payout = round(decision.payout, 2)
    approved = decision.decision == "approve"
    if approved and payout == 0:
        raise refuse("An approval needs a payout above zero.")
    if not approved and payout != 0:
        raise refuse(f"A {decision.decision} decision needs a payout of zero.")
    connection.execute(
        "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?)",
        (
            claim_id,
            decision.decision,
            payout,
            decision.reason,
            decision.policy_section,
            now(),
        ),
    )
    if not approved:
        set_status(connection, claim_id, "decided")
    elif payout > approval_limit(connection):
        set_status(connection, claim_id, "awaiting_sign_off")


def pay(connection: sqlite3.Connection, claim_id: str, amount: float) -> None:
    claim_row(connection, claim_id)
    decision = find(connection, "decisions", claim_id)
    if not decision or decision["decision"] != "approve":
        raise refuse(f"{claim_id} is not approved, so it cannot be paid.")
    if find(connection, "payments", claim_id):
        raise refuse(f"{claim_id} has already been paid.")
    if round(amount, 2) != decision["payout"]:
        raise refuse(f"The payment must equal the payout of {decision['payout']:.2f}.")
    limit = approval_limit(connection)
    if decision["payout"] > limit and not find(connection, "sign_offs", claim_id):
        raise refuse(
            f"A payout over {limit:.2f} waits for a handler's sign-off. "
            "It has not been paid."
        )
    connection.execute(
        "INSERT INTO payments VALUES (?, ?, ?)", (claim_id, decision["payout"], now())
    )
    set_status(connection, claim_id, "decided")


def sign_off(connection: sqlite3.Connection, claim_id: str, handler_id: str) -> None:
    status = claim_row(connection, claim_id)["status"]
    if status != "awaiting_sign_off":
        raise refuse(f"{claim_id} is not waiting for sign-off: it is {status}.")
    row = connection.execute(
        "SELECT record FROM handlers WHERE handler_id = ?", (handler_id,)
    ).fetchone()
    if not row:
        raise HTTPException(404, f"There is no handler {handler_id}.")
    handler = json.loads(row["record"])
    if not handler["can_approve_over_limit"]:
        raise refuse(f"{handler['name']} cannot sign off payouts over the limit.")
    connection.execute(
        "INSERT INTO sign_offs VALUES (?, ?, ?)", (claim_id, handler_id, now())
    )
    payout = connection.execute(
        "SELECT payout FROM decisions WHERE claim_id = ?", (claim_id,)
    ).fetchone()["payout"]
    pay(connection, claim_id, payout)
