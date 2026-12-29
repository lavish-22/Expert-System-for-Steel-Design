"""Preliminary IS 800:2007 beam checks for the project's ISMB scope.

The restrained branch follows Clauses 3.7, 8.2.1, 8.4, 9.2 and 5.6.1.
The unrestrained branch contains the Clause 8.2.2 elastic LTB calculation
framework, but deliberately fails closed when authoritative LTB properties,
restraint data or moment-gradient inputs are unavailable.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from calculations.section_database import Section


GAMMA_F = 1.5
GAMMA_M0 = 1.10
STEEL_E_MPA = 200_000.0
STEEL_G_MPA = 76_900.0
ROLLED_ALPHA_LT = 0.21
RESTRAINT_ASSUMPTION_NOTICE = (
    "This recommendation assumes the compression flange is adequately restrained against lateral displacement and twist "
    "throughout the beam span, as declared by the user. Confirm the actual restraint arrangement before construction or fabrication."
)
RESTRAINT_ASSUMPTION_STATUS = "PASS – SUBJECT TO DECLARED RESTRAINT ASSUMPTION"


@dataclass(frozen=True)
class DesignInput:
    span_m: float
    imposed_load_kn_m: float
    fy_mpa: float
    deflection_divisor: float
    dead_load_kn_m: float = 0.0
    support_condition: str = "Simply Supported"
    lateral_restraint: str = "Laterally Restrained"
    restraint_verification: str = "Not verified"
    restraint_declaration: str = "Not selected"
    effective_lateral_unrestrained_length_m: float | None = None
    actual_unsupported_length_m: float | None = None
    end_restraint_condition: str | None = None
    load_position: str | None = None
    moment_gradient_factor: float | None = None
    # Kept separate from fy. The implemented IS 800 beam resistance equations
    # use yield strength; fu is retained for material completeness and must
    # only be consumed by equations that explicitly call for tensile strength.
    fu_mpa: float | None = None
    material_grade: str | None = None


@dataclass(frozen=True)
class SteelStrengths:
    """Resolved material strengths for a section's flange and web."""

    fy_flange_mpa: float
    fy_web_mpa: float
    fu_mpa: float | None


def _e250_yield_strength(thickness_mm: float) -> float:
    """IS 800:2007 Table 1 values for IS 2062 E250 (Fe 410 W)."""
    if thickness_mm < 20.0:
        return 250.0
    if thickness_mm <= 40.0:
        return 240.0
    return 230.0


def resolve_steel_strengths(section: Section, design_input: DesignInput) -> SteelStrengths:
    """Resolve separate yield and ultimate strengths for the selected grade."""
    if design_input.material_grade in {"Fe 250", "Fe 410"}:
        return SteelStrengths(
            fy_flange_mpa=_e250_yield_strength(section.tf_mm),
            fy_web_mpa=_e250_yield_strength(section.tw_mm),
            fu_mpa=410.0,
        )
    return SteelStrengths(design_input.fy_mpa, design_input.fy_mpa, design_input.fu_mpa)


@dataclass(frozen=True)
class CalculationStep:
    title: str
    clause: str
    formula: str
    substitution: str
    result: str
    significance: str
    status: str = "INFO"
    utilization: float | None = None


@dataclass(frozen=True)
class SectionCheck:
    section: Section
    passed: bool
    overall_status: str
    calculation_passed: bool
    service_load_kn_m: float
    factored_load_kn_m: float
    reaction_kn: float
    moment_kn_m: float
    shear_kn: float
    classification: str
    shear_capacity_kn: float | None
    bending_capacity_kn_m: float | None
    ltb_capacity_kn_m: float | None
    deflection_mm: float
    deflection_limit_mm: float
    shear_utilization: float | None
    bending_utilization: float | None
    ltb_utilization: float | None
    deflection_utilization: float
    ltb_status: str
    failed_checks: tuple[str, ...]
    unverified_checks: tuple[str, ...]
    steps: tuple[CalculationStep, ...]
    fy_flange_mpa: float
    fy_web_mpa: float
    fu_mpa: float | None


@dataclass(frozen=True)
class CandidateScanEntry:
    """Per-section scan outcome, including a fail-closed data-gate result."""

    section: Section
    overall_status: str
    reason: str
    check: SectionCheck | None
    fy_flange_mpa: float | None = None
    fy_web_mpa: float | None = None
    fu_mpa: float | None = None


