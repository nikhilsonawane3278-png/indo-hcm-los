"""Indo-HCM 2017 LOS Calculator: home page. Run: streamlit run src/indo_hcm/app/Home.py"""

import _paths  # noqa: F401  (adds src/ to sys.path for a source checkout)
import streamlit as st

from indo_hcm.app.components.auth import require_login
from indo_hcm.services import catalog

st.set_page_config(page_title="Indo-HCM 2017 LOS Calculator", layout="wide")
require_login()
st.title("Indo-HCM 2017 LOS Calculator")
st.write("Level of Service calculations that follow the Indo-HCM 2017 manual (CSIR-CRRI) only. "
         "No equation, coefficient, PCU value or LOS threshold is taken from any other manual.")

about = catalog.about()
st.subheader("Chapters")
PAGES = (("02_Two_Lane_Roads", "Chapter 2: Two-Lane Roads"), ("03_Multilane_Highways", "Chapter 3: Multilane Highways"),
         ("04_Expressways", "Chapter 4: Expressways"), ("05_Urban_Roads", "Chapter 5: Urban Roads"),
         ("06_Signalized_Intersections", "Chapter 6: Signalized Intersections"),
         ("07_Roundabouts", "Chapter 7: Roundabouts"),
         ("08_Unsignalized_Intersections", "Chapter 8: Unsignalized Intersections"),
         ("09_Pedestrian_Facilities", "Chapter 9: Pedestrian Facilities"),
         ("10_Travel_Time_Reliability", "Chapter 10: Travel Time Reliability (field data)"))
for page, label in PAGES:
    st.page_link(f"pages/{page}.py", label=label)
st.caption("Chapter 1 (introduction) has no calculation. Chapter 9 crosswalks and Chapter 10 use field-observed "
           "data because the manual gives no predictive model for them. Each chapter uses only its own data.")

st.subheader("Versions")
st.write(f"Engine {about['engine_version']} · reference data Chapter 6 {about['data_version']}, "
         f"Chapter 8 {about['data_version_ch8']}")
st.caption(f"Saved analyses are kept in the SQLite file `{about['db_path']}` "
           "(set the INDO_HCM_DB environment variable to use another file).")
