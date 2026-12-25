"""Read-only analysis of existing results. All exports go to new result folders.

Run python -m src.final_evaluation. Does not run attack generators or alter raw
surveys. --verify-replay checks existing benchmark cases with the original code.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .evaluation_metrics import binary_metrics, cluster_bootstrap, bootstrap_mean, describe, wilson_interval, paired_seed_difference
from .phan_tich_khao_sat import read_csv, score_survey, summarize_users, replay_all, load_evidence, evidence_template
from .eda import run as run_eda

ROOT=Path(__file__).resolve().parents[1]
TAB=ROOT/'results/tables'
STAT=ROOT/'results/statistics'
FIG=ROOT/'results/figures'


def write_csv(frame,path):
    frame.to_csv(path,index=False,encoding='utf-8-sig')


def chart_matrix(matrix,path,title):
    fig,ax=plt.subplots(figsize=(11,6));im=ax.imshow(matrix.to_numpy(),cmap='Blues');fig.colorbar(im,ax=ax,label='Số lượt')
    ax.set_xticks(range(len(matrix.columns)),matrix.columns,rotation=25,ha='right')
    ax.set_yticks(range(len(matrix.index)),matrix.index)
    for i in range(len(matrix.index)):
        for j in range(len(matrix.columns)):
            ax.text(j,i,str(matrix.iloc[i,j]),ha='center',va='center',color='black')
    ax.set(xlabel='Dự đoán / câu trả lời',ylabel='Nhãn chuẩn',title=title)
    fig.tight_layout();fig.savefig(path,dpi=300);plt.close(fig)


def survey():
    raw=read_csv(ROOT/'results/khao_sat/khao_sat_goc_an_danh.csv')
    scored=score_survey(raw)
    summary=summarize_users(scored)
    write_csv(summary,TAB/'06_survey.csv')
    write_csv(summarize_users(scored,by='scenario'),STAT/'survey_by_scenario.csv')
    per=scored.groupby('participant_id')[[m+'_correct' for m in ['recognition','diagnosis','action']]].mean().reset_index()
    write_csv(per,STAT/'survey_by_participant.csv')
    rows=[]
    for group in ['A1','A2','A3','NONE','ALL']:
        data=scored if group=='ALL' else scored[scored.true_label==group]
        for metric in ['recognition','diagnosis','action']:
            col=metric+'_correct';lo,hi=cluster_bootstrap(data,'participant_id',col)
            rows.append(dict(population='RECORDED_SURVEY',group=group,metric=metric,n_responses=len(data),n_people=data.participant_id.nunique(),valid_n=data[col].count(),mean=data[col].mean(),ci_low=lo,ci_high=hi,method='participant cluster percentile bootstrap',resamples=10000,seed=2026))
    # The false-alarm denominator is ONLY healthy scenarios, not all trials.
    healthy=scored[scored.true_label.eq('NONE')].copy()
    healthy['false_alarm']=healthy.recognition_answer.eq('YES').astype(float).mask(healthy.recognition_answer.eq('MISSING'))
    lo,hi=cluster_bootstrap(healthy,'participant_id','false_alarm')
    rows.append(dict(population='RECORDED_SURVEY',group='NONE',metric='false_alarm',n_responses=len(healthy),n_people=healthy.participant_id.nunique(),valid_n=healthy.false_alarm.count(),mean=healthy.false_alarm.mean(),ci_low=lo,ci_high=hi,method='participant cluster percentile bootstrap',resamples=10000,seed=2026))
    write_csv(pd.DataFrame(rows),STAT/'survey_cluster_ci.csv')
    truth=scored.true_label.ne('NONE').astype(int)
    prediction=scored.recognition_answer.map({'YES':1,'NO':0})
    metrics=binary_metrics(truth,prediction)
    write_csv(pd.DataFrame([metrics]),STAT/'survey_detection_metrics.csv')
    pd.crosstab(scored.true_label,scored.user_diagnosis,dropna=False).to_csv(TAB/'survey_diagnosis_matrix.csv',encoding='utf-8-sig')
    binary=pd.crosstab(truth.map({0:'Bình thường',1:'Tấn công'}),scored.recognition_answer).reindex(columns=['YES','NO','UNCERTAIN','MISSING'],fill_value=0)
    binary.to_csv(TAB/'survey_detection_matrix.csv',encoding='utf-8-sig')
    chart_matrix(pd.crosstab(scored.true_label,scored.user_diagnosis),FIG/'10_survey_confusion.png',f'Chẩn đoán người tham gia (n={len(scored)}, {raw.user_id.nunique()} người)')
    fig,ax=plt.subplots(figsize=(11,6));x=np.arange(4)
    for j,(metric,label) in enumerate([('recognition','Nhận biết C1'),('diagnosis','Chẩn đoán C2'),('action','Chọn hành động C3')]):
        g=pd.DataFrame(rows);g=g[(g.metric==metric)&g.group.isin(['A1','A2','A3','NONE'])].set_index('group').loc[['A1','A2','A3','NONE']]
        y=g['mean'].to_numpy(float)*100
        bars=ax.bar(x+(j-1)*.25,y,.24,label=label,yerr=np.maximum(0,np.array([y-g.ci_low.to_numpy(float)*100,g.ci_high.to_numpy(float)*100-y])),capsize=3)
        ax.bar_label(bars,labels=[f'{v:.1f}%' for v in y],fontsize=8,padding=4)
    ax.set_xticks(x,['A1','A2','A3','NONE']);ax.set(ylim=(0,100),ylabel='Đúng trên phản hồi hợp lệ (%)',title=f'Khảo sát {raw.user_id.nunique()} người, {len(scored)} lượt, CI bootstrap theo người');ax.legend();fig.tight_layout();fig.savefig(FIG/'08_survey_results.png',dpi=300);plt.close(fig)
    # Order-only response map, explicitly not a timeline without timestamps.
    order=scored.pivot(index='participant_id',columns='scenario',values='diagnosis_correct').astype(float)
    chart_matrix(order,FIG/'survey_response_map.png','Bản đồ C2 theo tình huống, 1=đúng, 0=sai (không phải timeline)')
    helper=replay_all(load_evidence())
    write_csv(helper,STAT/'helper_evaluability.csv');write_csv(evidence_template(),STAT/'helper_evidence_template.csv')
    manifest=dict(participants=raw.user_id.nunique(),responses=len(raw),duplicates=int(raw.duplicated(['user_id','scenario']).sum()),missing_answers={q:int(raw[q].eq('').sum()) for q in ['C1','C2','C3']},complete_people=int(raw.groupby('user_id').scenario.nunique().eq(8).sum()),helper_evaluated=int(helper.helper_run_status.eq('EVALUATED').sum()),helper_not_evaluable=int(helper.helper_run_status.eq('NOT_EVALUABLE').sum()),timeline='NOT_EVALUABLE: no interaction timestamps or linked actions in original survey',ab='No verified research A/B sessions available',binary_detection=metrics)
    (STAT/'survey_audit.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return manifest


def experiments():
    folder=ROOT/'results/helper_cai_tien'
    frame=pd.read_csv(folder/'tung_luot.csv')
    if frame.duplicated(['seed','case','mode']).any(): raise ValueError('Duplicate benchmark trial')
    config=json.loads((folder/'cau_hinh.json').read_text(encoding='utf-8'))
    if hashlib.sha256((ROOT/'data/processed/octopus_london_2019.csv').read_bytes()).hexdigest()!=config['input_sha256']: raise ValueError('Benchmark input checksum mismatch')
    rows=[];ci=[];audit=[]
    old=pd.read_csv(folder/'tong_hop.csv').set_index(['case','mode'])
    for (case,mode),g in frame.groupby(['case','mode'],sort=False):
        if g.seed.nunique()!=len(g):raise ValueError('Repeated seed')
        row=dict(case=case,mode=mode,trials=len(g),seeds=g.seed.nunique(),days=g.date.nunique())
        for key in ['detected','diagnosed','correct_action','recovered','false_alarm','uncertain']:
            if not g[key].isin([0,1]).all():raise ValueError('Invalid binary score')
            n,k=len(g),int(g[key].sum());lo,hi=wilson_interval(k,n)
            row.update({key+'_n':k,key+'_pct':100*k/n})
            ci.append(dict(case=case,mode=mode,metric=key,n=n,k=k,mean=k/n,ci_low=lo,ci_high=hi,method='Wilson binomial, descriptive simulation'))
            audit.append(dict(case=case,mode=mode,metric=key,agrees_with_saved=bool(np.isclose(100*k/n,old.loc[(case,mode),key+'_pct']))))
        for key in ['mae_before_c','mae_after_c','post_action_mae_c','latency_minutes']:
            row[key]=g[key].mean()
            lo,hi=bootstrap_mean(g[key]);ci.append(dict(case=case,mode=mode,metric=key,n=g[key].count(),k=np.nan,mean=g[key].mean(),ci_low=lo,ci_high=hi,method='seed/day bootstrap 10000; conditional on available values'))
        rows.append(row)
    summary=pd.DataFrame(rows);write_csv(summary,TAB/'08_multiscenario.csv');write_csv(pd.DataFrame(audit),STAT/'saved_summary_audit.csv')
    write_csv(summary[summary.case.isin(['A0','A1','A2','A3'])],TAB/'07_configurations.csv')
    write_csv(pd.DataFrame(ci),TAB/'11_confidence_intervals.csv')
    write_csv(summary[['case','mode','trials','mae_before_c','mae_after_c','post_action_mae_c']],TAB/'10_mae_recovery.csv')
    write_csv(frame.groupby(['case','mode']).size().reset_index(name='n'),TAB/'05_experiment_matrix.csv')
    paired=[]
    paired_frame=frame[frame.case.isin(['A0','A1','A2','A3'])]
    for other in ['no_checkpoint','no_price_reference']:
        for metric in ['detected','recovered','mae_after_c']:
            paired.append(dict(left='full',right=other,metric=metric,**paired_seed_difference(paired_frame,'full',other,metric)))
    write_csv(pd.DataFrame(paired),STAT/'paired_ablation_ci.csv')
    full=frame[frame['mode'].eq('full')].copy()
    truth=full.truth.ne('A0').astype(int)
    # Detection event, not diagnosis. Healthy outcomes use false_alarm.
    prediction=np.where(truth,full.detected,full.false_alarm)
    write_csv(pd.DataFrame([binary_metrics(truth,prediction)]),TAB/'09_technical_binary_metrics.csv')
    pd.crosstab(truth,prediction,rownames=['truth_attack'],colnames=['any_attack_flag']).to_csv(TAB/'technical_binary_matrix.csv')
    main=full[full.case.isin(['A0','A1','A2','A3'])].copy()
    main['predicted']=main.first_diagnosis.fillna('UNDETECTED')
    main.loc[main.truth.eq('A0') & main.false_alarm.eq(0),'predicted']='A0'
    cm=pd.crosstab(main.truth,main.predicted)
    cm.to_csv(TAB/'technical_diagnosis_matrix.csv');chart_matrix(cm,FIG/'technical_confusion.png','Chẩn đoán kỹ thuật trên bốn kịch bản chính (n=400 lượt mô phỏng)')
    fig,ax=plt.subplots(figsize=(12,6));vals=summary[summary.case.isin(['A1','A2','A3'])]
    for j,(mode,label) in enumerate([('full','Đầy đủ'),('no_checkpoint','Bỏ checkpoint'),('no_price_reference','Bỏ đối chiếu giá')]):
        g=vals[vals['mode']==mode].set_index('case').loc[['A1','A2','A3']];bars=ax.bar(np.arange(3)+(j-1)*.25,g.recovered_pct,.24,label=label);ax.bar_label(bars,fmt='%.0f%%',padding=3)
    ax.set_xticks(range(3),['A1','A2','A3']);ax.set(ylabel='Khôi phục đạt tiêu chí (%)',ylim=(0,115),title='Cùng 100 seed/ngày cho mỗi cấu hình');ax.legend();fig.tight_layout();fig.savefig(FIG/'09_configurations.png',dpi=300);plt.close(fig)
    fig,ax=plt.subplots(figsize=(11,6));g=summary[(summary['mode']=='full')&summary.case.isin(['A1','A2','A3'])].set_index('case').loc[['A1','A2','A3']]
    for dx,col,label in [(-.18,'mae_before_c','Chưa xử lý'),(.18,'mae_after_c','Sau xử lý theo thời gian')]:
        bars=ax.bar(np.arange(3)+dx,g[col],.35,label=label);ax.bar_label(bars,fmt='%.3f',padding=3)
    ax.set_xticks(range(3),['A1','A2','A3']);ax.set(ylabel='MAE mục tiêu nhiệt độ (°C)',title='Bao gồm tổn hại trước phát hiện, n=100 lượt/kịch bản');ax.legend();fig.tight_layout();fig.savefig(FIG/'11_mae_recovery.png',dpi=300);plt.close(fig)
    cis=pd.DataFrame(ci);g=cis[(cis['mode']=='full')&(cis.metric=='recovered')&cis.case.isin(['A1','A2','A3'])]
    fig,ax=plt.subplots(figsize=(10,5));ax.errorbar(g.case,g['mean']*100,yerr=np.maximum(0,np.array([(g['mean']-g.ci_low)*100,(g.ci_high-g['mean'])*100])),fmt='o',capsize=7);ax.set(ylim=(85,101),ylabel='Khôi phục (%)',title='Khoảng Wilson 95%, 100 lượt mô phỏng/kịch bản');fig.tight_layout();fig.savefig(FIG/'12_confidence_intervals.png',dpi=300);plt.close(fig)
    fig,ax=plt.subplots(figsize=(12,5))
    for case,g in full[full.case.isin(['A1','A2','A3'])].groupby('case'):ax.plot(g.seed,g.mae_after_c,label=case,lw=1)
    ax.set(xlabel='Seed (mỗi seed gắn một ngày kiểm thử)',ylabel='MAE sau xử lý (°C)',title='Biến thiên theo seed/ngày trong cấu hình đầy đủ');ax.legend();fig.tight_layout();fig.savefig(FIG/'13_seed_stability.png',dpi=300);plt.close(fig)
    # Historical simulations are separate populations, never merged with surveys.
    for name in ['mo_phong_nguoi_dung','mo_phong_nguoi_dung_cai_tien']:
        d=pd.read_csv(ROOT/f'results/{name}/chi_tiet_60_luot.csv')
        out=d.groupby('tan_cong_thuc')[['phat_hien','chan_doan_dung','khac_phuc_dung']].agg(['sum','count','mean'])
        out.to_csv(STAT/(name+'_recomputed.csv'))
    oldseeds=pd.read_csv(ROOT/'results/thuc_nghiem_nhieu_seed/ket_qua_tung_seed.csv')
    write_csv(pd.DataFrame([dict(metric=c,**describe(oldseeds[c]),limitation='Post-poisoning model applied retrospectively; A3 repeated identical condition, no independent A3 uncertainty') for c in oldseeds if 'mae' in c]),STAT/'legacy_five_seed_audit.csv')
    (STAT/'benchmark_audit.json').write_text(json.dumps(dict(rows=len(frame),full_rows=len(full),unique_seeds=frame.seed.nunique(),unique_days=frame.date.nunique(),summary_checks=len(audit),summary_all_agree=all(a['agrees_with_saved'] for a in audit),false_alarm_denominator='Healthy trials only; any within-attack off-window alarm is reported separately',uncertain='any uncertain time step in day, not final abstention and not 1-coverage',limitations=['Days share a historical tariff series and assumed generative model','A0/A1/A2/A3 ablations paired by seed and case','No same-condition evaluation of original Fig5 versus improved algorithm','No human A/B effect estimate without research sessions']),ensure_ascii=False,indent=2),encoding='utf-8')
    return summary


def replay_existing():
    from .danh_gia_helper_cai_tien import make_case,run_case
    from .helper_tool_cai_tien import Config
    folder=ROOT/'results/helper_cai_tien';meta=json.loads((folder/'cau_hinh.json').read_text(encoding='utf-8'))
    price=pd.read_csv(ROOT/'data/processed/octopus_london_2019.csv');price.timestamp=pd.to_datetime(price.timestamp,utc=True)
    train=price[price.timestamp<'2019-02-01']["price_p_per_kwh"].to_numpy()
    old=pd.read_csv(folder/'tung_luot.csv');checks=[]
    for (seed,date,case),group in old.groupby(['seed','date','case'],sort=False):
        day=price[price.timestamp.dt.strftime('%Y-%m-%d')==date].reset_index(drop=True)
        generated=make_case(day,train,int(seed),case,meta['price_ref'])
        for row in group.to_dict('records'):
            actual,_=run_case(generated,Config(**meta['config']),row['mode'])
            ok=all((pd.isna(row[k]) and pd.isna(v)) or np.isclose(row[k],v,rtol=1e-9,atol=1e-9) for k,v in actual.items() if isinstance(v,(int,float,np.number)))
            checks.append(dict(seed=seed,case=case,mode=row['mode'],matched=ok))
        if len(checks)%170==0: print(f'Replayed {len(checks)}/{len(old)} archived trials',flush=True)
    write_csv(pd.DataFrame(checks),STAT/'replay_verification.csv')
    if not all(c['matched'] for c in checks):raise AssertionError('Archived benchmark replay mismatch')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--verify-replay',action='store_true');args=parser.parse_args()
    for p in [TAB,STAT,FIG]:p.mkdir(parents=True,exist_ok=True)
    inputs=[ROOT/'data/raw/csv_agile_C_London.csv',ROOT/'data/processed/octopus_london_2019.csv',ROOT/'results/khao_sat/khao_sat_goc_an_danh.csv',ROOT/'results/helper_cai_tien/tung_luot.csv']
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    run_eda();manifest=survey();experiments()
    if args.verify_replay:replay_existing()
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in hashes.items())
    (STAT/'evaluation_manifest.json').write_text(json.dumps(dict(seed=2026,bootstrap_resamples=10000,source_hashes=hashes,source_unchanged=True,survey=manifest),ensure_ascii=False,indent=2),encoding='utf-8')
    print('Evaluation complete. Sources unchanged.',flush=True)


if __name__=='__main__':main()