def _class_for_ratio(ratio: float, epsilon: float, limits: tuple[float, float, float]) -> str:
    if ratio <= limits[0] * epsilon:
        return "Plastic"
    if ratio <= limits[1] * epsilon:
        return "Compact"
    if ratio <= limits[2] * epsilon:
        return "Semi-compact"
    return "Slender"


def classify_section(section: Section, fy_mpa: float, fy_web_mpa: float | None = None) -> tuple[str, float, float, float, float, str, str]:
    """Classify flange and web using IS 800:2007 Table 2 limits."""
    epsilon_flange = math.sqrt(250.0 / fy_mpa)
    epsilon_web = math.sqrt(250.0 / (fy_web_mpa if fy_web_mpa is not None else fy_mpa))
    # Table 2's flange outstand is measured from the web face to the free edge.
    # For a centred web, the nominal outstand is (B - tw) / 2, not B / 2.
    flange_outstand_mm = (section.b_mm - section.tw_mm) / 2.0
    flange_ratio = flange_outstand_mm / section.tf_mm
    web_depth_mm = section.h_mm - 2.0 * section.tf_mm
    web_ratio = web_depth_mm / section.tw_mm
    flange_class = _class_for_ratio(flange_ratio, epsilon_flange, (9.4, 10.5, 15.7))
    web_class = _class_for_ratio(web_ratio, epsilon_web, (84.0, 105.0, 126.0))
    order = {"Plastic": 1, "Compact": 2, "Semi-compact": 3, "Slender": 4}
    overall = max((flange_class, web_class), key=lambda item: order[item])
    return overall, epsilon_web, flange_ratio, web_ratio, web_depth_mm, flange_class, web_class


def _ltb_missing(section: Section, design_input: DesignInput) -> list[str]:
    missing: list[str] = []
    for property_name, value, verification_status, source in (
        ("Iy", section.iy_cm4, section.iy_verification_status, section.iy_source),
        ("It", section.it_cm4, section.it_verification_status, section.it_source),
        ("Iw", section.iw_cm6, section.iw_verification_status, section.iw_source),
    ):
        if value is None:
            missing.append(f"{property_name} value")
        if not verification_status.lower().startswith("verified"):
            missing.append(f"{property_name} verification status")
        if not source:
            missing.append(f"{property_name} source")
    if section.ltb_verification_status.lower() != "verified":
        missing.append("verified LTB property status")
    if design_input.effective_lateral_unrestrained_length_m is None:
        missing.append("effective lateral unrestrained length")
    if design_input.actual_unsupported_length_m is None:
        missing.append("actual unsupported length")
    if not design_input.end_restraint_condition:
        missing.append("end restraint condition")
    if not design_input.load_position:
        missing.append("load position relative to shear centre")
    if design_input.moment_gradient_factor is None:
        missing.append("verified moment-gradient factor C1")
    return missing


def _validate_ltb_lengths(design_input: DesignInput) -> None:
    for name, value in (("effective lateral unrestrained length", design_input.effective_lateral_unrestrained_length_m), ("actual unsupported length", design_input.actual_unsupported_length_m)):
        if value is not None and value <= 0:
            raise ValueError(f"{name} must be greater than zero.")
    if design_input.moment_gradient_factor is not None and design_input.moment_gradient_factor <= 0:
        raise ValueError("Moment-gradient factor C1 must be greater than zero.")


def _require_verified_section_properties(section: Section) -> None:
    """Prevent engineering calculations from consuming preliminary records."""
    if section.verification_status.lower() != "verified":
        raise ValueError(
            f"{section.designation} section properties are not verified; "
            "calculation is blocked until the database record is independently verified."
        )
    if not section.source:
        raise ValueError(f"{section.designation} section-property source is missing; calculation is blocked.")


