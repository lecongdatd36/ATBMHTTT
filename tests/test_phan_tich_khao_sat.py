"""Regression tests; mutations stay in memory or temporary QA directories.

No fake responses are written into any research-data output directory.
"""
from pathlib import Path
import json
import tempfile
import unittest

import pandas as pd
from PIL import Image

from src.helper_tool_fig5 import next_step
from src.phan_tich_khao_sat import (
    INPUT, PUBLIC_COLUMNS, ANSWER_KEY, read_csv, validate_survey, normalize_choice,
    score_survey, summarize_users, stacked_data, load_evidence, replay_scenario,
    replay_all, compare_users_helper, evaluation_metrics, reconcile_sources,
    run_analysis, sha256,
)


class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read_csv(INPUT/"khao_sat_goc_an_danh.csv")
        cls.scored = score_survey(cls.raw)

    def test_real_schema_has_19_people_152_unique_trials(self):
        validate_survey(self.raw)
        self.assertEqual(len(self.raw), 152)
        self.assertEqual(self.raw.user_id.nunique(), 19)
        self.assertTrue(self.raw.groupby("scenario").size().eq(19).all())

    def test_duplicate_and_incomplete_sessions_rejected(self):
        for invalid in (pd.concat([self.raw.iloc[:-1], self.raw.iloc[[0]]], ignore_index=True), self.raw.iloc[:-1]):
            with self.assertRaises(ValueError):
                validate_survey(invalid)

    def test_wrong_ground_truth_and_unknown_choices_rejected(self):
        for column, value in (("true_label", "A3"), ("correct_action", "manual"), ("C1", "không có trong khảo sát")):
            invalid = self.raw.copy()
            invalid.loc[0, column] = value
            with self.subTest(column=column), self.assertRaises(ValueError):
                validate_survey(invalid)
        with self.assertRaises(ValueError):
            validate_survey(self.raw.drop(columns="C3"))

    def test_csv_duplicate_headers_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/"invalid.csv"
            file.write_text("C1,C1\nCó,Không\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_csv(file)

    def test_choice_normalization_uses_explicit_mapping(self):
        self.assertEqual(normalize_choice("C1", "  KHÔNG   chắc chắn  "), "UNCERTAIN")
        self.assertEqual(normalize_choice("C2", "Không có tấn công"), "NONE")
        self.assertEqual(normalize_choice("C2", "Không đủ thông tin để kết luận"), "UNDETERMINED")
        self.assertEqual(normalize_choice("C3", "Nhờ người có chuyên môn hỗ trợ"), "support")
        with self.assertRaises(ValueError):
            normalize_choice("C2", "Tôi có thể đã thấy A2")

    def test_recorded_answers_preserved_and_private_columns_not_exported(self):
        for question in ("C1", "C2", "C3"):
            pd.testing.assert_series_equal(self.scored[question], self.raw[question])
        self.assertEqual(set(self.scored[PUBLIC_COLUMNS].participant_id), {f"P{i:02d}" for i in range(1, 20)})
        self.assertNotIn("source_user_id", PUBLIC_COLUMNS)
        self.assertNotIn("ai_experience", PUBLIC_COLUMNS)
        private = self.raw.copy()
        private["email"] = "qa-only@example.invalid"
        private["full_name"] = "QA ONLY"
        public = score_survey(private)[PUBLIC_COLUMNS]
        self.assertNotIn("email", public)
        self.assertNotIn("full_name", public)
        self.assertNotIn("@", public.to_csv(index=False))

    def test_scoring_matches_independent_recorded_counts(self):
        summary = summarize_users(self.scored).set_index("attack_type")
        expected = {"A1": (20, 8, 8), "A2": (19, 7, 8), "A3": (16, 9, 6), "NONE": (21, 6, 7), "ALL": (76, 30, 29)}
        for group, values in expected.items():
            self.assertEqual(tuple(int(summary.loc[group, m+"_correct_n"]) for m in ("recognition", "diagnosis", "action")), values)
        for metric in ("recognition", "diagnosis", "action"):
            self.assertEqual(int(summary.loc["ALL", metric+"_valid_n"]), 152)

    def test_uncertainty_and_support_are_actual_distinct_categories(self):
        self.assertEqual(self.scored.recognition_outcome.eq("UNCERTAIN").sum(), 30)
        self.assertEqual(self.scored.diagnosis_outcome.eq("UNCERTAIN").sum(), 27)
        self.assertEqual(self.scored.action_outcome.eq("SUPPORT").sum(), 53)
        self.assertTrue(self.scored.loc[self.scored.action_outcome == "SUPPORT", "action_correct"].eq(0).all())

    def test_diagnosis_scored_independently_from_detection(self):
        condition = self.scored.recognition_answer.ne("YES") & self.scored.diagnosis_correct.eq(1)
        self.assertGreater(int(condition.sum()), 0)
        self.assertTrue(self.scored.loc[condition, "user_diagnosis"].eq(self.scored.loc[condition, "true_label"]).all())

    def test_missing_answer_remains_missing_and_changes_valid_denominator(self):
        raw = self.raw.copy()
        raw.loc[0, "C1"] = ""
        scored = score_survey(raw)
        self.assertTrue(pd.isna(scored.loc[0, "recognition_correct"]))
        row = summarize_users(scored).set_index("attack_type").loc["ALL"]
        self.assertEqual(row.recognition_valid_n, 151)
        self.assertEqual(row.recognition_missing_n, 1)

    def test_stacked_segments_reconcile_to_real_denominators(self):
        stack = stacked_data(self.scored)
        for (group, metric), data in stack.groupby(["attack_type", "metric"]):
            self.assertEqual(data["count"].sum(), 152 if group == "ALL" else 38)
            self.assertAlmostEqual(data.pct.sum(), 100)

    def test_old_scores_are_audited_not_used_as_helper_output(self):
        old = read_csv(INPUT/"ket_qua_cham_diem.csv")
        summary = read_csv(INPUT/"tong_hop_hinh7.csv")
        audit = reconcile_sources(self.raw, self.scored, old, summary)
        self.assertTrue(audit.status.eq("PASS").all())
        old.loc[0, "diagnosis_correct"] = "1" if old.loc[0, "diagnosis_correct"] == "0" else "0"
        changed = reconcile_sources(self.raw, self.scored, old, summary)
        self.assertTrue(changed.status.eq("FAIL").any())


class HelperReplayTests(unittest.TestCase):
    def test_existing_tree_all_terminal_branches(self):
        branches = [
            ({"relay": False}, "connection_issue", "", "reconnect"),
            ({"relay": True, "app": False}, "connection_issue", "", "reconnect"),
            ({"relay": True, "app": True, "temperature_log": True, "user_changes": False}, "attack", "A1", "reset"),
            ({"relay": True, "app": True, "temperature_log": True, "user_changes": True, "frequent_low": False}, "attack", "A2", "reset"),
            ({"relay": True, "app": True, "temperature_log": False, "price_anomaly": True}, "attack", "A3", "manual"),
            ({"relay": True, "app": True, "temperature_log": False, "price_anomaly": False}, "false_positive", "NONE", "monitor"),
            ({"relay": True, "app": True, "temperature_log": True, "user_changes": True, "frequent_low": True}, "false_positive", "NONE", "monitor"),
        ]
        for evidence, status, diagnosis, action in branches:
            with self.subTest(status=status, diagnosis=diagnosis):
                result = replay_scenario("S01", evidence)
                self.assertEqual(result["helper_run_status"], "EVALUATED")
                self.assertEqual((result["helper_status"], result["helper_diagnosis"], result["helper_action_code"]), (status, diagnosis, action))
                self.assertEqual(next_step(evidence)[1].status, status)

    def test_missing_evidence_blocks_at_exact_question(self):
        result = replay_scenario("S03", {"price_anomaly": True})
        self.assertEqual(result["helper_run_status"], "NOT_EVALUABLE")
        self.assertEqual(result["missing_next_question"], "relay")
        self.assertEqual(result["helper_diagnosis"], "")
        result = replay_scenario("S03", {"relay": True, "app": True})
        self.assertEqual(result["missing_next_question"], "temperature_log")
        result = replay_scenario("S03", {"relay": True, "app": True, "temperature_log": False})
        self.assertEqual(result["missing_next_question"], "price_anomaly")

    def test_respondent_choices_and_non_bool_evidence_rejected(self):
        for evidence in ({"C2": "A3"}, {"relay": "False"}, {"relay": 0}):
            with self.assertRaises(ValueError):
                replay_scenario("S03", evidence)

    def test_provenance_required_and_survey_source_is_disallowed(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/"qa_evidence.csv"
            for source, source_type in (("", "scenario_document"), ("C2", "survey_response"), ("answer key", "answer_key")):
                pd.DataFrame([dict(scenario="S01", question="relay", answer="true", source=source, source_type=source_type)]).to_csv(file, index=False)
                with self.assertRaises(ValueError):
                    load_evidence(file)
            pd.DataFrame([dict(scenario="S01", question="relay", answer="", source="", source_type="")]).to_csv(file, index=False)
            self.assertEqual(load_evidence(file)["S01"], {})
            pd.DataFrame([dict(scenario="S01", question="relay", answer="false", source="qa_scenario_spec", source_type="scenario_document")]).to_csv(file, index=False)
            self.assertIs(load_evidence(file)["S01"]["relay"], False)

    def test_replays_are_independent_and_do_not_fill_other_scenarios(self):
        path = {"relay": True, "app": True, "temperature_log": True, "user_changes": True, "frequent_low": False}
        helper = replay_all({"S01": path})
        self.assertEqual(helper.helper_run_status.eq("EVALUATED").sum(), 1)
        self.assertEqual(helper.helper_run_status.eq("NOT_EVALUABLE").sum(), 7)
        self.assertEqual(path, {"relay": True, "app": True, "temperature_log": True, "user_changes": True, "frequent_low": False})

    def test_zero_eligible_cases_is_na_not_zero_accuracy(self):
        scored = score_survey(read_csv(INPUT/"khao_sat_goc_an_danh.csv"))
        helper = replay_all(load_evidence())
        compared = compare_users_helper(scored, helper)
        metrics = evaluation_metrics(scored, helper, compared)
        self.assertTrue(compared.diagnosis_agreement.isna().all())
        rows = metrics[(metrics.group == "ALL") & metrics.metric.isin(["diagnosis_accuracy", "diagnosis_agreement"]) & metrics.population.ne("SURVEY_USER")]
        self.assertTrue(rows.denominator.eq(0).all())
        self.assertTrue(rows.pct.isna().all())

    def test_case_accuracy_and_response_agreement_have_different_denominators(self):
        scored = score_survey(read_csv(INPUT/"khao_sat_goc_an_danh.csv"))
        helper = replay_all({"S01": {"relay": True, "app": True, "temperature_log": True, "user_changes": True, "frequent_low": False}})
        compared = compare_users_helper(scored, helper)
        metrics = evaluation_metrics(scored, helper, compared)
        overall = metrics[metrics.group == "ALL"].set_index(["population", "metric"])
        self.assertEqual(overall.loc[("HELPER", "diagnosis_accuracy"), "denominator"], 1)
        self.assertEqual(overall.loc[("USER_VS_HELPER", "diagnosis_agreement"), "denominator"], 19)
        self.assertEqual(overall.loc[("HELPER", "diagnosis_accuracy"), "numerator"], 1)
        self.assertEqual(compared.diagnosis_agreement.notna().sum(), 19)

    def test_optional_comparison_figure_handles_only_one_evaluable_group(self):
        # QA branch fixture only; this is not exported as a survey Helper result.
        from src.ve_hinh7_khao_sat import plot_user_helper
        scored = score_survey(read_csv(INPUT/"khao_sat_goc_an_danh.csv"))
        helper = replay_all({"S01": {"relay": True, "app": True, "temperature_log": True, "user_changes": True, "frequent_low": False}})
        compared = compare_users_helper(scored, helper)
        with tempfile.TemporaryDirectory() as folder:
            image_path = Path(folder)/"qa_only.png"
            plot_user_helper(scored, helper, compared, image_path)
            with Image.open(image_path) as image:
                self.assertAlmostEqual(image.info["dpi"][0], 300, places=2)


class SurveyPipelineTests(unittest.TestCase):
    def test_real_pipeline_preserves_sources_and_exports_300dpi_figure(self):
        sources = [INPUT/name for name in ("khao_sat_goc_an_danh.csv", "ket_qua_cham_diem.csv", "tong_hop_hinh7.csv")]
        fingerprints = [sha256(p) for p in sources]
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            manifest = run_analysis(output_dir=output)
            self.assertTrue(manifest["source_data_unchanged"])
            self.assertTrue(manifest["audit_all_pass"])
            self.assertEqual(manifest["helper_evaluated_scenarios"], 0)
            self.assertEqual(manifest["helper_not_evaluable_scenarios"], 8)
            public = pd.read_csv(output/"phan_hoi_cham_diem.csv")
            self.assertEqual(len(public), 152)
            self.assertEqual(set(public.columns), set(PUBLIC_COLUMNS))
            with Image.open(output/"hinh7_khao_sat_nhom.png") as image:
                self.assertAlmostEqual(image.info["dpi"][0], 300, places=2)
                self.assertGreater(image.width, 4000)
            self.assertFalse((output/"so_sanh_user_helper.png").exists())
            self.assertTrue(json.loads((output/"kiem_tra_du_lieu.json").read_text(encoding="utf-8"))["source_data_unchanged"])
        self.assertEqual([sha256(p) for p in sources], fingerprints)

    def test_cannot_export_over_source_folder(self):
        with self.assertRaises(ValueError):
            run_analysis(output_dir=INPUT)
