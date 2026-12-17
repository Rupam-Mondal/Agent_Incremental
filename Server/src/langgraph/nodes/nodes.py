import json
import os
from datetime import date
from pathlib import Path

from src.claim.claim import get_claim_details
from src.config.db_config import SessionLocal
from src.langgraph.state import ClaimState
from langgraph.types import interrupt


RULES_DIR = Path(__file__).resolve().parents[3] / "data" / "rules"


def load_json_file(filename):
    with (RULES_DIR / filename).open(encoding="utf-8") as file:
        return json.load(file)


def load_claim(state: ClaimState):
    db = SessionLocal()
    try:
        claim = get_claim_details(db, state["claim_id"])
        if not claim:
            return {"error": "Claim not found"}

        return {
            "claim_details": {
                "claim_id": claim.claim_id,
                "policy_number": claim.policy_number,
                "incident_date": claim.incident_date.isoformat(),
                "claim_status": claim.claim_status,
                "vehicle_type": claim.vehicle_type,
                "damage_type": claim.damage_type,
                "severity": claim.severity,
                "reported_description": claim.reported_description,
                "estimated_damage_amount": claim.estimated_damage_amount,
                "assigned_team": claim.assigned_team
            }
        }
    finally:
        db.close()


def validate_claim(state: ClaimState):
    claim = state.get("claim_details")
    if not claim:
        return {"error": "Claim details not found"}

    required_fields = [
        "claim_id",
        "policy_number",
        "incident_date",
        "claim_status",
        "vehicle_type",
        "damage_type",
        "severity",
        "reported_description",
        "estimated_damage_amount",
        "assigned_team"
    ]
    missing_fields = [field for field in required_fields if not claim.get(field)]
    invalid_fields = []

    if claim.get("estimated_damage_amount", 0) <= 0:
        invalid_fields.append("estimated_damage_amount")

    return {
        "validation_result": {
            "is_valid": not missing_fields and not invalid_fields,
            "missing_fields": missing_fields,
            "invalid_fields": invalid_fields
        }
    }

def fetch_policy_and_rules(state: ClaimState):
    claim = state.get("claim_details", {})
    policies = load_json_file("policies.json")
    coverage_rules = load_json_file("coverage_rules.json")["rules"]

    policy = next(
        (item for item in policies if item["policy_number"] == claim.get("policy_number")),
        None,
    )

    if not policy:
        return {
            "policy_rules": coverage_rules,
            "policy_details": {},
        }

    return {
        "policy_details": policy,
        "policy_rules": coverage_rules,
    }


def coverage_agent(state: ClaimState):
    claim = state.get("claim_details", {})
    policy = state.get("policy_details", {})

    if not state.get("validation_result", {}).get("is_valid"):
        return {
            "coverage_agent_result": {
                "decision": "not_covered",
                "reason": "Claim details are incomplete or invalid.",
                "matched_rule": "VALIDATION-001",
            }
        }

    if not policy:
        return {
            "coverage_agent_result": {
                "decision": "needs_review",
                "reason": "Policy details could not be found.",
                "matched_rule": "POLICY-001",
            }
        }

    incident_date = date.fromisoformat(claim["incident_date"])
    effective_date = date.fromisoformat(policy["effective_date"])
    expiry_date = date.fromisoformat(policy["expiry_date"])
    cancelled_date = policy.get("cancelled_effective_date")
    damage_type = claim.get("damage_type", "").lower()

    if incident_date < effective_date or incident_date > expiry_date:
        result = ("not_covered", "Incident is outside the recorded policy period.", "PERIOD-001")
    elif cancelled_date and date.fromisoformat(cancelled_date) <= incident_date:
        result = ("not_covered", "Policy was cancelled before the incident.", "CANCEL-001")
    elif policy["policy_type"] == "third_party_only":
        result = ("not_covered", "Third-party-only policy does not cover own vehicle damage.", "TP-OWN-001")
    elif damage_type == "engine_failure":
        result = ("not_covered", "Standalone mechanical breakdown is not covered.", "WEAR-001")
    elif damage_type == "theft":
        result = ("needs_review", "Theft needs police report and evidence review.", "THEFT-001")
    elif damage_type == "fire_damage":
        result = ("needs_review", "Fire damage needs authority evidence and investigation.", "FIRE-001")
    else:
        result = ("needs_review", "Potential own-damage cover; inspection is still required.", "OD-ACC-001")

    return {
        "coverage_agent_result": {
            "decision": result[0],
            "reason": result[1],
            "matched_rule": result[2],
        }
    }


