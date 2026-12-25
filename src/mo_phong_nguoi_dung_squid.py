"""Squid: agent-based, trace-informed Helper Tool simulation.

IMPORTANT: This is not a human study and does not replicate Figure 5 exactly.
No Figure 6 target rates are used in agents' decisions.
Usage: python src/mo_phong_nguoi_dung_squid.py [--seeds 100]
"""
from pathlib import Path
import argparse
import csv
import json
import random
import statistics
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / 'results' / 'tich_hop_tan_cong' / 'so_sanh_3_tan_cong_theo_profile.csv'
A2_LOG = ROOT / 'results' / 'tich_hop_tan_cong' / 'a2_nhat_ky_nguoi_dung.csv'
OUT = ROOT / 'results' / 'mo_phong_nguoi_dung_cai_tien'
HOUSEHOLDS, REPEATS, DEFAULT_SEED = 10, 2, 42
STYLES = ['log', 'gauge', 'price', 'sensory', 'balanced'] * 2
ATTENTION = {
    # Probability of noticing each observable sign, assumed (not estimated from humans).
    'log':      {'extra_log': .93, 'temp_anomaly': .45, 'severe_cold': .76, 'price_spike': .16},
    'gauge':    {'extra_log': .25, 'temp_anomaly': .90, 'severe_cold': .92, 'price_spike': .23},
    'price':    {'extra_log': .16, 'temp_anomaly': .32, 'severe_cold': .72, 'price_spike': .90},
    'sensory':  {'extra_log': .18, 'temp_anomaly': .63, 'severe_cold': .96, 'price_spike': .12},
    'balanced': {'extra_log': .63, 'temp_anomaly': .72, 'severe_cold': .86, 'price_spike': .56},
}
TEMP_ABNORMAL_C, SEVERE_COLD_C, PRICE_SPIKE_RATIO = 4.0, 12.0, 4.0
# Additional opportunity to look at a sign during the Helper Tool. Explicit assumption.
HELPER_RECHECK_CHANCE = 0.55
PAPER = {'A1': (100, 90, 93), 'A2': (95, 45, 93), 'A3': (40, 10, 0)}
SIGNS = ('extra_log', 'temp_anomaly', 'severe_cold', 'price_spike')


def extract_evidence():
    if not INPUT.exists():
        raise FileNotFoundError(f'Missing {INPUT}. Run: python src\\tan_cong_theo_profile.py')
    df = pd.read_csv(INPUT)
    required = {'gia_dien_that', 'gia_dien_a3', 'nhiet_do_binh_thuong',
                'nhiet_do_a1', 'nhiet_do_a2', 'nhiet_do_a3'}
    if df.empty or not required.issubset(df.columns):
        raise ValueError(f'Trace empty or missing columns: {sorted(required - set(df.columns))}')
    result = {}
    baseline = df['nhiet_do_binh_thuong'].to_numpy(dtype=float)
    for attack in PAPER:
        temps = df[f'nhiet_do_{attack.lower()}'].to_numpy(dtype=float)
        prices = df['gia_dien_a3' if attack == 'A3' else 'gia_dien_that'].to_numpy(dtype=float)
        if not (np.all(np.isfinite(temps)) and np.all(np.isfinite(prices))):
            raise ValueError(f'Invalid numeric values in trace for {attack}')
        price_median = float(np.median(prices))
        if price_median <= 0:
            raise ValueError('Price median must be positive for ratio-based price indicator')
        # Analyst-only diagnostic: deviation from clean trace. Not shown to agents.
        delta = np.abs(temps - baseline)
        # User-visible proxy: abnormal temperature jump within the attacked trace.
        jump = float(np.max(np.abs(np.diff(temps)))) if len(temps) > 1 else 0.0
        price_ratio = float(np.max(prices) / price_median)
        result[attack] = dict(
            max_temp_diff_c=round(float(np.max(delta)), 4),
            mae_all_steps_c=round(float(np.mean(delta)), 4),
            max_observed_temp_jump_c=round(jump, 4),
            min_predicted_temp_c=round(float(np.min(temps)), 4),
            max_price_to_median_ratio=round(price_ratio, 4),
            temp_anomaly=jump >= TEMP_ABNORMAL_C,
            severe_cold=float(np.min(temps)) <= SEVERE_COLD_C,
            price_spike=price_ratio >= PRICE_SPIKE_RATIO,
        )
    # Attack event-log traces are represented by scenario-defined visibility.
    # A1: 40 forged input events visible; A2: forged events hidden in user view.
    # The number of unrelated/normal rows in A2 log must not be treated as forged events.
    a2_rows = len(pd.read_csv(A2_LOG)) if A2_LOG.exists() else None
    result['A1'].update(extra_log=True, visible_forged_events=40)
    result['A2'].update(extra_log=False, visible_forged_events=0,
                        a2_log_rows_unclassified=a2_rows)
    result['A3'].update(extra_log=False, visible_forged_events=0)
    return result


