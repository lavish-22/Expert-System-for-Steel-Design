"""User interface for the laterally restrained ISMB beam workflow."""

import streamlit as st

from calculations.beam_design import (
    RESTRAINT_ASSUMPTION_NOTICE,
    RESTRAINT_ASSUMPTION_STATUS,
    DesignInput,
    candidate_scan_row,
    governing_design_utilization,
    select_lightest_section,
)
from calculations.section_database import SectionDatabaseError, load_sections
from reports.beam_report import render_beam_pdf, render_beam_report
from ui import apply_theme, render_brand_header, render_footer


apply_theme()
render_brand_header("Beam Design", "Simply supported beam under a uniformly distributed imposed load")
st.info("Production section properties are verified against IS 808:2021, Table 1 – Medium Flange Beams. The beam checks use design provisions attributed to IS 800:2007 and remain subject to the application’s stated scope and limitations; verified section properties do not establish full code compliance.")

with st.container(border=True):
    st.markdown("### Beam parameters")
    st.caption("Enter the actions, material grade and serviceability limit.")
    beam_columns = st.columns(2, gap="large")
    with beam_columns[0]:
        span = st.number_input("Beam Span (m)", min_value=0.0, value=0.0, step=0.1, help="Required positive value.")
        steel_grade = st.selectbox("Steel Grade (MPa)", ["Select steel grade", "Fe 250", "Fe 345", "Fe 410"])
    with beam_columns[1]:
        imposed_load = st.number_input("Imposed Uniformly Distributed Load (kN/m)", min_value=0.0, value=0.0, step=0.1, help="Required positive value.")
        deflection_limit = st.selectbox("Deflection Limit", ["Select deflection limit", "L/250", "L/300", "L/325", "L/360"])
    dead_load = st.number_input("Additional Dead Load excluding beam self-weight (kN/m)", min_value=0.0, value=0.0, step=0.1, help="Enter 0 when no external dead load is present. Self-weight is added automatically.")

with st.container(border=True):
    st.markdown("### Design conditions")
    st.caption("This release is limited to simply supported, laterally restrained beams.")
    condition_columns = st.columns(2, gap="large")
    with condition_columns[0]:
        support_condition = st.selectbox("Support Condition", ["Simply Supported"])
        st.selectbox("Section Database", ["ISMB 100 to ISMB 600"])
    with condition_columns[1]:
        st.markdown("**Lateral restraint assumption**")
        restraint_declaration = st.selectbox(
            "Is the compression flange adequately restrained against lateral displacement and twist throughout the beam span?",
            ["Select an option", "Yes", "No"],
            help="Adequate restraint means the compression flange has positive lateral restraint against displacement along the span and sufficient torsional restraint, including appropriate support restraint. A declaration is not an independent verification of stiffness, spacing or force capacity.",
        )
        st.info("If Yes, the restrained beam checks can proceed, subject to verified section data. If No, the application stops final selection because LTB design is outside the current project scope.")

lateral_restraint = "Laterally Restrained"
restraint_verification = "User declaration; engineering restraint not independently verified"

st.markdown("### Section database")
try:
    sections = load_sections()
except SectionDatabaseError as error:
    sections = []
    st.error(f"Section database could not be loaded: {error}")
else:
    with st.container(border=True):
        st.caption("Relevant restrained-beam section properties are shown below. Backend LTB-only fields are preserved but excluded from this user-facing workflow.")
        st.success("Section properties: VERIFIED against IS 808:2021, Table 1 – Medium Flange Beams. Design calculations reference IS 800:2007 provisions separately; this does not certify full IS 800:2007 compliance.")
        summary_columns = st.columns(3, gap="medium")
        summary_columns[0].metric("Available sections", len(sections))
        summary_columns[1].metric("Section range", f"{sections[0].designation}–{sections[-1].designation}")
        summary_columns[2].metric("Sort order", "Mass / metre")
        search_query = st.text_input("Search section database", placeholder="Search by designation, e.g. ISMB 300")
        filtered_sections = [section for section in sections if search_query.strip().lower() in section.designation.lower()]
        if not filtered_sections:
            st.warning("No sections match the current search.")
        else:
            selected_designation = st.selectbox("Inspect section", [section.designation for section in filtered_sections])
            selected_section = next(section for section in filtered_sections if section.designation == selected_designation)
            properties = st.columns(3, gap="medium")
            properties[0].metric("Designation", selected_section.designation)
            properties[0].metric("Dimensions (h × b)", f"{selected_section.h_mm:g} × {selected_section.b_mm:g} mm")
            properties[1].metric("Thickness (tf × tw)", f"{selected_section.tf_mm:g} × {selected_section.tw_mm:g} mm")
            properties[1].metric("Mass", f"{selected_section.mass_kg_m:g} kg/m")
            properties[1].caption(f"Area: {selected_section.area_cm2:g} cm²")
            properties[2].metric("Ixx", f"{selected_section.ixx_cm4:g} cm⁴")
            properties[2].caption(f"Ze: {selected_section.ze_cm3:g} cm³; Zp: {selected_section.zp_cm3:g} cm³")
            st.dataframe([section.as_display_dict() for section in filtered_sections], width="stretch", hide_index=True)
            with st.expander("Data Verification Details"):
                verification_rows = [
                    {"Property": property_name, "Status": selected_section.verification_status, "Source": selected_section.source}
                    for property_name in ("h", "b", "tf", "tw", "Mass", "Area", "Ixx", "Ze", "Zp")
                ]
                st.dataframe(verification_rows, width="stretch", hide_index=True)
                st.caption("The displayed production properties are source-verified against IS 808:2021 Table 1. LTB implementation and structural restraint verification remain outside this restrained-beam release.")

