import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

from src.helper_tool_cai_tien import Checkpoint, Config, assess
from src.danh_gia_helper_cai_tien import make_case, run_case


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.cp = {"P": Checkpoint((21.0, -.1), 10, "2018-12-31T00:00:00Z")}
        self.readings = pd.DataFrame(dict(
            timestamp=pd.date_range("2019-02-01", periods=3, freq="30min", tz="UTC"),
            profile=["P"]*3, temperature=[21.0]*3, price=[10.0]*3,
            reference_price=[10.0]*3, reference_verified=[True]*3))

    def test_high_natural_price_is_not_attack(self):
        self.readings["price"] = self.readings["reference_price"] = 100.0
        self.readings["temperature"] = 12.0
        self.assertEqual(assess(self.readings, self.cp).status, "normal")

    def test_hidden_log_drift_is_suspected_a2(self):
        self.readings["temperature"] = 10.0
        self.assertEqual(assess(self.readings, self.cp).diagnosis, "A2")

    def test_future_visible_inputs_do_not_reveal_a1(self):
        self.readings["temperature"] = 10.0
        log = pd.DataFrame(dict(timestamp=["2019-02-02T00:00:00Z"]*40,
                                profile=["P"]*40, temperature=[8.0]*40))
        self.assertEqual(assess(self.readings, self.cp, log).diagnosis, "A2")
        log["timestamp"] = "2019-02-01T00:30:00Z"
        self.assertEqual(assess(self.readings, self.cp, log).diagnosis, "A1")

    def test_transient_and_profile_switch_do_not_confirm_drift(self):
        self.readings.loc[2, "temperature"] = 9
        self.assertEqual(assess(self.readings, self.cp).status, "normal")
        self.readings.loc[1, "temperature"] = 9
        self.readings.loc[1, "profile"] = "OTHER"
        self.assertEqual(assess(self.readings, self.cp).status, "normal")

    def test_zero_and_negative_reference_prices(self):
        for reference, received in ((0.0, 8.0), (-5.0, -15.0)):
            r = self.readings.copy()
            r["price"], r["reference_price"] = received, reference
            r["temperature"] = self.cp["P"].predict(received)
            self.assertEqual(assess(r, self.cp).diagnosis, "A3")

    def test_missing_reference_cannot_confirm_a3(self):
        self.readings["reference_verified"] = False
        self.readings["price"] = 100
        self.readings["temperature"] = self.cp["P"].predict(100)
        result = assess(self.readings, self.cp)
        self.assertEqual(result.status, "uncertain")
        self.assertIsNone(result.diagnosis)

    def test_invalid_and_future_checkpoint_cannot_trigger_rollback(self):
        self.readings["temperature"] = 8
        for cp in (replace(self.cp["P"], approved=False),
                   replace(self.cp["P"], created_at="2020-01-01T00:00:00Z"),
                   replace(self.cp["P"], mean=(float("nan"), -.1))):
            self.assertEqual(assess(self.readings, {"P": cp}).status, "uncertain")

    def test_invalid_input_rejected(self):
        self.readings.loc[1, "temperature"] = np.nan
        with self.assertRaises(ValueError):
            assess(self.readings, self.cp)

    def test_string_false_is_not_verified(self):
        self.readings["reference_verified"] = "False"
        with self.assertRaises(ValueError):
            assess(self.readings, self.cp)

    def test_scoring_columns_do_not_affect_assessment(self):
        before = assess(self.readings, self.cp)
        self.readings["attack_label"] = "A1"
        self.readings["clean_temperature"] = 1000
        self.assertEqual(assess(self.readings, self.cp), before)


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        times = pd.date_range("2019-03-01", periods=48, freq="30min", tz="UTC")
        cls.day = pd.DataFrame(dict(timestamp=times, price_p_per_kwh=10+3*np.sin(np.arange(48)/5)))

    def test_causal_rollback_preserves_other_profiles_and_past(self):
        case = make_case(self.day, np.linspace(2, 20, 100), 1000, "A1", 10)
        original = dict(case["checkpoints"])
        metrics, trace = run_case(case, Config())
        self.assertTrue(metrics["detected"])
        self.assertEqual(metrics["first_action"], "restore_profile")
        first = trace.index[trace["action"] == "restore_profile"][0]
        np.testing.assert_allclose(trace.loc[:first-1, "recovered_output"], trace.loc[:first-1, "attacked_output"])
        other = trace["profile"] != case["target"]
        np.testing.assert_allclose(trace.loc[other, "recovered_output"], trace.loc[other, "attacked_output"])
        self.assertEqual(case["checkpoints"], original)
        self.assertGreater(metrics["mae_after_c"], 0)  # damage before detection remains counted
        self.assertLess(metrics["mae_after_c"], metrics["mae_before_c"])

    def test_price_source_ablation_loses_a3(self):
        case = make_case(self.day, np.linspace(2, 20, 100), 1000, "A3", 10)
        full, _ = run_case(case, Config())
        missing, _ = run_case(case, Config(), "no_price_reference")
        self.assertTrue(full["detected"])
        self.assertTrue(full["recovered"])
        self.assertFalse(missing["detected"])

    def test_legitimate_change_can_false_alarm(self):
        counts = []
        for seed in range(1000, 1006):
            case = make_case(self.day, np.linspace(2, 20, 100), seed, "N_CHANGE", 10)
            metrics, _ = run_case(case, Config())
            counts.append(metrics["false_alarm"])
        self.assertGreater(sum(counts), 0)


if __name__ == "__main__":
    unittest.main()
