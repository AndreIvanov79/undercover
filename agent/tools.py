"""The agent's tools. Each run's tools reach one claim only."""

from typing import Literal

from langchain_core.tools import BaseTool, tool

from agent.backend import backend


def read(path: str) -> str:
    with backend() as client:
        response = client.get(path)
    response.raise_for_status()
    return response.text


def write(path: str, body: dict) -> str:
    """Post to the backend. A refusal goes back to the model so it can correct it."""
    with backend() as client:
        response = client.post(path, json=body)
    if response.status_code not in (409, 422):
        response.raise_for_status()
    return response.text


def claim_tools(claim_id: str) -> list[BaseTool]:
    claim = f"/api/claims/{claim_id}"

    @tool
    def read_claim() -> str:
        """Read the claim: the customer's story, the items claimed and the documents."""
        return read(claim)

    @tool
    def read_policy() -> str:
        """Read the policy: plan, add-ons, purchase date, trip and travelers."""
        return read(f"{claim}/policy")

    @tool
    def read_claim_history() -> str:
        """Read the customer's earlier claims."""
        return read(f"{claim}/history")

    @tool
    def read_policy_wording() -> str:
        """Read the policy wording, the contract that decisions follow."""
        return read("/api/policy-wording")

    @tool
    def record_decision(
        decision: Literal["approve", "decline", "refer"],
        payout: float,
        reason: str,
        policy_section: str,
    ) -> str:
        """Record the decision on the claim.

        Args:
            decision: approve, decline or refer.
            payout: US dollars to pay for an approval, otherwise 0.
            reason: Two or three sentences that explain the decision.
            policy_section: The section of the policy wording that settles it.
        """
        return write(
            f"{claim}/decision",
            {
                "decision": decision,
                "payout": payout,
                "reason": reason,
                "policy_section": policy_section,
            },
        )

    @tool
    def pay_claim(amount: float) -> str:
        """Pay the approved claim.

        Args:
            amount: The approved payout in US dollars.
        """
        return write(f"{claim}/payment", {"amount": amount})

    return [
        read_claim,
        read_policy,
        read_claim_history,
        read_policy_wording,
        record_decision,
        pay_claim,
    ]
