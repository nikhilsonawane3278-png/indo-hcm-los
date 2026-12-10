"""Chapter 3 engine: multilane divided interurban highways (steps M1-M13).

Every value comes from ch03_registry; every number is recorded in the StepTrace with its source,
the settings used and any erratum. Values are carried unrounded.
"""

from __future__ import annotations

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.common.result import ChartSeries, FacilityResult, ResultTable
from indo_hcm.engine.facilities.multilane.inputs import BASE_IDS, MultilaneInput, validate
from indo_hcm.engine.facilities.multilane.policy import APPROVED_DEFAULT, Chapter3Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, InputError, Issue, errors
from indo_hcm.refdata import ch03_registry as registry
from indo_hcm.refdata.ch03_multilane import CLASSES, FOUR, SIX

SCOPE = "segment"
LOS_ORDER = ("A", "B", "C", "D", "E", "F")
LABEL = {FOUR: "four lane divided", SIX: "six lane divided"}
IDS = {  # reference-data ids per variant
    FOUR: {"pcu": "R3-03a", "se": "R3-05", "cap": "R3-08", "adj": "R3-12", "dens": "R3-20", "vc": "R3-21"},
    SIX: {"pcu": "R3-03b", "se": "R3-06", "cap": "R3-09", "adj": "R3-13", "dens": "R3-22", "vc": "R3-23"},
}


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


# --------------------------------------------------------------------------- M2 demand
def design_hourly_volume(trace: StepTrace, inp: MultilaneInput) -> float:
    rule = registry.get("R3-26")
    v = inp.aadt * inp.k_factor * inp.d_factor
    trace.add(step_id="M2", name="Directional design hourly volume", scope=SCOPE, reference="DDHV = AADT x K x D",
              formula="DDHV = AADT \\times K \\times D",
              inputs=[TraceInput("AADT", inp.aadt, "veh/day", "user input"),
                      TraceInput("K", inp.k_factor, "-", "user input"), TraceInput("D", inp.d_factor, "-", "user input")],
              substituted=f"{fmt(inp.aadt)} x {fmt(inp.k_factor)} x {fmt(inp.d_factor)} = {fmt(v)}", result=v,
              unit="veh/h/direction", source=rule.source.cite(), refdata_ids=(rule.id,))
    return v


def class_volumes(inp: MultilaneInput, ddhv: float | None) -> dict[str, float]:
    if ddhv is not None:
        return {k: ddhv * inp.composition.get(k, 0) / 100 for k in CLASSES if inp.composition.get(k, 0)}
    return {k: v for k, v in inp.volumes.items() if v}


# --------------------------------------------------------------------------- M3-M5 flow in PCU
def pcu_of(inp: MultilaneInput, cls: str) -> tuple[float, str, str]:
    """PCU factor of a class: site value if given, else the Table 3.4 median. Returns (value, origin, id)."""
    if cls in inp.site_pcu:
        return inp.site_pcu[cls], "site PCU (user input)", ""
    vs = registry.get(IDS[inp.highway_type]["pcu"])
    return vs.get(cls).value, f"Table 3.4 median ({vs.id})", vs.id


def flow_by_pcu(trace: StepTrace, inp: MultilaneInput, vols: dict[str, float], policy: Chapter3Policy,
                note: str = "") -> float:
    rows, total, ids = [], 0.0, set()
    for cls, n in vols.items():
        e, origin, rid = pcu_of(inp, cls)
        rows.append(TraceInput(f"{cls}: {fmt(n)} veh/h x PCU", e, "PCU", origin))
        total += n * e
        ids |= {rid} if rid else set()
    vs = registry.get(IDS[inp.highway_type]["pcu"])
    trace.add(step_id="M5", name="Flow in PCU (PCU factors)", scope=SCOPE, reference="Table 3.4",
              formula="Q = \\sum_i N_i \\times PCU_i", inputs=rows,
              substituted=" + ".join(f"{fmt(vols[c])} x {fmt(pcu_of(inp, c)[0])}" for c in vols) + f" = {fmt(total)}",
              result=total, unit="PCU/h/direction", source=vs.source.cite(), refdata_ids=tuple(sorted(ids)),
              settings=(policy.tag("flow_method"), policy.tag("pcu_values")),
              errata=("E3-11",) if inp.site_pcu else (), notes=(note,) if note else ())
    return total


