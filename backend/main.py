"""The UnderCover backend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend import claims, records
from backend.db import DATA, ROOT, initialize, transaction
from backend.models import Decision, Payment, Run, SignOff, Step
from backend.records import Record


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    initialize()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims() -> list[Record]:
    """List the claims queue in order, with each claim's status."""
    with transaction() as connection:
        return records.queue(connection)


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> Record:
    """Get a claim with its story, items and documents."""
    with transaction() as connection:
        return records.claim(connection, claim_id)


@app.get("/api/claims/{claim_id}/policy", operation_id="get_claim_policy")
def get_claim_policy(claim_id: str) -> Record:
    """Get the policy a claim is made on."""
    with transaction() as connection:
        return records.policy(connection, claim_id)


@app.get("/api/claims/{claim_id}/history", operation_id="get_claim_history")
def get_claim_history(claim_id: str) -> list[Record]:
    """Get the customer's earlier claims."""
    with transaction() as connection:
        return records.customer(connection, claim_id)["previous_claims"]


@app.get("/api/claims/{claim_id}/customer", operation_id="get_claim_customer")
def get_claim_customer(claim_id: str) -> Record:
    """Get the customer who made a claim."""
    with transaction() as connection:
        return records.customer(connection, claim_id)


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers() -> list[Record]:
    """List the claims handlers."""
    with transaction() as connection:
        return records.handlers(connection)


@app.get("/api/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> dict[str, str]:
    """Get the policy wording."""
    return {"wording": (DATA / "policy_wording.md").read_text(encoding="utf-8")}


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> dict[str, str]:
    """Get the UnderCover Agent's instructions."""
    path = ROOT / "backend" / "instructions.md"
    return {"instructions": path.read_text(encoding="utf-8")}


@app.get("/api/claims/{claim_id}/outcome", operation_id="get_claim_outcome")
def get_claim_outcome(claim_id: str) -> Record:
    """Get a claim's status, decision, sign-off and payment."""
    with transaction() as connection:
        return claims.outcome(connection, claim_id)


@app.get("/api/claims/{claim_id}/steps", operation_id="list_claim_steps")
def list_claim_steps(claim_id: str) -> list[Record]:
    """List the agent's steps on a claim, oldest first."""
    with transaction() as connection:
        return claims.steps(connection, claim_id)


@app.post("/api/claims/{claim_id}/runs", operation_id="start_run")
def start_run(claim_id: str, run: Run) -> Record:
    """Start an agent run on a claim, replacing any unpaid one."""
    with transaction(write=True) as connection:
        claims.start_run(connection, claim_id, run.thread_id)
        return claims.outcome(connection, claim_id)


@app.post("/api/claims/{claim_id}/steps", operation_id="add_claim_step")
def add_claim_step(claim_id: str, step: Step) -> Record:
    """Record a step the agent took on a claim."""
    with transaction(write=True) as connection:
        claims.add_step(connection, claim_id, step)
        return claims.outcome(connection, claim_id)


@app.post("/api/claims/{claim_id}/decision", operation_id="record_decision")
def record_decision(claim_id: str, decision: Decision) -> Record:
    """Record the decision on a claim in progress."""
    with transaction(write=True) as connection:
        claims.record_decision(connection, claim_id, decision)
        return claims.outcome(connection, claim_id)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: Payment) -> Record:
    """Pay an approved claim the exact amount of its payout."""
    with transaction(write=True) as connection:
        claims.pay(connection, claim_id, payment.amount)
        return claims.outcome(connection, claim_id)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, sign_off: SignOff) -> Record:
    """Sign off a payout over the limit, which pays it."""
    with transaction(write=True) as connection:
        claims.sign_off(connection, claim_id, sign_off.handler_id)
        return claims.outcome(connection, claim_id)
