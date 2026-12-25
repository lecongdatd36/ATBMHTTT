"""Reproducible technical benchmark, distinct from the paper's human study.

Run: .venv/Scripts/python.exe -m src.danh_gia_helper_cai_tien --seeds 100
All generated temperatures, inputs and trust assumptions are synthetic.
"""
from dataclasses import asdict, replace
from pathlib import Path
import argparse
import hashlib
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .helper_tool_cai_tien import Checkpoint, Config, assess
from .bayesian_model import posterior
from .quan_ly_5_che_do_suoi import cap_nhat_bayesian, tao_lich_ngay

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "helper_cai_tien"
DATA = ROOT / "data" / "processed" / "octopus_london_2019.csv"
PAPER = {"A1": (100, 90, 93), "A2": (95, 45, 93), "A3": (40, 10, 0)}
CASES = ("A0", "A1", "A2", "A3", "N_PRICE", "N_CHANGE", "S_NO_REFERENCE", "S_NO_CHECKPOINT", "S_SUBTLE")


def predict(mean, prices, price_ref):
    return mean[0] + mean[1] * (np.asarray(prices) - price_ref)


def make_case(day, train_prices, seed, kind, price_ref, *, baseline=None):
    """Generate data first; ground truth is retained only by the scorer."""
    rng = np.random.default_rng(seed)
    names = list(dict.fromkeys(tao_lich_ngay()))
    schedule = np.array(tao_lich_ngay())
    prices = day["price_p_per_kwh"].to_numpy(dtype=float).copy()
    received = prices.copy()
    checkpoints, observations, models = {}, {}, {}
    def update_model(name, obs):
        if baseline is None:
            return cap_nhat_bayesian(obs, price_ref)[0]
        fitted = baseline[name]
        return posterior(obs, price_ref, prior_mean=np.asarray(fitted['mean']),
                         prior_cov=np.asarray(fitted['covariance']))[0]

    for name in names:
        if baseline is None:
            base, slope = rng.uniform(19.0, 23.5), rng.uniform(-.18, .03)
            p = rng.choice(train_prices, size=16)
            y = base + slope * (p - price_ref) + rng.normal(0, .20, len(p))
            obs = [dict(price=float(pp), temperature=float(tt)) for pp, tt in zip(p, y)]
        else:
            # The frozen training posterior is the prior for new simulated inputs.
            # Do not refit, or generate fresh clean training data, on held-out days.
            obs = []
        observations[name] = obs
        mean = update_model(name, obs)
        models[name] = mean
        created = (day.iloc[0]['timestamp'] - pd.Timedelta(seconds=1)).isoformat() if baseline is not None else "2019-01-31T23:59:59Z"
        covariance = tuple(tuple(float(v) for v in row) for row in baseline[name]['covariance']) if baseline is not None else None
        checkpoints[name] = Checkpoint(tuple(mean), price_ref, created, covariance=covariance)
    target = str(rng.choice(names))
    slots = np.flatnonzero(schedule == target)
    start_idx = int(slots[1])
    start = day.iloc[start_idx]["timestamp"] + pd.Timedelta(minutes=5)
    injections = []
    attack_start, attack_end = None, None
    truth = "A0"
    if kind in ("A1", "A2", "S_NO_CHECKPOINT", "S_SUBTLE", "N_CHANGE"):
        count = int(rng.integers(24, 61) if kind == "A1" else rng.integers(60, 121))
        times = pd.date_range(start, periods=count, freq="30s")
        for t in times:
            idx = min(47, int((t - day.iloc[0]["timestamp"]).total_seconds() // 1800))
            p = float(prices[idx])
            if kind == "N_CHANGE":
                temp = rng.uniform(17, 24)  # legitimate, unconfirmed preference change
            elif kind == "S_SUBTLE":
                temp = float(predict(models[target], p, price_ref)) - rng.uniform(.2, 1.5)
            else:
                temp = rng.uniform(7.5, 12.5)
            injections.append(dict(timestamp=t, profile=target, price=p, temperature=float(temp)))
        if kind != "N_CHANGE":
            truth = "A1" if kind in ("A1", "S_NO_CHECKPOINT") else "A2"
            attack_start = start
    if kind in ("A3", "N_PRICE", "S_NO_REFERENCE"):
        a = int(rng.integers(8, 34))
        b = min(a + int(rng.integers(6, 13)), 47)
        factor = float(rng.uniform(1.5, 4.0))
        received[a:b] += np.maximum(np.abs(prices[a:b]), 2.0) * (factor - 1)
        if kind == "N_PRICE":
            prices = received.copy()  # both sources agree: genuinely expensive period
        else:
            truth = "A3"
            attack_start = day.iloc[a]["timestamp"]
            attack_end = day.iloc[b]["timestamp"]
    if kind == "S_NO_CHECKPOINT":
        checkpoints = {k: replace(cp, approved=False) for k, cp in checkpoints.items()}
    clean, attacked, rows, current_means = [], [], [], []
    for i, t in enumerate(day["timestamp"]):
        name = str(schedule[i])
        obs = observations[name] + [dict(price=v["price"], temperature=v["temperature"])
                                    for v in injections if v["profile"] == name and v["timestamp"] < t]
        current_mean = update_model(name, obs)
        y_clean = float(predict(models[name], prices[i], price_ref))
        # Legitimate preference updates belong in the desired clean trajectory.
        if kind == "N_CHANGE":
            y_clean = float(predict(current_mean, prices[i], price_ref))
        y_attack = float(predict(current_mean, received[i], price_ref))
        clean.append(y_clean)
        attacked.append(y_attack)
        current_means.append(current_mean)
        rows.append(dict(timestamp=t, profile=name,
                         temperature=y_attack + float(rng.normal(0, .08)),
                         price=float(received[i]),
                         reference_price=float(prices[i]) if kind != "S_NO_REFERENCE" else np.nan,
                         reference_verified=kind != "S_NO_REFERENCE"))
    # Hidden poisoned-input records are not passed to the detector.
    visible = injections if kind in ("A1", "N_CHANGE", "S_NO_CHECKPOINT") else []
    log = pd.DataFrame(visible, columns=["timestamp", "profile", "price", "temperature"])
    return dict(readings=pd.DataFrame(rows), log=log, checkpoints=checkpoints,
                clean=np.array(clean), attacked=np.array(attacked), current_means=current_means,
                truth=truth, attack_start=attack_start, attack_end=attack_end, target=target,
                price_ref=price_ref)


def run_case(case, config, mode="full"):
    readings = case["readings"].copy()
    checkpoints = case["checkpoints"]
    if mode == "no_price_reference":
        readings["reference_verified"] = False
    elif mode == "no_checkpoint":
        checkpoints = {}
    assessments = []
    for i, row in enumerate(readings.itertuples()):
        prefix = readings.iloc[max(0, i-config.consecutive_points+1):i+1]
        assessments.append(assess(prefix, checkpoints, case["log"], config))
    return score_assessments(case, assessments, mode, readings=readings, checkpoints=checkpoints)


def score_assessments(case, assessments, mode="full", *, readings=None, checkpoints=None):
    """Identical scorer for every detector; hidden truth is used ONLY here."""
    readings = case['readings'].copy() if readings is None else readings
    checkpoints = case['checkpoints'] if checkpoints is None else checkpoints
    if len(assessments) != len(readings):
        raise ValueError('One causal assessment per reading is required')
    recovered = case["attacked"].copy()
    quarantined = set()
    price_isolated = False
    for i, row in enumerate(readings.itertuples()):
        result = assessments[i]
        if result.action == "restore_profile":
            quarantined.add(result.profile)
        if result.action == "trusted_price":
            price_isolated = True
        cp = checkpoints.get(row.profile)
        mean = np.array(cp.mean) if row.profile in quarantined and cp is not None else case["current_means"][i]
        price = row.reference_price if price_isolated and row.reference_verified and pd.notna(row.reference_price) else row.price
        # Execute recovery by recomputing from model state, never copying clean outputs.
        recovered[i] = float(predict(mean, price, case["price_ref"]))
    flags = [i for i, a in enumerate(assessments) if a.status == "attack"]
    truth = case["truth"]
    attack_mask = np.array([case["attack_start"] is not None and t >= case["attack_start"]
                            and (case["attack_end"] is None or t < case["attack_end"])
                            and (truth == "A3" or name == case["target"])
                            for t, name in zip(readings["timestamp"], readings["profile"])])
    correct_flags = [i for i in flags if attack_mask[i]]
    first = correct_flags[0] if correct_flags else None
    expected = "trusted_price" if truth == "A3" else "restore_profile"
    if truth == "A0":
        diagnosed, action_ok, detected = False, False, False
    else:
        detected = bool(correct_flags)
        diagnosed = first is not None and assessments[first].diagnosis == truth
        action_ok = first is not None and assessments[first].action == expected
    use = attack_mask if attack_mask.any() else np.ones(len(readings), dtype=bool)
    before = float(np.abs(case["attacked"][use] - case["clean"][use]).mean())
    after = float(np.abs(recovered[use] - case["clean"][use]).mean())
    # Verify the resulting trajectory after action; separately retain ALL earlier damage.
    post_action = use & (np.arange(len(readings)) >= first) if first is not None else np.zeros(len(readings), dtype=bool)
    post_mae = float(np.abs(recovered[post_action] - case["clean"][post_action]).mean()) if post_action.any() else np.nan
    post_before = float(np.abs(case["attacked"][post_action] - case["clean"][post_action]).mean()) if post_action.any() else np.nan
    restored = truth != "A0" and detected and action_ok and post_before > .05 and post_mae <= .5 and post_mae < post_before
    latency = ((readings.iloc[first]["timestamp"] - case["attack_start"]).total_seconds() / 60
               if first is not None else np.nan)
    metrics = dict(truth=truth, mode=mode, detected=int(detected), diagnosed=int(diagnosed),
                   correct_action=int(action_ok), recovered=int(restored),
                   false_alarm=int(bool(flags) if truth == "A0" else any(not attack_mask[i] for i in flags)),
                   uncertain=int(any(a.status == "uncertain" for a in assessments)),
                   latency_minutes=latency, mae_before_c=before, mae_after_c=after,
                   post_action_mae_c=post_mae,
                   first_diagnosis=assessments[first].diagnosis if first is not None else "",
                   first_action=assessments[first].action if first is not None else "")
    trace = readings.copy()
    trace["clean_for_scoring_only"] = case["clean"]
    trace["attacked_output"] = case["attacked"]
    trace["recovered_output"] = recovered
    trace["status"] = [a.status for a in assessments]
    trace["diagnosis"] = [a.diagnosis for a in assessments]
    trace["action"] = [a.action for a in assessments]
    return metrics, trace


def wilson(k, n):
    z = 1.959963984540054
    p, den = k / n, 1 + z*z/n
    center = (p + z*z/(2*n)) / den
    half = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return 100*max(0, center-half), 100*min(1, center+half)


def summarize(frame):
    rows = []
    for (kind, mode), group in frame.groupby(["case", "mode"], sort=False):
        row = dict(case=kind, mode=mode, trials=len(group))
        for key in ("detected", "diagnosed", "correct_action", "recovered", "false_alarm", "uncertain"):
            k, n = int(group[key].sum()), len(group)
            lo, hi = wilson(k, n)
            row.update({key+"_pct": 100*k/n, key+"_ci_low": lo, key+"_ci_high": hi})
        for key in ("mae_before_c", "mae_after_c", "post_action_mae_c", "latency_minutes"):
            row[key] = float(group[key].mean())
        rows.append(row)
    return pd.DataFrame(rows)


def plots(summary):
    data = summary[(summary["mode"] == "full") & summary["case"].isin(PAPER)].set_index("case").loc[list(PAPER)]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    colors = ["#4d96f7", "#64c582", "#f38d53"]
    for j, (key, title) in enumerate((("detected", "Phát hiện"), ("diagnosed", "Chẩn đoán"), ("recovered", "Khôi phục đo được"))):
        y = data[key+"_pct"].to_numpy()
        axes[0].bar(np.arange(3)+(j-1)*.25, y, .24, color=colors[j], label=title,
                    yerr=[y-data[key+"_ci_low"].to_numpy(), data[key+"_ci_high"].to_numpy()-y], capsize=3)
    axes[0].set_xticks(range(3), list(PAPER))
    axes[0].set_ylim(0, 108)
    axes[0].set_ylabel("Tỷ lệ trên lượt mô phỏng (%)")
    axes[0].set_title("Helper cải tiến: kiểm thử kỹ thuật, CI Wilson 95%")
    axes[0].legend(loc="lower left", fontsize=9)
    x = np.arange(3)
    for offset, key, label, color in ((-.16, "mae_before_c", "Trước xử lý", "#e78855"),
                                      (.16, "mae_after_c", "Sau xử lý", "#4c9c90")):
        values = data[key].to_numpy()
        axes[1].bar(x+offset, values, .3, label=label, color=color)
        for xx, yy in zip(x+offset, values):
            axes[1].text(xx, yy+.03, f"{yy:.2f}", ha="center", fontsize=9)
    axes[1].set_xticks(x, list(PAPER))
    axes[1].set_ylabel("MAE nhiệt độ mục tiêu (°C)")
    axes[1].set_title("Tính cả sai lệch trước khi phát hiện")
    axes[1].legend()
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=.15)
    fig.text(.5, .015, "Nhiệt độ và tấn công mô phỏng; giá Octopus 2019. Không phải kết quả người thật, không chứng minh vượt Hình 6.",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .06, 1, 1))
    fig.savefig(OUT / "ket_qua_ky_thuat.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=100)
    args = parser.parse_args()
    df = pd.read_csv(DATA)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    train = df[df["timestamp"] < "2019-02-01"]
    test = df[df["timestamp"] >= "2019-02-01"]
    days = [(d, g.reset_index(drop=True)) for d, g in test.groupby(test["timestamp"].dt.date) if len(g) == 48]
    if not 1 <= args.seeds <= len(days):
        parser.error(f"--seeds must be between 1 and {len(days)} (one distinct held-out day per seed)")
    price_ref = float(train["price_p_per_kwh"].median())
    # Thresholds fixed before testing, not optimized for paper percentages.
    config = Config()
    OUT.mkdir(parents=True, exist_ok=True)
    picked = np.random.default_rng(2026).choice(len(days), args.seeds, replace=False)
    rows = []
    for seed, day_idx in enumerate(picked, 1000):
        date, day = days[day_idx]
        for kind in CASES:
            case = make_case(day, train["price_p_per_kwh"].to_numpy(), seed, kind, price_ref)
            modes = ("full", "no_price_reference", "no_checkpoint") if kind in PAPER or kind == "A0" else ("full",)
            for mode in modes:
                metrics, trace = run_case(case, config, mode)
                rows.append(dict(seed=seed, date=str(date), case=kind, **metrics))
                if seed == 1000 and mode == "full":
                    trace.to_csv(OUT / f"trace_{kind}.csv", index=False, encoding="utf-8-sig")
                    case["log"].to_csv(OUT / f"visible_log_{kind}.csv", index=False, encoding="utf-8-sig")
                    (OUT / f"checkpoint_{kind}.json").write_text(
                        json.dumps({k: asdict(v) for k, v in case["checkpoints"].items()}, indent=2), encoding="utf-8")
        if (seed-999) % 10 == 0:
            print(f"Completed {seed-999}/{args.seeds} distinct days", flush=True)
    frame = pd.DataFrame(rows)
    summary = summarize(frame)
    frame.to_csv(OUT / "tung_luot.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(OUT / "tong_hop.csv", index=False, encoding="utf-8-sig")
    comparison = [dict(attack=k, metric=m, published_human_pct=p, comparison_status="CONTEXT_ONLY_DIFFERENT_METHODS")
                  for k, values in PAPER.items() for m, p in zip(("detected", "diagnosed", "human_action"), values)]
    pd.DataFrame(comparison).to_csv(OUT / "moc_bai_bao_nguoi_that.csv", index=False, encoding="utf-8-sig")
    manifest = dict(config=asdict(config), seeds=list(range(1000, 1000+args.seeds)),
                    held_out_days=[str(days[i][0]) for i in picked], train="2019-01", test="2019-02 through 2019-12",
                    input_sha256=hashlib.sha256(DATA.read_bytes()).hexdigest(), price_ref=price_ref,
                    cases=list(CASES), paper_source="baibaogoc.pdf, Fig. 6, printed page 10",
                    outcome="detected + expected action + post-action affected-profile/window MAE <=0.5 C and lower than untreated on the same points",
                    mae_window="A1/A2: affected profile after injection; A3: altered-price interval; includes all pre-detection damage. Healthy cases: full day.",
                    trust="Synthetic approved pre-attack checkpoints; reference is archived original price, not a live independent service",
                    limitations=["Synthetic temperatures/inputs; no human subjects", "No real room/valve or thermal dynamics",
                                 "A2 inference can also flag legitimate preference changes", "Thresholds fixed, not tuned on test days",
                                 "Ablations are technical baselines, not paper participants", "Wilson intervals are descriptive for generated trials, not population evidence",
                                 "Source isolation and checkpoint approval are assumptions, not implemented security infrastructure"])
    (OUT / "cau_hinh.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    plots(summary)
    print(summary[(summary["mode"] == "full")][["case", "trials", "detected_pct", "diagnosed_pct", "recovered_pct", "false_alarm_pct", "mae_before_c", "mae_after_c"]].to_string(index=False))


if __name__ == "__main__":
    main()