def risk_agent(state: ClaimState):
    claim = state.get("claim_details", {})
    policy = state.get("policy_details", {})
    flags = []

    if not policy:
        flags.append("Policy details are unavailable and need manual verification")

    if claim.get("severity", "").lower() == "major":
        flags.append("Major severity claim needs assessor review")

    if claim.get("damage_type", "").lower() in ["theft", "fire_damage"]:
        flags.append("Theft or fire claim needs additional evidence")

    insured_value = policy.get("insured_declared_value", 0)
    amount = claim.get("estimated_damage_amount", 0)
    if insured_value and amount > insured_value * 0.70:
        flags.append("Estimated damage amount is high compared with insured value")

    risk_level = "high" if len(flags) >= 2 else "medium" if flags else "low"
    return {
        "risk_agent_result": {
            "risk_flags": flags,
            "risk_level": risk_level,
            "reason": "; ".join(flags) if flags else "No major risk flags found.",
        },
        "risk_flags": flags,
        "risk_result": {
            "risk_level": risk_level,
            "reason": "; ".join(flags) if flags else "No major risk flags found.",
        },
    }


def supervisor(state: ClaimState):
    coverage = state.get("coverage_agent_result", {})
    risk = state.get("risk_agent_result", {})

    if coverage.get("decision") == "not_covered":
        recommendation = "reject"
        confidence = 0.95
    elif risk.get("risk_level") == "high":
        recommendation = "reject"
        confidence = 0.75
    else:
        recommendation = "approve"
        confidence = 0.80 if risk.get("risk_level") == "low" else 0.65

    reason = f"Coverage: {coverage.get('reason', 'No coverage result')}. Risk: {risk.get('reason', 'No risk result')}"

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        )
        prompt = (
            "Write one short, clear explanation for a claims admin. "
            "Do not change the recommendation.\n"
            f"Recommendation: {recommendation}\n"
            f"Claim analysis: {reason}"
        )
        llm_reason = llm.invoke(prompt).text.strip()
        if llm_reason:
            reason = llm_reason
    except Exception:
        return {
            "error": "Our model is facing heavy traffic. Please try again after some time."
        }

    return {
        "error": "",
        "coverage_result": coverage,
        "risk_flags": risk.get("risk_flags", []),
        "risk_result": risk,
        "agent_recommendation": recommendation,
        "agent_reason": reason,
        "agent_confidence": confidence,
    }


def human_review_interrupt(state: ClaimState):
    review_data = {
        "claim_id": state.get("claim_id"),
        "claim_details": state.get("claim_details"),
        "coverage_result": state.get("coverage_result"),
        "risk_flags": state.get("risk_flags", []),
        "agent_recommendation": state.get("agent_recommendation"),
        "agent_reason": state.get("agent_reason"),
        "agent_confidence": state.get("agent_confidence"),
        "allowed_decisions": ["approve", "reject"],
    }
    admin_decision = interrupt(review_data)

    decision = admin_decision.get("decision", "").lower()
    if decision not in ["approve", "reject"]:
        return {"error": "Admin decision must be approve or reject"}

    return {
        "human_decision": decision,
        "reviewer_id": admin_decision.get("reviewer_id", "admin"),
        "reviewer_note": admin_decision.get("reviewer_note", ""),
        "final_decision": decision,
    }