st.markdown("### Input validation")
submitted = st.button("Validate Inputs", type="primary", width="content")

if submitted:
    errors = []
    if span <= 0: errors.append("Beam Span must be greater than zero (m).")
    if imposed_load <= 0: errors.append("Imposed Uniformly Distributed Load must be greater than zero (kN/m).")
    if steel_grade == "Select steel grade": errors.append("Steel Grade is required.")
    if deflection_limit == "Select deflection limit": errors.append("Deflection Limit is required.")
    if restraint_declaration == "Select an option": errors.append("Compression-flange restraint declaration is required.")
    if errors:
        for error in errors: st.error(error)
    elif restraint_declaration == "No":
        st.warning("Final design selection stopped: the compression flange was declared inadequately restrained. Lateral-torsional buckling design is outside the current project scope.")
    elif not sections:
        st.error("No section database is available, so the calculation cannot run.")
    else:
        # Fe 410 is the IS 2062 E250 (Fe 410 W) designation: fy is
        # thickness-dependent (Table 1), while fu is 410 MPa.
        fy = {"Fe 250": 250.0, "Fe 345": 345.0, "Fe 410": 250.0}[steel_grade]
        fu = 410.0 if steel_grade in {"Fe 250", "Fe 410"} else None
        divisor = float(deflection_limit.split("/")[1])
        inputs = DesignInput(
            float(span), float(imposed_load), fy, divisor, float(dead_load), support_condition,
            lateral_restraint, restraint_verification, restraint_declaration,
            fu_mpa=fu, material_grade=steel_grade,
        )
        try:
            recommendation, checks = select_lightest_section(sections, inputs)
        except ValueError as error:
            st.error(str(error))
            recommendation, checks = None, []
        st.markdown("### Design result")
        if recommendation is None:
            st.error("No candidate cleared all supported design checks. The section database status is separate; see the per-section candidate reasons below.")
            result = None
        else:
            result = recommendation
            st.markdown(f"### RECOMMENDED – {result.section.designation}")
            if result.overall_status == RESTRAINT_ASSUMPTION_STATUS:
                st.warning(RESTRAINT_ASSUMPTION_NOTICE)
            else:
                st.info(f"Overall design status: {result.overall_status}.")
            st.info("Section properties verified against IS 808:2021, Table 1 – Medium Flange Beams.")
            st.info("Design checks based on IS 800:2007.")
            st.warning("This recommendation is based on the stated design assumptions and implemented IS 800:2007 design checks. For actual construction or fabrication, obtain independent verification and approval from a qualified structural engineer.")
        if result is not None:
            governing_check, governing_utilization = governing_design_utilization(result)
            metrics = st.columns(5, gap="medium")
            metrics[0].metric("Overall status", result.overall_status)
            metrics[1].metric("Mass", f"{result.section.mass_kg_m:.2f} kg/m")
            metrics[2].metric("Design utilisation", f"{governing_utilization:.2f} ({governing_check})")
            metrics[3].metric("Design moment", f"{result.moment_kn_m:.2f} kN·m")
            metrics[4].metric("Design shear", f"{result.shear_kn:.2f} kN")
            st.download_button(
                "Download PDF Report",
                data=render_beam_pdf(result, inputs),
                file_name=f"Steel_Design_Pro_{result.section.designation.replace(' ', '_')}_Calculation_Report.pdf",
                mime="application/pdf",
                key="download_beam_pdf",
                on_click="ignore",
                width="content",
            )
            st.markdown("### Calculation trace")
            for step in result.steps:
                with st.expander(f"{step.title} · {step.status}", expanded=step.title in {"Design actions", "Bending capacity", "High-shear bending capacity", "Lateral-torsional buckling"}):
                    st.markdown(f"**Clause:** {step.clause}")
                    st.markdown(f"**Formula:** `{step.formula}`")
                    st.markdown(f"**Substitution:** `{step.substitution}`")
                    st.markdown(f"**Result:** {step.result}")
                    st.caption(step.significance)
        st.markdown("### Candidate scan")
        st.dataframe([candidate_scan_row(candidate) for candidate in checks], width="stretch", hide_index=True)
render_footer()
