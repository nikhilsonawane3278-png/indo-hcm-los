"""Report document for the chapters built after Chapter 8 (stored FacilityResult summaries)."""

from __future__ import annotations

from typing import Any

from indo_hcm.reports.model import ReportDocument, Table, common_parts


def _fmt_input(v: Any) -> Any:
    if isinstance(v, dict):
        return "; ".join(f"{k} {x}" for k, x in v.items() if x not in (0, None, "")) or "-"
    return "-" if v is None or v == "" else v


def build(ctx: dict[str, Any]) -> ReportDocument:
    a, out = ctx["analysis"], ctx["outputs"]
    project = ctx.get("project")
    header = [("Analysis", f"#{a['id']}: {a['title']}"),
              ("Project", f"{project['name']} ({project['location']})" if project else "not assigned"),
              ("Facility", ctx["facility_title"]), ("Saved", a["created_at"]), ("Status", a["status"]),
              ("Engine version", a["engine_version"]), ("Reference data version", a["data_version"]),
              ("Report generated", ctx["generated_at"]), ("Method", out["method"])]
    if a.get("parent_id"):
        header.insert(1, ("Derived from", f"analysis #{a['parent_id']}"))
    head = Table("Result", ["Measure", "Value"], [list(kv) for kv in out["headline"]],
                 note=out.get("los_note", ""))
    tables = [head] + [Table(t["title"], t["columns"], t["rows"], t.get("note", "")) for t in out["tables"]]
    inputs = Table("Inputs (as saved)", ["Input", "Value", "Unit"],
                   [[f["label"], _fmt_input(ctx["form"].get(f["key"])), f["unit"]] for f in ctx["fields"]
                    if f["shown"]] + [["Name", ctx["form"].get("name"), ""], ["Location", ctx["form"].get("location")
                                                                             or "-", ""]])
    los = out["los"] or "-"
    return ReportDocument(
        title=f"Indo-HCM 2017 Chapter {out['chapter']} analysis: {a['title']}",
        subtitle=f"{ctx['facility_title']}: LOS {los} ({out['primary_measure']}) (analysis #{a['id']})",
        header=header, summary_tables=tables, input_tables=[inputs],
        interpretations=sorted(out.get("interpretations", {}).items()),
        subject=f"Indo-HCM 2017 Chapter {out['chapter']} calculation report", summary_weights=((3, 4),),
        **common_parts(ctx, ctx["policy_title"]))
