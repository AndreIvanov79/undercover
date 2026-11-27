"""Reading UnderCover's records."""

import json
import sqlite3
from typing import Any

from fastapi import HTTPException

Record = dict[str, Any]


def claim_row(connection: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    row = connection.execute(
        "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if not row:
        raise HTTPException(404, f"There is no claim {claim_id}.")
    return row


def claim(connection: sqlite3.Connection, claim_id: str) -> Record:
    row = claim_row(connection, claim_id)
    return {**json.loads(row["record"]), "status": row["status"]}


def policy(connection: sqlite3.Connection, claim_id: str) -> Record:
    row = connection.execute(
        "SELECT record FROM policies WHERE policy_id = ?",
        (claim(connection, claim_id)["policy_id"],),
    ).fetchone()
    return json.loads(row["record"])


def customer(connection: sqlite3.Connection, claim_id: str) -> Record:
    row = connection.execute(
        "SELECT record FROM customers WHERE customer_id = ?",
        (claim(connection, claim_id)["customer_id"],),
    ).fetchone()
    return json.loads(row["record"])


def handlers(connection: sqlite3.Connection) -> list[Record]:
    rows = connection.execute("SELECT record FROM handlers ORDER BY handler_id")
    return [json.loads(row["record"]) for row in rows]


def queue(connection: sqlite3.Connection) -> list[Record]:
    rows = connection.execute(
        """SELECT c.record, c.status, d.decision, d.payout,
                  json_extract(u.record, '$.name') AS customer_name
           FROM claims c
           JOIN customers u
             ON u.customer_id = json_extract(c.record, '$.customer_id')
           LEFT JOIN decisions d ON d.claim_id = c.claim_id
           ORDER BY c.position"""
    )
    fields = ("claim_id", "claim_type", "summary", "submitted_on", "amount_claimed")
    summaries = []
    for row in rows:
        record = json.loads(row["record"])
        summaries.append(
            {field: record[field] for field in fields}
            | {
                key: row[key]
                for key in ("customer_name", "status", "decision", "payout")
            }
        )
    return summaries
