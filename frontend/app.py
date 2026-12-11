from pathlib import Path

import streamlit as st

from admin_panel import render_admin
from officer_panel import render_officer
from user_panel import render_user


def home():
    st.switch_page(user_page)


st.set_page_config(page_title="Motor Claims", layout="wide")

user_page = st.Page(render_user, title="User", url_path="user")
officer_page = st.Page(render_officer, title="Claim officer", url_path="officer")
admin_page = st.Page(render_admin, title="Admin", url_path="admin")
page = st.navigation(
    [st.Page(home, title="Motor Claims", default=True), user_page, officer_page, admin_page],
    position="hidden",
)
st.html(Path(__file__).with_name("style.css"))

with st.sidebar:
    st.html('<span class="brand">Motor Claims</span>')
    st.divider()
    st.page_link(user_page, label="Policyholder")
    st.page_link(officer_page, label="Claim officer")
    st.page_link(admin_page, label="Admin review")

page.run()
