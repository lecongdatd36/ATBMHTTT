"""Fit on train only, evaluate frozen Bayesian profiles and attacks on all splits.

Temperature labels are SYNTHETIC, not measurements. Run:
    python -m src.danh_gia_cac_tap --workers 3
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

from .bayesian_model import posterior, predict_distribution
from .chia_du_lieu import load_split, SPLITS, OUTPUT as SPLIT_DIR, PRICE
from .danh_gia_helper_cai_tien import make_case, run_case, summarize, CASES
from .helper_tool_cai_tien import Config
from .quan_ly_5_che_do_suoi import tao_lich_ngay, PROFILE_NAMES
from .evaluation_metrics import binary_metrics

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'results/chia_tap'


def synthetic_labels(frame, price_ref, parameters, seed):
    """Fixed synthetic profile law, independent noise; no targets from CSV."""
    data = frame.copy()
    slots = data.timestamp.dt.hour * 2 + data.timestamp.dt.minute // 30
    data['profile'] = np.asarray(tao_lich_ngay())[slots.to_numpy()]
    data['temperature_clean_c'] = [
        parameters[name]['intercept'] + parameters[name]['slope'] * (price-price_ref)
        for name, price in zip(data.profile, data[PRICE])]
    data['temperature_synthetic_c'] = (
        data.temperature_clean_c + np.random.default_rng(seed).normal(0, .20, len(data)))
    return data


def fit_profiles(train, price_ref):
    models = {}
    for name in PROFILE_NAMES:
        group = train[train.profile.eq(name)]
        observations = [dict(price=float(p), temperature=float(t))
                        for p, t in zip(group[PRICE], group.temperature_synthetic_c)]
        mean, covariance = posterior(observations, price_ref)
        models[name] = dict(mean=mean.tolist(), covariance=covariance.tolist(),
                            training_rows=len(group))
    return models


def regression_scores(data, models, price_ref):
    result = data.copy()
    for name in PROFILE_NAMES:
        mask = result.profile.eq(name)
        model = models[name]
        prediction = predict_distribution(np.asarray(model['mean']),
                                          np.asarray(model['covariance']),
                                          result.loc[mask, PRICE], price_ref, confidence=.95)
        for source, column in [('mean', 'prediction_c'), ('predictive_low', 'lower_95_c'),
                               ('predictive_high', 'upper_95_c')]:
            result.loc[mask, column] = prediction[source]
    error = result.prediction_c - result.temperature_synthetic_c
    denominator = ((result.temperature_synthetic_c-result.temperature_synthetic_c.mean())**2).sum()
    scores = dict(rows=len(result), mae_c=float(error.abs().mean()),
                  rmse_c=float(np.sqrt((error**2).mean())),
                  r2=float(1-(error**2).sum()/denominator) if denominator > 0 else None,
                  predictive_coverage_95_pct=float(100*((result.temperature_synthetic_c >= result.lower_95_c)
                                                       & (result.temperature_synthetic_c <= result.upper_95_c)).mean()))
    return result, scores


def evaluate_day(task):
    split, date, day, seed, baseline, price_ref = task
    rows = []
    for kind in CASES:
        case = make_case(day, None, seed, kind, price_ref, baseline=baseline)
        metrics, _ = run_case(case, Config())
        rows.append(dict(split=split, date=str(date), seed=seed, case=kind, **metrics))
    return rows


def attack_overview(frame):
    rows = []
    for split in SPLITS:
        data = frame[frame.split.eq(split)]
        main = data[data.case.isin(['A0', 'A1', 'A2', 'A3'])]
        attacks = main[main.truth.ne('A0')]
        healthy = main[main.truth.eq('A0')]
        prediction = np.where(main.truth.ne('A0'), main.detected, main.false_alarm)
        metrics = binary_metrics(main.truth.ne('A0').astype(int), prediction)
        rows.append(dict(split=split, days=data.date.nunique(), trials=len(data),
                         main_trials=len(main), attack_trials=len(attacks),
                         detected_attack_pct=100*attacks.detected.mean(),
                         diagnosed_attack_pct=100*attacks.diagnosed.mean(),
                         recovered_attack_pct=100*attacks.recovered.mean(),
                         healthy_false_alarm_pct=100*healthy.false_alarm.mean(),
                         mae_before_attack_c=attacks.mae_before_c.mean(),
                         mae_after_attack_c=attacks.mae_after_c.mean(),
                         **metrics))
    return pd.DataFrame(rows)


def write_report(output, regression, overview, summary):
    lines = ['# Kết quả train / validation / test', '',
             'Nhiệt độ và tấn công là mô phỏng trên giá điện London 2019. '
             'Đây không phải độ chính xác trên nhiệt độ thực hay người dùng thực.', '',
             'Mô hình học từ toàn bộ train, cố định khi dự đoán validation/test. '
             'Ngưỡng Helper giữ mặc định, không tối ưu trên validation hoặc test. '
             'Train là đánh giá trong mẫu; hai tập còn lại là ngoài mẫu.', '',
             '## Dự đoán nhiệt độ mô phỏng', '',
             '| Tập | Dòng | MAE (°C) | RMSE (°C) | R² |',
             '| --- | ---: | ---: | ---: | ---: |']
    for row in regression.to_dict('records'):
        lines.append(f"| {row['split']} | {row['rows']} | {row['mae_c']:.4f} | {row['rmse_c']:.4f} | {row['r2']:.4f} |")
    lines += ['', '## Phát hiện và khôi phục', '',
              'Mỗi ngày chạy đủ 9 tình huống ở chế độ full. Bảng dưới chỉ gộp '
              'A1/A2/A3 cho các tỷ lệ phát hiện và khôi phục; báo động giả tính riêng trên A0.', '',
              '| Tập | Ngày | Lượt (9 tình huống) | Phát hiện A1–A3 | Khôi phục A1–A3 | Báo động giả A0 |',
              '| --- | ---: | ---: | ---: | ---: | ---: |']
    for row in overview.to_dict('records'):
        lines.append(f"| {row['split']} | {row['days']} | {row['trials']} | {row['detected_attack_pct']:.2f}% | {row['recovered_attack_pct']:.2f}% | {row['healthy_false_alarm_pct']:.2f}% |")
    lines += ['', '## Từng tấn công', '',
              '| Tập | Tình huống | Lượt | Phát hiện | Chẩn đoán | Khôi phục | MAE trước (°C) | MAE sau (°C) |',
              '| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in summary[summary.case.isin(['A1', 'A2', 'A3'])].to_dict('records'):
        lines.append(f"| {row['split']} | {row['case']} | {row['trials']} | {row['detected_pct']:.2f}% | {row['diagnosed_pct']:.2f}% | {row['recovered_pct']:.2f}% | {row['mae_before_c']:.4f} | {row['mae_after_c']:.4f} |")
    lines += ['', '## Cách đọc kết quả', '',
              '- Mỗi profile học toàn bộ các mốc train thuộc lịch của profile đó. '
              'Đây là lịch mô phỏng, không có nhãn nhiệt độ thực trong CSV.',
              '- Nhiễu nhãn là Gaussian với SD 0,20°C. Prior và noise variance của mô hình '
              'giữ như mã gốc (0,25°C²). Khoảng dự đoán 95% vì vậy có thể bao phủ cao hơn 95%.',
              '- Khôi phục yêu cầu có phát hiện, hành động đúng và MAE sau hành động ≤0,5°C '
              'đồng thời giảm so với không xử lý. Không phát hiện không được tính là khôi phục.',
              '- Các checkpoint là bản sao mô hình train trong mô phỏng. Train là replay '
              'trong mẫu, không phải backtest theo thời gian. Với validation/test, toàn bộ '
              'dữ liệu học đều có trước ngày đánh giá.',
              '- Tấn công chỉ thêm 24–120 quan sát trên mô hình đã học hàng nghìn quan sát '
              'mỗi profile; tác động có thể nhỏ hơn ngưỡng phát hiện 2°C. '
              'Các tỷ lệ thấp vẫn được báo cáo, không loại ngày hoặc đổi ngưỡng để nâng kết quả.',
              '- Không cập nhật mô hình nền từ validation/test. Cập nhật bằng dữ liệu tấn công '
              'chỉ tồn tại trong bản sao của từng kịch bản rồi bị bỏ.',
              '- Chi tiết chín tình huống và CI Wilson 95% có trong `tong_hop_tan_cong.csv`; '
              'CI mô tả lượt mô phỏng, không suy ra hiệu quả trên dân số.', '']
    (output / 'KET_QUA.md').write_text('\n'.join(lines), encoding='utf-8')


def plot_results(output, regression, overview):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    x = np.arange(3)
    axes[0].bar(x-.18, regression.mae_c, .36, label='MAE')
    axes[0].bar(x+.18, regression.rmse_c, .36, label='RMSE')
    axes[0].set(ylabel='Temperature error (C)', title='Synthetic temperature prediction')
    axes[1].bar(x-.18, overview.detected_attack_pct, .36, label='Detection')
    axes[1].bar(x+.18, overview.recovered_attack_pct, .36, label='Recovery')
    axes[1].set(ylabel='Trials (%)', ylim=(0, 105), title='A1 / A2 / A3, equal case weights')
    for ax in axes:
        ax.set_xticks(x, SPLITS)
        ax.legend()
    fig.suptitle('Train-only fitted model; synthetic labels and attacks')
    fig.tight_layout()
    fig.savefig(output / 'so_sanh_cac_tap.png', dpi=300)
    plt.close(fig)


def run(output=OUTPUT, workers=3):
    if workers < 1:
        raise ValueError('workers must be positive')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    frames = {}
    for name in SPLITS:
        frames[name], price_ref = load_split(name)
    parameters = {}
    rng = np.random.default_rng(20261215)
    for name in PROFILE_NAMES:
        parameters[name] = dict(intercept=float(rng.uniform(19., 23.5)),
                                slope=float(rng.uniform(-.18, .03)))
    labelled = {name: synthetic_labels(frames[name], price_ref, parameters, 4100+i)
                for i, name in enumerate(SPLITS)}
    models = fit_profiles(labelled['train'], price_ref)
    model_text = json.dumps(models, sort_keys=True)
    (output / 'mo_hinh_train.json').write_text(model_text+'\n', encoding='utf-8')
    regression_rows = []
    tasks = []
    for name in SPLITS:
        folder = output / name
        folder.mkdir(exist_ok=True)
        predictions, scores = regression_scores(labelled[name], models, price_ref)
        predictions.to_csv(folder / 'du_doan.csv', index=False, encoding='utf-8-sig')
        regression_rows.append(dict(split=name, **scores))
        for date, group in frames[name].groupby(frames[name].timestamp.dt.date):
            if len(group) != 48 or not group.timestamp.diff().dropna().eq(pd.Timedelta(minutes=30)).all():
                raise ValueError(f'Incomplete/nonregular day {date}; no days may be silently excluded')
            tasks.append((name, date, group.reset_index(drop=True),
                          1000+int(pd.Timestamp(date).day_of_year), models, price_ref))
    regression = pd.DataFrame(regression_rows)
    regression.to_csv(output / 'hoi_quy_cac_tap.csv', index=False, encoding='utf-8-sig')
    manifest = dict(status='RUNNING', seed=20261215, label_noise_sd_c=.20,
                    label_noise_seeds=dict(zip(SPLITS, range(4100, 4103))),
                    labels='SYNTHETIC_NOT_MEASURED', trained_on='train ONLY; all scheduled rows per profile',
                    validation_use='Evaluation only; thresholds fixed in advance; no tuning',
                    train_evaluation='In-sample retrospective diagnostics, not a causal historical backtest',
                    price_ref=price_ref, true_synthetic_parameters=parameters,
                    model_sha256=hashlib.sha256((output / 'mo_hinh_train.json').read_bytes()).hexdigest(),
                    config=asdict(Config()), cases=list(CASES), modes=['full'],
                    split_manifest=json.loads((SPLIT_DIR / 'manifest.json').read_text(encoding='utf-8')))
    (output / 'cau_hinh.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(regression.to_string(index=False), flush=True)
    rows = []
    # Ordered map makes exports deterministic regardless of worker completion order.
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for index, day_rows in enumerate(pool.map(evaluate_day, tasks, chunksize=1), 1):
            rows.extend(day_rows)
            if index % 10 == 0 or index == len(tasks):
                print(f'Completed {index}/{len(tasks)} days ({len(rows)} trials); '
                      f"latest split={day_rows[0]['split']}", flush=True)
    frame = pd.DataFrame(rows)
    frame.to_csv(output / 'tung_luot_tan_cong.csv', index=False, encoding='utf-8-sig')
    summaries = []
    for name in SPLITS:
        part = frame[frame.split.eq(name)].copy()
        part.to_csv(output / name / 'tan_cong_tung_luot.csv', index=False, encoding='utf-8-sig')
        summary = summarize(part)
        summary.insert(0, 'split', name)
        summary.to_csv(output / name / 'tong_hop_tan_cong.csv', index=False, encoding='utf-8-sig')
        summaries.append(summary)
    summary = pd.concat(summaries, ignore_index=True)
    summary.to_csv(output / 'tong_hop_tan_cong.csv', index=False, encoding='utf-8-sig')
    overview = attack_overview(frame)
    overview.to_csv(output / 'tong_quan_cac_tap.csv', index=False, encoding='utf-8-sig')
    if json.dumps(models, sort_keys=True) != model_text:
        raise RuntimeError('Frozen model mutated during evaluation')
    write_report(output, regression, overview, summary)
    plot_results(output, regression, overview)
    manifest.update(status='COMPLETED', days=len(tasks), trials=len(frame),
                    model_unchanged_after_evaluation=True)
    (output / 'cau_hinh.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(overview.to_string(index=False), flush=True)
    return regression, overview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    run(args.output, args.workers)


if __name__ == '__main__':
    main()
