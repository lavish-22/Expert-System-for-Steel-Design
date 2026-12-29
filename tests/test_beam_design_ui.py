import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class BeamDesignPageTests(unittest.TestCase):
    def test_recommendation_is_prominent_and_conditional(self):
        app = AppTest.from_file(str(APP_PATH), default_timeout=10).run()
        app.switch_page("pages/1_Beam_Design.py").run()

        app.number_input[0].set_value(5.0).run()
        app.number_input[1].set_value(25.0).run()
        app.selectbox[0].select("Fe 250").run()
        app.selectbox[1].select("L/300").run()
        app.selectbox[4].select("Yes").run()
        app.button[0].click().run()

        self.assertFalse(app.exception)
        rendered_markdown = "\n".join(item.value for item in app.markdown)
        rendered_warnings = "\n".join(item.value for item in app.warning)
        rendered_metrics = "\n".join(f"{item.label}: {item.value}" for item in app.metric)
        self.assertIn("RECOMMENDED – ISMB 300", rendered_markdown)
        self.assertIn("PASS – SUBJECT TO DECLARED RESTRAINT ASSUMPTION", rendered_metrics)
        self.assertIn("This recommendation assumes the compression flange is adequately restrained against lateral displacement and twist throughout the beam span, as declared by the user. Confirm the actual restraint arrangement before construction or fabrication.", rendered_warnings)
        self.assertIn("Mass:", rendered_metrics)
        self.assertIn("Design utilisation:", rendered_metrics)
        self.assertEqual(app.get_by_key("download_beam_pdf").label, "Download PDF Report")

    def test_no_restraint_does_not_render_a_recommendation(self):
        app = AppTest.from_file(str(APP_PATH), default_timeout=10).run()
        app.switch_page("pages/1_Beam_Design.py").run()

        app.number_input[0].set_value(5.0).run()
        app.number_input[1].set_value(25.0).run()
        app.selectbox[0].select("Fe 250").run()
        app.selectbox[1].select("L/300").run()
        app.selectbox[4].select("No").run()
        app.button[0].click().run()

        self.assertFalse(app.exception)
        rendered_markdown = "\n".join(item.value for item in app.markdown)
        rendered_warnings = "\n".join(item.value for item in app.warning)
        self.assertNotIn("RECOMMENDED –", rendered_markdown)
        self.assertIn("Lateral-torsional buckling design is outside the current project scope", rendered_warnings)


        with self.assertRaises(KeyError):
            app.get_by_key("download_beam_pdf")

    def test_fe410_live_trace_and_candidate_scan_show_distinct_fy_fu(self):
        app = AppTest.from_file(str(APP_PATH), default_timeout=10).run()
        app.switch_page("pages/1_Beam_Design.py").run()
        app.number_input[0].set_value(5.0).run()
        app.number_input[1].set_value(25.0).run()
        app.selectbox[0].select("Fe 410").run()
        app.selectbox[1].select("L/300").run()
        app.selectbox[4].select("Yes").run()
        app.button[0].click().run()

        self.assertFalse(app.exception)
        rendered = "\n".join(item.value for item in app.markdown)
        self.assertIn("fy,flange=250 MPa", rendered)
        self.assertIn("fy,web=250 MPa", rendered)
        self.assertIn("fu=410.0 MPa", rendered)
        candidate_table = next(item.value for item in app.dataframe if "fy,flange (MPa)" in item.value.columns)
        ismb300 = candidate_table[candidate_table["Section"] == "ISMB 300"].iloc[0]
        self.assertEqual((str(ismb300["fy,flange (MPa)"]), str(ismb300["fy,web (MPa)"]), str(ismb300["fu (MPa)"])), ("250", "250", "410"))


if __name__ == "__main__":
    unittest.main()
