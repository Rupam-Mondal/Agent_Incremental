import streamlit as st

from api import ApiError, claim_path, list_claims, request
from claim_view import field, label, render_claim, status_label


def render_admin():
    active = st.session_state.get("reviewing_claim")
    if active and st.button("Back to claims"):
        st.session_state.pop("reviewing_claim")
        st.rerun()
    st.title(f"Claim {active}" if active else "Claim inbox")
    if not active and st.sidebar.button("Refresh claims", width="stretch"):
        st.session_state.pop("admin_claims", None)
    if "admin_claims" not in st.session_state:
        try:
            with st.spinner("Loading claims…"):
                st.session_state.admin_claims = list_claims()
        except ApiError as error:
            st.error(str(error))
            return

    claims = st.session_state.admin_claims
    if not claims:
        st.info("No claims have been registered yet.")
        return

    workflows = st.session_state.setdefault("claim_workflows", {})
    if active:
        claim = next((item for item in claims if item["claim_id"] == active), None)
        if claim and active in workflows:
            render_workflow(claim, workflows)
            return
        st.session_state.pop("reviewing_claim", None)
        st.rerun()

    with st.container(horizontal=True, vertical_alignment="bottom"):
        search = st.text_input("Search", placeholder="Claim ID or policy number").strip().casefold()
        statuses = sorted({claim_status(claim, workflows) for claim in claims})
        status = st.selectbox("Status", ["All statuses", *statuses])
    visible = [
        claim for claim in claims
        if (status == "All statuses" or claim_status(claim, workflows) == status)
        and any(search in str(claim[key]).casefold() for key in ("claim_id", "policy_number"))
    ]
    st.caption(f"{len(visible)} of {len(claims)} claims")
    if not visible:
        st.info("No claims match these filters.")
    for claim in visible:
        claim_id = claim["claim_id"]
        state = claim_status(claim, workflows)
        with st.container(border=True):
            identity, incident, review = st.columns([1.5, 1.5, 1], vertical_alignment="center")
            identity.markdown("**Claim ID**")
            identity.text(claim_id)
            identity.caption(f"Policy {claim['policy_number']}")
            identity.caption(f"User {claim.get('user_id', '—')}")
            incident.text(label(claim["damage_type"]))
            incident.caption(f"{claim['incident_date']} · {label(claim['severity'])} severity")
            review.caption(state)
            completed = state in {"Approved", "Rejected"}
            action = "View decision" if completed else "Start processing"
            if state == "Awaiting human review":
                action = "Continue review"
            if review.button(action, key=f"open_{claim_id}", type="secondary" if completed else "primary", width="stretch"):
                try:
                    with review, st.spinner("Opening assessment…" if completed else "Preparing assessment…"):
                        workflows[claim_id] = request("POST", f"/process/claim/{claim_path(claim_id)}")
                except ApiError as error:
                    review.error(str(error))
                    continue
                st.session_state.reviewing_claim = claim_id
                st.rerun()


def claim_status(claim, workflows):
    workflow = workflows.get(claim["claim_id"], {})
    if claim["claim_status"] in {"approve", "reject"}:
        return status_label(claim["claim_status"])
    if workflow.get("status") == "completed":
        return status_label(workflow["data"]["final_decision"])
    if workflow.get("status") == "pending_admin_approval":
        return "Awaiting human review"
    return status_label(claim["claim_status"])


def render_workflow(claim, workflows):
    claim_id = claim["claim_id"]
    path_id = claim_path(claim_id)
    workflow = workflows[claim_id]
    with st.expander("Claim details"):
        render_claim(claim)
    report = workflow["data"]
    with st.container(border=True, key="assessment"):
        st.subheader("Assessment report")
        render_report(report)

    if workflow["status"] == "pending_admin_approval":
        with st.container(border=True, key="review_decision"):
            st.subheader("Human review")
            st.write("The workflow is paused. Submit your decision to finish processing.")
            decision_error = workflow.get("decision_error")
            if decision_error:
                st.error(decision_error)
                st.info("Reload the report to check the workflow before submitting another decision.")
            with st.form(f"decision_{claim_id}"):
                reviewer = st.text_input("Reviewer ID", value="admin", max_chars=100).strip()
                note = st.text_area("Reviewer note", placeholder="Optional. Record the reason for your decision.").strip()
                allowed = report["allowed_decisions"]
                approve, reject = st.columns(2)
                approved = approve.form_submit_button(
                    "Approve claim", type="primary", disabled=bool(decision_error) or "approve" not in allowed,
                )
                rejected = reject.form_submit_button(
                    "Reject claim", disabled=bool(decision_error) or "reject" not in allowed,
                )
            if approved or rejected:
                if not reviewer:
                    st.error("Enter a reviewer ID.")
                    return
                submit_decision(claim, workflows, report, "approve" if approved else "reject", reviewer, note)
            if st.button("Reload report", key=f"reload_{claim_id}"):
                try:
                    with st.spinner("Checking workflow status…"):
                        workflows[claim_id] = request("POST", f"/process/claim/{path_id}")
                except ApiError as error:
                    st.error(str(error))
                    return
                st.rerun()
    elif workflow["status"] == "completed":
        with st.container(border=True):
            st.subheader("Final decision")
            st.success(f"Claim {status_label(report['final_decision']).lower()}. Processing complete.")
            left, right = st.columns(2)
            field(left, "Reviewer ID", report.get("reviewer_id"))
            if report.get("reviewed_at"):
                field(right, "Reviewed at", report["reviewed_at"].replace("T", " ").split(".")[0])
            if report.get("reviewer_note"):
                field(st, "Reviewer note", report["reviewer_note"])


def render_report(report):
    coverage = report.get("coverage_result") or {}
    recommendation, confidence, outcome = st.columns(3)
    field(recommendation, "Recommendation", label(report.get("agent_recommendation")))
    score = report.get("agent_confidence")
    field(confidence, "Confidence", f"{score:.0%}" if score is not None else None)
    field(outcome, "Coverage", label(coverage.get("decision")))
    field(st, "Assessment rationale", report.get("agent_reason"))
    field(st, "Coverage rationale", coverage.get("reason"))
    field(st, "Matched rule", coverage.get("matched_rule"))
    flags = report.get("risk_flags") or []
    field(st, "Risk flags", "\n".join(f"• {flag}" for flag in flags) if flags else "No risk flags reported.")


def submit_decision(claim, workflows, report, decision, reviewer, note):
    claim_id = claim["claim_id"]
    try:
        with st.spinner("Recording the decision and finishing processing…"):
            result = request(
                "POST", f"/admin/claim/{claim_path(claim_id)}",
                decision=decision, reviewer_id=reviewer, reviewer_note=note,
            )
    except ApiError as error:
        if error.status is None or error.status == 409 or error.status >= 500:
            workflows[claim_id]["decision_error"] = str(error)
            st.rerun()
        st.error(str(error))
        return

    workflows[claim_id] = {**result, "data": {**report, **result["data"]}}
    claim["claim_status"] = result["data"]["final_decision"]
    st.rerun()
