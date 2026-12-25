import copy
import unittest

import numpy as np
import pandas as pd

from src.bayesian_model import posterior
from src.danh_gia_cac_tap import synthetic_labels, fit_profiles, regression_scores
from src.danh_gia_helper_cai_tien import make_case, run_case
from src.helper_tool_cai_tien import Config
from src.quan_ly_5_che_do_suoi import PROFILE_NAMES, tao_lich_ngay


class FrozenModelTests(unittest.TestCase):
    def setUp(self):
        self.day = pd.DataFrame({
            'timestamp': pd.date_range('2019-10-01', periods=48, freq='30min', tz='UTC'),
            'price_p_per_kwh': 10 + 3*np.sin(np.arange(48)/5),
        })
        self.baseline = {name: dict(mean=[21., -.1], covariance=[[.03, .001], [.001, .005]])
                         for name in PROFILE_NAMES}

    def test_baseline_clean_outputs_and_checkpoint_are_frozen(self):
        before = copy.deepcopy(self.baseline)
        case = make_case(self.day, None, 1001, 'A0', 10., baseline=self.baseline)
        np.testing.assert_allclose(case['clean'], 21.-.1*(self.day.price_p_per_kwh-10.))
        metrics, trace = run_case(case, Config())
        self.assertFalse(metrics['false_alarm'])
        self.assertEqual(self.baseline, before)
        np.testing.assert_allclose(trace.recovered_output, case['clean'])

    def test_poisoned_update_equals_training_posterior_plus_new_inputs(self):
        case = make_case(self.day, None, 1001, 'A1', 10., baseline=self.baseline)
        slot = max(i for i, name in enumerate(tao_lich_ngay()) if name == case['target'])
        now = self.day.timestamp.iloc[slot]
        log = case['log'][case['log'].timestamp.lt(now)]
        obs = log[['price', 'temperature']].to_dict('records')
        model = self.baseline[case['target']]
        expected, _ = posterior(obs, 10., prior_mean=np.asarray(model['mean']),
                                prior_cov=np.asarray(model['covariance']))
        np.testing.assert_allclose(case['current_means'][slot], expected)

    def test_validation_labels_never_change_the_fit(self):
        parameters = {name: dict(intercept=21.+i, slope=-.1)
                      for i, name in enumerate(PROFILE_NAMES)}
        train = synthetic_labels(self.day, 10., parameters, 11)
        models = fit_profiles(train, 10.)
        before = copy.deepcopy(models)
        validation = synthetic_labels(self.day, 10., parameters, 12)
        prediction, score = regression_scores(validation, models, 10.)
        validation.temperature_synthetic_c += 100
        changed, changed_score = regression_scores(validation, models, 10.)
        self.assertEqual(models, before)
        np.testing.assert_allclose(prediction.prediction_c, changed.prediction_c)
        self.assertGreater(changed_score['mae_c'], score['mae_c']+90)
        self.assertEqual(sum(m['training_rows'] for m in models.values()), 48)


if __name__ == '__main__':
    unittest.main()