def _ltb_capacity(section: Section, design_input: DesignInput, fy_mpa: float) -> tuple[float, float, float, float, float, float]:
    """Return Mcr, lambda_LT, chi_LT, fbd, Md_LT and beta_b.

    This is the Annex E E-1.1 doubly-symmetric, prismatic, shear-centre
    loading form of the Clause 8.2.2.1 elastic critical moment. The UI only
    permits this calculation when both ends are torsionally restrained and
    the loading is through the shear centre; other cases require the full
    Annex E method and are returned as NOT VERIFIED.
    """
    assert section.iy_cm4 is not None and section.it_cm4 is not None and section.iw_cm6 is not None
    assert design_input.effective_lateral_unrestrained_length_m is not None
    assert design_input.moment_gradient_factor is not None
    length_mm = design_input.effective_lateral_unrestrained_length_m * 1000.0
    iy_mm4 = section.iy_cm4 * 10_000.0
    it_mm4 = section.it_cm4 * 10_000.0
    iw_mm6 = section.iw_cm6 * 1_000_000_000_000.0
    c1 = design_input.moment_gradient_factor
    mcr_nmm = c1 * math.pi**2 * STEEL_E_MPA * iy_mm4 / length_mm**2 * math.sqrt(iw_mm6 / iy_mm4 + length_mm**2 * STEEL_G_MPA * it_mm4 / (math.pi**2 * STEEL_E_MPA * iy_mm4))
    mcr_kn_m = mcr_nmm / 1_000_000.0
    fcrb_mpa = mcr_nmm / (section.ze_cm3 * 1000.0)
    lambda_lt = math.sqrt(fy_mpa / fcrb_mpa)
    phi_lt = 0.5 * (1.0 + ROLLED_ALPHA_LT * (lambda_lt - 0.2) + lambda_lt**2)
    chi_lt = 1.0 / (phi_lt + math.sqrt(phi_lt**2 - lambda_lt**2))
    fbd_mpa = chi_lt * fy_mpa / GAMMA_M0
    beta_b = 1.0 if section.zp_cm3 / section.ze_cm3 >= 1.0 else section.ze_cm3 / section.zp_cm3
    md_kn_m = beta_b * section.zp_cm3 * fbd_mpa / 1000.0
    return mcr_kn_m, lambda_lt, chi_lt, fbd_mpa, md_kn_m, beta_b


