"""Chapter 6 charts on the results view. The figures come from the services layer (the same
figures the PDF report embeds); this module only places them on the page."""

from __future__ import annotations

from typing import Any

import streamlit as st

from indo_hcm.services import report_service, trace_service


def show(outputs: dict[str, Any], key: str = "charts") -> None:
    data = trace_service.chart_data(outputs)
    figs = report_service.figures(data)
    st.subheader("Charts")
    if data["breakdown_available"]:
        st.plotly_chart(figs["delay"], key=f"{key}_delay", width="stretch")
        st.caption(data["delay_caption"])
    else:
        st.info(data["breakdown_missing_note"], icon="ℹ️")
    st.plotly_chart(figs["vc"], key=f"{key}_vc", width="stretch")
    st.caption(data["vc_caption"])
