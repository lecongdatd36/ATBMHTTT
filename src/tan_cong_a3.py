
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/octopus_london_2019.csv"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA)
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

ngay = pd.Timestamp("2019-01-01").date()
day = df[df["timestamp"].dt.date == ngay].copy()
day = day.sort_values("timestamp").reset_index(drop=True)

assert len(day) == 48, "Ngay chon khong du 48 moc"

price_ref = float(df["price_p_per_kwh"].median())
gia_that = day["price_p_per_kwh"].to_numpy(dtype=float)

# Su dung dung 4 thao tac hop le cua baseline
positions = [5, 15, 25, 35]
temps = [21.5, 21.0, 22.0, 21.5]

prior_mean = np.array([22.0, -0.1])
prior_cov = np.diag([4.0, 0.04])
noise_var = 0.25

X = np.column_stack([
    np.ones(len(positions)),
    gia_that[positions] - price_ref
])

P0 = np.linalg.inv(prior_cov)
P = P0 + X.T @ X / noise_var
cov = np.linalg.inv(P)
model = cov @ (
    P0 @ prior_mean +
    X.T @ np.array(temps) / noise_var
)

def du_doan(prices):
    return model[0] + model[1] * (prices - price_ref)

# A3: can thiep gia dien tu 15:00 den truoc 20:00 UTC
bat_dau = pd.Timestamp("2019-01-01 15:00:00+00:00")
ket_thuc = pd.Timestamp("2019-01-01 20:00:00+00:00")

mask = (
    (day["timestamp"] >= bat_dau) &
    (day["timestamp"] < ket_thuc)
).to_numpy()

# Gia dinh cua nhom: gia nhan 3 lan trong 5 gio
he_so_gia = 3.0

gia_bi_sua = gia_that.copy()
gia_bi_sua[mask] *= he_so_gia

truoc = du_doan(gia_that)
trong_tan_cong = du_doan(gia_bi_sua)

ket_qua = day[["timestamp", "price_p_per_kwh"]].copy()
ket_qua["gia_dien_bi_sua"] = gia_bi_sua
ket_qua["du_doan_binh_thuong"] = truoc
ket_qua["du_doan_khi_a3"] = trong_tan_cong
ket_qua["sai_lech"] = trong_tan_cong - truoc
ket_qua["dang_bi_tan_cong"] = mask

ket_qua.to_csv(
    OUT / "a3_so_sanh.csv",
    index=False
)

# Kiem tra co dung 5 gio va co khoi phuc khong
assert mask.sum() == 10
assert np.array_equal(gia_bi_sua[~mask], gia_that[~mask])
assert np.array_equal(trong_tan_cong[~mask], truoc[~mask])

metrics = {
    "tan_cong": "A3 - Evasion",
    "bat_dau": str(bat_dau),
    "ket_thuc": str(ket_thuc),
    "thoi_luong_gio": 5,
    "so_moc_gia_bi_sua": int(mask.sum()),
    "he_so_nhan_gia_gia_dinh": he_so_gia,
    "tham_so_mo_hinh_khong_doi": model.tolist(),
    "sai_lech_trung_binh_trong_tan_cong": float(
        np.mean(np.abs(trong_tan_cong[mask] - truoc[mask]))
    ),
    "sai_lech_lon_nhat": float(
        np.max(np.abs(trong_tan_cong - truoc))
    ),
    "sai_lech_sau_tan_cong": float(
        np.max(np.abs(trong_tan_cong[~mask] - truoc[~mask]))
    )
}

with open(
    OUT / "a3_ket_qua.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(metrics, f, ensure_ascii=False, indent=2)

fig, ax = plt.subplots(figsize=(12, 6))

ax.plot(truoc, label="Nhiet do binh thuong")
ax.plot(trong_tan_cong, label="Nhiet do khi A3")
ax.axvspan(30, 39, alpha=0.15, label="5 gio tan cong")

ax.set_xlabel("Khoang 30 phut trong ngay")
ax.set_ylabel("Nhiet do muc tieu (do C)")
ax.set_title("Squid - Evasion Attack A3")
ax.legend()
fig.tight_layout()
fig.savefig(OUT / "a3_bieu_do.png", dpi=160)
plt.close(fig)

print("=== THU NGHIEM A3 ===")
print("Thoi luong: 5 gio")
print("So moc gia bi sua:", mask.sum())
print("Tham so Bayesian:", model)
print(
    "Sai lech trung binh trong A3:",
    round(metrics["sai_lech_trung_binh_trong_tan_cong"], 4),
    "do C"
)
print(
    "Sai lech sau A3:",
    metrics["sai_lech_sau_tan_cong"],
    "do C"
)
print("Da luu CSV, JSON va bieu do A3")
