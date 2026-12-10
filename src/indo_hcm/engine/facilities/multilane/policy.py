"""Interpretation settings S3-1 to S3-8 for Chapter 3 (decided under the authority Nikhil delegated on
2026-12-10; decision log docs/DECISIONS_ch03.md). Each option is a reading of Chapter 3 itself."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from indo_hcm.engine.common.settings import SettingsBase


@dataclass(frozen=True)
class Chapter3Policy(SettingsBase):
    flow_method: str = "se"
    pcu_values: str = "median"
    iri_term: str = "full_above_threshold"
    vos_range: str = "warn"
    los_boundary: str = "worse"
    los_measure: str = "density"
    tt_rule: str = "split_at_threshold"
    shoulder_median: str = "when_non_base"

    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        "flow_method": ("se", "pcu"),
        "pcu_values": ("median",),
        "iri_term": ("full_above_threshold", "excess_over_threshold"),
        "vos_range": ("warn", "block"),
        "los_boundary": ("worse", "better"),
        "los_measure": ("density", "vc"),
        "tt_rule": ("split_at_threshold",),
        "shoulder_median": ("when_non_base", "always"),
    }
    SETTING_IDS: ClassVar[dict[str, str]] = {
        "flow_method": "S3-1", "pcu_values": "S3-2", "iri_term": "S3-3", "vos_range": "S3-4",
        "los_boundary": "S3-5", "los_measure": "S3-6", "tt_rule": "S3-7",
        "shoulder_median": "S3-8"}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "S3-1": "Conversion of veh/h to PCU/h: stream equivalency factor Se, Eq. 3.7/3.8 (Method 1 of both "
                "operational examples, default) or Table 3.4 PCU factors (Method 2).",
        "S3-2": "PCU factor from the Table 3.4 range: the printed median ('for ready adoption'). Site PCUs entered "
                "by the user replace it and are flagged.",
        "S3-3": "Roughness term of Eq. 3.11/3.12: no term at IRI <= 2.7 m/km and the full IRI above it, as Example "
                "3.12.1 (default), or only the excess over 2.7 m/km (E3-02).",
        "S3-4": "Operating speed outside 70-100 km/h (range of Eq. 3.9/3.10): compute with a warning (default) or "
                "block the calculation.",
        "S3-5": "A density or v/c between two printed LOS bands of Table 3.8/3.9: worse LOS (default) or better "
                "LOS (E3-07).",
        "S3-6": "LOS measure: density (Sec. 3.10 'recommended'; v/c shown as a check, default) or v/c.",
        "S3-7": "Tractors (TT), which have no Se coefficient: below 2 % of the stream they stay in N; at 2 % or "
                "more Se is applied without TT and TT is added with its Table 3.4 PCU (decision D3-2, E3-08).",
        "S3-8": "Eq. 3.13-3.15 are applied when the shoulders or median differ from the base conditions (paved "
                "shoulder not 1.5 m, an unpaved shoulder, or a four-lane median below 2.50 m; default, as Examples "
                "3.12.2 and 3.12.3, which use C unadjusted), or always as printed, which adds 74 PCU/h on a "
                "four-lane base section (E3-01).",
    }


APPROVED_DEFAULT = Chapter3Policy()
