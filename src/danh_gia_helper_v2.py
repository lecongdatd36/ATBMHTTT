"""Validation-only threshold selection, then paired frozen-config evaluation.

Run: python -m src.danh_gia_helper_v2 --workers 3
Uses the same models, random seeds, tariffs, attack strength and outcome scorer
as results/chia_tap. The original results remain intact.
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from .chia_du_lieu import load_split, SPLITS
from .danh_gia_helper_cai_tien import make_case, score_assessments, summarize, CASES
from .danh_gia_cac_tap import attack_overview
from .helper_tool_v2 import ConfigV2, compile_evidence, decision_arrays, assessments

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'results/chia_tap'
OUTPUT = ROOT/'results/helper_v2_final'
HEALTHY = ('A0', 'N_PRICE', 'N_CHANGE')
MAIN = ('A1', 'A2', 'A3')


def generate_day(task):
    split, date, day, models, reference = task
    seed = 1000 + int(pd.Timestamp(date).day_of_year)
    prepared = []
    for kind in CASES:
        case = make_case(day, None, seed, kind, reference, baseline=models)
        evidence = compile_evidence(case['readings'], case['checkpoints'], case['log'])
        prepared.append((dict(split=split, date=str(date), seed=seed, case=kind), evidence, case))
    return prepared


def attack_mask(case):
    return np.array([case['attack_start'] is not None and t >= case['attack_start']
                     and (case['attack_end'] is None or t < case['attack_end'])
                     and (case['truth'] == 'A3' or name == case['target'])
                     for t,name in zip(case['readings'].timestamp, case['readings'].profile)])


def validation_score(prepared, config):
    detected = {kind: [] for kind in MAIN}
    false = {kind: [] for kind in HEALTHY}
    for metadata, evidence, case in prepared:
        kind = metadata['case']
        if kind not in MAIN + HEALTHY:
            continue
        status, diagnosis, _ = decision_arrays(evidence, config)
        flags = status == 'attack'
        if kind in HEALTHY:
            false[kind].append(bool(flags.any()))
        else:
            eligible = np.flatnonzero(flags & attack_mask(case))
            detected[kind].append(bool(len(eligible) and diagnosis[eligible[0]] == case['truth']))
    recall = {kind: float(np.mean(values)) for kind,values in detected.items()}
    far = {kind: float(np.mean(values)) for kind,values in false.items()}
    macro = float(np.mean(list(recall.values())))
    overall_far = float(np.mean(list(far.values())))
    return dict(**asdict(config), **{kind+'_recall':value for kind,value in recall.items()},
                **{kind+'_false_alarm':value for kind,value in far.items()},
                macro_recall=macro, healthy_false_alarm=overall_far,
                feasible=max(far.values()) <= .05, selection_score=macro-overall_far)


def prepare_split(split, models, reference, workers):
    frame, ref = load_split(split)
    if ref != reference:
        raise ValueError('Reference price mismatch')
    tasks = []
    for date, group in frame.groupby(frame.timestamp.dt.date):
        if len(group) != 48 or not group.timestamp.diff().dropna().eq(pd.Timedelta(minutes=30)).all():
            raise ValueError(f'Incomplete day: {date}')
        tasks.append((split,date,group.reset_index(drop=True),models,reference))
    prepared = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, cases in enumerate(pool.map(generate_day,tasks),1):
            prepared.extend(cases)
            if i % 20 == 0 or i == len(tasks):
                print(f'Prepared {split}: {i}/{len(tasks)} days',flush=True)
    return prepared


def score_prepared(prepared, config, output):
    rows = []
    for metadata,evidence,case in prepared:
        verdicts = assessments(evidence,config)
        metrics,trace = score_assessments(case,verdicts)
        rows.append(dict(**metadata,**metrics))
        if metadata['seed'] in (1256,1311) and metadata['case'] in MAIN:
            folder=output/'traces';folder.mkdir(exist_ok=True)
            trace.to_csv(folder/f"{metadata['split']}_{metadata['case']}.csv",index=False,encoding='utf-8-sig')
    return pd.DataFrame(rows)


def export_demo(output, config, models, reference):
    """Reproducible first TEST day for the interactive tool, not a selected success."""
    frame,_=load_split('test')
    date=frame.timestamp.dt.date.iloc[0]
    day=frame[frame.timestamp.dt.date.eq(date)].reset_index(drop=True)
    folder=Path(output)/'demo';folder.mkdir(exist_ok=True)
    rows=[]
    for metadata,evidence,case in generate_day(('test',date,day,models,reference)):
        metrics,trace=score_assessments(case,assessments(evidence,config))
        kind=metadata['case']
        trace.to_csv(folder/f'trace_{kind}.csv',index=False,encoding='utf-8-sig')
        case['log'].to_csv(folder/f'visible_log_{kind}.csv',index=False,encoding='utf-8-sig')
        (folder/f'checkpoint_{kind}.json').write_text(json.dumps({k:asdict(v) for k,v in case['checkpoints'].items()},indent=2),encoding='utf-8')
        rows.append(dict(**metadata,**metrics))
    pd.DataFrame(rows).to_csv(folder/'tung_luot.csv',index=False,encoding='utf-8-sig')


def export_results(frame, baseline, config, selection, output):
    frame.to_csv(output/'tung_luot.csv',index=False,encoding='utf-8-sig')
    summary=[]
    for split in SPLITS:
        folder=output/split;folder.mkdir(exist_ok=True)
        data=frame[frame.split.eq(split)]
        data.to_csv(folder/'tung_luot.csv',index=False,encoding='utf-8-sig')
        part=summarize(data);part.insert(0,'split',split)
        part.to_csv(folder/'tong_hop.csv',index=False,encoding='utf-8-sig')
        summary.append(part)
    summary=pd.concat(summary,ignore_index=True)
    summary.to_csv(output/'tong_hop.csv',index=False,encoding='utf-8-sig')
    overview=attack_overview(frame)
    overview.to_csv(output/'tong_quan.csv',index=False,encoding='utf-8-sig')
    controls=[]
    for split in SPLITS:
        for kind in HEALTHY:
            data=frame[frame.split.eq(split)&frame.case.eq(kind)]
            controls.append(dict(split=split,case=kind,trials=len(data),false_alarm_n=int(data.false_alarm.sum()),
                                 false_alarm_pct=100*data.false_alarm.mean()))
    controls=pd.DataFrame(controls)
    controls.to_csv(output/'bao_dong_gia.csv',index=False,encoding='utf-8-sig')
    previous=pd.read_csv(BASE/'tong_hop_tan_cong.csv')
    comparison=previous[['split','case','trials','detected_pct','diagnosed_pct','recovered_pct','false_alarm_pct']].merge(
        summary[['split','case','trials','detected_pct','diagnosed_pct','recovered_pct','false_alarm_pct']],
        on=['split','case','trials'],suffixes=('_baseline','_v2'),validate='one_to_one')
    comparison['detection_gain_pp']=comparison.detected_pct_v2-comparison.detected_pct_baseline
    comparison.to_csv(output/'so_sanh_baseline_v2.csv',index=False,encoding='utf-8-sig')
    lines=['# Đánh giá Helper V2', '',
           'Cùng dữ liệu, mô hình train, ngày, seed, cường độ tấn công và cách chấm với bản baseline. '
           'Nhiệt độ và tấn công là mô phỏng. Các tỷ lệ này không phải hiệu quả người dùng của bài báo.', '',
           f"Chọn cấu hình bằng validation: ngưỡng trung bình {config.temperature_delta_c:.2f}°C, "
           f"cửa sổ {config.mean_window_points} mốc liên tiếp cùng hồ sơ. "
           'Bổ sung phát hiện chuỗi ≥12 lần nhập ≤12°C trong 90 phút khi có checkpoint được duyệt. '
           'Tối đa 5% báo động giả trên từng nhóm A0, N_PRICE và N_CHANGE của validation. '
           'Chốt cấu hình trước khi nạp test, không đổi cường độ tấn công hay nhãn chấm.', '',
           'V2 dùng mean/covariance trong checkpoint train để tính lại dự đoán từ các thao tác hợp lệ '
           'nhìn thấy trong log. Chỉ dùng thao tác có trước thời điểm đánh giá và không có chuỗi nhập thấp. '
           'Độ lệch còn lại mới dùng để phát hiện A2. Không truyền mô hình hiện tại ẩn hoặc nhãn chuẩn vào detector.', '',
           '| Tập | Tấn công | Lượt | Phát hiện baseline | Phát hiện V2 | Khôi phục V2 |',
           '| --- | --- | ---: | ---: | ---: | ---: |']
    for row in comparison[comparison.case.isin(MAIN)].to_dict('records'):
        lines.append(f"| {row['split']} | {row['case']} | {row['trials']} | {row['detected_pct_baseline']:.2f}% | {row['detected_pct_v2']:.2f}% | {row['recovered_pct_v2']:.2f}% |")
    lines+=['','## Báo động giả trên tình huống không tấn công','',
            '| Tập | Tình huống | Báo nhầm / lượt | Tỷ lệ |','| --- | --- | ---: | ---: |']
    for row in controls.to_dict('records'):
        lines.append(f"| {row['split']} | {row['case']} | {row['false_alarm_n']}/{row['trials']} | {row['false_alarm_pct']:.2f}% |")
    lines+=['','## Giới hạn','',
            '- Các quy luật sinh dữ liệu và nguồn tin cậy đều là giả định mô phỏng. Cần kiểm tra bằng dữ liệu thực và kịch bản rộng hơn.',
            '- A1 trong mô phỏng có chuỗi nhập thấp nhìn thấy được. V2 phát hiện dấu hiệu này trước khi sai lệch mô hình lớn.',
            '- Thiếu checkpoint hoặc nguồn giá vẫn được báo cáo riêng trong bảng chín tình huống, không bỏ khỏi dữ liệu xuất.',
            '- Train là đánh giá trong mẫu. Validation phục vụ chọn tham số. Test dùng cấu hình đã chốt.',
            '- Test của baseline đã được xem trước khi phát triển V2. V2 chỉ chọn tham số từ validation, nhưng cần một tập ngoài mới để kiểm chứng kết luận nghiên cứu độc lập.',
            '- Hiệu quả vượt baseline cùng giao thức không đồng nghĩa vượt nghiên cứu thực địa của bài báo.', '']
    (output/'KET_QUA.md').write_text('\n'.join(lines),encoding='utf-8')
    test=comparison[comparison.split.eq('test')&comparison.case.isin(MAIN)].set_index('case').loc[list(MAIN)]
    fig,ax=plt.subplots(figsize=(9,5));x=np.arange(3)
    ax.bar(x-.18,test.detected_pct_baseline,.36,label='Baseline')
    ax.bar(x+.18,test.detected_pct_v2,.36,label='Helper V2')
    ax.set_xticks(x,MAIN);ax.set(ylim=(0,110),ylabel='Detected trials (%)',title='Same test scenarios, synthetic attacks')
    ax.legend();fig.tight_layout();fig.savefig(output/'so_sanh_test.png',dpi=300);plt.close(fig)
    return summary,overview,comparison


def run(output=OUTPUT,workers=3):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    base_config=json.loads((BASE/'cau_hinh.json').read_text(encoding='utf-8'))
    model_path=BASE/'mo_hinh_train.json'
    model_bytes=model_path.read_bytes()
    if hashlib.sha256(model_bytes).hexdigest()!=base_config['model_sha256']:
        raise ValueError('Training model checksum mismatch')
    models=json.loads(model_bytes)
    reference=base_config['price_ref']
    # Predeclare the grid and objective before preparing ANY validation cases.
    grid=[ConfigV2(delta,window) for window in (2,3,4)
          for delta in (.08,.10,.12,.15,.18,.20,.25,.30,.40,.50,.75,1.,2.)]
    protocol=dict(status='VALIDATION_SELECTION',grid=[asdict(c) for c in grid],
                  objective='maximize macro correct-diagnosis recall minus healthy false-alarm rate',
                  false_alarm_constraint='each of A0/N_PRICE/N_CHANGE validation day false-alarm rate <= 5%',
                  test_used_for_parameter_selection=False, baseline_test_previously_observed=True,
                  unchanged_inputs='same tariff partitions, training model, seeds, attacks, synthetic temperatures and outcome scorer',
                  preference_compensation='training posterior + visible past input timestamps/prices/temperatures only; no hidden model or clean target',
                  model_sha256=hashlib.sha256(model_bytes).hexdigest())
    (output/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n',encoding='utf-8')
    validation=prepare_split('validation',models,reference,workers)
    selection=pd.DataFrame([validation_score(validation,c) for c in grid])
    selection.to_csv(output/'chon_tham_so_validation.csv',index=False,encoding='utf-8-sig')
    feasible=selection[selection.feasible].sort_values(
        ['selection_score','healthy_false_alarm','temperature_delta_c','mean_window_points'],
        ascending=[False,True,False,True],kind='stable')
    if feasible.empty: raise RuntimeError('No candidate meets the predeclared false-alarm constraint')
    best=feasible.iloc[0]
    config=ConfigV2(float(best.temperature_delta_c),int(best.mean_window_points))
    selected=json.dumps(dict(config=asdict(config),validation=best.to_dict()),indent=2,allow_nan=False)+'\n'
    locked=output/'selected_config.json'
    locked.write_text(selected,encoding='utf-8')
    selected_hash=hashlib.sha256(locked.read_bytes()).hexdigest()
    print('LOCKED CONFIG BEFORE TEST:',asdict(config),flush=True)
    print(feasible.head(5).to_string(index=False),flush=True)
    frames=[score_prepared(validation,config,output)]
    del validation
    for split in ('train','test'):
        prepared=prepare_split(split,models,reference,workers)
        frames.append(score_prepared(prepared,config,output))
        del prepared
    frame=pd.concat(frames,ignore_index=True)
    baseline=pd.read_csv(BASE/'tung_luot_tan_cong.csv')
    paired=baseline.merge(frame,on=['split','date','seed','case','mode'],suffixes=('_old','_new'),validate='one_to_one')
    if len(paired)!=len(baseline) or len(frame)!=len(baseline):
        raise ValueError('Different trials between baseline and V2')
    np.testing.assert_allclose(paired.mae_before_c_old,paired.mae_before_c_new,atol=1e-12)
    if not (paired.truth_old==paired.truth_new).all(): raise ValueError('Changed ground truth')
    if locked.read_text(encoding='utf-8')!=selected: raise ValueError('Selected config was changed after locking')
    if model_path.read_bytes()!=model_bytes: raise ValueError('Frozen model mutated')
    summary,overview,comparison=export_results(frame,baseline,config,selection,output)
    export_demo(output,config,models,reference)
    protocol.update(status='COMPLETED',selected_config=asdict(config),selected_config_sha256=selected_hash,
                    trials=len(frame),paired_inputs_verified=True)
    (output/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n',encoding='utf-8')
    print(comparison[comparison.split.eq('test')].to_string(index=False),flush=True)
    return summary,overview


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--output',type=Path,default=OUTPUT)
    args=parser.parse_args()
    if args.workers<1: parser.error('workers must be positive')
    run(args.output,args.workers)


if __name__=='__main__':main()
