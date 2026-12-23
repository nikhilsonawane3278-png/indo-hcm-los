"""Indo-HCM 2017 LOS Calculator: home page. Run: streamlit run src/indo_hcm/app/Home.py"""

import _paths  # noqa: F401  (adds src/ to sys.path for a source checkout)
import streamlit as st

from indo_hcm.app.components import theme
from indo_hcm.app.components.auth import require_login
from indo_hcm.services import catalog

theme.setup("Indo-HCM 2017 LOS Calculator", "🚦")
require_login()

theme.hero("CSIR-CRRI · Indo-HCM 2017", "Level of Service calculations that follow the Indo-HCM 2017 manual "
           "(CSIR-CRRI) only. No equation, coefficient, PCU value or LOS threshold is taken from any other manual.",
           icon="🛣️", chips=("9 calculation chapters", "Step-by-step trace", "Errata disclosed",
                             "PDF & Excel reports"))
st.title("Indo-HCM 2017 LOS Calculator")

about = catalog.about()
s = st.columns(4)
for col, (v, k) in zip(s, ((str(len(theme.CHAPTERS)), "Chapters"), (about["engine_version"], "Engine version"),
                           (about["data_version"], "Ch 6 reference data"),
                           (about["data_version_ch8"], "Ch 8 reference data"))):
    head, _, rest = str(v).partition(" ")
    col.markdown(f'<div class="ih-stat"><div class="v">{theme._e(head)}</div><div class="k">{k}'
                 + (f' · {theme._e(rest.strip("()"))}' if rest else "") + "</div></div>",
                 unsafe_allow_html=True)

theme.section("▸", "Choose a chapter", "Each chapter uses only its own data, equations and LOS thresholds")
for row in range(0, len(theme.CHAPTERS), 3):
    cols = st.columns(3)
    for col, (ch, page, title, icon, desc) in zip(cols, theme.CHAPTERS[row:row + 3]):
        with col:
            st.markdown(f'<div class="ih-card"><div class="top"><div class="ico">{icon}</div>'
                        f'<span class="ch">Chapter {ch}</span></div><div class="t">{title}</div>'
                        f'<div class="d">{desc}</div></div>', unsafe_allow_html=True)
            label = f"Chapter {ch}: {title}" + (" (field data)" if ch == 10 else "")
            st.page_link(f"pages/{page}.py", label=f"Open {label} →")

theme.section("i", "How it works")
h = st.columns(3)
for col, (t, d) in zip(h, (("1 · Enter or load", "Start blank, load a worked example from the manual, or reopen a "
                                                  "saved analysis from the sidebar."),
                           ("2 · Check and calculate", "Inputs are checked live; interpretation settings are "
                                                       "pre-set to the approved defaults and disclosed."),
                           ("3 · Review and export", "Inspect every step with its equation and source page, view "
                                                     "charts, and export PDF/Excel reports."))):
    col.markdown(f'<div class="ih-stat"><div class="k">{t}</div><div style="margin-top:.35rem;color:#334155">'
                 f'{d}</div></div>', unsafe_allow_html=True)

st.caption("Chapter 1 (introduction) has no calculation. Chapter 9 crosswalks and Chapter 10 use field-observed "
           "data because the manual gives no predictive model for them. Each chapter uses only its own data.")
st.caption(f"Saved analyses are kept in the SQLite file `{about['db_path']}` "
           "(set the INDO_HCM_DB environment variable to use another file).")
theme.footer(f"Engine {about['engine_version']} · reference data Chapter 6 {about['data_version']}, "
             f"Chapter 8 {about['data_version_ch8']}")
