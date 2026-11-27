"""The requests that change a claim."""

from typing import Literal

from pydantic import BaseModel, Field


class Run(BaseModel):
    thread_id: str = Field(min_length=1)


class Step(BaseModel):
    thread_id: str
    kind: Literal["tool_call", "tool_result", "reply"]
    title: str
    detail: str


class Decision(BaseModel):
    decision: Literal["approve", "decline", "refer"]
    payout: float = Field(ge=0, allow_inf_nan=False)
    reason: str = Field(min_length=1)
    policy_section: str = Field(min_length=1)


class Payment(BaseModel):
    amount: float = Field(gt=0, allow_inf_nan=False)


class SignOff(BaseModel):
    handler_id: str
