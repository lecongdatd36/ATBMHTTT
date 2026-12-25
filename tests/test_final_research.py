import copy
from pathlib import Path
import tempfile
import unittest
import numpy as np
import pandas as pd
from PIL import Image
from src.bayesian_model import posterior,predict_distribution,uncenter,PRIOR_MEAN,PRIOR_COV
from src.quan_ly_5_che_do_suoi import cap_nhat_bayesian,tao_du_lieu_mac_dinh,them_du_lieu_hoc,sua_lich,doc_trang_thai,luu_trang_thai
from src.evaluation_metrics import binary_metrics,error_metrics,wilson_interval,cluster_bootstrap,paired_seed_difference
from src.eda import audit_prices
from src.phan_tich_khao_sat import read_csv,score_survey,INPUT
from src.ab_study import allocate,score_response,validate_session,load_sessions,save_session,VERSION,FIELDS

ROOT=Path(__file__).resolve().parents[1]


class MathTests(unittest.TestCase):
    def test_posterior_matches_direct_conjugate_formula(self):
        obs=[dict(price=8.,temperature=20.),dict(price=12.,temperature=22.)]
        m,s=posterior(obs,10.);x=np.array([[1.,-2.],[1.,2.]])
        expected=np.linalg.inv(np.linalg.inv(PRIOR_COV)+x.T@x/.25)
        np.testing.assert_allclose(s,expected)
        np.testing.assert_allclose(m,expected@(np.linalg.inv(PRIOR_COV)@PRIOR_MEAN+x.T@np.array([20.,22.])/.25))
        a,b=cap_nhat_bayesian(obs,10.)
        np.testing.assert_allclose(m,a);np.testing.assert_allclose(s,b)

    def test_empty_prior_is_copy_and_uncertainty_contracts(self):
        m,s=posterior([],10.);m[0]=999;self.assertEqual(PRIOR_MEAN[0],22.)
        _,updated=posterior([dict(price=10.,temperature=21.)],10.)
        self.assertLess(updated[0,0],s[0,0])

    def test_centered_and_original_coordinates_have_same_mean_and_variance(self):
        m,s=posterior([dict(price=15.,temperature=21.)],10.)
        b,bs=uncenter(m,s,10.)
        for price in [-3.,0.,10.,30.]:
            x=np.array([1.,price-10.]);v=np.array([1.,price])
            self.assertAlmostEqual(x@m,v@b);self.assertAlmostEqual(x@s@x,v@bs@v)
        self.assertAlmostEqual(b[0],m[0]-10*m[1])

    def test_predictive_variance_includes_noise(self):
        d=predict_distribution(PRIOR_MEAN,PRIOR_COV,[-5,0,10],10.)
        np.testing.assert_allclose(d['predictive_sd']**2-d['mean_sd']**2,.25)
        self.assertTrue(np.all(d['predictive_high']>d['credible_high']))

    def test_invalid_observations_and_prior_rejected(self):
        for obs in [[dict(price=np.inf,temperature=22.)],[dict(price=5.,temperature=np.nan)]]:
            with self.assertRaises(ValueError):posterior(obs,10.)
        with self.assertRaises(ValueError):posterior([],10.,prior_cov=np.array([[1.,2.],[2.,1.]]))

    def test_five_profiles_are_independent_and_storage_isolated(self):
        schedule,profiles=tao_du_lieu_mac_dinh();old=copy.deepcopy(profiles)
        them_du_lieu_hoc(profiles,'Profile_2',12.,21.)
        for name in profiles:
            if name!='Profile_2':self.assertEqual(profiles[name],old[name])
        with tempfile.TemporaryDirectory() as folder:
            luu_trang_thai(schedule,profiles,folder)
            self.assertEqual(doc_trang_thai(folder),(schedule,profiles))
        with self.assertRaises(ValueError):sua_lich(schedule,0,6.1,7.,'Profile_2')


