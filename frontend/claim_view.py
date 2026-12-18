import streamlit as st


def label(value):
    return str(value).replace("_", " ").title() if value is not None else "—"


def status_label(value):
    return {"approve": "Approved", "reject": "Rejected"}.get(value, label(value))


def field(container, title, value):
    container.caption(title)
    container.text("—" if value is None or value == "" else str(value))


def render_claim(claim):
    left, middle, right = st.columns(3)
    field(left, "Claim ID", claim.get("claim_id"))
    field(middle, "Policy number", claim.get("policy_number"))
    field(right, "Status", status_label(claim.get("claim_status")))
    field(left, "Incident date", claim.get("incident_date"))
    field(middle, "Vehicle", label(claim.get("vehicle_type")))
    field(right, "Damage", label(claim.get("damage_type")))
    amount = claim.get("estimated_damage_amount")
    field(left, "Estimated damage", f"{amount:,.2f}" if amount is not None else None)
    field(middle, "Severity", label(claim.get("severity")))
    field(right, "Assigned team", label(claim.get("assigned_team")))
    field(st, "Incident description", claim.get("reported_description"))

    officer_message = claim.get("officer_message")
    reviewer_message = claim.get("reviewer_message")
    if officer_message or reviewer_message:
        st.subheader("Claim updates")
        officer, reviewer = st.columns(2)
        if officer_message:
            officer.markdown("**Message from your claim officer**")
            officer.info(officer_message)
        if reviewer_message:
            reviewer.markdown("**Reviewer decision message**")
            reviewer.info(reviewer_message)
