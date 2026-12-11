import streamlit as st

from api import ApiError, claim_path, request
from claim_view import label, render_claim, status_label


def render_officer():
    st.title("Claim officer")
    if st.sidebar.button("Refresh claims", width="stretch"):
        st.session_state.pop("officer_claims", None)
        st.rerun()
    if "officer_claims" not in st.session_state:
        try:
            with st.spinner("Loading claim requests…"):
                st.session_state.officer_claims = request("GET", "/officer/claims")["data"]
        except ApiError as error:
            st.error(str(error))
            return

    claims = st.session_state.officer_claims
    if not claims:
        st.info("There are no claim requests yet.")
        return

    workflows = st.session_state.setdefault("officer_workflows", {})
    search = st.text_input("Search", placeholder="Claim ID or policy number").strip().casefold()
    visible = [
        claim for claim in claims
        if any(search in str(claim.get(key, "")).casefold() for key in ("claim_id", "policy_number", "user_id"))
    ]
    st.caption(f"{len(visible)} claims")
    for claim in visible:
        claim_id = claim["claim_id"]
        status = claim["claim_status"]
        with st.container(border=True):
            left, middle, right = st.columns([1.4, 1.4, 1], vertical_alignment="center")
            left.markdown(f"**{claim_id}**")
            left.caption(f"Policy {claim['policy_number']} · User {claim.get('user_id', '—')}")
            middle.write(label(claim["damage_type"]))
            middle.caption(f"{claim['incident_date']} · {label(claim['severity'])} severity")
            right.caption(status_label(status))
            if status in {"request", "pending"}:
                if right.button("Register claim", key=f"register_{claim_id}", type="primary", width="stretch"):
                    update_claim(claim_id, "/officer/claim/{}/register", "Registering claim…")
            elif status == "registered":
                if right.button("Start review", key=f"start_{claim_id}", type="primary", width="stretch"):
                    try:
                        with st.spinner("Running the claim assessment…"):
                            workflows[claim_id] = request("POST", f"/process/claim/{claim_path(claim_id)}")
                        claim["claim_status"] = "under_review"
                        st.rerun()
                    except ApiError as error:
                        right.error(str(error))
            elif status == "under_review":
                if right.button("View assessment", key=f"view_{claim_id}", width="stretch"):
                    try:
                        with st.spinner("Loading the assessment…"):
                            workflows[claim_id] = request("POST", f"/process/claim/{claim_path(claim_id)}")
                        st.rerun()
                    except ApiError as error:
                        right.error(str(error))
            if status in {"approve", "reject"}:
                right.caption("Admin decision recorded")

        workflow = workflows.get(claim_id)
        if workflow and workflow.get("status") == "pending_admin_approval":
            with st.expander(f"Assessment · {claim_id}"):
                report = workflow["data"]
                st.write(f"**Agent recommendation:** {label(report.get('agent_recommendation'))}")
                confidence = report.get("agent_confidence")
                st.write(f"**Confidence:** {confidence:.0%}" if confidence is not None else "**Confidence:** —")
                coverage = report.get("coverage_result") or {}
                st.write(f"**Coverage:** {label(coverage.get('decision'))}")
                if report.get("agent_reason"):
                    st.write(report["agent_reason"])
                st.info("Assessment is ready for admin review. The officer cannot approve or reject claims.")


def update_claim(claim_id, route_template, spinner):
    try:
        with st.spinner(spinner):
            claim = request("POST", route_template.format(claim_path(claim_id)))["data"]
        for item in st.session_state.get("officer_claims", []):
            if item["claim_id"] == claim_id:
                item["claim_status"] = claim["claim_status"]
                break
        st.rerun()
    except ApiError as error:
        st.error(str(error))