def check_section(section: Section, design_input: DesignInput) -> SectionCheck:
    strengths = resolve_steel_strengths(section, design_input)
    # For the currently implemented uniform-strength bending expressions, use
    # the lower component yield value conservatively. Shear uses web yield.
    fy_mpa = min(strengths.fy_flange_mpa, strengths.fy_web_mpa)
    fyw_mpa = strengths.fy_web_mpa
    scalar_inputs = {
        "span": design_input.span_m,
        "imposed load": design_input.imposed_load_kn_m,
        "dead load": design_input.dead_load_kn_m,
        "steel yield strength": design_input.fy_mpa,
        "deflection divisor": design_input.deflection_divisor,
    }
    if design_input.fu_mpa is not None:
        scalar_inputs["steel ultimate tensile strength"] = design_input.fu_mpa
    for name, value in scalar_inputs.items():
        if not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number.")
    if design_input.span_m <= 0:
        raise ValueError("Beam span must be greater than zero.")
    if design_input.imposed_load_kn_m < 0 or design_input.dead_load_kn_m < 0:
        raise ValueError("Dead and imposed loads cannot be negative.")
    if design_input.fy_mpa <= 0:
        raise ValueError("Steel yield strength must be greater than zero.")
    if design_input.fu_mpa is not None and design_input.fu_mpa <= 0:
        raise ValueError("Steel ultimate tensile strength must be greater than zero when provided.")
    if design_input.deflection_divisor <= 0:
        raise ValueError("Deflection-limit divisor must be greater than zero.")
    if design_input.support_condition != "Simply Supported":
        raise ValueError("Only the project scope 'Simply Supported' is implemented.")
    if design_input.lateral_restraint not in {"Laterally Restrained", "Laterally Unrestrained"}:
        raise ValueError("Select a supported lateral restraint condition.")
    if design_input.restraint_declaration == "No":
        raise ValueError("LTB design is outside the current project scope when compression-flange restraint is declared No.")
    if design_input.restraint_declaration != "Yes":
        raise ValueError("Compression-flange restraint declaration is required; the application never assumes restraint automatically.")
    _require_verified_section_properties(section)
    _validate_ltb_lengths(design_input)

    span_mm = design_input.span_m * 1000.0
    self_weight = section.mass_kg_m * 9.81 / 1000.0
    service_load = design_input.dead_load_kn_m + design_input.imposed_load_kn_m + self_weight
    factored_load = GAMMA_F * service_load
    reaction = factored_load * design_input.span_m / 2.0
    moment = factored_load * design_input.span_m**2 / 8.0
    class_name, epsilon, flange_ratio, web_ratio, _, flange_class, web_class = classify_section(section, strengths.fy_flange_mpa, strengths.fy_web_mpa)
    epsilon_flange = math.sqrt(250.0 / strengths.fy_flange_mpa)

    web_shear_buckling_required = web_ratio > 67.0 * epsilon
    failed: list[str] = []
    unverified: list[str] = []
    if class_name == "Slender":
        failed.append("slender section outside current scope")
    if web_shear_buckling_required:
        unverified.append("Clause 8.4.2 shear-buckling branch required")

    # Clause 8.4.2 is not implemented in this restrained-beam release. Do not
    # expose the Clause 8.4.1 yielding expression as Vd when web buckling may
    # govern, because Clause 9.2 requires the governing shear strength.
    shear_area = section.h_mm * section.tw_mm
    shear_capacity: float | None = None
    shear_utilization: float | None = None
    high_shear = False
    shear_ratio: float | None = None
    if not web_shear_buckling_required:
        shear_capacity = shear_area * fyw_mpa / (math.sqrt(3.0) * GAMMA_M0) / 1000.0
        shear_utilization = reaction / shear_capacity
        shear_ratio = reaction / shear_capacity
        high_shear = reaction > 0.6 * shear_capacity and not math.isclose(reaction, 0.6 * shear_capacity, rel_tol=1e-9, abs_tol=1e-9)
        if shear_utilization > 1.0 or math.isclose(shear_utilization, 1.0, rel_tol=1e-9, abs_tol=1e-9):
            failed.append("shear strength")

    beta_b = 1.0 if class_name in {"Plastic", "Compact"} else section.ze_cm3 / section.zp_cm3
    # IS 800:2007 Clause 8.2.1.2: Md = beta_b*Zp*fy/gamma_m0,
    # limited to 1.2*Ze*fy/gamma_m0 for a simply supported beam.
    base_bending_capacity = min(beta_b * section.zp_cm3 * fy_mpa / GAMMA_M0, 1.2 * section.ze_cm3 * fy_mpa / GAMMA_M0) / 1000.0
    bending_capacity: float | None = None
    if high_shear and class_name in {"Plastic", "Compact"} and shear_capacity is not None:
        zfd_cm3 = section.zfd_cm3
        if (
            zfd_cm3 is None
            or section.zfd_verification_status.lower() != "verified"
            or not section.zfd_source.strip()
        ):
            # Clause 9.2.2(a) requires Mfd for the area excluding shear area.
            # Do not replace missing source-verified Zfd with nominal geometry.
            unverified.append("Clause 9.2.2(a) Mfd for area excluding shear area is not verified from the stored rolled-section properties")
            bending_step = CalculationStep(
                "High-shear bending capacity",
                "IS 800:2007 8.2.1.3, 9.2.1 and 9.2.2(a)",
                "Mdv requires verified Mfd for the area excluding Av",
                f"V={reaction:.3f} kN; Vd={shear_capacity:.3f} kN; V/Vd={shear_ratio:.3f}; Mfd=NOT VERIFIED",
                "NOT VERIFIED: Clause 9.2.2(a) bending interaction cannot be finalized without verified Mfd.",
                "No nominal-geometry estimate is used as a verified design strength.",
                status="NOT VERIFIED",
            )
        else:
            mfd_kn_m = zfd_cm3 * fy_mpa / GAMMA_M0 / 1000.0
            p = (2.0 * reaction / shear_capacity - 1.0) ** 2
            elastic_limit = 1.2 * section.ze_cm3 * fy_mpa / GAMMA_M0 / 1000.0
            bending_capacity = min(mfd_kn_m - p * (mfd_kn_m - elastic_limit), elastic_limit, base_bending_capacity)
            bending_step = CalculationStep(
                "High-shear bending capacity",
                "IS 800:2007 8.2.1.3, 9.2.1 and 9.2.2(a)",
                "Mdv = Mfd - p(Mfd - 1.2 Ze fy/gamma_m0), p = (2V/Vd - 1)^2",
                f"V={reaction:.3f} kN; Vd={shear_capacity:.3f} kN; V/Vd={shear_ratio:.3f}; fy={fy_mpa:g} MPa; fu={strengths.fu_mpa if strengths.fu_mpa is not None else 'not specified'} MPa (not used); Mfd={mfd_kn_m:.3f} kN.m; p={p:.3f}",
                f"Mdv={bending_capacity:.3f} kN.m; Mu={moment:.3f} kN.m",
                "Verified Zfd supplies Mfd; reduced capacity is capped at both the Clause 9.2.2 elastic limit and normal Md.",
                status="FAIL" if moment > bending_capacity else "PASS",
                utilization=moment / bending_capacity if bending_capacity > 0 else None,
            )
    elif high_shear and class_name == "Semi-compact" and shear_capacity is not None:
        # Clause 9.2.2(b) does not use the plastic/compact beta reduction.
        bending_capacity = section.ze_cm3 * fy_mpa / GAMMA_M0 / 1000.0
        bending_step = CalculationStep("High-shear bending capacity", "IS 800:2007 8.2.1.3, 9.2.1 and 9.2.2(b)", "Mdv = Ze fy/γm0", f"V={reaction:.3f} kN; Vd={shear_capacity:.3f} kN; V/Vd={shear_ratio:.3f}; Ze={section.ze_cm3:g} cm³; fy={fy_mpa:g} MPa; fu={strengths.fu_mpa if strengths.fu_mpa is not None else 'not specified'} MPa (not used)", f"Mdv={bending_capacity:.3f} kN·m; Mu={moment:.3f} kN·m", "Semi-compact sections use the Clause 9.2.2(b) expression; the plastic/compact beta equation is not applied.", status="PASS" if moment <= bending_capacity else "FAIL", utilization=moment / bending_capacity)
    else:
        bending_capacity = base_bending_capacity
        if web_shear_buckling_required:
            bending_capacity = None
            bending_step = CalculationStep("Bending capacity", "IS 800:2007 8.2.1.1 and 8.2.1.2", "Md requires the applicable web-buckling method", "Vd=NOT VERIFIED because Clause 8.4.2 is applicable", "NOT VERIFIED: normal bending strength cannot be finalized until the governing shear-buckling branch is implemented.", "Clause 8.2.1.1 web-buckling effects are not silently replaced with the yielding-only branch.", status="NOT VERIFIED")
        else:
            bending_step = CalculationStep("Bending capacity", "IS 800:2007 8.2.1.2", "Md = min(βb Zp fy/γm0, 1.2 Ze fy/γm0)", f"βb={beta_b:.3f}; Zp={section.zp_cm3:g} cm³; Ze={section.ze_cm3:g} cm³; fy={fy_mpa:g} MPa; fu={strengths.fu_mpa if strengths.fu_mpa is not None else 'not specified'} MPa (not used); V/Vd={shear_ratio:.3f}", f"Md={bending_capacity:.3f} kN·m; Mu={moment:.3f} kN·m", "V does not exceed 0.6Vd, so no Clause 9.2.2 bending reduction is applied.", status="PASS" if moment <= bending_capacity else "FAIL", utilization=moment / bending_capacity)
    bending_utilization = moment / bending_capacity if bending_capacity is not None and bending_capacity > 0 else None
    if bending_utilization is not None and bending_utilization > 1.0:
        failed.append("bending strength")

    ltb_capacity: float | None = None
    ltb_utilization: float | None = None
    if design_input.lateral_restraint == "Laterally Restrained":
        ltb_status = "ASSUMPTION"
        unverified.append(RESTRAINT_ASSUMPTION_NOTICE)
        ltb_step = CalculationStep("Lateral restraint assumption", "IS 800:2007 8.2.1", "Use the laterally supported branch only when the compression flange is adequately restrained", f"Condition={design_input.lateral_restraint}; verification={design_input.restraint_verification}", "ASSUMPTION — LTB CHECK NOT PERFORMED", "The compression flange is assumed restrained against lateral displacement and twist throughout the span; the application does not perform an LTB check.", status="ASSUMPTION")
    else:
        missing = _ltb_missing(section, design_input)
        if design_input.end_restraint_condition != "Torsionally restrained at both ends":
            missing.append("supported end-restraint case for the implemented Annex E form")
        if design_input.load_position != "Through shear centre":
            missing.append("shear-centre loading for the implemented Annex E form")
        if missing:
            ltb_status = "NOT VERIFIED"
            unverified.append("LTB missing: " + ", ".join(dict.fromkeys(missing)))
            ltb_step = CalculationStep("Lateral-torsional buckling", "IS 800:2007 8.2.2, 8.2.2.1 and Annex E E-1.1", "Mcr and Md_LT require verified Iy, It, Iw, LLT, end restraints and loading data", "Required LTB input/property set is incomplete", "NOT VERIFIED: " + ", ".join(dict.fromkeys(missing)), "The engine fails closed and cannot select a final unrestrained design from incomplete LTB data.", status="NOT VERIFIED")
        else:
            mcr, lambda_lt, chi_lt, fbd, ltb_capacity, _ = _ltb_capacity(section, design_input, fy_mpa)
            ltb_utilization = moment / ltb_capacity
            ltb_status = "PASS" if ltb_utilization <= 1.0 else "FAIL"
            if ltb_utilization > 1.0:
                failed.append("lateral-torsional buckling strength")
            ltb_step = CalculationStep("Lateral-torsional buckling", "IS 800:2007 8.2.2, 8.2.2.1 and Annex E E-1.1", "Mcr = C1 π² E Iy/L_LT² × √(Iw/Iy + L_LT² G It/(π² E Iy)); Md,LT = βb Zp χLT fy/γm0", f"C1={design_input.moment_gradient_factor:g}; LLT={design_input.effective_lateral_unrestrained_length_m:g} m; λLT={lambda_lt:.3f}; χLT={chi_lt:.3f}; fbd={fbd:.3f} MPa", f"Mcr={mcr:.3f} kN·m; Md,LT={ltb_capacity:.3f} kN·m; Mu/Md,LT={ltb_utilization:.3f}", "Calculation is limited to the verified doubly-symmetric, prismatic, shear-centre loading form.", status=ltb_status, utilization=ltb_utilization)

    deflection = 5.0 * service_load * span_mm**4 / (384.0 * STEEL_E_MPA * section.ixx_cm4 * 10_000.0)
    deflection_limit = span_mm / design_input.deflection_divisor
    deflection_utilization = deflection / deflection_limit
    if deflection_utilization > 1.0:
        failed.append("deflection")

    steps = [
        CalculationStep("Material strengths", "IS 800:2007 2.2.4.2, Table 1", "For E250 (Fe 410 W): fy by component thickness; fu=410 MPa", f"tf={section.tf_mm:g} mm => fy,flange={strengths.fy_flange_mpa:g} MPa; tw={section.tw_mm:g} mm => fy,web={strengths.fy_web_mpa:g} MPa; fu={strengths.fu_mpa if strengths.fu_mpa is not None else 'not specified'} MPa", "Resolved separately for the selected section; bending uses the lower component fy and shear uses web fy.", "The ultimate tensile strength is not substituted for yield strength.", status="INFO"),
        CalculationStep("Self-weight", "IS 800:2007 5.3.2.1; project database mass", "w_sw = m × g / 1000", f"{section.mass_kg_m:g} × 9.81 / 1000", f"{self_weight:.3f} kN/m", "Adds the trial section's characteristic self-weight."),
        CalculationStep("Service load", "IS 800:2007 3.2.1 and 5.6.1", "w = w_dead + w_imposed + w_sw", f"{design_input.dead_load_kn_m:g} + {design_input.imposed_load_kn_m:g} + {self_weight:.3f}", f"{service_load:.3f} kN/m", "Unfactored load for deflection."),
        CalculationStep("Factored load", "IS 800:2007 3.5.1(a), Table 4", "wu = 1.5(DL + LL)", f"1.5 × {service_load:.3f}", f"{factored_load:.3f} kN/m", "Strength combination."),
        CalculationStep("Design actions", "Simply supported beam statics", "Mu = wu L²/8; Vu = wu L/2", f"Mu={factored_load:.3f}×{design_input.span_m:g}²/8; Vu={factored_load:.3f}×{design_input.span_m:g}/2", f"Mu={moment:.3f} kN·m; Vu={reaction:.3f} kN", "Maximum actions for the UDL model."),
        CalculationStep("Section classification", "IS 800:2007 3.7.2, Table 2", "ε=√(250/fy); flange b/tf; web d/tw", f"ε={epsilon:.3f}; flange={flange_ratio:.3f} ({flange_class}); web={web_ratio:.3f} ({web_class})", class_name, "Least favourable element governs.", status="PASS" if class_name != "Slender" else "FAIL"),
        CalculationStep("Shear capacity", "IS 800:2007 8.4, 8.4.1 and 8.4.2", "Vd=Av fyw/(√3 γm0), Av=h tw only when web buckling is not applicable", f"Av={shear_area:.1f} mm²; fyw={fyw_mpa:g} MPa; fu={strengths.fu_mpa if strengths.fu_mpa is not None else 'not specified'} MPa (not used); V={reaction:.3f} kN; Vd={(f'{shear_capacity:.3f} kN' if shear_capacity is not None else 'NOT VERIFIED')}; V/Vd={(f'{shear_ratio:.3f}' if shear_ratio is not None else 'NOT VERIFIED')}; 0.6Vd={(f'{0.6*shear_capacity:.3f} kN' if shear_capacity is not None else 'NOT VERIFIED')}", f"{(f'{shear_capacity:.3f} kN' if shear_capacity is not None else 'NOT VERIFIED: Clause 8.4.2 shear-buckling branch required')}", "Clause 9.2 requires the governing web-yielding or web-buckling Vd before a high-shear ratio can be used.", status=("NOT VERIFIED" if web_shear_buckling_required else ("FAIL" if shear_utilization is not None and (shear_utilization > 1.0 or math.isclose(shear_utilization, 1.0, rel_tol=1e-9, abs_tol=1e-9)) else "PASS")), utilization=shear_utilization),
        bending_step,
        ltb_step,
        CalculationStep("Deflection", "IS 800:2007 5.6.1; E from 2.2.4.1(a)", "δ=5wL⁴/(384 E Ixx)", f"w={service_load:.3f} kN/m; Ixx={section.ixx_cm4:g} cm⁴; limit=L/{design_input.deflection_divisor:g}", f"δ={deflection:.3f} mm; limit={deflection_limit:.3f} mm; ratio={deflection_utilization:.3f}", "Serviceability uses unfactored load.", status="PASS" if deflection_utilization <= 1.0 else "FAIL", utilization=deflection_utilization),
    ]

    blocking_unverified = [item for item in unverified if item != RESTRAINT_ASSUMPTION_NOTICE]
    calculation_passed = not failed and not blocking_unverified and (design_input.lateral_restraint == "Laterally Restrained" or ltb_status == "PASS")
    # A verified failed applicable check must never be hidden by an
    # unverified item. Missing data is reported as NOT VERIFIED only when no
    # applicable engineering check has already failed.
    if failed:
        overall_status = "FAIL"
    elif section.verification_status.lower() != "verified":
        overall_status = "NOT VERIFIED"
    elif unverified:
        restraint_only = unverified == [RESTRAINT_ASSUMPTION_NOTICE]
        overall_status = RESTRAINT_ASSUMPTION_STATUS if restraint_only else "NOT VERIFIED"
    else:
        overall_status = "PASS"
    strict_passed = overall_status == "PASS" and calculation_passed
    return SectionCheck(section, strict_passed, overall_status, calculation_passed, service_load, factored_load, reaction, moment, reaction, class_name, shear_capacity, bending_capacity, ltb_capacity, deflection, deflection_limit, shear_utilization, bending_utilization, ltb_utilization, deflection_utilization, ltb_status, tuple(failed), tuple(unverified), tuple(steps), strengths.fy_flange_mpa, strengths.fy_web_mpa, strengths.fu_mpa)


