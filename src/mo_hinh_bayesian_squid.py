
from pathlib import Path
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data/processed/octopus_london_2019.csv"
OUTPUT = ROOT / "results"
OUTPUT.mkdir(parents=True, exist_ok=True)

# Doc gia dien that cua Octopus nam 2019
df = pd.read_csv(DATA_FILE)
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

if df["timestamp"].duplicated().any():
    raise ValueError("Timestamp gia dien bi trung")
assert df["price_p_per_kwh"].notna().all(), "Gia dien bi thieu"

# 5 heating profile doc lap theo mo ta cua bai bao
# Ten va khung gio cu the se doi chieu voi Figure 2 sau
profiles = {
    f"Profile_{i}": [] for i in range(1, 6)
}

# Gia tham chieu de he so doc de hieu
price_ref = float(df["price_p_per_kwh"].median())

# Moi profile co prior rieng:
# theta = [nhiet do tai gia tham chieu, do nhay theo gia]
prior_mean = np.array([22.0, -0.10], dtype=float)
prior_cov = np.diag([4.0, 0.04])

# Gia dinh ky thuat cua nhom, KHONG phai tham so Squid goc
noise_variance = 0.25

def bayesian_update(observations):
    """Cap nhat phan phoi tham so hoi quy Bayesian."""
    precision0 = np.linalg.inv(prior_cov)

    if not observations:
        return prior_mean.copy(), prior_cov.copy()

    prices = np.array([x["price"] for x in observations])
    temps = np.array([x["temperature"] for x in observations])

    X = np.column_stack([
        np.ones(len(prices)),
        prices - price_ref
    ])

    precision = precision0 + X.T @ X / noise_variance
    cov = np.linalg.inv(precision)
    mean = cov @ (
        precision0 @ prior_mean +
        X.T @ temps / noise_variance
    )
    return mean, cov

def predict(mean, cov, prices):
    prices = np.asarray(prices, dtype=float)
    X = np.column_stack([
        np.ones(len(prices)),
        prices - price_ref
    ])
    y = X @ mean
    std = np.sqrt(np.sum((X @ cov) * X, axis=1))
    return y, std

def main():
    # Luu lai trang thai mac dinh cua 5 profile
    default_states = {}

    for name in profiles:
        mean, cov = bayesian_update(profiles[name])
        default_states[name] = {
            "mean": mean.tolist(),
            "cov": cov.tolist()
        }

    with open(
        OUTPUT / "trang_thai_mac_dinh.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(default_states, f, indent=2)

    # Lay gia dien that trong ngay 01/01/2019
    day = df.loc[
        df["timestamp"].dt.date ==
        pd.Timestamp("2019-01-01").date()
    ].copy()

    prices_day = day["price_p_per_kwh"].to_numpy()
    normal_mean, normal_cov = bayesian_update(profiles["Profile_1"])
    normal_temp, normal_std = predict(
        normal_mean, normal_cov, prices_day
    )

    # MO PHONG 4 LAN NGUOI DUNG DIEU CHINH NHIET DO
    # Nhung gia dien lay tu Octopus that,
    # nhiet do la gia dinh cua nhom, khong phai du lieu tac gia.
    sample_positions = [5, 15, 25, 35]
    user_temperatures = [21.5, 21.0, 22.0, 21.5]

    for pos, temperature in zip(sample_positions, user_temperatures):
        profiles["Profile_1"].append({
            "price": float(prices_day[pos]),
            "temperature": temperature
        })

    learned_mean, learned_cov = bayesian_update(profiles["Profile_1"])
    learned_temp, learned_std = predict(
        learned_mean, learned_cov, prices_day
    )

    # Luu bang so sanh
    result = day[["timestamp", "price_p_per_kwh"]].copy()
    result["nhiet_do_mac_dinh"] = normal_temp
    result["nhiet_do_sau_khi_hoc"] = learned_temp
    result["do_bat_dinh"] = learned_std

    result.to_csv(
        OUTPUT / "ket_qua_bayesian.csv",
        index=False
    )

    # Ve bieu do
    plt.figure(figsize=(12, 6))
    time = np.arange(len(day))

    plt.plot(
        time, normal_temp,
        label="Nhiet do mac dinh",
        linestyle="--"
    )

    plt.plot(
        time, learned_temp,
        label="Nhiet do sau khi hoc"
    )

    plt.fill_between(
        time,
        learned_temp - 2.576 * learned_std,
        learned_temp + 2.576 * learned_std,
        alpha=0.2,
        label="Khoang tin cay 99% tham so"
    )

    plt.xlabel("Khoang 30 phut trong ngay")
    plt.ylabel("Nhiet do muc tieu (do C)")
    plt.title("Squid - Bayesian Linear Regression")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        OUTPUT / "bieu_do_bayesian.png",
        dpi=160
    )

    plt.close()

    print("=== KET QUA SQUID BAYESIAN ===")
    print("So ban ghi gia dien:", len(df))
    print("So heating profile:", len(profiles))
    print("Gia tham chieu:", round(price_ref, 4))
    print("Mac dinh:", normal_mean)
    print("Sau khi hoc:", learned_mean)
    print("Da luu ket qua va bieu do.")


if __name__ == "__main__":
    main()
