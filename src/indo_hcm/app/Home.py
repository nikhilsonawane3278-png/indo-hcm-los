"""Indo-HCM 2017 LOS Calculator: home page. Run: streamlit run src/indo_hcm/app/Home.py"""

import _paths  # noqa: F401  (adds src/ to sys.path for a source checkout)
import streamlit as st

from indo_hcm.services import catalog

st.set_page_config(page_title="Indo-HCM 2017 LOS Calculator", layout="wide")
st.title("Indo-HCM 2017 LOS Calculator")
st.write("Level of Service calculations that follow the Indo-HCM 2017 manual (CSIR-CRRI) only. "
         "No equation, coefficient, PCU value or LOS threshold is taken from any other manual.")

about = catalog.about()
st.subheader("Available now")
st.page_link("pages/06_Signalized_Intersections.py", label="Chapter 6: Signalized Intersections", icon="🚦")
st.page_link("pages/08_Unsignalized_Intersections.py", label="Chapter 8: Unsignalized Intersections", icon="🛑")
st.caption("Chapters 2-5, 7, 9 and 10 are not started yet.")

st.subheader("Versions")
st.write(f"Engine {about['engine_version']} · reference data Chapter 6 {about['data_version']}, "
         f"Chapter 8 {about['data_version_ch8']}")
st.caption(f"Saved analyses are kept in the SQLite file `{about['db_path']}` "
           "(set the INDO_HCM_DB environment variable to use another file).")
