"""The UnderCover Agent."""

import json
import os
import sys
import uuid

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent.backend import backend
from agent.tools import claim_tools

load_dotenv(override=True)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"


def model() -> ChatOpenAI:
    """Return the model set by MODEL_NAME and MODEL_BASE_URL.

    The default is GPT-6 Luna on OpenRouter. The OpenRouter key is not sent to
    any other server.
    """
    name = os.getenv("MODEL_NAME")
    url = os.getenv("MODEL_BASE_URL")
    key = "not-needed" if url else os.environ["OPENROUTER_API_KEY"]
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=url or OPENROUTER_BASE_URL,
        api_key=SecretStr(key),
        reasoning_effort=None if name else "low",
    )


def steps_in(message: AnyMessage) -> list[dict[str, str]]:
    """Describe what a new message shows the agent doing."""
    if isinstance(message, ToolMessage):
        return [
            {"kind": "tool_result", "title": str(message.name), "detail": message.text}
        ]
    if not isinstance(message, AIMessage):
        return []
    reply = [{"kind": "reply", "title": "reply", "detail": message.text}]
    calls = [
        {
            "kind": "tool_call",
            "title": call["name"],
            "detail": json.dumps(call["args"]),
        }
        for call in message.tool_calls
    ]
    return (reply if message.text else []) + calls


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    claim = f"/api/claims/{claim_id}"
    with backend() as client:
        instructions = client.get("/api/instructions").raise_for_status().json()
        started = client.post(f"{claim}/runs", json={"thread_id": thread_id})
        if started.status_code in (404, 409):
            raise SystemExit(started.json()["detail"])
        started.raise_for_status()

    agent = create_agent(
        llm or model(),
        tools=claim_tools(claim_id),
        system_prompt=instructions["instructions"],
    )
    reply = ""
    for update in agent.stream(
        {"messages": [{"role": "user", "content": f"Work claim {claim_id}."}]},
        config={"configurable": {"thread_id": thread_id}},
        stream_mode="updates",
    ):
        for change in update.values():
            for message in (change or {}).get("messages", []):
                with backend() as client:
                    for step in steps_in(message):
                        client.post(
                            f"{claim}/steps", json={"thread_id": thread_id, **step}
                        ).raise_for_status()
                if isinstance(message, AIMessage):
                    reply = message.text
    return reply


def report(claim_id: str) -> str:
    """Say where a claim stands after a run."""
    with backend() as client:
        response = client.get(f"/api/claims/{claim_id}/outcome")
    outcome = response.raise_for_status().json()
    decision = outcome["decision"]
    if not decision:
        return f"{claim_id}: no decision. The claim stays in progress."
    status = outcome["status"].replace("_", " ")
    return f"{claim_id}: {decision['decision']} ${decision['payout']:,.2f} ({status})"


def waiting_claims() -> list[str]:
    with backend() as client:
        claims = client.get("/api/claims").raise_for_status().json()
    return [claim["claim_id"] for claim in claims if claim["status"] == "waiting"]


def main(arguments: list[str] | None = None, llm: BaseChatModel | None = None) -> None:
    """Work the claims named, or every waiting claim in queue order."""
    claim_ids = sys.argv[1:] if arguments is None else arguments
    for claim_id in claim_ids or waiting_claims():
        run(claim_id, str(uuid.uuid4()), llm)
        print(report(claim_id), flush=True)
