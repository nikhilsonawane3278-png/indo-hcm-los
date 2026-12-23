"""Chapter 3: Multilane Divided Interurban Highways. Calls indo_hcm.services only (shared facility page)."""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[3]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import streamlit as st  # noqa: E402

from indo_hcm.app.components.auth import require_login  # noqa: E402
from indo_hcm.app.components import facility_page  # noqa: E402

st.set_page_config(page_title="Ch 3 Multilane Highways", layout="wide")
require_login()
facility_page.render("multilane")
