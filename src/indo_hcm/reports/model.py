"""Format-neutral report document (Architecture doc, Section 4.5).

build() turns a report context (assembled by services.report_service from one stored analysis)
into sections. Cells keep the stored, unrounded values; each writer decides how to display them,
so the PDF and the Excel workbook show the same record.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Table:
    title: str
    columns: list[str]
    rows: list[list[Any]]
    note: str = ""


@dataclass(frozen=True)
class StepEntry:
    seq: int
    step_id: str
    title: str
    scope: str
    category: str
    reference: str
    formula: str
    formula_kind: str  # "latex" or "text"
    inputs: list[tuple[str, Any, str, str]]  # name, value, unit, origin
    substituted: str
    result: Any
    unit: str
    is_final: bool
    document: str
    chapter: str
    section: str
    item: str
    page: str
    cite: str
    refdata_ids: list[str]
    settings: list[str]  # "S1 volume_basis = eq_6_1"
    errata_ids: list[str]
    notes: list[str]


@dataclass(frozen=True)
class ChartImage:
    title: str
    png: bytes | None
    caption: str


@dataclass(frozen=True)
class ReportDocument:
    title: str
    subtitle: str
    header: list[tuple[str, str]]
    summary_tables: list[Table]
    input_tables: list[Table]
    policy_table: Table
    deviations: list[str]
    interpretations: list[tuple[str, str]]
    warnings_table: Table
    errata_table: Table
    steps: list[StepEntry]
    references_table: Table
    method_notes: list[str]
    charts: list[ChartImage] = field(default_factory=list)
    chart_note: str = ""
    subject: str = "Indo-HCM 2017 Chapter 6 calculation report"
    summary_weights: tuple = ((3, 4, 1),)  # PDF column weights per summary table; missing entries = equal widths


def _yn(x) -> str:
    return {None: "not stated", True: "yes", False: "no"}[x]


def _blank(x, text="not entered"):
    return text if x is None or x == "" else x


def _input_tables(form: dict[str, Any], hints: dict[str, Any], class_labels: dict[str, str]) -> list[Table]:
    T = hints["analysis_period"]
    general = Table("General", ["Input", "Value", "Unit"], [
        ["Intersection name", form["name"], ""],
        ["Location", _blank(form.get("location"), "-"), ""],
        ["Notes", _blank(form.get("notes"), "-"), ""],
        ["Cycle length C", form["cycle_length"], "s"],
        ["Analysis period T", _blank(form.get("analysis_period"),
                                     f"not entered: manual value {T['value']} {T['unit']} used ({T['id']})"), "h"],
        ["Total lost time L", _blank(form.get("lost_time")), "s"],
    ])
    phases = Table("Signal phases", ["Phase", "Green G (s)", "Amber (s)", "All-red (s)"],
                   [[p["id"], p["green"], p["amber"], p.get("all_red", 0.0)] for p in form["phases"]])
    flags = [("exclusive_left_lane", "Excl. LT lane"), ("exclusive_right_lane", "Excl. RT lane"),
             ("exclusive_right_phase", "Excl. RT phase"), ("bus_stop_within_75m", "Bus stop <= 75 m"),
             ("bus_bay", "Bus bay"), ("buses_hinder_discharge", "Buses hinder"),
             ("anticipation_effect", "Anticipation"), ("flare_effect", "Flare")]
    approaches = Table(
        "Approaches: geometry, buses and initial surge",
        ["Approach", "Width w (m)", "PHF", "Lanes", "Volume input"] + [f[1] for f in flags]
        + ["nB (buses/h)", "Land use", "tb (s)", "Surge level", "SR"],
        [[a["id"], a["width"], a["phf"], _blank(a.get("lanes"), "-"),
          "PCU/h" if a.get("volume_mode", "pcu") == "pcu" else "classified veh/h"]
         + ["yes" if a.get(f) else "no" for f, _ in flags]
         + [a.get("buses_per_hour", 0.0), _blank(a.get("land_use"), "-"), _blank(a.get("bus_blockage_time"), "-"),
            _blank(a.get("surge_level"), "-"), _blank(a.get("surge_ratio"), "-")] for a in form["approaches"]])
    vol_rows = []
    for a in form["approaches"]:
        if a.get("volume_mode", "pcu") == "pcu":
            vol_rows += [[a["id"], m, "PCU", v, "PCU/h"] for m, v in a["volumes_pcu"].items() if v]
        else:
            vol_rows += [[a["id"], m, class_labels.get(c, c), n, "veh/h"]
                         for m, by_cls in a["volumes_classified"].items() for c, n in by_cls.items() if n]
    volumes = Table("Traffic volumes (as entered)", ["Approach", "Movement", "Class", "Volume", "Unit"], vol_rows,
                    note="Movements with zero volume are not listed.")
    groups = Table(
        "Movement groups",
        ["Approach", "Group", "Movements", "Width (m)", "Phases", "g (s)", "Qb (PCU)", "wr (m)",
         "Bus blockage applies", "TR (s)"],
        [[a["id"], g["id"], "".join(g["movements"]), g["width"], ", ".join(g["phases"]),
          _blank(g.get("effective_green")), g.get("initial_queue", 0.0),
          _blank(g.get("wr"), f"default {hints['wr']['value']} m ({hints['wr']['id']})"),
          _yn(g.get("bus_blockage_applies")), _blank(g.get("surge_duration"), "-")]
         for a in form["approaches"] for g in a["groups"]])
    return [general, phases, approaches, volumes, groups]


def _summary_tables(out: dict[str, Any]) -> list[Table]:
    it = out["intersection"]
    inter = Table("Intersection", ["Measure", "Value", "Unit"], [
        ["Intersection control delay dI (Eq. 6.16)", it["delay"], "s/PCU"],
        ["Intersection LOS (Table 6.7)", it["los"], ""],
        ["Intersection volume", it["volume"], "PCU/h"],
        ["Critical v/c XI (Eq. 6.8)", _blank(it["critical_vc"], "not computed"), ""],
        ["Critical movement groups", ", ".join(it["critical_groups"]), ""],
        ["Total lost time L", _blank(it["lost_time"], "not given"), "s"],
        ["Lost time method", it["lost_time_method"], ""],
    ], note=it.get("critical_vc_note") or "")
    appr = Table("Approaches (Eq. 6.15)", ["Approach", "Volume (PCU/h)", "Delay dA (s/PCU)", "LOS (Table 6.7)"],
                 [[a["approach_id"], a["volume"], a["delay"], a["los"]] for a in out["approaches"]])
    cols = [("approach_id", "Appr."), ("group_id", "Group"), ("movements", "Moves"), ("v", "v (PCU/h)"),
            ("w", "w (m)"), ("usf0", "USF0"), ("fbb", "fbb"), ("fbr", "fbr"), ("fis", "fis"), ("sf", "SF (PCU/h)"),
            ("g", "g (s)"), ("g_over_c", "g/C"), ("capacity", "c (PCU/h)"), ("x", "X"), ("d1", "d1"),
            ("d1_adjusted", "0.9 d1"), ("d2", "d2"), ("d3", "d3"), ("delay", "d (s/PCU)"),
            ("los_delay", "LOS (6.7)"), ("los_vc_guide", "LOS guide (6.8)")]
    groups = Table("Movement groups", [c[1] for c in cols],
                   [["".join(g[k]) if k == "movements" else g.get(k) for k, _ in cols] for g in out["groups"]],
                   note="Delays in s/PCU. Values are unrounded in the Excel workbook and rounded for display in "
                        "the PDF.")
    return [inter, appr, groups]


def common_parts(ctx: dict[str, Any], policy_title: str) -> dict[str, Any]:
    """Report parts every facility shares: settings, warnings, errata, steps, references, charts, notes."""
    policy = Table(policy_title,
                   ["Setting", "Key", "Option used", "Approved default", "Changed", "Description"],
                   [[r["id"], r["key"], f"{r['value']}: {r['label']}", r["default"], "yes" if r["changed"] else "no",
                     r["description"]] for r in ctx["policy_rows"]])
    deviations = [f"{r['id']} {r['key']} = {r['value']} (approved default: {r['default']})"
                  for r in ctx["policy_rows"] if r["changed"]]
    warnings = Table("Validation warnings", ["Level", "Code", "Scope", "Message", "Source", "Errata"],
                     [[w["level"], w["code"], w["scope"], w["message"], w["source_ref"] or "-",
                       ", ".join(w["erratum_ids"]) or "-"] for w in ctx["warnings"]])
    errata = Table("Manual errata cited", ["Erratum", "Title", "Classification", "Where", "Description",
                                            "Software handling"],
                   [[e["id"], e["title"], e["classification"], e["where"], e["description"], e["handling"]]
                    for e in ctx["errata"]])
    steps = [StepEntry(
        seq=s["seq"], step_id=s["step_id"], title=s["title"], scope=s["scope"], category=s["category"],
        reference=s["equation_id"], formula=s["equation_latex"], formula_kind=s["formula_kind"],
        inputs=[(i["name"], i["value"], i["unit"], i["origin"]) for i in s["inputs"]], substituted=s["substituted"],
        result=s["result"], unit=s["result_unit"], is_final=s["is_final"], document=s["source"]["document"],
        chapter=s["source"]["chapter"], section=s["source"]["section"], item=s["source"]["item"],
        page=s["source"]["page"], cite=s["source"]["cite"], refdata_ids=list(s["refdata_ids"]),
        settings=[f"{t['id']} {t['key']} = {t['value']}" for t in s["settings_text"]],
        errata_ids=list(s["erratum_ids"]), notes=list(s["notes"])) for s in ctx["steps"]]
    cites: dict[str, list[str]] = {}
    for s in steps:
        cites.setdefault(s.cite, [])
        if s.step_id not in cites[s.cite]:
            cites[s.cite].append(s.step_id)
    refs = Table("Indo-HCM 2017 sources cited", ["Citation", "Steps"],
                 [[c, ", ".join(ids)] for c, ids in sorted(cites.items(), key=lambda kv: kv[0])])
    charts = [ChartImage(c["title"], c["png"], c["caption"]) for c in ctx.get("charts", [])]
    return {"policy_table": policy, "deviations": deviations, "warnings_table": warnings, "errata_table": errata,
            "steps": steps, "references_table": refs, "method_notes": ctx["method_notes"], "charts": charts,
            "chart_note": ctx.get("chart_note", "")}


def build(ctx: dict[str, Any]) -> ReportDocument:
    a, out = ctx["analysis"], ctx["outputs"]
    project = ctx.get("project")
    header = [
        ("Analysis", f"#{a['id']}: {a['title']}"),
        ("Project", f"{project['name']} ({project['location']})" if project else "not assigned"),
        ("Facility", "Signalized intersection (Indo-HCM 2017, Chapter 6)"),
        ("Saved", a["created_at"]),
        ("Status", a["status"]),
        ("Engine version", a["engine_version"]),
        ("Reference data version", a["data_version"]),
        ("Report generated", ctx["generated_at"]),
        ("Method", out["method"]),
    ]
    if a.get("parent_id"):
        header.insert(1, ("Derived from", f"analysis #{a['parent_id']}"))
    parts = common_parts(ctx, "Interpretation settings S1-S12")
    return ReportDocument(
        title=f"Indo-HCM 2017 Chapter 6 analysis: {a['title']}",
        subtitle=f"Intersection LOS {out['intersection']['los']}, control delay "
                 f"{out['intersection']['delay']:.1f} s/PCU (analysis #{a['id']})",
        header=header, summary_tables=_summary_tables(out),
        input_tables=_input_tables(ctx["form"], ctx["hints"], ctx["class_labels"]),
        interpretations=sorted(out.get("interpretations", {}).items()), **parts)
