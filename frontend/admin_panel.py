import streamlit as st

from api import ApiError, claim_path, list_claims, request
from claim_view import field, label, render_claim, status_label


def render_admin():
    active = st.session_state.get("reviewing_claim")
    if active and st.button("Back to claims"):
        st.session_state.pop("reviewing_claim", None)
        st.rerun()
    st.title(f"Claim {active}" if active else "Admin review")

    if not active and st.sidebar.button("Refresh claims", width="stretch"):
        st.session_state.pop("admin_claims", None)
        st.session_state.pop("admin_history", None)
    if "admin_claims" not in st.session_state:
        try:
            with st.spinner("Loading pending reviews…"):
                st.session_state.admin_claims = request("GET", "/admin/claims/pending")["data"]
        except ApiError as error:
            st.error(str(error))
            return

    claims = list(reversed(st.session_state.admin_claims))
    workflows = st.session_state.setdefault("admin_workflows", {})
    if active:
        claim = next((item for item in claims if item["claim_id"] == active), None)
        if claim:
            if active not in workflows:
                try:
                    with st.spinner("Loading officer assessment…"):
                        workflows[active] = request("GET", f"/admin/claim/{claim_path(active)}/review")
                except ApiError as error:
                    st.error(str(error))
                    return
            render_workflow(claim, workflows)
            return
        st.session_state.pop("reviewing_claim", None)
        st.rerun()

    st.subheader("Awaiting admin review")
    if not claims:
        st.info("There are no claims awaiting admin review.")
    else:
        search = st.text_input("Search pending claims", placeholder="Claim ID or policy number").strip().casefold()
        visible = [claim for claim in claims if any(
            search in str(claim.get(key, "")).casefold() for key in ("claim_id", "policy_number", "user_id")
        )]
        st.caption(f"{len(visible)} claims awaiting review")
        if not visible:
            st.info("No claims match this search.")
        for claim in visible:
            claim_id = claim["claim_id"]
            with st.container(border=True):
                identity, incident, action = st.columns([1.5, 1.5, 1], vertical_alignment="center")
                identity.markdown(f"**{claim_id}**")
                identity.caption(f"Policy {claim['policy_number']} · User {claim.get('user_id', '—')}")
                incident.text(label(claim["damage_type"]))
                incident.caption(f"{claim['incident_date']} · {label(claim['severity'])} severity")
                action.caption("Awaiting admin decision")
                if action.button("Review assessment", key=f"review_{claim_id}", type="primary", width="stretch"):
                    st.session_state.reviewing_claim = claim_id
                    st.rerun()

    st.divider()
    st.subheader("Past claims")
    if "admin_history" not in st.session_state:
        try:
            with st.spinner("Loading past claims…"):
                st.session_state.admin_history = list_claims()
        except ApiError as error:
            st.error(str(error))
            st.session_state.admin_history = []

    past_claims = [
        claim for claim in reversed(st.session_state.admin_history)
        if claim.get("claim_status") in {"approve", "reject", "rejected"}
    ]
    if not past_claims:
        st.info("There are no completed or rejected claims yet.")
    else:
        st.caption(f"{len(past_claims)} completed or rejected claims")
        for claim in past_claims:
            claim_id = claim.get("claim_id", "Unknown claim")
            status = status_label(claim.get("claim_status"))
            policy_number = claim.get("policy_number", "—")
            with st.expander(f"{claim_id} · {status} · Policy {policy_number}"):
                render_claim(claim)


def render_workflow(claim, workflows):
    claim_id = claim["claim_id"]
    report = workflows[claim_id]["data"]
    with st.expander("Claim details", expanded=True):
        render_claim(claim)
    with st.container(border=True):
        st.subheader("Agent assessment")
        coverage = report.get("coverage_result") or {}
        recommendation, confidence, outcome = st.columns(3)
        field(recommendation, "Recommendation", label(report.get("agent_recommendation")))
        score = report.get("agent_confidence")
        field(confidence, "Confidence", f"{score:.0%}" if score is not None else None)
        field(outcome, "Coverage", label(coverage.get("decision")))
        field(st, "Assessment rationale", report.get("agent_reason"))
        field(st, "Coverage rationale", coverage.get("reason"))
        coverage_agent = report.get("coverage_agent_result") or {}
        risk_agent = report.get("risk_agent_result") or {}
        field(st, "Coverage agent finding", coverage_agent.get("reason"))
        field(st, "Risk agent finding", risk_agent.get("reason"))
        flags = report.get("risk_flags") or []
        field(st, "Risk flags", "\n".join(f"• {flag}" for flag in flags) if flags else "No risk flags reported.")

    with st.container(border=True):
        st.subheader("Admin decision")
        with st.form(f"decision_{claim_id}"):
            reviewer = st.text_input("Reviewer ID", value="admin", max_chars=100).strip()
            note = st.text_area("Message for the customer", max_chars=500, placeholder="Explain the approval or rejection in a short message.").strip()
            approve, reject = st.columns(2)
            approved = approve.form_submit_button("Approve claim", type="primary")
            rejected = reject.form_submit_button("Reject claim")
        if approved or rejected:
            if not reviewer:
                st.error("Enter a reviewer ID.")
                return
            if not note:
                st.error("Add a short message explaining the decision.")
                return
            try:
                with st.spinner("Recording the admin decision…"):
                    result = request(
                        "POST", f"/admin/claim/{claim_path(claim_id)}",
                        decision="approve" if approved else "reject",
                        reviewer_id=reviewer,
                        reviewer_message=note,
                    )
            except ApiError as error:
                st.error(str(error))
                return
            st.success(f"Claim {status_label(result['data']['final_decision']).lower()}.")
            st.session_state.pop("admin_claims", None)
            st.session_state.pop("admin_history", None)
            st.session_state.pop("admin_workflows", None)
            st.session_state.pop("reviewing_claim", None)
            st.rerun()
