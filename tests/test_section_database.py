import csv
import tempfile
import unittest
from pathlib import Path

from calculations.section_database import (
    DEFAULT_DATABASE_PATH,
    REQUIRED_COLUMNS,
    SectionDatabaseError,
    load_sections,
)


class SectionDatabaseTests(unittest.TestCase):
    def test_all_fourteen_sections_load(self):
        sections = load_sections(DEFAULT_DATABASE_PATH)
        self.assertEqual(len(sections), 14)
        self.assertEqual(sections[0].designation, "ISMB 100")
        self.assertEqual(sections[-1].designation, "ISMB 600")
        self.assertTrue(all(section.verification_status == "VERIFIED" for section in sections))

    def test_production_source_names_is808_medium_flange_table(self):
        sections = load_sections(DEFAULT_DATABASE_PATH)
        self.assertTrue(all("IS 808:2021 Table 1 – Medium Flange Beams" in section.source for section in sections))
        self.assertTrue(all(section.ltb_verification_status == "UNVERIFIED" for section in sections))

    def test_designations_are_unique(self):
        sections = load_sections(DEFAULT_DATABASE_PATH)
        designations = [section.designation for section in sections]
        self.assertEqual(len(designations), len(set(designations)))

    def test_required_values_are_present_and_positive(self):
        sections = load_sections(DEFAULT_DATABASE_PATH)
        for section in sections:
            for value in (
                section.h_mm,
                section.b_mm,
                section.tf_mm,
                section.tw_mm,
                section.mass_kg_m,
                section.area_cm2,
                section.ixx_cm4,
                section.ze_cm3,
                section.zp_cm3,
            ):
                self.assertGreater(value, 0)
            self.assertTrue(section.verification_status)
            self.assertTrue(section.source)

    def test_sections_are_sorted_by_mass(self):
        sections = load_sections(DEFAULT_DATABASE_PATH)
        masses = [section.mass_kg_m for section in sections]
        self.assertEqual(masses, sorted(masses))

    def test_user_display_contains_active_properties_only(self):
        display = load_sections(DEFAULT_DATABASE_PATH)[0].as_display_dict()
        self.assertIn("Area (cm2)", display)
        self.assertIn("Ixx (cm4)", display)
        self.assertIn("Ze (cm3)", display)
        self.assertIn("Zp (cm3)", display)
        self.assertNotIn("It (cm4)", display)
        self.assertNotIn("Iw (cm6)", display)
        self.assertNotIn("It source", display)
        self.assertNotIn("Iw source", display)

    def test_is808_2021_properties_are_transcribed_with_provenance(self):
        sections = load_sections(DEFAULT_DATABASE_PATH)
        expected = [
            (12.5, 2.15, 315), (38.4, 3.99, 1560), (46.7, 4.36, 2830),
            (76.6, 7.17, 6340), (136.0, 10.7, 15000), (218.0, 18.6, 29700),
            (334.0, 25.5, 57300), (486.0, 34.7, 123000), (537.0, 43.1, 183000),
            (622.0, 59.6, 269000), (834.0, 81.0, 457000), (1360.0, 103.0, 974000),
            (1830.0, 150.0, 1550000), (2570.0, 198.0, 2630000),
        ]
        for section, (iy, it, iw) in zip(sections, expected):
            self.assertEqual(section.iy_cm4, iy)
            self.assertEqual(section.iy_verification_status, "VERIFIED")
            self.assertIn("IS 808:2021 Table 1", section.iy_source)
            self.assertEqual(section.it_cm4, it)
            self.assertEqual(section.iw_cm6, iw)
            self.assertEqual(section.it_verification_status, "VERIFIED")
            self.assertEqual(section.iw_verification_status, "VERIFIED")
            self.assertIn("IS 808:2021 Table 1", section.it_source)
            self.assertIn("IS 808:2021 Table 1", section.iw_source)
            self.assertEqual(section.ltb_verification_status, "UNVERIFIED")
            self.assertIn("LTB implementation", section.ltb_source)

    def test_invalid_csv_reports_missing_column(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            path.write_text("Designation,h (mm)\nISMB 100,100\n", encoding="utf-8")
            with self.assertRaisesRegex(SectionDatabaseError, "Missing required column"):
                load_sections(path)

    def test_invalid_csv_reports_duplicate_and_non_positive_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            fieldnames = list(REQUIRED_COLUMNS)
            rows = [
                {"Designation": "ISMB 100", "h (mm)": "100", "b (mm)": "75", "tf (mm)": "7.2", "tw (mm)": "4.0", "Mass (kg/m)": "11.5", "Area (cm2)": "14.60", "Ixx (cm4)": "257.5", "Ze (cm3)": "51.5", "Zp (cm3)": "57.4", "Iy (cm4)": "40.8", "It (cm4)": "", "Iw (cm6)": "", "Iy_verification_status": "VERIFIED", "Iy_source": "test", "It_verification_status": "MISSING", "It_source": "test", "Iw_verification_status": "MISSING", "Iw_source": "test", "verification_status": "UNVERIFIED", "source": "test", "ltb_verification_status": "UNVERIFIED", "ltb_source": "test"},
                {"Designation": "ISMB 100", "h (mm)": "0", "b (mm)": "75", "tf (mm)": "7.2", "tw (mm)": "4.0", "Mass (kg/m)": "11.5", "Area (cm2)": "14.60", "Ixx (cm4)": "257.5", "Ze (cm3)": "51.5", "Zp (cm3)": "57.4", "Iy (cm4)": "40.8", "It (cm4)": "", "Iw (cm6)": "", "Iy_verification_status": "VERIFIED", "Iy_source": "test", "It_verification_status": "MISSING", "It_source": "test", "Iw_verification_status": "MISSING", "Iw_source": "test", "verification_status": "UNVERIFIED", "source": "test", "ltb_verification_status": "UNVERIFIED", "ltb_source": "test"},
            ]
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(SectionDatabaseError, "duplicate designation") as context:
                load_sections(path)
            self.assertIn("must be positive", str(context.exception))

    def test_invalid_ltb_provenance_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid_ltb.csv"
            row = {column: "" for column in REQUIRED_COLUMNS}
            row.update({
                "Designation": "ISMB 100", "h (mm)": "100", "b (mm)": "75", "tf (mm)": "7.2", "tw (mm)": "4.0",
                "Mass (kg/m)": "11.5", "Area (cm2)": "14.60", "Ixx (cm4)": "257.5", "Ze (cm3)": "51.5", "Zp (cm3)": "57.4",
                "Iy (cm4)": "40.8", "Iy_verification_status": "MISSING", "Iy_source": "test",
                "It_verification_status": "MISSING", "It_source": "test", "Iw_verification_status": "MISSING", "Iw_source": "test",
                "verification_status": "UNVERIFIED", "source": "test", "ltb_verification_status": "UNVERIFIED", "ltb_source": "test",
            })
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(REQUIRED_COLUMNS))
                writer.writeheader()
                writer.writerow(row)
            with self.assertRaisesRegex(SectionDatabaseError, "has a value but Iy_verification_status is not verified"):
                load_sections(path)

    def test_optional_verified_zfd_is_loaded_for_high_shear_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "zfd.csv"
            fieldnames = list(REQUIRED_COLUMNS) + ["Zfd (cm3)", "Zfd_verification_status", "Zfd_source"]
            row = {column: "" for column in fieldnames}
            row.update({
                "Designation": "ISMB 100", "h (mm)": "100", "b (mm)": "75", "tf (mm)": "7.2", "tw (mm)": "4.0",
                "Mass (kg/m)": "11.5", "Area (cm2)": "14.60", "Ixx (cm4)": "257.5", "Ze (cm3)": "51.5", "Zp (cm3)": "57.4",
                "Iy (cm4)": "40.8", "Iy_verification_status": "VERIFIED", "Iy_source": "test",
                "It_verification_status": "MISSING", "It_source": "test", "Iw_verification_status": "MISSING", "Iw_source": "test",
                "verification_status": "UNVERIFIED", "source": "test", "ltb_verification_status": "UNVERIFIED", "ltb_source": "test",
                "Zfd (cm3)": "40.0", "Zfd_verification_status": "VERIFIED", "Zfd_source": "illustrative test fixture",
            })
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerow(row)
            section = load_sections(path)[0]
            self.assertEqual(section.zfd_cm3, 40.0)
            self.assertEqual(section.zfd_verification_status, "VERIFIED")
            self.assertIn("illustrative", section.zfd_source)


if __name__ == "__main__":
    unittest.main()
