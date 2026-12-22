import streamlit as st

from api import ApiError, claim_path, request
from claim_view import label, render_claim, status_label


def render_officer():
    st.markdown("<div class='officer-kicker'>CLAIMS WORKSPACE</div>", unsafe_allow_html=True)
    st.title("Claim officer")
    st.caption("Review new requests, view estimate details, and move claims into assessment.")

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

    claims = list(reversed(st.session_state.officer_claims))
    workflows = st.session_state.setdefault("officer_workflows", {})
    active_count = sum(item.get("claim_status") in {"request", "pending"} for item in claims)
    assessment_count = sum(item.get("claim_status") in {"registered", "under_review"} for item in claims)
    total_estimate = sum(item.get("estimated_damage_amount", 0) or 0 for item in claims)

    overview = st.columns(3)
    overview[0].metric("New requests", active_count)
    overview[1].metric("In assessment", assessment_count)
    overview[2].metric("Estimated total", f"₹{total_estimate:,.0f}")

    if not claims:
        st.info("No claim requests yet. New requests will appear here.")
        return

    st.subheader("Claim requests")
    search = st.text_input("Search claims", placeholder="Claim ID, policy number, or user").strip().casefold()
    visible = [
        claim for claim in claims
        if any(search in str(claim.get(key, "")).casefold() for key in ("claim_id", "policy_number", "user_id"))
    ]
    st.caption(f"Showing {len(visible)} of {len(claims)} claims")
    if not visible:
        st.info("No claims match this search.")
        return

    for claim in visible:
        claim_id = claim["claim_id"]
        status = claim["claim_status"]
        amount = claim.get("estimated_damage_amount")
        with st.container(border=True):
            st.markdown("<span class='officer-card-marker'></span>", unsafe_allow_html=True)
            identity, estimate, status_col = st.columns([1.5, 1, .9], vertical_alignment="center")
            identity.markdown(f"**{claim_id}**")
            identity.caption(f"Policy {claim.get('policy_number', '—')} · User {claim.get('user_id', '—')}")
            identity.write(f"{label(claim.get('damage_type'))} · {label(claim.get('vehicle_type'))}")
            identity.caption(f"{claim.get('incident_date', '—')} · {label(claim.get('severity'))} severity")
            estimate.caption("INDICATIVE ESTIMATE")
            estimate.markdown(f"### ₹{amount:,.2f}" if amount is not None else "### —")
            status_col.caption("STATUS")
            status_col.markdown(f"**{status_label(status)}**")

            actions = st.columns([1, 1, 2.1])
            if status in {"request", "pending"}:
                if actions[0].button("Register", key=f"register_{claim_id}", type="primary", width="stretch"):
                    update_claim(claim_id, "/officer/claim/{}/register", "Registering claim…")
                if actions[1].button("Reject request", key=f"reject_{claim_id}", width="stretch"):
                    reject_claim(claim_id, claim.get("officer_message", ""))
            elif status == "registered":
                if actions[0].button("Run assessment", key=f"start_{claim_id}", type="primary", width="stretch"):
                    load_assessment(claim_id, claim, workflows)
            elif status == "under_review":
                if actions[0].button("View assessment", key=f"view_{claim_id}", type="primary", width="stretch"):
                    load_assessment(claim_id, claim, workflows)
            elif status in {"reject", "rejected"}:
                actions[0].caption("Request rejected")
            elif status == "approve":
                actions[0].caption("Approved by admin")

            with st.expander("Claim details"):
                detail_left, detail_right = st.columns(2)
                detail_left.markdown("**Incident description**")
                detail_left.write(claim.get("reported_description") or "No description provided.")
                detail_left.markdown("**Assigned team**")
                detail_left.write(label(claim.get("assigned_team")))
                detail_right.markdown("**Estimate inputs**")
                detail_right.write(f"{label(claim.get('vehicle_type'))} · {label(claim.get('damage_type'))} · {label(claim.get('severity'))}")
                detail_right.markdown("**Claim ID**")
                detail_right.code(claim_id, language=None)

            message_key = f"officer_message_input_{claim_id}"
            with st.expander("Message from officer"):
                message = st.text_area(
                    "Officer message",
                    value=claim.get("officer_message") or "",
                    max_chars=500,
                    height=90,
                    key=message_key,
                    placeholder="Share a brief update or explain what the customer should know.",
                ).strip()
                if st.button("Save message", key=f"save_officer_message_{claim_id}"):
                    save_officer_message(claim_id, message)
            if st.session_state.get("officer_message_saved") == claim_id:
                st.success("Message saved and visible to the customer.")
                del st.session_state.officer_message_saved

        workflow = workflows.get(claim_id)
        if workflow and workflow.get("status") == "pending_admin_approval":
            render_assessment(claim, workflow["data"])


