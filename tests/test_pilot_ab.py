from pathlib import Path
import tempfile
import unittest

import pandas as pd

from src.tong_hop_thu_nghiem_ab import EXPECTED, load_completed


class PilotDataTests(unittest.TestCase):
    def make_session(self):
        return pd.DataFrame([dict(source="HUMAN_ENTERED_UI", participant_id="qa_synthetic",
            case=kind, arm="assisted", order=i, detection_correct=1, diagnosis_correct=1,
            action_choice_correct=1, false_alarm=0, duration_seconds=10, study_version="pilot_v1")
            for i, kind in enumerate(sorted(EXPECTED), 1)])

    def test_empty_folder_does_not_fabricate_rates(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertTrue(load_completed(Path(folder)).empty)

    def test_complete_session_is_one_participant(self):
        with tempfile.TemporaryDirectory() as folder:
            self.make_session().to_csv(Path(folder)/"qa.csv", index=False)
            frame = load_completed(Path(folder))
            self.assertEqual(len(frame), 6)
            self.assertEqual(frame["participant_id"].nunique(), 1)

    def test_simulated_source_and_incomplete_session_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"qa.csv"
            session = self.make_session()
            session.iloc[:5].to_csv(path, index=False)
            with self.assertRaises(ValueError):
                load_completed(Path(folder))
            session["source"] = "SIMULATED_AGENTS"
            session.to_csv(path, index=False)
            with self.assertRaises(ValueError):
                load_completed(Path(folder))

    def test_duplicate_participant_files_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("one", "two"):
                self.make_session().to_csv(Path(folder)/f"{name}.csv", index=False)
            with self.assertRaises(ValueError):
                load_completed(Path(folder))