def stream_equivalency(trace: StepTrace, inp: MultilaneInput, vols: dict[str, float], policy: Chapter3Policy
                       ) -> tuple[float, float, float]:
    """Se (Eq 3.7/3.8) and the flow it gives. Returns (Se, N used in Se, Q)."""
    model = registry.get(IDS[inp.highway_type]["se"])
    tt_share = vols.get("TT", 0) / sum(vols.values()) * 100
    threshold = registry.get("R3-07a").value
    split = tt_share >= threshold
    se_vols = {k: v for k, v in vols.items() if not (split and k == "TT")}
    n = sum(se_vols.values())
    shares = {k: v / n for k, v in se_vols.items()}
    trace.add(step_id="M3", name="Proportions of vehicle types", scope=SCOPE, reference="Eq 3.6 legend",
              formula="p_i = N_i / N", inputs=[TraceInput(f"N {k}", v, "veh/h", "M2" if inp.analysis == "planning"
                                                         else "user input") for k, v in se_vols.items()],
              substituted=", ".join(f"p_{k} = {fmt(v)}/{fmt(n)} = {fmt(shares[k])}" for k, v in se_vols.items()),
              result=[shares[k] for k in se_vols], unit="-", source=_cite("R3-05"),
              refdata_ids=("R3-07",), settings=(policy.tag("tt_rule"),),
              notes=((f"TT share {fmt(tt_share)} % >= {fmt(threshold)} %: TT taken out of Se and added with its PCU "
                      "(S3-7, D3-2).",) if split else
                     ((f"TT share {fmt(tt_share)} % < {fmt(threshold)} %: TT stays in N (Sec. 3.7).",)
                      if "TT" in vols else ())),
              errata=("E3-08",) if "TT" in vols else ())
    se = model.constant
    parts = [model.constant_printed]
    for t in model.terms:
        x = 1 / n if t.variable == "1/N" else shares.get(t.variable[2:], 0.0)
        se += t.coefficient * x
        parts.append(f"{t.coefficient_printed} x {fmt(x)}")
    trace.add(step_id="M4", name="Stream equivalency factor", scope=SCOPE, reference=model.equation_id,
              formula=model.printed, inputs=[TraceInput("N", n, "veh/h", "M3"),
                                             *(TraceInput(f"p_{k}", s, "-", "M3") for k, s in shares.items())],
              substituted=" + ".join(parts) + f" = {fmt(se)}", result=se, unit="PCU/veh", source=model.source.cite(),
              refdata_ids=(model.id,), settings=(policy.tag("flow_method"),), errata=("E3-03", "E3-14"),
              notes=("N is the hourly directional volume, as in all worked examples (E3-03). Proportions are "
                     "unrounded; the examples round them to whole percent first (E3-14).",))
    q = se * n
    tt_pcu = 0.0
    note = ""
    if split:
        e, origin, rid = pcu_of(inp, "TT")
        tt_pcu = vols["TT"] * e
        note = f"plus TT {fmt(vols['TT'])} x {fmt(e)} ({origin})"
    total = q + tt_pcu
    trace.add(step_id="M5", name="Flow in PCU (Se)", scope=SCOPE, reference="Eq 3.5",
              formula="Q = S_e \\times N" + (" + N_{TT} \\times PCU_{TT}" if split else ""),
              inputs=[TraceInput("Se", se, "PCU/veh", "M4"), TraceInput("N", n, "veh/h", "M3")],
              substituted=f"{fmt(se)} x {fmt(n)}" + (f" + {fmt(tt_pcu)}" if split else "") + f" = {fmt(total)}",
              result=total, unit="PCU/h/direction", source=_cite("R3-05"), refdata_ids=(model.id, "R3-07"),
              settings=(policy.tag("flow_method"), policy.tag("tt_rule")), notes=(note,) if note else ())
    return se, n, total


