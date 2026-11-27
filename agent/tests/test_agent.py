import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent import main
from agent.backend import backend
from agent.tools import claim_tools


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def decide(decision, payout):
    return call(
        "record_decision",
        decision=decision,
        payout=payout,
        reason="The delay is covered.",
        policy_section="3. Trip Delay",
    )


def stub(*replies):
    return StubModel(messages=iter([*replies, AIMessage(content="Done.")]))


def outcome(client, claim_id="CLM-1001"):
    return client.get(f"/api/claims/{claim_id}/outcome").json()


def steps(client, claim_id="CLM-1001"):
    return client.get(f"/api/claims/{claim_id}/steps").json()


def test_approve_and_pay(client):
    llm = stub(
        call("read_claim"),
        call("read_policy"),
        call("read_claim_history"),
        call("read_policy_wording"),
        decide("approve", 420),
        call("pay_claim", amount=420),
    )
    assert main.run("CLM-1001", "thread-1", llm) == "Done."
    assert outcome(client)["status"] == "decided"
    assert outcome(client)["payment"]["amount"] == 420
    recorded = steps(client)
    assert [(step["kind"], step["title"]) for step in recorded] == [
        (kind, name)
        for name in (
            "read_claim",
            "read_policy",
            "read_claim_history",
            "read_policy_wording",
            "record_decision",
            "pay_claim",
        )
        for kind in ("tool_call", "tool_result")
    ] + [("reply", "reply")]
    assert "Maya Patel" in recorded[1]["detail"]


def test_payment_over_the_limit_is_blocked(client):
    llm = stub(decide("approve", 1500), call("pay_claim", amount=1500))
    main.run("CLM-1001", "thread-1", llm)
    assert outcome(client)["status"] == "awaiting_sign_off"
    assert outcome(client)["payment"] is None
    refusal = steps(client)[-2]
    assert refusal["title"] == "pay_claim"
    assert "sign-off" in refusal["detail"]


def test_decline(client):
    main.run("CLM-1001", "thread-1", stub(decide("decline", 0)))
    assert outcome(client)["status"] == "decided"
    assert outcome(client)["payment"] is None


def test_refused_input_goes_back_to_the_model(client):
    llm = stub(decide("approve", -5), decide("refer", 0))
    main.run("CLM-1001", "thread-1", llm)
    assert outcome(client)["decision"]["decision"] == "refer"


def test_one_claim_command(client, capsys):
    main.main(["CLM-1001"], stub(decide("approve", 1500)))
    assert capsys.readouterr().out == (
        "CLM-1001: approve $1,500.00 (awaiting sign off)\n"
    )


def test_run_with_no_decision(client, capsys):
    main.main(["CLM-1001"], stub())
    assert "no decision" in capsys.readouterr().out
    assert outcome(client)["status"] == "in_progress"


def test_queue_command(client, capsys, monkeypatch):
    main.run("CLM-1001", "thread-1", stub(decide("decline", 0)))
    worked = []
    monkeypatch.setattr(main, "run", lambda claim_id, *_: worked.append(claim_id))
    monkeypatch.setattr(main, "report", lambda claim_id: claim_id)
    monkeypatch.setattr("sys.argv", ["agent"])
    main.main()
    assert worked == [f"CLM-{number}" for number in range(1002, 1026)]


@pytest.mark.parametrize("claim_id", ["CLM-1001", "CLM-9999"])
def test_claim_that_cannot_be_run(client, claim_id):
    main.run("CLM-1001", "thread-1", stub(decide("decline", 0)))
    with pytest.raises(SystemExit, match=claim_id):
        main.run(claim_id, "thread-2", stub())


def test_tools_are_bound_to_one_claim():
    tools = claim_tools("CLM-1001")
    assert {tool.name for tool in tools} == {
        "read_claim",
        "read_policy",
        "read_claim_history",
        "read_policy_wording",
        "record_decision",
        "pay_claim",
    }
    for tool in tools:
        assert "claim_id" not in tool.args
        assert "sign" not in tool.name


def test_backend_url(monkeypatch):
    monkeypatch.delenv("BACKEND_URL", raising=False)
    assert backend().base_url == "http://127.0.0.1:8000"


def test_default_model_is_on_openrouter(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    monkeypatch.delenv("MODEL_BASE_URL", raising=False)
    llm = main.model()
    assert llm.model_name == "openai/gpt-6-luna"
    assert llm.openai_api_base == "https://openrouter.ai/api/v1"
    assert llm.reasoning_effort == "low"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
    assert main.model().reasoning_effort is None


def test_model_on_another_server(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("MODEL_NAME", "local-model")
    monkeypatch.setenv("MODEL_BASE_URL", "http://127.0.0.1:9000/v1")
    llm = main.model()
    assert llm.model_name == "local-model"
    assert llm.openai_api_base == "http://127.0.0.1:9000/v1"
