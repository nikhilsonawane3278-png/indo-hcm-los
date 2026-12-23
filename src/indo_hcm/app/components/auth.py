"""ID and password login. Every page calls require_login() straight after theme.setup().

The IDs and passwords live in Streamlit secrets, never in the code:

    [users]
    nikhil = "a-strong-password"

With no [users] section the app stays locked."""

import hmac
import time

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from indo_hcm.app.components import theme

KEY = "auth_user"


def _users() -> dict[str, str]:
    try:
        users = dict(st.secrets["users"])
    except (KeyError, TypeError, ValueError, StreamlitSecretNotFoundError):
        return {}
    return {str(name): str(pwd) for name, pwd in users.items() if str(pwd)}


def _valid(users: dict[str, str], user_id: str, password: str) -> bool:
    expected = users.get(user_id)
    same = hmac.compare_digest(password.encode(), (expected or "").encode())
    return expected is not None and same


def _log_out() -> None:
    st.session_state.clear()


def require_login() -> None:
    """Show the login form and stop the page unless this browser session is logged in."""
    users = _users()
    if st.session_state.get(KEY) in users:
        with st.sidebar:
            st.caption(f"Logged in as {st.session_state[KEY]}")
            st.button("Log out", on_click=_log_out, key="auth_log_out")
        return

    theme.hero("CSIR-CRRI · Indo-HCM 2017", "Log in to use the calculator.", icon="🔒")
    st.title(theme.BRAND)
    if not users:
        st.error("Login is not set up yet. Add a [users] section with an ID and password to the app's secrets.")
        st.stop()
    with st.form("auth_login"):
        user_id = st.text_input("ID")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")
    if submitted:
        if _valid(users, user_id.strip(), password):
            st.session_state[KEY] = user_id.strip()
            st.rerun()
        time.sleep(1)  # slows down repeated guessing
        st.error("Wrong ID or password.")
    st.stop()