def load_assessment(claim_id, claim, workflows):
    try:
        with st.spinner("Running the claim assessment…" if claim["claim_status"] == "registered" else "Loading the assessment…"):
            workflows[claim_id] = request("POST", f"/process/claim/{claim_path(claim_id)}")
        if workflows[claim_id].get("status") == "pending_admin_approval":
            claim["claim_status"] = "under_review"
        st.rerun()
    except ApiError as error:
        st.error(str(error))


def render_assessment(claim, report):
    claim_id = claim["claim_id"]
    with st.expander(f"Assessment details · {claim_id}", expanded=True):
        st.markdown("#### Claim summary")
        details = report.get("claim_details") or claim
        render_claim(details)

        st.markdown("#### Assessment")
        coverage = report.get("coverage_result") or {}
        coverage_agent = report.get("coverage_agent_result") or {}
        risk_agent = report.get("risk_agent_result") or {}
        recommendation, confidence, coverage_col = st.columns(3)
        recommendation.metric("Agent recommendation", label(report.get("agent_recommendation")))
        score = report.get("agent_confidence")
        confidence.metric("Confidence", f"{score:.0%}" if score is not None else "—")
        coverage_col.metric("Coverage", label(coverage.get("decision") or coverage_agent.get("decision")))

        if report.get("agent_reason"):
            st.markdown("**Assessment rationale**")
            st.write(report["agent_reason"])
        if coverage_agent.get("reason"):
            st.markdown("**Coverage finding**")
            st.write(coverage_agent["reason"])
        if risk_agent.get("reason"):
            st.markdown("**Risk finding**")
            st.write(risk_agent["reason"])
        flags = report.get("risk_flags") or []
        st.markdown("**Risk flags**")
        if flags:
            for flag in flags:
                st.warning(flag)
        else:
            st.success("No risk flags reported.")
        st.info("Assessment is ready for admin review. Final approval or rejection is handled by an administrator.")


def update_claim(claim_id, route_template, spinner):
    try:
        with st.spinner(spinner):
            result = request("POST", route_template.format(claim_path(claim_id)))["data"]
        for item in st.session_state.get("officer_claims", []):
            if item["claim_id"] == claim_id:
                item["claim_status"] = result["claim_status"]
                break
        st.rerun()
    except ApiError as error:
        st.error(str(error))


def reject_claim(claim_id, message):
    message = (message or "").strip()
    if not message:
        st.error("Save a short customer message before rejecting this claim.")
        return
    try:
        with st.spinner("Rejecting claim request…"):
            request(
                "POST", f"/officer/claim/{claim_path(claim_id)}/reject",
                officer_message=message,
            )
        for item in st.session_state.get("officer_claims", []):
            if item["claim_id"] == claim_id:
                item["claim_status"] = "rejected"
                break
        st.rerun()
    except ApiError as error:
        st.error(str(error))


def save_officer_message(claim_id, message):
    if not message:
        st.error("Enter a message before saving.")
        return
    try:
        with st.spinner("Saving customer message…"):
            request(
                "POST", f"/officer/claim/{claim_path(claim_id)}/message",
                officer_message=message,
            )
        for item in st.session_state.get("officer_claims", []):
            if item["claim_id"] == claim_id:
                item["officer_message"] = message
                break
        st.session_state.officer_message_saved = claim_id
        st.rerun()
    except ApiError as error:
        st.error(str(error))