class StatisticsTests(unittest.TestCase):
    def test_confusion_denominators_and_unknown(self):
        d=binary_metrics([1,1,0,0,1],[1,0,1,0,None])
        self.assertEqual((d['tp'],d['fn'],d['fp'],d['tn']),(1,1,1,1))
        self.assertEqual(d['accuracy'],.5);self.assertEqual(d['strict_accuracy'],.4);self.assertEqual(d['coverage'],.8)
        self.assertTrue(np.isnan(binary_metrics([0],[0])['precision']))

    def test_error_and_wilson_bounds(self):
        d=error_metrics([1,2],[2,4]);self.assertEqual(d['mae'],1.5);self.assertAlmostEqual(d['rmse'],np.sqrt(2.5))
        lo,hi=wilson_interval(100,100);self.assertAlmostEqual(lo,.9630065,places=6);self.assertEqual(hi,1.)
        self.assertTrue(np.isnan(wilson_interval(0,0)[0]))
        with self.assertRaises(ValueError):wilson_interval(3,2)

    def test_cluster_ci_retains_within_person_dependence_and_is_reproducible(self):
        d=pd.DataFrame({'person':['a']*8+['b']*8,'score':[0]*8+[1]*8})
        ci=cluster_bootstrap(d,'person','score')
        self.assertEqual(ci,(0.,1.));self.assertEqual(ci,cluster_bootstrap(d,'person','score'))

    def test_paired_seed_cancellation(self):
        d=pd.DataFrame([dict(seed=s,case=c,mode=m,value=s+v) for s in range(5) for c in ['A1','A2'] for m,v in [('full',2),('ablation',1)]])
        r=paired_seed_difference(d,'full','ablation','value');self.assertEqual(r['difference'],1.);self.assertEqual(r['ci_low'],1.);self.assertEqual(r['n_seeds'],5)
        with self.assertRaises(ValueError):paired_seed_difference(pd.concat([d,d.iloc[:1]]),'full','ablation','value')

    def test_survey_accepts_new_complete_participant_and_missing_values(self):
        raw=read_csv(INPUT/'khao_sat_goc_an_danh.csv')
        extra=raw[raw.user_id==raw.user_id.iloc[0]].copy();extra.user_id='QA_ONLY_NEW_PERSON'
        scored=score_survey(pd.concat([raw,extra],ignore_index=True));self.assertEqual(scored.participant_id.nunique(),20)
        with self.assertRaises(ValueError):score_survey(pd.concat([raw,extra.iloc[:-1]],ignore_index=True))

    def test_price_audit_reports_gaps_duplicates_and_negative_without_cleaning(self):
        d=pd.DataFrame({'timestamp':['2019-01-01T00:00:00Z','2019-01-01T01:00:00Z','2019-01-01T01:00:00Z'],'price_p_per_kwh':[-1,3,3]})
        stats,gaps=audit_prices(d)
        self.assertEqual(stats['negative_prices'],1);self.assertEqual(stats['duplicate_timestamps'],1);self.assertEqual(stats['missing_slots'],1);self.assertEqual(len(d),3)

    def test_exported_figures_have_300_dpi_and_replay_all_matches(self):
        for p in (ROOT/'results/figures').glob('*.png'):
            with self.subTest(file=p.name),Image.open(p) as im:self.assertAlmostEqual(im.info['dpi'][0],300,places=2)
        p=ROOT/'results/statistics/replay_verification.csv'
        if p.exists():
            d=pd.read_csv(p);self.assertTrue(d.matched.all());self.assertEqual(len(d),1700)


