"""Chapter 8 (unsignalized intersections) report document. Uses the shared report parts in
reports.model; only the facility-specific header, summary and input tables are built here."""

from __future__ import annotations

from typing import Any

from indo_hcm.reports.model import ReportDocument, Table, common_parts

SUMMARY_WEIGHTS = ((3, 3, 1), (0.7, 0.6, 1.4, 1, 1, 1, 1, 0.9, 0.9, 0.8, 0.9, 0.9, 1, 0.8, 0.6, 1.6))


def _summary_tables(out: dict[str, Any]) -> list[Table]:
    crit = Table("Intersection", ["Measure", "Value", "Unit"], [
        ["Critical movement (highest v/c)", out["critical_movement"] or "none computed", ""],
        ["Highest v/c (Eq. 8.14 capacity)", out["critical_vc"] or "-", ""],
        ["LOS of that movement (Table 8.9)", out["critical_los"] or "-", ""],
    ], note=out["intersection_los_note"])
    cols = [("movement", "Mvt"), ("rank", "Rank"), ("status", "Status"), ("v", "v (PCU/h)"), ("vc", "Vc (PCU/h)"),
            ("vc_reference", "Vc eq."), ("plv", "PLV"), ("tc_base", "tc base (s)"), ("flv", "fLV"), ("tc", "tc (s)"),
            ("tf", "tf (s)"), ("a", "a"), ("b", "b"), ("capacity", "c (PCU/h)"), ("los", "LOS"), ("vc_ratio", "v/c")]
    rows = [[m.get(k) for k, _ in cols] for m in out["movements"]]
    moves = Table("Movements (Eq. 8.1-8.14, Table 8.9)", [c[1] for c in cols], rows,
                  note="LOS is given per movement only (Sec. 8.5.6). Values are unrounded in the Excel workbook "
                       "and rounded for display in the PDF.")
    return [crit, moves]


def _input_tables(form: dict[str, Any], labels: dict[str, Any]) -> list[Table]:
    yn = {None: "not stated", True: "yes", False: "no"}
    general = Table("General", ["Input", "Value"], [
        ["Intersection name", form["name"]], ["Location", form.get("location") or "-"],
        ["Notes", form.get("notes") or "-"], ["Number of legs", form["legs"]],
        ["Major road", labels["config"].get(form["major_configuration"], form["major_configuration"])],
        ["Movement 3 left turn channelised", yn[form.get("lt3_channelized")]],
        ["Movement 6 left turn channelised", yn[form.get("lt6_channelized")]],
    ], note="A channelisation 'not stated' takes the default of input field lt*_channelized (channelised on a "
            "four-lane major road).")
    base = Table("Base conditions (Sec. 8.3)", ["Id", "Condition", "Met"],
                 [[b["id"], b["text"], yn[form["base_conditions"].get(b["id"])]] for b in labels["base"]])
    vol_rows = [[m, labels["classes"].get(c, c), n] for m, row in sorted(form["volumes"].items(), key=lambda x: int(x[0]))
                for c, n in row.items() if n]
    volumes = Table("Traffic volumes (veh/h, as entered)", ["Movement", "Vehicle class", "Volume"], vol_rows,
                    note="Zero volumes are not listed.")
    site = [["Critical gap, movement " + m, v, "s (Annexure 8A)"] for m, v in form.get("site_critical_gap", {}).items()]
    site += [["PCU, " + labels["classes"].get(k, k), v, "(Annexure 8B)"] for k, v in form.get("site_pcu", {}).items()]
    overrides = Table("Site-specific values", ["Item", "Value", "Source"], site,
                      note="Used in place of the chapter tables only where entered.")
    return [general, base, volumes, overrides]


def build(ctx: dict[str, Any]) -> ReportDocument:
    a, out = ctx["analysis"], ctx["outputs"]
    project = ctx.get("project")
    header = [
        ("Analysis", f"#{a['id']}: {a['title']}"),
        ("Project", f"{project['name']} ({project['location']})" if project else "not assigned"),
        ("Facility", "Unsignalized intersection (Indo-HCM 2017, Chapter 8)"),
        ("Saved", a["created_at"]), ("Status", a["status"]), ("Engine version", a["engine_version"]),
        ("Reference data version", a["data_version"]), ("Report generated", ctx["generated_at"]),
        ("Method", out["method"]),
    ]
    if a.get("parent_id"):
        header.insert(1, ("Derived from", f"analysis #{a['parent_id']}"))
    crit = (f"highest v/c {out['critical_vc']:.2f} at movement {out['critical_movement']}, LOS {out['critical_los']}"
            if out["critical_movement"] else "no movement computed")
    return ReportDocument(
        title=f"Indo-HCM 2017 Chapter 8 analysis: {a['title']}",
        subtitle=f"Unsignalized intersection: {crit} (analysis #{a['id']}). LOS is per movement.",
        header=header, summary_tables=_summary_tables(out), input_tables=_input_tables(ctx["form"], ctx["labels"]),
        interpretations=sorted(out.get("interpretations", {}).items()),
        subject="Indo-HCM 2017 Chapter 8 calculation report", summary_weights=SUMMARY_WEIGHTS,
        **common_parts(ctx, "Interpretation settings S8-1 to S8-14"))
