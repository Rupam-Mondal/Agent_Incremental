from src.claim.claim import get_claim_details
from src.config.db_config import SessionLocal
from src.langgraph.state import ClaimState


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

def fetch_policy_and_rules():
    pass


def evalute_coverage():
    pass

def assess_risk_and_fraud():
    pass

def generate_recommendation():
    pass

def human_review_interrupt():
    pass
