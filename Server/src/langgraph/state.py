from typing import Any, TypedDict


class ClaimState(TypedDict, total=False):
    claim_id: str
    claim_details: dict[str, Any]
    validation_result: dict[str, Any]
    error: str
    policy_details: dict[str, Any]
    policy_rules: list[dict[str, Any]]
    coverage_agent_result: dict[str, Any]
    risk_agent_result: dict[str, Any]
    coverage_result: dict[str, Any]
    risk_flags: list[str]
    risk_result: dict[str, Any]
    agent_recommendation: str
    agent_reason: str
    agent_confidence: float
    human_decision: str
    reviewer_id: str
    reviewer_note: str
    final_decision: str