def select_lightest_section(sections: list[Section], design_input: DesignInput) -> tuple[SectionCheck | None, list[CandidateScanEntry]]:
    """Scan every section independently and retain its own status/reason."""
    entries: list[CandidateScanEntry] = []
    for section in sections:
        try:
            check = check_section(section, design_input)
        except ValueError as error:
            strengths = resolve_steel_strengths(section, design_input)
            entries.append(CandidateScanEntry(section, "NOT VERIFIED", str(error), None, strengths.fy_flange_mpa, strengths.fy_web_mpa, strengths.fu_mpa))
            continue
        reasons = tuple(dict.fromkeys(check.failed_checks + check.unverified_checks))
        entries.append(CandidateScanEntry(
            section=section,
            overall_status=check.overall_status,
            reason="; ".join(reasons) if reasons else "All applicable supported checks passed.",
            check=check,
            fy_flange_mpa=check.fy_flange_mpa,
            fy_web_mpa=check.fy_web_mpa,
            fu_mpa=check.fu_mpa,
        ))
    eligible = (lambda check: check.passed) if design_input.lateral_restraint == "Laterally Unrestrained" else (lambda check: check.calculation_passed)
    passing_checks = [entry.check for entry in entries if entry.check is not None and eligible(entry.check)]
    recommendation = min(passing_checks, key=lambda check: check.section.mass_kg_m, default=None)
    return recommendation, entries


