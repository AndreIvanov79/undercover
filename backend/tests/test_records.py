import pytest

from backend.db import DATA, initialize, transaction


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_queue(client):
    claims = client.get("/api/claims").json()
    assert len(claims) == 25
    assert [claim["claim_id"] for claim in claims][:2] == ["CLM-1001", "CLM-1002"]
    assert {claim["status"] for claim in claims} == {"waiting"}
    assert claims[0]["customer_name"] == "Maya Patel"
    assert claims[0]["decision"] is None


def test_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["story"]
    assert claim["items"]
    assert claim["documents"]
    assert claim["status"] == "waiting"


def test_claim_records(client):
    policy = client.get("/api/claims/CLM-1001/policy").json()
    assert policy["policy_id"] == "POL-2001"
    history = client.get("/api/claims/CLM-1001/history").json()
    assert history[0]["claim_id"] == "CLM-0412"
    assert "email" not in history[0]
    customer = client.get("/api/claims/CLM-1001/customer").json()
    assert customer["name"] == "Maya Patel"


@pytest.mark.parametrize("path", ["", "/policy", "/history", "/customer"])
def test_unknown_claim(client, path):
    assert client.get(f"/api/claims/CLM-9999{path}").status_code == 404


def test_reference_records(client):
    assert len(client.get("/api/handlers").json()) == 3
    wording = client.get("/api/policy-wording").json()["wording"]
    assert wording == (DATA / "policy_wording.md").read_text(encoding="utf-8")
    instructions = client.get("/api/instructions").json()["instructions"]
    assert instructions.startswith("You are the UnderCover Agent")


def test_reset(client):
    with transaction(write=True) as connection:
        connection.execute("UPDATE claims SET status = 'decided'")
    initialize()
    assert client.get("/api/claims/CLM-1001").json()["status"] == "decided"
    initialize(reset=True)
    assert client.get("/api/claims/CLM-1001").json()["status"] == "waiting"
