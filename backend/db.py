"""The claims database and its seed from the records in data/."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
TABLES = (
    "claims",
    "policies",
    "customers",
    "handlers",
    "settings",
    "decisions",
    "sign_offs",
    "payments",
    "steps",
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY, position INTEGER, record TEXT,
    status TEXT, thread_id TEXT
);
CREATE TABLE IF NOT EXISTS policies (policy_id TEXT PRIMARY KEY, record TEXT);
CREATE TABLE IF NOT EXISTS customers (customer_id TEXT PRIMARY KEY, record TEXT);
CREATE TABLE IF NOT EXISTS handlers (handler_id TEXT PRIMARY KEY, record TEXT);
CREATE TABLE IF NOT EXISTS settings (approval_limit REAL);
CREATE TABLE IF NOT EXISTS decisions (
    claim_id TEXT PRIMARY KEY, decision TEXT, payout REAL,
    reason TEXT, policy_section TEXT, decided_at TEXT
);
CREATE TABLE IF NOT EXISTS sign_offs (
    claim_id TEXT PRIMARY KEY, handler_id TEXT, signed_at TEXT
);
CREATE TABLE IF NOT EXISTS payments (
    claim_id TEXT PRIMARY KEY, amount REAL, paid_at TEXT
);
CREATE TABLE IF NOT EXISTS steps (
    step_id INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT,
    kind TEXT, title TEXT, detail TEXT, created_at TEXT
);
"""


def database_path() -> Path:
    return Path(os.getenv("UNDERCOVER_DB") or ROOT / "backend" / "undercover.db")


@contextmanager
def transaction(write: bool = False) -> Iterator[sqlite3.Connection]:
    """Open a transaction that commits on success and rolls back otherwise."""
    connection = sqlite3.connect(database_path(), isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield connection
        connection.execute("COMMIT")
    finally:
        connection.close()


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def seed(connection: sqlite3.Connection) -> None:
    for position, claim in enumerate(load("claims.json")):
        claim.pop("status")
        connection.execute(
            "INSERT INTO claims VALUES (?, ?, ?, 'waiting', NULL)",
            (claim["claim_id"], position, json.dumps(claim)),
        )
    for table, key, records in (
        ("policies", "policy_id", load("policies.json")),
        ("customers", "customer_id", load("customers.json")),
        ("handlers", "handler_id", load("handlers.json")),
    ):
        connection.executemany(
            f"INSERT INTO {table} VALUES (?, ?)",  # noqa: S608
            [(record[key], json.dumps(record)) for record in records],
        )
    connection.execute(
        "INSERT INTO settings VALUES (?)",
        (load("company.json")["payout_approval_limit"],),
    )


def initialize(reset: bool = False) -> None:
    """Create the tables and seed them if they are empty, or start them afresh."""
    database_path().parent.mkdir(parents=True, exist_ok=True)
    with transaction(write=True) as connection:
        if reset:
            for table in TABLES:
                connection.execute(f"DROP TABLE IF EXISTS {table}")
        for statement in SCHEMA.split(";"):
            connection.execute(statement)
        if not connection.execute("SELECT 1 FROM claims").fetchone():
            seed(connection)