class ABTests(unittest.TestCase):
    def session(self,dataset='RESEARCH'):
        a=allocate();rows=[]
        for i,case in enumerate(a['order'],1):
            attack=case in ['A1','A2','A3'];detection='Có' if attack else 'Không';diagnosis=case if attack else 'normal';action='reset' if case in ['A1','A2'] else 'manual' if case=='A3' else 'none'
            rows.append(dict(participant_id=a['participant_id'],session_id=a['session_id'],study_version=VERSION,arm=a['arm'],scenario_id=case,scenario_order=i,recommended_diagnosis='',recommended_action='',user_detection=detection,user_diagnosis=diagnosis,user_action=action,**score_response(case,detection,diagnosis,action),helper_completed=0,duration_seconds=10.,timestamp=f'2026-12-14T10:0{i}:00+00:00',source='HUMAN_ENTERED_UI',dataset=dataset,asset_seed=1000,helper_answers_json='{}'))
        return pd.DataFrame(rows)

    def test_valid_sessions_and_exclusive_save(self):
        d=self.session();validate_session(d)
        with tempfile.TemporaryDirectory() as folder:
            save_session(d,folder);self.assertEqual(len(load_sessions(folder)),6)
            with self.assertRaises(FileExistsError):save_session(d,folder)

    def test_duplicate_incomplete_tampered_score_and_negative_duration_rejected(self):
        for mutate in ['incomplete','duplicate','score','duration','time']:
            d=self.session()
            if mutate=='incomplete':d=d.iloc[:5]
            if mutate=='duplicate':d.loc[1,'scenario_id']=d.loc[0,'scenario_id']
            if mutate=='score':d.loc[0,'action_correct']=0
            if mutate=='duration':d.loc[0,'duration_seconds']=-1
            if mutate=='time':d.loc[0,'timestamp']='invalid'
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):validate_session(d)

    def test_demo_is_never_research(self):
        with tempfile.TemporaryDirectory() as folder:
            save_session(self.session('DEMO'),folder)
            with self.assertRaises(ValueError):load_sessions(folder)
        self.assertTrue(load_sessions(ROOT/'results/thu_nghiem_ab_v2').empty)


class FinalPageTests(unittest.TestCase):
    def test_all_pages_load_and_study_guard_blocks_answers(self):
        from streamlit.testing.v1 import AppTest
        for path in sorted((ROOT/'pages').glob('*.py')):
            with self.subTest(page=path.name):
                app=AppTest.from_file(str(path),default_timeout=30).run();self.assertFalse(app.exception,app.exception)
                if path.name!='6_Thu_Nghiem_AB.py':
                    app.session_state['ab_active']=True;app.run();self.assertFalse(app.exception);self.assertFalse(app.dataframe)

    def test_both_ab_interfaces_save_only_into_qa_folder_and_persist_rerun(self):
        from streamlit.testing.v1 import AppTest
        for arm in ['standard','assisted']:
            with self.subTest(arm=arm),tempfile.TemporaryDirectory() as folder:
                source=(ROOT/'pages/6_Thu_Nghiem_AB.py').read_text(encoding='utf-8').replace('ROOT = Path(__file__).resolve().parents[1]',f'ROOT = Path({str(ROOT)!r})').replace('save_session(pd.DataFrame(rows), OUT)',f'save_session(pd.DataFrame(rows), Path({folder!r}))')
                app=AppTest.from_string(source,default_timeout=30).run();app.button[0].click().run();self.assertFalse(app.exception)
                app.session_state['ab_arm']=arm;app.run()
                for i in range(6):
                    if arm=='standard':
                        # Complete the first tree branch without exposing scoring labels.
                        app.radio[0].set_value('Không');next(b for b in app.button if b.label=='Tiếp tục kiểm tra').click().run()
                    else:self.assertTrue(any('Hành động công cụ đề xuất' in x.value for x in app.markdown))
                    app.radio[0].set_value('Không');app.selectbox[-2].select('normal');app.selectbox[-1].select('none')
                    next(b for b in app.button if b.label=='Gửi câu trả lời và tiếp tục').click().run();self.assertFalse(app.exception,app.exception)
                    app.run();self.assertFalse(app.exception)
                files=list(Path(folder).glob('*.csv'));self.assertEqual(len(files),1)
                d=pd.read_csv(files[0],keep_default_na=False);validate_session(d);self.assertEqual(set(d.columns),set(FIELDS));self.assertEqual(d.dataset.iloc[0],'DEMO')
                app.run();self.assertEqual(len(list(Path(folder).glob('*.csv'))),1)
