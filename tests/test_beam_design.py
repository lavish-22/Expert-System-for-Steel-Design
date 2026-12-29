import unittest
from dataclasses import replace
from io import BytesIO

from pypdf import PdfReader

from calculations.beam_design import (
    RESTRAINT_ASSUMPTION_NOTICE,
    RESTRAINT_ASSUMPTION_STATUS,
    DesignInput,
    candidate_scan_row,
    check_section,
    classify_section,
    governing_design_utilization,
    resolve_steel_strengths,
    select_lightest_section,
)
from calculations.section_database import load_sections
from reports.beam_report import render_beam_pdf, render_beam_report


class BeamDesignBranchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw_sections = load_sections()
        # These fixtures isolate the calculation engine from production provenance
        # gating while retaining the IS 808:2021 section values.
        cls.sections = [replace(section, verification_status="verified", source="verified test fixture") for section in raw_sections]

    def test_fe410_page_constructor_does_not_pass_unsupported_fu_keyword(self):
        # Mirrors the page constructor call; fu is resolved from material_grade.
        inputs = DesignInput(
            5.0,
            25.0,
            250.0,
            300.0,
            0.0,
            "Simply Supported",
            "Laterally Restrained",
            "User declaration",
            "Yes",
            material_grade="Fe 410",
        )
        self.assertEqual(inputs.fy_mpa, 250.0)
        self.assertEqual(inputs.material_grade, "Fe 410")
        strengths = resolve_steel_strengths(self.sections[0], inputs)
        self.assertEqual((strengths.fy_flange_mpa, strengths.fy_web_mpa, strengths.fu_mpa), (250.0, 250.0, 410.0))

    def test_fe410_material_resolves_fy_and_fu_separately_by_thickness(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        inputs = DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes", material_grade="Fe 410")
        strengths = resolve_steel_strengths(section, inputs)
        self.assertEqual((strengths.fy_flange_mpa, strengths.fy_web_mpa, strengths.fu_mpa), (250.0, 250.0, 410.0))

        thick_section = replace(section, tf_mm=25.0, tw_mm=45.0)
        thick_strengths = resolve_steel_strengths(thick_section, inputs)
        self.assertEqual((thick_strengths.fy_flange_mpa, thick_strengths.fy_web_mpa, thick_strengths.fu_mpa), (240.0, 230.0, 410.0))
        thick_result = check_section(thick_section, inputs)
        self.assertAlmostEqual(thick_result.shear_capacity_kn, thick_section.h_mm * thick_section.tw_mm * 230.0 / ((3.0 ** 0.5) * 1.10) / 1000.0, places=9)
        self.assertAlmostEqual(thick_result.bending_capacity_kn_m, min(thick_section.zp_cm3 * 230.0 / 1.10, 1.2 * thick_section.ze_cm3 * 230.0 / 1.10) / 1000.0, places=9)

    def test_fe250_grade_constructor_flow_keeps_ultimate_strength_separate(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        inputs = DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes", material_grade="Fe 250")
        result = check_section(section, inputs)
        self.assertEqual((result.fy_flange_mpa, result.fy_web_mpa, result.fu_mpa), (250.0, 250.0, 410.0))

    def test_fe410_live_trace_candidate_scan_and_reports_keep_fy_distinct_from_fu(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        inputs = DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes", fu_mpa=410.0, material_grade="Fe 410")
        result = check_section(section, inputs)
        trace = "\n".join(f"{step.title}: {step.substitution}; {step.result}" for step in result.steps)
        self.assertIn("fy,flange=250 MPa", trace)
        self.assertIn("fy,web=250 MPa", trace)
        self.assertIn("fu=410.0 MPa", trace)
        self.assertAlmostEqual(result.shear_capacity_kn, section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0, places=9)
        self.assertAlmostEqual(result.bending_capacity_kn_m, min(section.zp_cm3 * 250.0 / 1.10, 1.2 * section.ze_cm3 * 250.0 / 1.10) / 1000.0, places=9)

        _, candidates = select_lightest_section(self.sections, inputs)
        row = candidate_scan_row(next(entry for entry in candidates if entry.section.designation == section.designation))
        self.assertEqual((row["fy,flange (MPa)"], row["fy,web (MPa)"], row["fu (MPa)"]), ("250", "250", "410"))

        markdown = render_beam_report(result, inputs)
        pdf_text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(render_beam_pdf(result, inputs))).pages)
        self.assertIn("fy,flange = 250 MPa; fy,web = 250 MPa; fu = 410 MPa", markdown)
        self.assertIn("fy,flange = 250 MPa; fy,web = 250 MPa; fu = 410 MPa", " ".join(pdf_text.split()))

    def test_production_section_uses_is808_verified_record(self):
        section = load_sections()[0]
        self.assertEqual(section.verification_status, "VERIFIED")
        result = check_section(section, DesignInput(5.0, 0.1, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertTrue(result.calculation_passed)
        report = render_beam_report(result, DesignInput(5.0, 0.1, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertIn("IS 808:2021, Table 1 – Medium Flange Beams", report)
        self.assertIn("does not claim full IS 800:2007 compliance", report)

    def test_restraint_declaration_is_mandatory(self):
        with self.assertRaisesRegex(ValueError, "declaration is required"):
            check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0))

    def test_no_restraint_stops_design_for_current_scope(self):
        with self.assertRaisesRegex(ValueError, "LTB design is outside"):
            check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="No"))

    def test_invalid_load_and_design_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "cannot be negative"):
            check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0, dead_load_kn_m=-0.1, restraint_declaration="Yes"))
        with self.assertRaisesRegex(ValueError, "yield strength must be greater"):
            check_section(self.sections[0], DesignInput(5.0, 25.0, 0.0, 300.0, restraint_declaration="Yes"))
        with self.assertRaisesRegex(ValueError, "ultimate tensile strength must be greater"):
            check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes", fu_mpa=0.0))

    def test_report_contains_restraint_declaration_and_assumption(self):
        result = check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes"))
        report = render_beam_report(result, DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertIn("Compression-flange restraint declaration: Yes", report)
        self.assertIn("assumed adequately restrained against lateral displacement and twist", report)
        self.assertNotIn("LTB status: PASS", report)

    def test_laterally_restrained_selection_preserves_benchmark(self):
        inputs = DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes")
        result, checks = select_lightest_section(self.sections, inputs)
        self.assertIsNotNone(result)
        self.assertEqual(result.section.designation, "ISMB 300")
        self.assertTrue(result.calculation_passed)
        self.assertEqual(result.overall_status, RESTRAINT_ASSUMPTION_STATUS)
        self.assertFalse(result.passed)
        self.assertTrue(all(check.check is None or not check.check.calculation_passed for check in checks[:7]))
        selected_row = next(entry for entry in checks if entry.section.designation == result.section.designation)
        self.assertEqual(selected_row.overall_status, result.overall_status)
        self.assertIn(RESTRAINT_ASSUMPTION_NOTICE, selected_row.reason)
        self.assertEqual(candidate_scan_row(selected_row)["Status / reason"], "PASS – restraint assumed")
        self.assertFalse(result.failed_checks)
        self.assertEqual(result.unverified_checks, (RESTRAINT_ASSUMPTION_NOTICE,))
        governing_check, governing_utilization = governing_design_utilization(result)
        self.assertEqual(governing_check, "Bending")
        markdown = render_beam_report(result, inputs)
        pdf_text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(render_beam_pdf(result, inputs))).pages)
        normalized_pdf_text = " ".join(pdf_text.split()).replace(" – ", " - ")
        self.assertIn(f"Overall status: {RESTRAINT_ASSUMPTION_STATUS}", markdown)
        self.assertIn(f"Overall status: {RESTRAINT_ASSUMPTION_STATUS.replace(' – ', ' - ')}", normalized_pdf_text)
        self.assertIn(RESTRAINT_ASSUMPTION_NOTICE, markdown)
        self.assertIn(RESTRAINT_ASSUMPTION_NOTICE, normalized_pdf_text)
        recommendation = f"RECOMMENDED – {result.section.designation}"
        self.assertIn(recommendation, markdown)
        self.assertIn(recommendation.replace(" – ", " - "), normalized_pdf_text)
        self.assertIn(f"Mass: {result.section.mass_kg_m:.2f} kg/m", markdown)
        self.assertIn(f"Governing design utilisation: {governing_utilization:.2f} ({governing_check})", markdown)
        self.assertIn(f"Governing design utilisation: {governing_utilization:.2f} ({governing_check})", pdf_text)
        self.assertIn("Section properties verified against IS 808:2021, Table 1 – Medium Flange Beams.", markdown)
        self.assertIn("Design calculations reference provisions attributed to IS 800:2007.", markdown)
        disclaimer = "This recommendation is based on the stated design assumptions and implemented IS 800:2007 design checks. For actual construction or fabrication, obtain independent verification and approval from a qualified structural engineer."
        self.assertIn(disclaimer, markdown)
        self.assertIn(disclaimer, normalized_pdf_text)

    def test_candidate_scan_is_independent_when_one_section_is_unverified(self):
        sections = [replace(section, verification_status="UNVERIFIED") if section.designation == "ISMB 100" else section for section in load_sections()]
        result, entries = select_lightest_section(sections, DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertEqual(len(entries), 14)
        unavailable = next(entry for entry in entries if entry.section.designation == "ISMB 100")
        self.assertEqual(unavailable.overall_status, "NOT VERIFIED")
        self.assertIsNone(unavailable.check)
        self.assertIn("section properties are not verified", unavailable.reason)
        self.assertIsNotNone(result)
        self.assertEqual(result.section.designation, "ISMB 300")
        selected = next(entry for entry in entries if entry.section.designation == "ISMB 300")
        self.assertEqual(candidate_scan_row(selected)["Status / reason"], "PASS – restraint assumed")

    def test_lightest_passing_section_is_selected_independent_of_input_order(self):
        result, _ = select_lightest_section(
            list(reversed(self.sections)),
            DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes"),
        )
        self.assertIsNotNone(result)
        self.assertEqual(result.section.designation, "ISMB 300")
        self.assertTrue(result.calculation_passed)
        self.assertFalse(result.failed_checks)

    def test_no_section_is_recommended_when_every_candidate_fails(self):
        result, entries = select_lightest_section(
            self.sections,
            DesignInput(5.0, 500.0, 250.0, 300.0, restraint_declaration="Yes"),
        )
        self.assertIsNone(result)
        self.assertEqual(len(entries), len(self.sections))
        self.assertTrue(all(entry.check is None or not entry.check.calculation_passed for entry in entries))
        failed = next(entry for entry in entries if entry.check is not None and entry.check.failed_checks)
        failed_row_status = candidate_scan_row(failed)["Status / reason"]
        self.assertTrue(failed_row_status.startswith("FAIL: "))
        self.assertIn(failed.check.failed_checks[0], failed_row_status)

    def test_no_restraint_declaration_produces_no_recommendation(self):
        result, entries = select_lightest_section(
            self.sections,
            DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="No"),
        )
        self.assertIsNone(result)
        self.assertTrue(all(entry.overall_status == "NOT VERIFIED" for entry in entries))

    def test_candidate_scan_row_accepts_section_check_without_nested_check_attribute(self):
        result = check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes"))
        row = candidate_scan_row(result)
        self.assertEqual(row["Section"], result.section.designation)
        self.assertEqual(row["Status / reason"].split(":", 1)[0], result.overall_status)
        self.assertEqual(row["Mu (kN·m)"], f"{result.moment_kn_m:.3f}")

    def test_classification_uses_clear_flange_outstand(self):
        section = self.sections[0]
        _, _, flange_ratio, _, _, _, _ = classify_section(section, 250.0)
        self.assertAlmostEqual(flange_ratio, ((section.b_mm - section.tw_mm) / 2.0) / section.tf_mm)

    def test_laterally_unrestrained_selection_fails_closed_when_properties_missing(self):
        inputs = DesignInput(5.0, 25.0, 250.0, 300.0, lateral_restraint="Laterally Unrestrained", restraint_declaration="Yes", effective_lateral_unrestrained_length_m=5.0, actual_unsupported_length_m=5.0, end_restraint_condition="Torsionally restrained at both ends", load_position="Through shear centre", moment_gradient_factor=1.0)
        result, checks = select_lightest_section(self.sections, inputs)
        self.assertIsNone(result)
        self.assertEqual(len(checks), 14)
        entry = next(item for item in checks if item.section.designation == "ISMB 300")
        self.assertIsNotNone(entry.check)
        self.assertEqual(entry.check.ltb_status, "NOT VERIFIED")
        self.assertIn("verified LTB property status", " ".join(entry.check.unverified_checks))
        self.assertEqual(entry.overall_status, "NOT VERIFIED")

    def test_missing_ltb_inputs_are_reported(self):
        section = self.sections[0]
        result = check_section(section, DesignInput(5.0, 25.0, 250.0, 300.0, lateral_restraint="Laterally Unrestrained", restraint_declaration="Yes"))
        self.assertEqual(result.ltb_status, "NOT VERIFIED")
        self.assertIn("effective lateral unrestrained length", " ".join(result.unverified_checks))
        self.assertFalse(result.passed)

    def test_invalid_unsupported_length_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "actual unsupported length"):
            check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0, lateral_restraint="Laterally Unrestrained", restraint_declaration="Yes", effective_lateral_unrestrained_length_m=5.0, actual_unsupported_length_m=0.0))

    def test_missing_end_restraint_information_is_not_verified(self):
        result = check_section(self.sections[0], DesignInput(5.0, 25.0, 250.0, 300.0, lateral_restraint="Laterally Unrestrained", restraint_declaration="Yes", effective_lateral_unrestrained_length_m=5.0, actual_unsupported_length_m=5.0, load_position="Through shear centre", moment_gradient_factor=1.0))
        self.assertEqual(result.ltb_status, "NOT VERIFIED")
        self.assertIn("end restraint condition", " ".join(result.unverified_checks))

    def test_high_shear_uses_reduction_branch(self):
        result = check_section(self.sections[0], DesignInput(5.0, 10.0, 250.0, 300.0, restraint_declaration="Yes"))
        step = next(step for step in result.steps if step.title == "High-shear bending capacity")
        self.assertIn("9.2.2", step.clause)
        self.assertIsNone(result.bending_capacity_kn_m)
        self.assertEqual(step.status, "NOT VERIFIED")
        self.assertIn("Mfd=NOT VERIFIED", step.substitution)

    def test_shear_ratio_below_point_six_has_no_reduction(self):
        result = check_section(self.sections[0], DesignInput(5.0, 5.0, 250.0, 300.0, restraint_declaration="Yes"))
        step = next(step for step in result.steps if step.title == "Bending capacity")
        self.assertNotIn("9.2.2", step.clause)
        self.assertNotIn("Clause 9.2.2", " ".join(result.unverified_checks))

    def test_shear_ratio_equal_to_point_six_has_no_reduction(self):
        section = self.sections[0]
        shear_capacity = section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0
        service_load = (2.0 * 0.6 * shear_capacity / 5.0) / 1.5
        imposed_load = service_load - section.mass_kg_m * 9.81 / 1000.0
        result = check_section(section, DesignInput(5.0, imposed_load, 250.0, 300.0, restraint_declaration="Yes"))
        step = next(step for step in result.steps if step.title == "Bending capacity")
        self.assertNotIn("9.2.2", step.clause)

    def test_high_shear_compact_bending_fails_closed_without_verified_mfd(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        shear_capacity = section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0
        service_load = (2.0 * 0.75 * shear_capacity / 1.0) / 1.5
        imposed_load = service_load - section.mass_kg_m * 9.81 / 1000.0
        result = check_section(section, DesignInput(1.0, imposed_load, 250.0, 300.0, restraint_declaration="Yes"))
        step = next(step for step in result.steps if step.title == "High-shear bending capacity")
        self.assertIsNone(result.bending_capacity_kn_m)
        self.assertEqual(step.status, "NOT VERIFIED")
        self.assertIn("Mfd", " ".join(result.unverified_checks))
        self.assertEqual(result.overall_status, "NOT VERIFIED")

    def test_high_shear_compact_does_not_publish_an_unverified_mfd_estimate(self):
        section = self.sections[0]
        result = check_section(section, DesignInput(5.0, 10.0, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertIsNone(result.bending_capacity_kn_m)
        self.assertTrue(any("Clause 9.2.2(a) Mfd" in item for item in result.unverified_checks))

    def test_high_shear_compact_uses_only_explicitly_verified_zfd(self):
        section = replace(
            next(item for item in self.sections if item.designation == "ISMB 300"),
            zfd_cm3=900.0,
            zfd_verification_status="verified",
            zfd_source="test-only verified Zfd fixture",
        )
        shear_capacity = section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0
        service_load = (2.0 * 0.75 * shear_capacity / 1.0) / 1.5
        imposed_load = service_load - section.mass_kg_m * 9.81 / 1000.0
        result = check_section(section, DesignInput(1.0, imposed_load, 250.0, 300.0, restraint_declaration="Yes", fu_mpa=410.0, material_grade="Fe 410"))

        step = next(step for step in result.steps if step.title == "High-shear bending capacity")
        mfd = section.zfd_cm3 * 250.0 / 1.10 / 1000.0
        p = (2.0 * result.shear_kn / result.shear_capacity_kn - 1.0) ** 2
        elastic_limit = 1.2 * section.ze_cm3 * 250.0 / 1.10 / 1000.0
        normal_md = min(section.zp_cm3 * 250.0 / 1.10, 1.2 * section.ze_cm3 * 250.0 / 1.10) / 1000.0
        expected = min(mfd - p * (mfd - elastic_limit), elastic_limit, normal_md)

        self.assertEqual(step.status, "PASS")
        self.assertAlmostEqual(result.bending_capacity_kn_m, expected, places=9)
        self.assertNotAlmostEqual(
            result.bending_capacity_kn_m,
            min(
                mfd * 410.0 / 250.0 - p * (mfd * 410.0 / 250.0 - elastic_limit * 410.0 / 250.0),
                elastic_limit * 410.0 / 250.0,
                normal_md * 410.0 / 250.0,
            ),
            places=6,
        )
        self.assertFalse(any("Clause 9.2.2(a) Mfd" in item for item in result.unverified_checks))
        self.assertEqual(result.overall_status, RESTRAINT_ASSUMPTION_STATUS)

    def test_ismb300_controlled_high_shear_reduction(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        shear_capacity = section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0
        target_shear = 0.75 * shear_capacity
        service_load = (2.0 * target_shear / 5.0) / 1.5
        imposed_load = service_load - section.mass_kg_m * 9.81 / 1000.0
        result = check_section(section, DesignInput(5.0, imposed_load, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertAlmostEqual(result.shear_kn / result.shear_capacity_kn, 0.75, places=9)
        self.assertIsNone(result.bending_capacity_kn_m)
        self.assertEqual(next(step for step in result.steps if step.title == "High-shear bending capacity").status, "NOT VERIFIED")
        self.assertIn("9.2.2(a)", next(step for step in result.steps if step.title == "High-shear bending capacity").clause)
        self.assertEqual(result.overall_status, "FAIL")

    def test_ismb300_normal_shear_does_not_reduce_bending(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        result = check_section(section, DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes", fu_mpa=410.0))
        normal_md = min(section.zp_cm3 * 250.0 / 1.10, 1.2 * section.ze_cm3 * 250.0 / 1.10) / 1000.0
        self.assertLessEqual(result.shear_kn, 0.6 * result.shear_capacity_kn)
        self.assertAlmostEqual(result.bending_capacity_kn_m, normal_md, places=6)
        self.assertNotAlmostEqual(
            result.bending_capacity_kn_m,
            min(section.zp_cm3 * 410.0 / 1.10, 1.2 * section.ze_cm3 * 410.0 / 1.10) / 1000.0,
            places=6,
        )
        expected_vd = section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0
        self.assertAlmostEqual(result.shear_capacity_kn, expected_vd, places=9)
        self.assertNotAlmostEqual(result.shear_capacity_kn, section.h_mm * section.tw_mm * 410.0 / ((3.0 ** 0.5) * 1.10) / 1000.0, places=6)

    def test_ismb300_shear_at_vd_cannot_increase_bending_strength(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        shear_capacity = section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0
        service_load = (2.0 * shear_capacity / 5.0) / 1.5
        imposed_load = service_load - section.mass_kg_m * 9.81 / 1000.0
        result = check_section(section, DesignInput(5.0, imposed_load, 250.0, 300.0, restraint_declaration="Yes"))
        normal_md = min(section.zp_cm3 * 250.0 / 1.10, 1.2 * section.ze_cm3 * 250.0 / 1.10) / 1000.0
        self.assertAlmostEqual(result.shear_kn / result.shear_capacity_kn, 1.0, places=9)
        self.assertIsNone(result.bending_capacity_kn_m)
        self.assertIn("Mfd", " ".join(result.unverified_checks))
        self.assertEqual(result.overall_status, "FAIL")

    def test_shear_equal_to_vd_is_shear_boundary(self):
        section = self.sections[0]
        shear_capacity = section.h_mm * section.tw_mm * 250.0 / ((3.0 ** 0.5) * 1.10) / 1000.0
        service_load = (2.0 * shear_capacity / 5.0) / 1.5
        imposed_load = service_load - section.mass_kg_m * 9.81 / 1000.0
        result = check_section(section, DesignInput(5.0, imposed_load, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertAlmostEqual(result.shear_kn / result.shear_capacity_kn, 1.0, places=9)
        self.assertIn("shear strength", result.failed_checks)
        self.assertEqual(next(step for step in result.steps if step.title == "Shear capacity").status, "FAIL")
        self.assertEqual(result.overall_status, "FAIL")

    def test_shear_above_vd_fails_shear(self):
        section = self.sections[0]
        result = check_section(section, DesignInput(5.0, 20.0, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertGreater(result.shear_kn, result.shear_capacity_kn)
        self.assertIn("shear strength", result.failed_checks)
        self.assertEqual(result.overall_status, "FAIL")

    def test_semi_compact_uses_clause_9_2_2_b_without_beta(self):
        section = replace(self.sections[0], b_mm=140.0, tf_mm=5.0)
        result = check_section(section, DesignInput(5.0, 10.0, 250.0, 300.0, restraint_declaration="Yes", fu_mpa=410.0, material_grade="Fe 410"))
        step = next(step for step in result.steps if step.title == "High-shear bending capacity")
        self.assertIn("9.2.2(b)", step.clause)
        self.assertNotIn("beta", step.formula.lower())
        self.assertAlmostEqual(result.bending_capacity_kn_m, section.ze_cm3 * 250.0 / 1.10 / 1000.0, places=6)
        self.assertNotAlmostEqual(result.bending_capacity_kn_m, section.ze_cm3 * 410.0 / 1.10 / 1000.0, places=6)

    def test_shear_buckling_applicability_blocks_unverified_vd(self):
        section = replace(self.sections[0], h_mm=300.0, tw_mm=4.0)
        result = check_section(section, DesignInput(1.0, 0.1, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertIsNone(result.shear_capacity_kn)
        self.assertIsNone(result.shear_utilization)
        self.assertIn("Clause 8.4.2", " ".join(result.unverified_checks))
        self.assertEqual(result.overall_status, "NOT VERIFIED")

    def test_deflection_failure_is_reported(self):
        result = check_section(self.sections[0], DesignInput(10.0, 25.0, 250.0, 360.0, restraint_declaration="Yes"))
        self.assertIn("deflection", result.failed_checks)
        self.assertEqual(result.overall_status, "FAIL")

    def test_lightest_passing_calculation_is_selected(self):
        result, _ = select_lightest_section(self.sections, DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertEqual(result.section.designation, "ISMB 300")

    def test_regression_values_match_existing_benchmark(self):
        section = next(item for item in self.sections if item.designation == "ISMB 300")
        result = check_section(section, DesignInput(5.0, 25.0, 250.0, 300.0, restraint_declaration="Yes"))
        self.assertAlmostEqual(result.service_load_kn_m, 25.4514562, places=6)
        self.assertAlmostEqual(result.factored_load_kn_m, 38.1771843, places=6)
        self.assertAlmostEqual(result.moment_kn_m, 119.3037009375, places=6)
        self.assertAlmostEqual(result.shear_kn, 95.44296075, places=6)
        self.assertAlmostEqual(result.shear_capacity_kn, 303.1088913245535, places=6)
        self.assertAlmostEqual(result.bending_capacity_kn_m, 154.77272727272725, places=6)
        self.assertAlmostEqual(result.deflection_mm, 11.519715283329857, places=6)


if __name__ == "__main__":
    unittest.main()