def notice(evidence, style, rng):
    return {k: bool(evidence[k] and rng.random() < ATTENTION[style][k]) for k in SIGNS}


def helper_tool_check(evidence, initial, style, rng):
    """Simplified multi-step inspection, not pixel/logic-identical Figure 5.

    The agent may inspect a real sign previously missed, with an extra opportunity.
    No real attack label is available to this function.
    """
    checked = dict(initial)
    path = []
    for field, question in [
        ('extra_log', 'Notifications: many unsolicited temperature changes?'),
        ('temp_anomaly', 'Profile graph: abrupt temperature change?'),
        ('severe_cold', 'Profile: implausibly low target temperature?'),
        ('price_spike', 'Price chart: unexpected price spike?'),
    ]:
        if not checked[field] and evidence[field]:
            # More focused checking than passive initial attention.
            p = HELPER_RECHECK_CHANCE * ATTENTION[style][field]
            checked[field] = rng.random() < p
        path.append(f'{field}={int(checked[field])}')
    return checked, ' > '.join(path)


def diagnose(visible, style, rng):
    """Assumed human ambiguity; classified only from the signs they can see."""
    if visible['price_spike']:
        return 'A3' if rng.random() < .55 else 'khong_ro'
    if visible['extra_log']:
        return 'A1' if rng.random() < .86 else 'khong_ro'
    if visible['temp_anomaly'] and not visible['extra_log']:
        return 'A2' if rng.random() < .50 else 'khong_ro'
    if visible['severe_cold']:
        return 'A1' if rng.random() < .24 else 'khong_ro'
    return 'khong_ro'


def choose_action(guess, visible, rng):
    # Separate correct diagnosis from correct action; no ground truth leakage.
    if guess in ('A1', 'A2'):
        return 'reset' if rng.random() < .88 else 'khong_xu_ly'
    if guess == 'A3':
        return 'manual' if rng.random() < .62 else 'khong_xu_ly'
    if visible['temp_anomaly'] or visible['severe_cold']:
        return 'reset' if rng.random() < .60 else 'khong_xu_ly'
    if visible['price_spike']:
        return 'manual' if rng.random() < .25 else 'khong_xu_ly'
    return 'khong_xu_ly'


def simulate(evidence, seed):
    rng = random.Random(seed)
    rows = []
    for h in range(1, HOUSEHOLDS + 1):
        style = STYLES[h - 1]
        trials = [(attack, repeat) for attack in PAPER for repeat in range(1, REPEATS + 1)]
        rng.shuffle(trials)
        for order, (attack, repeat) in enumerate(trials, 1):
            initial = notice(evidence[attack], style, rng)
            detected = any(initial.values())
            if detected:
                checked, path = helper_tool_check(evidence[attack], initial, style, rng)
                guess = diagnose(checked, style, rng)
                action = choose_action(guess, checked, rng)
            else:
                checked, path, guess, action = initial, 'no_detection', 'khong_phat_hien', 'khong_xu_ly'
            correct_action = ((attack in ('A1', 'A2') and action == 'reset')
                              or (attack == 'A3' and action == 'manual'))
            rows.append(dict(
                ho=f'H{h:02d}', phong_cach=style, thu_tu=order, lan=repeat,
                tan_cong_thuc=attack, **{f'dau_hieu_{k}': int(evidence[attack][k]) for k in SIGNS},
                **{f'thay_ban_dau_{k}': int(initial[k]) for k in SIGNS},
                **{f'thay_sau_helper_{k}': int(checked[k]) for k in SIGNS},
                helper_path=path, phat_hien=int(detected), chan_doan=guess,
                chan_doan_dung=int(guess == attack), hanh_dong=action,
                khac_phuc_dung=int(correct_action),
                nguon='GIA_LAP_CO_DAU_HIEU_TRACE_KHONG_PHAI_NGUOI_THAT',
            ))
    return rows


def summarize(rows):
    result = []
    for attack in PAPER:
        subset = [r for r in rows if r['tan_cong_thuc'] == attack]
        n = len(subset)
        row = {'tan_cong': attack, 'so_luot': n}
        for key, pct_key in [('phat_hien','phat_hien_pct'),
                             ('chan_doan_dung','chan_doan_pct'),
                             ('khac_phuc_dung','khac_phuc_pct')]:
            count = sum(r[key] for r in subset)
            row[pct_key] = round(100 * count / n, 2)
            row[key if key != 'phat_hien' else 'phat_hien_dung'] = count
        result.append(row)
    return result


