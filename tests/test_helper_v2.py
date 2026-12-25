import unittest
import numpy as np
import pandas as pd
from src.helper_tool_cai_tien import Checkpoint, Config, assess as original_assess
from src.helper_tool_v2 import ConfigV2, assess, compile_evidence, assessments
from src.danh_gia_helper_cai_tien import make_case, run_case, score_assessments


class V2Tests(unittest.TestCase):
    def setUp(self):
        self.cp = {'P': Checkpoint((21., -.1), 10., '2018-12-31T00:00:00Z')}
        self.readings = pd.DataFrame(dict(timestamp=pd.date_range('2019-02-01', periods=5, freq='30min', tz='UTC'),
            profile=['P']*5, temperature=[21.]*5, price=[10.]*5, reference_price=[10.]*5, reference_verified=[True]*5))

    def test_burst_detected_before_large_model_damage(self):
        log = pd.DataFrame(dict(timestamp=['2019-02-01T00:31:00Z']*20, profile=['P']*20, temperature=[9.]*20))
        self.assertEqual(assess(self.readings, self.cp, log).diagnosis, 'A1')
        future = log.copy(); future.timestamp = '2019-02-02T00:00:00Z'
        self.assertEqual(assess(self.readings, self.cp, future).status, 'normal')
        self.assertEqual(assess(self.readings, {}, log).action, 'manual_review')

    def test_persistent_small_drift_and_transient_noise(self):
        self.readings.temperature = [21., 20.6, 20.6, 20.6, 20.6]
        self.assertEqual(assess(self.readings, self.cp).diagnosis, 'A2')
        self.readings.temperature = [21., 21., 21., 21., 20.6]
        self.assertEqual(assess(self.readings, self.cp).status, 'normal')
        self.readings.temperature = 20.6
        self.readings.loc[3, 'profile'] = 'OTHER'
        self.assertEqual(assess(self.readings, self.cp).status, 'normal')

    def test_prefix_invariance_and_scoring_labels_ignored(self):
        self.readings.temperature = [21., 20.5, 20.5, 20.5, 20.5]
        all_results = assessments(compile_evidence(self.readings, self.cp))
        for i in range(len(self.readings)):
            self.assertEqual(all_results[i].status, assess(self.readings.iloc[:i+1], self.cp).status)
            self.assertEqual(all_results[i].diagnosis, assess(self.readings.iloc[:i+1], self.cp).diagnosis)
        before = assess(self.readings, self.cp)
        self.readings['truth'] = 'A3'; self.readings['clean_for_scoring'] = 999
        self.assertEqual(assess(self.readings, self.cp), before)

    def test_visible_preference_updates_explain_shift_without_future_leak(self):
        from src.bayesian_model import posterior
        cp=Checkpoint((21.,-.1),10.,'2018-12-31T00:00:00Z',
                      covariance=((.2,0.),(0.,.01)))
        log=pd.DataFrame(dict(timestamp=['2019-02-01T00:01:00Z']*20,
                               profile=['P']*20,price=[10.]*20,temperature=[18.]*20))
        mean,_=posterior([dict(price=10.,temperature=18.)]*20,10.,
                          prior_mean=np.asarray(cp.mean),prior_cov=np.asarray(cp.covariance))
        self.readings.loc[1:,'temperature']=mean[0]
        self.assertEqual(assess(self.readings,{'P':cp},log).status,'normal')
        self.assertEqual(assess(self.readings,{'P':cp}).diagnosis,'A2')
        log.timestamp='2019-02-02T00:01:00Z'
        self.assertEqual(assess(self.readings,{'P':cp},log).diagnosis,'A2')

    def test_same_scorer_preserves_original_metrics(self):
        day = pd.DataFrame(dict(timestamp=pd.date_range('2019-03-01', periods=48, freq='30min', tz='UTC'),
                                price_p_per_kwh=10+3*np.sin(np.arange(48)/5)))
        for kind in ['A0','A1','A2','A3','N_CHANGE']:
            case = make_case(day, np.linspace(2,20,100), 1000, kind, 10.)
            old, _ = run_case(case, Config())
            r = case['readings']
            verdicts = [original_assess(r.iloc[max(0,i-1):i+1], case['checkpoints'], case['log']) for i in range(len(r))]
            shared, _ = score_assessments(case, verdicts)
            for key in old:
                if isinstance(old[key], float) and np.isnan(old[key]):
                    self.assertTrue(np.isnan(shared[key]))
                else:
                    self.assertEqual(old[key], shared[key])

    def test_invalid_flags_timestamps_and_configuration_rejected(self):
        for flags in (['False']*5, [None]*5):
            self.readings.reference_verified = flags
            with self.assertRaises(ValueError): compile_evidence(self.readings, self.cp)
        for delta, window in [(0,3),(.2,1),(.2,2.5),(np.nan,3)]:
            with self.assertRaises(ValueError): ConfigV2(delta,window)


if __name__ == '__main__': unittest.main()