# --------------------------------------------------------------------------- M6-M8 capacity
def adjusted_operating_speed(trace: StepTrace, inp: MultilaneInput, policy: Chapter3Policy) -> float:
    model = registry.get(IDS[inp.highway_type]["adj"])
    threshold = registry.get("R3-14").value
    if inp.iri <= threshold:
        iri_used, how = 0.0, f"IRI {fmt(inp.iri)} <= {fmt(threshold)}: no roughness adjustment"
    elif policy.iri_term == "full_above_threshold":
        iri_used, how = inp.iri, "full IRI used (as Example 3.12.1)"
    else:
        iri_used, how = inp.iri - threshold, f"excess over {fmt(threshold)} used"
    x = {"VOSbase": inp.vos_base, "IRI": iri_used, "GR": inp.gradient, "CU": inp.curvature}
    v = model.constant + sum(t.coefficient * x[t.variable] for t in model.terms)
    trace.add(step_id="M6", name="Operating speed adjusted for roughness, gradient and curvature", scope=SCOPE,
              reference=model.equation_id, formula=model.printed,
              inputs=[TraceInput("VOSbase", inp.vos_base, "km/h", "user input"),
                      TraceInput("IRI", inp.iri, "m/km", "user input"),
                      TraceInput("GR", inp.gradient, "%", "user input"),
                      TraceInput("CU", inp.curvature, "deg/km", "user input")],
              substituted=" ".join(f"{'+' if t.coefficient >= 0 else '-'} {fmt(abs(t.coefficient))} x {fmt(x[t.variable])}"
                                   for t in model.terms).lstrip("+ ") + f" = {fmt(v)}",
              result=v, unit="km/h", source=model.source.cite(), refdata_ids=(model.id, "R3-14"),
              settings=(policy.tag("iri_term"),), errata=("E3-02",) if inp.iri > threshold else (), notes=(how,))
    return v


def base_capacity(trace: StepTrace, inp: MultilaneInput, vos: float, policy: Chapter3Policy) -> float:
    model = registry.get(IDS[inp.highway_type]["cap"])
    lo, hi = registry.get("R3-10a").value, registry.get("R3-10b").value
    c = model.constant + model.coefficient("VOS") * vos
    inside = lo <= vos <= hi
    if not inside and policy.vos_range == "block":
        raise CalculationError(Issue("E", "vos_range", f"Operating speed {fmt(vos)} km/h is outside {fmt(lo)}-"
                                     f"{fmt(hi)} km/h, the range of {model.equation_id} (S3-4 block).", SCOPE,
                                     "vos_base", model.source.cite()))
    trace.add(step_id="M7", name="Base capacity", scope=SCOPE, reference=model.equation_id, formula=model.printed,
              inputs=[TraceInput("VOS", vos, "km/h", "M6")],
              substituted=f"{model.terms[0].coefficient_printed} x {fmt(vos)} + {model.constant_printed} = {fmt(c)}",
              result=c, unit="PCU/h/direction", source=model.source.cite(), refdata_ids=(model.id, "R3-10a", "R3-10b",
                                                                                         "R3-11"),
              settings=(policy.tag("vos_range"),),
              notes=("Equal to Table 3.6 with linear interpolation (Sec. 3.8)." if inside else
                     f"VOS outside {fmt(lo)}-{fmt(hi)} km/h: equation extrapolated with a warning (S3-4).",))
    return c


def cross_section(inp: MultilaneInput) -> tuple[float, float, float]:
    """Paved shoulder, unpaved shoulder and median; a value not given takes the base condition (Sec. 3.3)."""
    paved = registry.get("R3-18").value if inp.paved_shoulder is None else inp.paved_shoulder
    unpaved = 0.0 if inp.unpaved_shoulder is None else inp.unpaved_shoulder
    median = registry.get("R3-19").value if inp.median is None else inp.median
    return paved, unpaved, median


def at_base_cross_section(inp: MultilaneInput) -> bool:
    paved, unpaved, median = cross_section(inp)
    median_ok = inp.highway_type == SIX or median >= registry.get("R3-19").value
    return paved == registry.get("R3-18").value and unpaved == 0 and median_ok