def candidate_scan_row(candidate: SectionCheck | CandidateScanEntry) -> dict[str, object]:
    """Format a scan row from either supported result shape using real fields."""
    if isinstance(candidate, SectionCheck):
        check: SectionCheck | None = candidate
        section = candidate.section
        status = candidate.overall_status
        blocking_unverified = tuple(item for item in candidate.unverified_checks if item != RESTRAINT_ASSUMPTION_NOTICE)
        reasons = tuple(dict.fromkeys(candidate.failed_checks + blocking_unverified))
        reason = "; ".join(reasons) if reasons else "All applicable supported checks passed."
    else:
        check = candidate.check
        section = candidate.section
        status = candidate.overall_status
        reason = candidate.reason
    fy_flange_mpa = check.fy_flange_mpa if check else candidate.fy_flange_mpa if isinstance(candidate, CandidateScanEntry) else None
    fy_web_mpa = check.fy_web_mpa if check else candidate.fy_web_mpa if isinstance(candidate, CandidateScanEntry) else None
    fu_mpa = check.fu_mpa if check else candidate.fu_mpa if isinstance(candidate, CandidateScanEntry) else None
    if check is not None and check.calculation_passed and check.overall_status == RESTRAINT_ASSUMPTION_STATUS:
        status = "PASS – restraint assumed"
        reason = ""
    elif check is not None and check.failed_checks:
        blocking_unverified = tuple(item for item in check.unverified_checks if item != RESTRAINT_ASSUMPTION_NOTICE)
        failure_reasons = tuple(dict.fromkeys(check.failed_checks + blocking_unverified))
        reason = "; ".join(failure_reasons)
    return {
        "Section": section.designation,
        "fy,flange (MPa)": f"{fy_flange_mpa:g}" if fy_flange_mpa is not None else "—",
        "fy,web (MPa)": f"{fy_web_mpa:g}" if fy_web_mpa is not None else "—",
        "fu (MPa)": f"{fu_mpa:g}" if fu_mpa is not None else "not specified",
        "Mass (kg/m)": section.mass_kg_m,
        "Mu (kN·m)": f"{check.moment_kn_m:.3f}" if check else "—",
        "Md (kN·m)": f"{check.bending_capacity_kn_m:.3f}" if check and check.bending_capacity_kn_m is not None else "—",
        "Md,LT (kN·m)": f"{check.ltb_capacity_kn_m:.3f}" if check and check.ltb_capacity_kn_m is not None else "—",
        "Vu/Vd": f"{check.shear_utilization:.3f}" if check and check.shear_utilization is not None else "—",
        "Status / reason": f"{status}: {reason}" if reason else status,
    }


def governing_design_utilization(check: SectionCheck) -> tuple[str, float]:
    """Return the largest utilization among applicable evaluated design checks."""
    utilizations = [
        ("Shear", check.shear_utilization),
        ("Bending", check.bending_utilization),
        ("Deflection", check.deflection_utilization),
    ]
    if check.ltb_status in {"PASS", "FAIL"}:
        utilizations.append(("LTB", check.ltb_utilization))
    available = [(name, value) for name, value in utilizations if value is not None]
    return max(available, key=lambda item: item[1])
