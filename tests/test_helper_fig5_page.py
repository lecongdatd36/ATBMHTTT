"""Regression coverage for batched form submission and trial reset.

All completed QA sessions write into a temporary directory, never human data.
"""
from pathlib import Path
import csv
import tempfile
import unittest

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


class HelperPageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name)
        source = (ROOT / "pages/4_Helper_Tool_Fig5.py").read_text(encoding="utf-8")
        source = source.replace("ROOT = Path(__file__).resolve().parents[1]",
                                f"ROOT = Path({str(ROOT)!r})")
        source = source.replace("OUT = ROOT / 'results' / 'thu_nghiem_nguoi_dung' / 'helper_fig5'",
                                f"OUT = Path({str(self.output)!r})")
        self.app = AppTest.from_string(source, default_timeout=20).run()
        self.assertFalse(self.app.exception)

    def submit(self, value):
        self.assertFalse(self.app.button[0].disabled)
        self.app.radio[0].set_value(value)
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)

    def test_submit_without_choice_shows_validation_and_stays_on_question(self):
        self.assertFalse(self.app.button[0].disabled)
        self.app.button[0].click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(len(self.app.error), 1)
        self.assertEqual(self.app.session_state["ht_answers"], {})
        self.submit("Có")
        self.assertEqual(self.app.session_state["ht_answers"], {"relay": True})
        self.assertEqual(self.app.subheader[0].value, "Kiểm tra ứng dụng Squid")

    def test_all_terminal_paths_can_be_submitted_and_saved(self):
        paths = [
            (["Không"], "connection_issue", ""),
            (["Có", "Có", "Có", "Không"], "attack", "A1"),
            (["Có", "Có", "Có", "Có", "Không"], "attack", "A2"),
            (["Có", "Có", "Không", "Có"], "attack", "A3"),
            (["Có", "Có", "Không", "Không"], "false_positive", ""),
        ]
        for choices, status, diagnosis in paths:
            with self.subTest(diagnosis=diagnosis, status=status):
                trial_id = self.app.session_state["ht_id"]
                for value in choices:
                    self.submit(value)
                self.assertTrue(self.app.session_state["ht_saved"])
                path = self.output / f"{trial_id}.csv"
                with path.open(encoding="utf-8-sig", newline="") as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["status"], status)
                self.assertEqual(rows[0]["diagnosis"], diagnosis)
                self.app.button[0].click().run()  # Start a new trial.
                self.assertFalse(self.app.exception)
                self.assertNotEqual(self.app.session_state["ht_id"], trial_id)
                self.assertEqual(self.app.session_state["ht_answers"], {})
                self.assertIsNone(self.app.radio[0].value)
