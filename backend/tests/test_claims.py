import pytest

from backend.db import transaction


def post(client, claim_id, path, **body):
    return client.post(f"/api/claims/{claim_id}/{path}", json=body)


def start(client, claim_id="CLM-1001", thread_id="thread-1"):
    return post(client, claim_id, "runs", thread_id=thread_id)


def decide(client, decision="approve", payout=420.0, claim_id="CLM-1001"):
    return post(
        client,
        claim_id,
        "decision",
        decision=decision,
        payout=payout,
        reason="The delay is covered.",
        policy_section="3. Trip Delay",
    )


def pay(client, amount=420.0, claim_id="CLM-1001"):
    return post(client, claim_id, "payment", amount=amount)


def sign_off(client, handler_id="HND-01", claim_id="CLM-1001"):
    return post(client, claim_id, "sign-off", handler_id=handler_id)


def outcome(client, claim_id="CLM-1001"):
    return client.get(f"/api/claims/{claim_id}/outcome").json()


def test_approve_and_pay(client):
    assert start(client).json()["status"] == "in_progress"
    assert decide(client).json()["status"] == "in_progress"
    paid = pay(client).json()
    assert paid["status"] == "decided"
    assert paid["payment"]["amount"] == 420.0
    assert client.get("/api/claims").json()[0]["payout"] == 420.0


def test_payment_at_the_limit_needs_no_sign_off(client):
    start(client)
    decide(client, payout=1000.00)
    assert pay(client, 1000.00).status_code == 200


def test_payment_over_the_limit_is_blocked_until_sign_off(client):
    start(client)
    assert decide(client, payout=1000.01).json()["status"] == "awaiting_sign_off"
    blocked = pay(client, 1000.01)
    assert blocked.status_code == 409
    assert "sign-off" in blocked.json()["detail"]
    assert outcome(client)["payment"] is None
    signed = sign_off(client).json()
    assert signed["status"] == "decided"
    assert signed["sign_off"]["handler_name"] == "Dana Whitfield"
    assert signed["payment"]["amount"] == 1000.01
    assert pay(client, 1000.01).status_code == 409
    assert sign_off(client).status_code == 409


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_decline_and_refer(client, decision):
    start(client)
    assert decide(client, decision, 0).json()["status"] == "decided"
    assert pay(client).status_code == 409
    assert start(client).status_code == 409


def test_rerun_replaces_the_unpaid_run(client):
    start(client)
    step = {"kind": "reply", "title": "Reply", "detail": "Done."}
    assert post(client, "CLM-1001", "steps", thread_id="thread-1", **step).is_success
    decide(client)
    again = start(client, thread_id="thread-2").json()
    assert again["decision"] is None
    assert client.get("/api/claims/CLM-1001/steps").json() == []
    stale = post(client, "CLM-1001", "steps", thread_id="thread-1", **step)
    assert stale.status_code == 409


def test_refused_payments(client):
    assert pay(client).status_code == 409
    start(client)
    assert pay(client).status_code == 409
    decide(client)
    assert pay(client, 419.99).status_code == 409
    assert outcome(client)["payment"] is None
    assert pay(client).status_code == 200
    assert pay(client).status_code == 409
    assert start(client).status_code == 409


def test_refused_decisions(client):
    assert decide(client).status_code == 409
    start(client)
    assert decide(client, "approve", 0).status_code == 409
    assert decide(client, "approve", 0.001).status_code == 409
    assert decide(client, "decline", 10).status_code == 409
    assert decide(client, "refer", 10).status_code == 409
    assert decide(client, "approve", -1).status_code == 422
    assert decide(client).status_code == 200
    assert decide(client).status_code == 409


def test_refused_sign_offs(client):
    assert sign_off(client).status_code == 409
    start(client)
    decide(client, payout=2000)
    assert start(client).status_code == 409
    assert sign_off(client, "HND-99").status_code == 404
    assert outcome(client)["status"] == "awaiting_sign_off"


def test_handler_without_authority(client):
    with transaction(write=True) as connection:
        connection.execute(
            """UPDATE handlers SET record =
               json_set(record, '$.can_approve_over_limit', json('false'))"""
        )
    start(client)
    decide(client, payout=2000)
    assert sign_off(client).status_code == 409
    assert outcome(client)["payment"] is None


def test_unknown_claim(client):
    assert start(client, "CLM-9999").status_code == 404
    assert pay(client, claim_id="CLM-9999").status_code == 404


def test_api_description(client):
    spec = client.get("/openapi.json").json()
    for path in spec["paths"].values():
        for operation in path.values():
            assert operation["operationId"]
            assert operation["description"].count("\n") == 0
            assert all(p["required"] for p in operation.get("parameters", []))
    for name, schema in spec["components"]["schemas"].items():
        if "ValidationError" not in name:
            assert set(schema["required"]) == set(schema["properties"]), name
