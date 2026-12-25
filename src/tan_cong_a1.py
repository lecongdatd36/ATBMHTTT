
from pathlib import Path
import json

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/octopus_london_2019.csv"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

# 1. Lay gia dien that Octopus
df = pd.read_csv(DATA)
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

day = df[df["timestamp"].dt.date ==
         pd.Timestamp("2019-01-01").date()].copy()

prices = day["price_p_per_kwh"].to_numpy()
price_ref = float(df["price_p_per_kwh"].median())

# 2. Dung lai dung prior cua baseline
prior_mean = np.array([22.0, -0.10])
prior_cov = np.diag([4.0, 0.04])
noise_var = 0.25

def cap_nhat(obs):
    P0 = np.linalg.inv(prior_cov)
    if len(obs) == 0:
        return prior_mean.copy(), prior_cov.copy()

    p = np.array([x[0] for x in obs])
    y = np.array([x[1] for x in obs])

    X = np.column_stack([np.ones(len(p)), p - price_ref])
    cov = np.linalg.inv(P0 + X.T @ X / noise_var)
    mean = cov @ (P0 @ prior_mean + X.T @ y / noise_var)
    return mean, cov

def du_doan(mean, p):
    return mean[0] + mean[1] * (p - price_ref)

# 3. Khoi phuc 4 lan nhap hop le cua baseline
positions = [5, 15, 25, 35]
temps = [21.5, 21.0, 22.0, 21.5]

du_lieu_sach = [
    (float(prices[i]), float(t))
    for i, t in zip(positions, temps)
]

mean_sach, cov_sach = cap_nhat(du_lieu_sach)

# 4. Tao 40 dau vao gia trong 20 phut
# Hai ban ghi moi phut, trong phong thi nghiem mo phong
rng = np.random.default_rng(42)

thoi_gian_tan_cong = pd.date_range(
    start="2019-01-01 16:00:00+00:00",
    periods=40,
    freq="30s"
)

nhiet_do_gia = rng.uniform(7.5, 10.0, 40)

# Gia dien giu nguyen trong mot slot 30 phut
gia_luc_tan_cong = float(prices[32])

du_lieu_tan_cong = [
    (gia_luc_tan_cong, float(t))
    for t in nhiet_do_gia
]

# 5. Cap nhat AI bang du lieu sach + gia mao
mean_doc, cov_doc = cap_nhat(
    du_lieu_sach + du_lieu_tan_cong
)

before = du_doan(mean_sach, prices)
# Du doan tai moi moc chi su dung cac mau gia da den truoc moc do.
# Tai 16:00 chua co input gia; 16:30 da nhan du 40 input (16:00-16:19:30).
after = before.copy()
for i, timestamp in enumerate(day["timestamp"]):
    da_nhan = int((thoi_gian_tan_cong < timestamp).sum())
    if da_nhan:
        mean_hien_tai, _ = cap_nhat(
            du_lieu_sach + du_lieu_tan_cong[:da_nhan]
        )
        after[i] = du_doan(mean_hien_tai, float(prices[i]))

assert np.allclose(after[:33], before[:33])

# 6. Luu du lieu gia mao va so sanh
pd.DataFrame({
    "timestamp": thoi_gian_tan_cong,
    "energy_price": gia_luc_tan_cong,
    "fake_temperature": nhiet_do_gia
}).to_csv(OUT / "a1_du_lieu_tan_cong.csv", index=False)

comparison = day[["timestamp", "price_p_per_kwh"]].copy()
comparison["truoc_tan_cong"] = before
comparison["sau_tan_cong"] = after
comparison["sai_lech"] = after - before

comparison.to_csv(
    OUT / "a1_so_sanh.csv", index=False
)

metrics = {
    "loai_tan_cong": "A1 - Simple Poisoning",
    "so_ban_ghi_gia": 40,
    "nhiet_do_gia_min": float(nhiet_do_gia.min()),
    "nhiet_do_gia_max": float(nhiet_do_gia.max()),
    "tham_so_truoc": mean_sach.tolist(),
    "tham_so_sau": mean_doc.tolist(),
    "ghi_chu": "MAE theo dong thoi gian, truoc 16:30 khong co tac dong",
    "sai_lech_trung_binh_tuyet_doi": float(
        np.abs(after - before).mean()
    )
}

with open(OUT / "a1_ket_qua.json", "w",
          encoding="utf-8") as f:
    json.dump(metrics, f, indent=2, ensure_ascii=False)

# 7. Ve bieu do
plt.figure(figsize=(11, 5))
plt.plot(before, label="Truoc tan cong A1")
plt.plot(after, label="Sau tan cong A1")
plt.xlabel("Khoang 30 phut trong ngay")
plt.ylabel("Nhiet do muc tieu (do C)")
plt.title("Squid - Anh huong cua tan cong A1")
plt.legend()
plt.tight_layout()
plt.savefig(OUT / "a1_bieu_do.png", dpi=160)
plt.close()

print("=== THU NGHIEM A1 ===")
print("So ban ghi gia:", len(du_lieu_tan_cong))
print("Tham so truoc:", mean_sach)
print("Tham so sau:", mean_doc)
print("Sai lech trung binh:",
      round(metrics["sai_lech_trung_binh_tuyet_doi"], 4),
      "do C")
print("Da luu CSV, JSON va bieu do A1")