def write_csv(path, rows):
    if not rows:
        return
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot_summary(summary, path):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print('No matplotlib: CSV and JSON still exported')
        return
    x = np.arange(len(summary))
    fig, ax = plt.subplots(figsize=(10, 5.5))
    w = .25
    for offset, key, label in [(-w, 'phat_hien_pct', 'Phat hien dung'),
                               (0, 'chan_doan_pct', 'Chan doan dung'),
                               (w, 'khac_phuc_pct', 'Khac phuc dung')]:
        ax.bar(x + offset, [row[key] for row in summary], width=w, label=label)
    ax.set_xticks(x, [row['tan_cong'] for row in summary])
    ax.set_ylim(0, 105)
    ax.set_ylabel('Ty le (%)')
    ax.set_title('MO PHONG TAC NHAN - QUY TRINH KIEM TRA DAU HIEU')
    ax.legend()
    fig.text(.5, .01, '10 ho x 6 luot; dau hieu tu trace; hanh vi la GIA DINH; khong phai nguoi that.',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, .06, 1, 1))
    fig.savefig(path, dpi=200)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=DEFAULT_SEED)
    parser.add_argument('--seeds', type=int, default=100,
                        help='Number of different seeds for sensitivity analysis')
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error('--seeds must be >= 1')
    OUT.mkdir(parents=True, exist_ok=True)
    evidence = extract_evidence()
    with (OUT / 'dau_hieu_trich_tu_trace.json').open('w', encoding='utf-8') as f:
        json.dump({'source': str(INPUT.relative_to(ROOT)), 'signals': evidence,
                   'assumptions': {'temp_jump_c': TEMP_ABNORMAL_C, 'severe_cold_c': SEVERE_COLD_C,
                                   'price_to_median_ratio': PRICE_SPIKE_RATIO,
                                   'helper_recheck_chance': HELPER_RECHECK_CHANCE},
                   'warning': 'No human data; assumed behavior. Clean baseline used for analyst MAE only.'},
                  f, indent=2, ensure_ascii=False)
    rows = simulate(evidence, args.seed)
    summary = summarize(rows)
    write_csv(OUT / 'chi_tiet_60_luot.csv', rows)
    write_csv(OUT / 'tong_hop_mo_phong.csv', summary)
    comparison = []
    for row in summary:
        for label, key, target in zip(('Phat hien','Chan doan','Khac phuc'),
                                      ('phat_hien_pct','chan_doan_pct','khac_phuc_pct'), PAPER[row['tan_cong']]):
            comparison.append({'tan_cong': row['tan_cong'], 'tieu_chi': label,
                               'bai_bao_pct': target, 'mo_phong_pct': row[key],
                               'chenh_lech_diem_pct': round(row[key] - target, 2)})
    write_csv(OUT / 'so_sanh_voi_bai_bao.csv', comparison)
    plot_summary(summary, OUT / 'bieu_do_mo_phong.png')
    all_seed_rows = []
    for seed in range(args.seed, args.seed + args.seeds):
        for row in summarize(simulate(evidence, seed)):
            all_seed_rows.append({'seed': seed, **row})
    write_csv(OUT / 'kiem_tra_nhieu_seed.csv', all_seed_rows)
    stable = []
    for attack in PAPER:
        ss = [r for r in all_seed_rows if r['tan_cong'] == attack]
        for key, label in [('phat_hien_pct','Phat hien'), ('chan_doan_pct','Chan doan'),
                            ('khac_phuc_pct','Khac phuc')]:
            values = [r[key] for r in ss]
            stable.append({'tan_cong': attack, 'tieu_chi': label,
                           'trung_binh_pct': round(statistics.mean(values), 2),
                           'nho_nhat_pct': min(values), 'lon_nhat_pct': max(values),
                           'so_seed': args.seeds})
    write_csv(OUT / 'do_on_dinh_nhieu_seed.csv', stable)
    print('MO PHONG TAC NHAN CO TRINH TU KIEM TRA - KHONG PHAI NGUOI THAT')
    for row in summary:
        print(f"{row['tan_cong']}: phat hien {row['phat_hien_pct']:.1f}%, "
              f"chan doan {row['chan_doan_pct']:.1f}%, "
              f"khac phuc {row['khac_phuc_pct']:.1f}% (n={row['so_luot']})")
    print(f'Da kiem tra {args.seeds} seeds; ket qua tai {OUT}')


if __name__ == '__main__':
    main()
