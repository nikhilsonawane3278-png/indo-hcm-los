"""Step F: present a stored calculation trace and chart data. Nothing is recalculated here.

Steps come either from SQLite (history_service.open_saved) or, for an unsaved run, from the
same plain records the save would write (analysis_service). This module only reshapes them:
it groups steps by scope, splits the source citation into its parts, and attaches the text of
each interpretation setting and erratum the step cites. Chart data is the stored group outputs
plus the printed Table 6.7 / 6.8 bands read from the reference data.
"""

from __future__ import annotations

from typing import Any

from indo_hcm.engine.policy import DESCRIPTIONS
from indo_hcm.refdata import registry

CATEGORIES = (("intersection", "Intersection"), ("phase", "Phases"), ("approach", "Approaches"),
              ("group", "Movement groups"))
LATEX_MARKS = ("\\", "_", "^")  # plain sentences such as "LOS = Table 6.7(d)" are shown as text


class SourceFormatError(ValueError):
    pass


def split_source(cite: str) -> dict[str, str]:
    """Parts of a SourceRef.cite() string: 'Indo-HCM 2017 (CSIR-CRRI), Ch. 6, Sec. 6.6, Equation 6.2, p. 6-9'."""
    parts = [p.strip() for p in cite.split(", ")]
    if len(parts) < 4 or not parts[1].startswith("Ch. ") or not parts[-1].startswith("p. "):
        raise SourceFormatError(f"Not a manual citation: {cite!r}")
    section = parts[2][len("Sec. "):] if parts[2].startswith("Sec. ") else ""
    item_parts = parts[3:-1] if section else parts[2:-1]
    return {"document": parts[0], "chapter": parts[1][len("Ch. "):], "section": section,
            "item": ", ".join(item_parts), "page": parts[-1][len("p. "):], "cite": cite}


def erratum_text(eid: str) -> dict[str, str]:
    e = registry.ERRATA[eid]
    return {"id": e.id, "title": e.title, "description": e.description, "classification": e.classification,
            "handling": e.software_handling,
            "where": "; ".join(f"{loc.item}, p. {loc.manual_page}" for loc in e.locations)}


def setting_text(sid: str, option: str) -> dict[str, str]:
    key, _, value = option.partition("=")
    return {"id": sid, "key": key, "value": value, "description": DESCRIPTIONS[sid]}


def category_of(scope: str) -> str:
    head = scope.split(" ", 1)[0]
    if head not in dict(CATEGORIES):
        raise ValueError(f"Unknown step scope {scope!r}")
    return head


def present_step(step: dict[str, Any]) -> dict[str, Any]:
    formula = step["equation_latex"]
    is_latex = any(m in formula for m in LATEX_MARKS) or " " not in formula.strip()
    return {**step,
            "category": category_of(step["scope"]),
            "formula_kind": "latex" if is_latex else "text",
            "source": split_source(step["source_ref"]),
            "settings_text": [setting_text(sid, opt) for sid, opt in step["settings"]],
            "errata_text": [erratum_text(e) for e in step["erratum_ids"]],
            "notes": [n for n in step.get("note", "").split("\n") if n]}


def present(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Steps grouped: category -> units (one per scope, in first-seen order) -> steps in calculation order."""
    out = []
    shown = [present_step(s) for s in sorted(steps, key=lambda s: s["seq"])]
    for key, label in CATEGORIES:
        units: dict[str, list] = {}
        for s in shown:
            if s["category"] == key:
                units.setdefault(s["scope"], []).append(s)
        out.append({"key": key, "label": label, "step_count": sum(len(v) for v in units.values()),
                    "units": [{"scope": sc, "label": sc[0].upper() + sc[1:], "steps": v} for sc, v in units.items()]})
    return out


def step_ids(steps: list[dict[str, Any]]) -> list[str]:
    return sorted({s["step_id"] for s in steps}, key=lambda x: int(x[1:]))


def _bands(rid: str) -> dict[str, Any]:
    t = registry.get(rid)
    return {"id": rid, "table": t.source.item, "name": t.name, "unit": t.unit_of_bands, "source": t.source.cite(),
            "notes": list(t.notes), "errata": list(t.errata),
            "bands": [{"label": b.label, "printed": b.printed, "lower": b.lower, "upper": b.upper} for b in t.bands]}


def chart_data(outputs: dict[str, Any]) -> dict[str, Any]:
    """Stored group results for the two charts, with the printed LOS bands. None-safe for records saved
    before the 0.9 d1 term was stored (Step E): such groups have d1_adjusted = None."""
    groups = [{"label": f"{g['approach_id']} · {g['group_id']}" if g["group_id"] != g["approach_id"]
               else g["group_id"], "approach": g["approach_id"], "group": g["group_id"],
               "d1_adjusted": g.get("d1_adjusted"), "d2": g["d2"], "d3": g["d3"], "delay": g["delay"],
               "los_delay": g["los_delay"], "x": g["x"], "capacity": g["capacity"], "v": g["v"],
               "los_vc_guide": g["los_vc_guide"]} for g in outputs["groups"]]
    return {"groups": groups, "delay_bands": _bands("R6-14"), "vc_bands": _bands("R6-15"),
            "breakdown_available": all(g["d1_adjusted"] is not None for g in groups),
            "settings_used": outputs.get("settings_used", {})}
