from datetime import date

import streamlit as st

from api import ApiError, claim_path, request
from claim_view import render_claim


browser_identity = st.components.v2.component(
    "motor_claims_identity",
    js="""
    export default function ({ data, setStateValue }) {
      const key = "motor_claims.user_id";
      try {
        if (data.command?.action === "save") {
          localStorage.setItem(key, data.command.userId);
        } else if (data.command?.action === "clear") {
          localStorage.removeItem(key);
        }
        setStateValue("identity", { userId: localStorage.getItem(key), error: false });
      } catch {
        setStateValue("identity", { userId: null, error: true });
      }
    }
    """,
)


def render_user():
    section = st.sidebar.radio("Policyholder tools", ["Policy chat", "Register a claim", "Check a claim"])
    st.title(section)

    identity = browser_identity(
        key="browser_identity",
        data={"command": st.session_state.pop("identity_command", None)},
        on_identity_change=lambda: None,
    ).identity
    user_id = st.session_state.get("current_user_id")
    if "current_user_id" not in st.session_state and identity:
        user_id = identity["userId"]
        st.session_state.current_user_id = user_id

    if section == "Policy chat":
        if identity and identity["error"]:
            st.warning("Browser storage is unavailable. Your user ID will last for this session.")
        if identity is None and "current_user_id" not in st.session_state:
            st.caption("Checking for a saved user ID…")
        elif user_id:
            render_chat(user_id)
        else:
            register_user()
    elif section == "Register a claim":
        register_claim()
    else:
        lookup_claim()


def register_user():
    with st.container(border=True):
        st.subheader("Create a user ID")
        st.write("Choose an ID to start chatting. If you already have an ID, enter it here.")
        with st.form("register_user"):
            user_id = st.text_input("User ID", max_chars=100).strip()
            submitted = st.form_submit_button("Continue with this ID", type="primary")
        if submitted:
            if not user_id:
                st.error("Enter a user ID.")
                return
            try:
                with st.spinner("Setting up your user ID…"):
                    request("POST", "/auth/user", user_id=user_id)
            except ApiError as error:
                st.error(str(error))
                return
            st.session_state.current_user_id = user_id
            st.session_state.identity_command = {"action": "save", "userId": user_id}
            st.rerun()


def render_chat(user_id: str):
    chats = st.session_state.setdefault("chats", {})
    messages = chats.setdefault(user_id, [])
    with st.sidebar:
        st.divider()
        st.caption("Chatting as")
        st.text(user_id)
        if st.button("Change user ID", width="stretch"):
            st.session_state.current_user_id = None
            st.session_state.identity_command = {"action": "clear"}
            st.rerun()

        search_mode = st.selectbox(
            "Search mode",
            ["similarity", "keyword", "hybrid"],
            format_func=str.title,
            help="Similarity finds related wording. Keyword matches terms. Hybrid combines both.",
            key="chat_filter",
        ) or "similarity"

    with st.container(border=True):
        conversation = st.container(key="chat_transcript", height=440, border=False, autoscroll=True)
        prompt = st.chat_input("Ask a question about your policy", max_chars=4000)

    with conversation:
        question = prompt.strip() if prompt else ""
        if not messages and not question:
            st.subheader("How can we help?")
            st.write("Ask about coverage, claim documents, or an estimated repair cost.")
        for role, message in messages:
            with st.chat_message(role):
                st.markdown(message)

        if question:
            with st.chat_message("user"):
                st.markdown(question)
            try:
                with st.spinner("Looking up your answer…"):
                    result = request("POST", "/chat", user_id=user_id, question=question, filter=search_mode)
            except ApiError as error:
                if str(error) == "User not found":
                    st.error("This user ID is missing from the backend. Select Change user ID to register it again.")
                else:
                    st.error(str(error))
                return
            answer = result["data"]
            messages.extend([("user", question), ("assistant", answer)])
            with st.chat_message("assistant"):
                st.markdown(answer)


def register_claim():
    user_id = st.session_state.get("current_user_id")
    if not user_id:
        st.info("Create a user ID before registering a claim.")
        register_user()
        return

    with st.container(border=True):
        st.caption("Incident and policy details")
        with st.form("register_claim", clear_on_submit=False):
            left, right = st.columns(2)
            policy_number = right.text_input("Policy number", max_chars=100).strip()
            incident_date = left.date_input("Incident date", value=None, min_value=date(1900, 1, 1), max_value=date.today())
            vehicle_type = right.selectbox("Vehicle type", ["sedan", "hatchback", "SUV"], format_func=str.title)
            damage_type = left.selectbox("Damage type", [
                "front_bumper", "rear_bumper", "windscreen", "rear_door",
                "side_mirror", "front_fender", "engine_failure", "theft", "fire_damage",
            ], format_func=lambda value: value.replace("_", " ").title())
            severity = right.selectbox("Severity", ["minor", "moderate", "major"], format_func=str.title)
            team = right.text_input("Assigned team", value="motor_assessment", max_chars=100).strip()
            description = st.text_area("What happened?").strip()
            submitted = st.form_submit_button("Request claim", type="primary")

        if submitted:
            if not all([policy_number, incident_date, vehicle_type, damage_type, team, description]):
                st.error("Fill in every field before registering the claim.")
                return
            try:
                with st.spinner("Submitting your claim request…"):
                    result = request(
                        "POST", "/register", user_id=user_id,
                        policy_number=policy_number,
                        incident_date=incident_date.isoformat(),
                        vehicle_type=vehicle_type, damage_type="_".join(damage_type.lower().split()),
                        severity=severity, reported_description=description,
                        assigned_team=team,
                    )
            except ApiError as error:
                st.error(str(error))
                return
            claim = result["data"]
            st.session_state.latest_claim_id = claim["claim_id"]
            st.success("Claim request submitted. A claim officer will register it before assessment.")
            st.info(f"Your claim ID: **{claim['claim_id']}**\n\nIndicative repair estimate: **₹{claim['estimated_damage_amount']:,.2f}**")


def lookup_claim():
    with st.container(border=True):
        st.caption("Enter the claim ID shown after registration.")
        with st.form("lookup_claim"):
            claim_id = st.text_input("Claim ID", value=st.session_state.get("latest_claim_id", ""), max_chars=100).strip()
            submitted = st.form_submit_button("Check status", type="primary")
        if not submitted:
            return
        if not claim_id:
            st.error("Enter a claim ID.")
            return
        try:
            with st.spinner("Finding your claim…"):
                claim = request("GET", f"/get/{claim_path(claim_id)}")["data"]
        except ApiError as error:
            st.error(str(error))
            return
        render_claim(claim)