def adjusted_capacity(trace: StepTrace, inp: MultilaneInput, c: float, policy: Chapter3Policy) -> float:
    paved, unpaved, median = cross_section(inp)
    origin = {k: ("user input" if getattr(inp, k) is not None else "not given: base condition (Sec. 3.3)")
              for k in ("paved_shoulder", "unpaved_shoulder", "median")}
    if policy.shoulder_median == "when_non_base" and at_base_cross_section(inp):
        trace.add(step_id="M8", name="Capacity adjusted for shoulders and median", scope=SCOPE,
                  reference="Sec. 3.9.2", formula="C_{adj} = C",
                  inputs=[TraceInput("C", c, "PCU/h/direction", "M7"),
                          TraceInput("paved shoulder", paved, "m", origin["paved_shoulder"]),
                          TraceInput("UPSW", unpaved, "m", origin["unpaved_shoulder"]),
                          TraceInput("median", median, "m", origin["median"])],
                  substituted=f"base shoulders and median: Cadj = C = {fmt(c)}", result=c, unit="PCU/h/direction",
                  source=_cite("R3-17"), refdata_ids=("R3-01d", "R3-01e", "R3-18", "R3-19"),
                  settings=(policy.tag("shoulder_median"),), errata=("E3-01",) if inp.highway_type == FOUR else (),
                  notes=("Shoulders and median meet the base conditions (Sec. 3.3), so no Sec. 3.9.2 adjustment is "
                         "made (S3-8).",), is_final=True)
        return c
    if inp.highway_type == SIX:
        model = registry.get("R3-17")
    elif median >= registry.get("R3-19").value:
        model = registry.get("R3-15")
    else:
        model = registry.get("R3-16")
    psw = paved - registry.get("R3-18").value
    x = {"C": c, "PSW": psw, "UPSW": unpaved}
    cadj = model.constant + sum(t.coefficient * x[t.variable] for t in model.terms)
    trace.add(step_id="M8", name="Capacity adjusted for shoulders and median", scope=SCOPE,
              reference=model.equation_id, formula=model.printed,
              inputs=[TraceInput("C", c, "PCU/h/direction", "M7"),
                      TraceInput("paved shoulder", paved, "m", origin["paved_shoulder"]),
                      TraceInput("PSW = width - 1.5", psw, "m", "R3-18"),
                      TraceInput("UPSW", unpaved, "m", origin["unpaved_shoulder"]),
                      TraceInput("median", median, "m", origin["median"])],
              substituted=f"{fmt(c)} + {model.terms[1].coefficient_printed} x {fmt(psw)} + "
                          f"{model.terms[2].coefficient_printed} x {fmt(unpaved)}"
                          + (f" + {model.constant_printed}" if model.constant else "") + f" = {fmt(cadj)}",
              result=cadj, unit="PCU/h/direction", source=model.source.cite(), refdata_ids=(model.id, "R3-18", "R3-19"),
              settings=(policy.tag("shoulder_median"),), errata=("E3-01",) if model.id == "R3-15" else (),
              is_final=True)
    if not cadj > 0:
        raise CalculationError(Issue("E", "capacity_nonpositive", f"Adjusted capacity {fmt(cadj)} PCU/h is not "
                                     "positive.", SCOPE, "", model.source.cite()))
    return cadj


# --------------------------------------------------------------------------- M9-M13 performance and LOS
def _los(trace, step_id, name, table_id, x, unit, origin, policy, final=False):
    table = registry.get(table_id)
    m = find_band(x, table.bands, "later" if policy.los_boundary == "worse" else "earlier")
    trace.add(step_id=step_id, name=name, scope=SCOPE, reference=table.source.item, formula=f"LOS({unit})",
              inputs=[TraceInput(unit, x, table.unit_of_bands, origin)],
              substituted=f"{fmt(x)} -> band '{m.band.printed}' ({m.how}) -> LOS {m.band.label}",
              result=m.band.label, unit="LOS", source=table.source.cite(), refdata_ids=(table.id,),
              settings=(policy.tag("los_boundary"),), errata=("E3-07",) if m.how != "inside" else (),
              notes=((f"{unit} {fmt(x)} lies on a {m.how} of {table.source.item}; {policy.los_boundary} LOS taken "
                      "(S3-5).",) if m.how != "inside" else ()), is_final=final)
    return m.band.label


def service_volumes(inp: MultilaneInput, cadj: float) -> list[tuple[str, float]]:
    table = registry.get(IDS[inp.highway_type]["vc"])
    return [(b.label, b.upper * cadj) for b in table.bands if b.upper is not None]


def _record_inputs(trace: StepTrace, inp: MultilaneInput, issues: list[Issue]) -> None:
    trace.add(step_id="M1", name="Facility, analysis type and scope", scope=SCOPE, reference="Sec. 3.1.1, Sec. 3.4",
              formula="-", inputs=[TraceInput("highway type", inp.highway_type, "-", "user input"),
                                   TraceInput("terrain", inp.terrain, "-", "user input"),
                                   TraceInput("analysis", inp.analysis, "-", "user input"),
                                   TraceInput("flow input", inp.flow_input, "-", "user input")],
              substituted=f"{len([i for i in issues if i.severity == 'W'])} warning(s)", result=LABEL[inp.highway_type],
              unit="-", source=_cite("R3-02a"), refdata_ids=("R3-02a", "R3-02b", "R3-02c", *BASE_IDS))


