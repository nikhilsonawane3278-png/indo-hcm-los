"""Chapter 4 worked examples (Sec. 4.9) as engine inputs: used by the validation tests and as presets."""

from __future__ import annotations

from indo_hcm.engine.facilities.expressway.inputs import ExpresswayInput

EX1_SITE_PCU = {"LCV": 3.15}  # Example 4.9.1 Method 2 LCV factor, not the Table 4.4 median (E4-11)


def example_1(**kw) -> ExpresswayInput:
    return ExpresswayInput("Indo-HCM 2017 Example 4.9.1 (four-lane interurban expressway, level)",
                           volumes=dict(SC=1196, BC=400, LCV=98, TAT=170, MAT=20, BUS=80), sms=80, **kw)


def problem_2(**kw) -> ExpresswayInput:
    return ExpresswayInput("Indo-HCM 2017 Problem 4.9.2 (lanes for 4850 PCU/h at LOS C)", analysis="design",
                           flow_input="pcu", flow_pcu=4850, target_los="C", **kw)


def problem_3(k: float = 0.08, d: float = 0.5, **kw) -> ExpresswayInput:
    return ExpresswayInput(f"Indo-HCM 2017 Problem 4.9.3 (AADT 100000 PCU/day, K {k}, D {d})", analysis="design",
                           aadt=100000, k_factor=k, d_factor=d, target_los="C", **kw)


PRESETS = {
    "4.9.1": ("Example 4.9.1 (four-lane interurban, operational)", example_1),
    "4.9.2": ("Problem 4.9.2 (lanes required, flow in PCU)", problem_2),
    "4.9.3": ("Problem 4.9.3 (lanes required from AADT, K 0.08, D 0.5)", problem_3),
}
