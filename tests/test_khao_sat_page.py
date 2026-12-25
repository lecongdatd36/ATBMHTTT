from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


class SurveyPageTests(unittest.TestCase):
    def test_new_page_displays_real_data_and_unavailable_helper(self):
        page = AppTest.from_file(str(ROOT/"pages/7_Ket_qua_khao_sat_va_Helper_Tool.py"), default_timeout=30).run()
        self.assertFalse(page.exception, page.exception)
        self.assertEqual(page.metric[0].value, "19")
        self.assertEqual(page.metric[1].value, "152")
        self.assertEqual(page.metric[2].value, "0/8 tình huống")
        self.assertTrue(any("N/A" in message.value for message in page.warning))
        for scenario in ("S01", "S08"):
            page.selectbox[0].select(scenario).run()
            self.assertFalse(page.exception, page.exception)
            self.assertTrue(any("NOT_EVALUABLE" in message.value for message in page.warning))

    def test_existing_homepage_still_loads(self):
        page = AppTest.from_file(str(ROOT/"app.py"), default_timeout=30).run()
        self.assertFalse(page.exception, page.exception)
        self.assertTrue(any("SQUID" in title.value for title in page.title))