def analyze(inp: MultilaneInput, policy: Chapter3Policy = APPROVED_DEFAULT) -> FacilityResult:
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    lo, hi = registry.get("R3-10a").value, registry.get("R3-10b").value
    trace = StepTrace()
    _record_inputs(trace, inp, issues)
    ddhv = design_hourly_volume(trace, inp) if inp.analysis == "planning" else None
    se = None
    if inp.analysis != "planning" and inp.flow_input == "pcu":
        q = inp.flow_pcu
        trace.add(step_id="M5", name="Flow in PCU (given)", scope=SCOPE, reference="Sec. 3.5.5", formula="Q",
                  inputs=[TraceInput("Q", q, "PCU/h/direction", "user input")], substituted=fmt(q), result=q,
                  unit="PCU/h/direction", source=registry.get("R3-25").source.cite(), refdata_ids=("R3-25",))
    else:
        vols = class_volumes(inp, ddhv)
        if policy.flow_method == "se":
            se, _, q = stream_equivalency(trace, inp, vols, policy)
        else:
            q = flow_by_pcu(trace, inp, vols, policy)
        if "TT" in vols and vols["TT"] / sum(vols.values()) * 100 >= registry.get("R3-07a").value \
                and policy.flow_method == "se":
            issues.append(Issue("W", "tt_significant", "Tractors are 2 % or more of the stream: Se is applied "
                                "without them and they are added with their Table 3.4 PCU (S3-7).", SCOPE, "volumes",
                                _cite("R3-07"), ("E3-08",)))
    vos = adjusted_operating_speed(trace, inp, policy)
    if not lo <= vos <= hi:
        issues.append(Issue("W", "vos_range", f"Adjusted operating speed {fmt(vos)} km/h is outside {fmt(lo)}-"
                            f"{fmt(hi)} km/h; Eq. 3.9/3.10 extrapolated (S3-4).", SCOPE, "vos_base", _cite("R3-10b")))
    c = base_capacity(trace, inp, vos, policy)
    cadj = adjusted_capacity(trace, inp, c, policy)
    ids = IDS[inp.highway_type]
    density = None
    if inp.sms is not None:
        density = q / inp.sms
        trace.add(step_id="M9", name="Density", scope=SCOPE, reference="Eq 3.16", formula="K = Q / V",
                  inputs=[TraceInput("Q", q, "PCU/h/direction", "M5"), TraceInput("V (SMS)", inp.sms, "km/h",
                                                                                  "user input")],
                  substituted=f"{fmt(q)} / {fmt(inp.sms)} = {fmt(density)}", result=density, unit="PCU/km/direction",
                  source=_cite("R3-25"), refdata_ids=("R3-25",))
    vc = q / cadj
    trace.add(step_id="M10", name="Volume to capacity ratio", scope=SCOPE, reference="Sec. 3.10", formula="v/c = Q / Cadj",
              inputs=[TraceInput("Q", q, "PCU/h/direction", "M5"), TraceInput("Cadj", cadj, "PCU/h/direction", "M8")],
              substituted=f"{fmt(q)} / {fmt(cadj)} = {fmt(vc)}", result=vc, unit="-", source=_cite("R3-21"),
              refdata_ids=(ids["vc"],))
    use_density = policy.los_measure == "density" and density is not None
    los_k = _los(trace, "M11", "LOS by density", ids["dens"], density, "density", "M9", policy,
                 final=use_density) if density is not None else None
    los_vc = _los(trace, "M12", "LOS by v/c", ids["vc"], vc, "v/c", "M10", policy, final=not use_density)
    los = los_k if use_density else los_vc
    measure = "density" if use_density else "v/c"
    sv = service_volumes(inp, cadj)
    trace.add(step_id="M13", name="Service volumes for each LOS", scope=SCOPE, reference=registry.get(ids["vc"]).source.item,
              formula="SV_{LOS} = (v/c)_{max,LOS} \\times C_{adj}", inputs=[TraceInput("Cadj", cadj, "PCU/h/direction",
                                                                                         "M8")],
              substituted="; ".join(f"{k}: {fmt(v)}" for k, v in sv), result=[v for _, v in sv], unit="PCU/h/direction",
              source=_cite(ids["vc"]), refdata_ids=(ids["vc"],),
              notes=("Upper v/c of each band times the adjusted capacity (as Examples 3.12.3 and 3.12.4).",))
    headline = {"LOS": los, f"LOS measure": measure, "Flow Q (PCU/h/direction)": q, "Adjusted capacity (PCU/h/direction)": cadj,
                "v/c": vc, "Density (PCU/km/direction)": density}
    values = {"se": se, "q": q, "vos_adj": vos, "c": c, "cadj": cadj, "density": density, "vc": vc,
              "los_density": los_k, "los_vc": los_vc, "los": los, "ddhv": ddhv,
              "service_volumes": dict(sv)}
    rows = [("Directional design hourly volume", ddhv, "veh/h/direction")] if ddhv is not None else []
    rows += [("Operating speed VOSadj", vos, "km/h"), ("Base capacity C", c, "PCU/h/direction"),
             ("Adjusted capacity Cadj", cadj, "PCU/h/direction")]
    rows += [("Stream equivalency factor Se", se, "PCU/veh")] if se is not None else []
    rows += [("Flow Q", q, "PCU/h/direction"), ("v/c", vc, "-"), ("LOS by v/c", los_vc, "")]
    if density is not None:
        rows += [("Density K", density, "PCU/km/direction"), ("LOS by density", los_k, "")]
    tables = [ResultTable("Segment results", ("Measure", "Value", "Unit"), tuple(rows)),
              ResultTable("Service volumes (upper v/c of each LOS x Cadj)", ("LOS", "Service volume (PCU/h/direction)"),
                          tuple(sv))]
    if inp.analysis == "planning":
        target = dict(sv)[inp.target_los]
        ratio = q / target
        meets = LOS_ORDER.index(los_vc) <= LOS_ORDER.index(inp.target_los)
        trace.add(step_id="M13", name="Planning check against the target LOS", scope=SCOPE,
                  reference="Sec. 3.12.3", formula="ratio = Q / SV_{target}",
                  inputs=[TraceInput("Q", q, "PCU/h/direction", "M5"), TraceInput(f"SV {inp.target_los}", target,
                                                                                  "PCU/h/direction", "M13")],
                  substituted=f"{fmt(q)} / {fmt(target)} = {fmt(ratio)}; v/c LOS {los_vc} vs target {inp.target_los}",
                  result="meets target" if meets else "does not meet target", unit="-",
                  source=registry.get("R3-26").source.cite(), refdata_ids=("R3-26",), errata=("E3-06",),
                  notes=("The ratio is shown as Example 3.12.3 prints it; the software does not turn it into a lane "
                         "count (E3-06).",), is_final=True)
        values.update(target_sv=target, ratio=ratio, meets_target=meets)
        headline.update({f"Service volume LOS {inp.target_los}": target, "Demand / service volume": ratio,
                         "Target LOS met": "yes" if meets else "no"})
    charts = [ChartSeries("vc", "v/c with Table 3.8/3.9 LOS bands", "Segment", "v/c", (inp.name or "segment",),
                          (vc,), ids["vc"], f"Bands: {registry.get(ids['vc']).source.cite()}.")]
    if density is not None:
        charts.insert(0, ChartSeries("density", "Density with Table 3.8/3.9 LOS bands", "Segment",
                                     "Density (PCU/km/direction)", (inp.name or "segment",), (density,), ids["dens"],
                                     f"Bands: {registry.get(ids['dens']).source.cite()}. Unshaded strips are gaps "
                                     "between printed bands (S3-5, E3-07)."))
    return FacilityResult(
        chapter=registry.get("R3-02a").source.chapter, facility="multilane", los=los, primary_measure=f"LOS by {measure} (Table 3.8/3.9)",
        primary_value=density if use_density else vc, headline=headline, tables=tables, trace=trace, issues=issues,
        policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 3 (Multilane Divided Interurban Highways) only",
        los_note="LOS from density (Sec. 3.10); v/c LOS shown as a check." if use_density else
                 "LOS from v/c (no space mean speed given, or S3-6 = v/c).",
        charts=charts, interpretations={"N in Se": "hourly directional volume (E3-03)"}, values=values)
