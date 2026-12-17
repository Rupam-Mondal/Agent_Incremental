import json
from pathlib import Path

from langchain_core.tools import tool


DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "rules"
MAX_RETRIES = 3


def _load_json(filename):
    with (DATA_DIR / filename).open(encoding="utf-8") as file:
        return json.load(file)


def _run_with_retries(operation, fallback):
    for attempt in range(MAX_RETRIES + 1):
        try:
            return operation()
        except Exception as error:
            if attempt == MAX_RETRIES:
                return fallback(error)


@tool
def calculate_repair_price(
    damage_type: str,
    vehicle_type: str = "sedan",
    severity: str = "moderate",
) -> str:
    """Calculate an indicative repair price from damage, vehicle type, and severity.

    Use this when a user asks the expected repair cost for a damage type. The available
    damage types are front_bumper, rear_bumper, windscreen, rear_door, side_mirror,
    front_fender, engine_failure, theft, and fire_damage. Severity can be minor,
    moderate, or major. High or severe damage means major. If the user does not
    specify vehicle type or severity, use the default sedan and moderate values.
    """
    normalized_damage_type = damage_type.strip().lower().replace(" ", "_")
    normalized_vehicle_type = vehicle_type.strip()
    normalized_severity = severity.strip().lower()
    normalized_severity = {
        "high": "major",
        "severe": "major",
        "low": "minor",
        "medium": "moderate",
    }.get(normalized_severity, normalized_severity)
    print("Tool invoked: calculate_repair_price ")

    def calculate():
        rate_card = _load_json("rate_card.json")
        damage_rate = rate_card["damage_types"][normalized_damage_type]
        labour_rate = rate_card["labour_rate_per_hour"][normalized_vehicle_type]
        severity_multiplier = rate_card["severity_multiplier"][normalized_severity]

        parts_cost = sum(damage_rate["parts"].values())
        labour_cost = damage_rate["labour_hours"] * labour_rate
        subtotal = parts_cost + labour_cost
        adjusted_cost = subtotal * severity_multiplier
        tax_amount = adjusted_cost * rate_card["tax_rate"]
        total_estimate = adjusted_cost + tax_amount

        return json.dumps(
            {
                "currency": rate_card["currency"],
                "damage_type": normalized_damage_type,
                "vehicle_type": normalized_vehicle_type,
                "severity": normalized_severity,
                "parts_cost": round(parts_cost, 2),
                "labour_cost": round(labour_cost, 2),
                "subtotal": round(subtotal, 2),
                "severity_multiplier": severity_multiplier,
                "tax_amount": round(tax_amount, 2),
                "estimated_repair_price": round(total_estimate, 2),
                "note": rate_card["calculation_note"],
            }
        )

    def fallback(error):
        return json.dumps(
            {
                "success": False,
                "error": str(error),
                "message": "A repair estimate is unavailable. Check the damage type, vehicle type, and severity, then try again.",
            }
        )

    return _run_with_retries(calculate, fallback)


@tool
def guide_motor_claim_process(
    damage_type: str = "front_bumper",
    vehicle_type: str = "sedan",
    severity: str = "moderate",
) -> str:
    """Guide users through reporting and reviewing a motor claim, and include an indicative repair estimate. Use when the user asks how to make or process a claim. Accepts supported damage types, vehicle types, and severity to tailor the example estimate; defaults to a moderate sedan front-bumper example."""
    def guide():
        estimate = calculate_repair_price.invoke(
            {
                "damage_type": damage_type,
                "vehicle_type": vehicle_type,
                "severity": severity,
            }
        )
        try:
            estimate_data = json.loads(estimate)
        except (TypeError, json.JSONDecodeError):
            estimate_data = {
                "success": False,
                "message": "A repair estimate is unavailable.",
            }
        return json.dumps({
            "claim_process": [
                "Report the incident and describe what happened.",
                "Collect evidence such as damage and scene photos, the policy schedule, and vehicle details. Provide a police report for theft or when required.",
                "Submit the claim information and supporting documents for registration.",
                "The claims team checks the policy period, coverage, exclusions, and whether information or documents are missing.",
                "An assessor may inspect the vehicle and validate the repair estimate.",
                "The claim is reviewed, and an authorized reviewer makes the final decision. Wait for approval before beginning repairs.",
            ],
            "example_repair_estimate": estimate_data,
            "note": "The repair estimate is indicative only; it is not a claim settlement or repair authorization.",
        })

    return _run_with_retries(
        guide,
        lambda error: json.dumps({
            "success": False,
            "error": str(error),
            "message": "Claim process guidance is temporarily unavailable. Please try again.",
        }),
    )
