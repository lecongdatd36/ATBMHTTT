
from pathlib import Path
import sys
import json
import copy

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ============================================
# 1. KET NOI VOI DU AN SQUID
# ============================================

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quan_ly_5_che_do_suoi import (
    PROFILE_NAMES,
    doc_gia_dien,
    doc_trang_thai,
    cap_nhat_bayesian,
    du_doan,
)

OUT = ROOT / "results" / "thuc_nghiem_nhieu_seed"
OUT.mkdir(parents=True, exist_ok=True)

# 5 lan chay lap lai
SEEDS = [10, 20, 30, 42, 123]

# Thong so mo phong cua nhom
SO_MAU_A1 = 40
SO_MAU_A2 = 120
NHIET_DO_MIN = 7.5
NHIET_DO_MAX = 10.0

# ============================================
# 2. DOC DU LIEU GOC
# ============================================

df, gia_ref = doc_gia_dien()
lich, profiles_goc = doc_trang_thai()

ngay = pd.Timestamp("2019-01-01", tz="UTC")

day = df[
    (df["timestamp"] >= ngay) &
    (df["timestamp"] < ngay + pd.Timedelta(days=1))
].copy()

day = day.sort_values("timestamp").reset_index(drop=True)

assert len(day) == 48, "Ngay khong du 48 moc"
assert day["timestamp"].is_unique
assert day["price_p_per_kwh"].notna().all()

gia_that = day["price_p_per_kwh"].to_numpy(
    dtype=float
)

# ============================================
# 3. XAC DINH PROFILE THEO LICH
# ============================================

def profile_tai(timestamp):
    thu = int(timestamp.weekday())

    slot = (
        timestamp.hour * 2 +
        timestamp.minute // 30
    )

    return lich[str(thu)][slot]


profiles_theo_gio = [
    profile_tai(t)
    for t in day["timestamp"]
]

moc_16h = ngay + pd.Timedelta(hours=16)

profile_muc_tieu = profile_tai(moc_16h)

mask_profile = np.array([
    name == profile_muc_tieu
    for name in profiles_theo_gio
])

assert mask_profile.any()

# ============================================
# 4. DU DOAN BAYESIAN THEO LICH
# ============================================

def du_doan_lich(profiles, prices):
    models = {}

    for name in PROFILE_NAMES:
        models[name] = cap_nhat_bayesian(
            profiles[name]["observations"],
            gia_ref
        )

    temperatures = []

    for i, price in enumerate(prices):
        name = profiles_theo_gio[i]

        mean, cov = models[name]

        temperature, _ = du_doan(
            mean,
            cov,
            float(price),
            gia_ref
        )

        temperatures.append(temperature)

    return np.asarray(temperatures), models


du_doan_sach, models_sach = du_doan_lich(
    profiles_goc, gia_that
)

# ============================================
# 5. HAM TINH SAI LECH
# ============================================

def mae(y_clean, y_attack, mask=None):
    if mask is not None:
        y_clean = y_clean[mask]
        y_attack = y_attack[mask]

    return float(
        np.mean(np.abs(y_clean - y_attack))
    )


def them_mau_gia(profiles, name, prices, temperatures):
    ban_sao = copy.deepcopy(profiles)

    for price, temperature in zip(
        prices, temperatures
    ):
        ban_sao[name]["observations"].append({
            "price": float(price),
            "temperature": float(temperature)
        })

    return ban_sao


# Gia dien tai 16:00
gia_16h = float(
    day.loc[
        day["timestamp"] == moc_16h,
        "price_p_per_kwh"
    ].iloc[0]
)

# A2: 120 mau trong 60 phut
# 60 mau dau tu 16:00 den truoc 16:30
# 60 mau sau tu 16:30 den truoc 17:00

gia_16h30 = float(
    day.loc[
        day["timestamp"] ==
        moc_16h + pd.Timedelta(minutes=30),
        "price_p_per_kwh"
    ].iloc[0]
)

gia_a2 = np.concatenate([
    np.full(60, gia_16h),
    np.full(60, gia_16h30)
])

assert len(gia_a2) == SO_MAU_A2

# ============================================
# 6. A3 - EVASION CO DINH
# ============================================

# A3 khong co ngau nhien trong mo phong nay

mask_a3 = (
    (day["timestamp"] >=
     ngay + pd.Timedelta(hours=15)) &
    (day["timestamp"] <
     ngay + pd.Timedelta(hours=20))
).to_numpy()

assert mask_a3.sum() == 10

gia_bi_sua = gia_that.copy()
gia_bi_sua[mask_a3] *= 3.0

du_doan_a3, models_a3 = du_doan_lich(
    profiles_goc, gia_bi_sua
)

assert np.allclose(
    du_doan_a3[~mask_a3],
    du_doan_sach[~mask_a3]
)

for name in PROFILE_NAMES:
    assert np.allclose(
        models_sach[name][0],
        models_a3[name][0]
    )

a3_mae_ca_ngay = mae(
    du_doan_sach, du_doan_a3
)

a3_mae_trong_5_gio = mae(
    du_doan_sach,
    du_doan_a3,
    mask_a3
)

# ============================================
# 7. CHAY NHIEU SEED
# ============================================

ket_qua = []

for seed in SEEDS:
    print(f"\nDang chay seed = {seed}")

    # Tach RNG de hai kich ban doc lap
    rng_a1 = np.random.default_rng(seed)
    rng_a2 = np.random.default_rng(seed + 10000)

    # ----------------------------------------
    # A1 - SIMPLE POISONING
    # ----------------------------------------

    nhiet_do_gia_a1 = rng_a1.uniform(
        NHIET_DO_MIN,
        NHIET_DO_MAX,
        SO_MAU_A1
    )

    profiles_a1 = them_mau_gia(
        profiles_goc,
        profile_muc_tieu,
        np.full(SO_MAU_A1, gia_16h),
        nhiet_do_gia_a1
    )

    du_doan_a1, models_a1 = du_doan_lich(
        profiles_a1, gia_that
    )

    # ----------------------------------------
    # A2 - COMPLEX POISONING
    # ----------------------------------------

    nhiet_do_gia_a2 = rng_a2.uniform(
        NHIET_DO_MIN,
        NHIET_DO_MAX,
        SO_MAU_A2
    )

    profiles_a2 = them_mau_gia(
        profiles_goc,
        profile_muc_tieu,
        gia_a2,
        nhiet_do_gia_a2
    )

    du_doan_a2, models_a2 = du_doan_lich(
        profiles_a2, gia_that
    )

    # ----------------------------------------
    # KIEM TRA DOC LAP
    # ----------------------------------------

    for name in PROFILE_NAMES:
        if name != profile_muc_tieu:
            assert np.allclose(
                models_sach[name][0],
                models_a1[name][0]
            )

            assert np.allclose(
                models_sach[name][0],
                models_a2[name][0]
            )

    assert np.allclose(
        du_doan_a1[~mask_profile],
        du_doan_sach[~mask_profile]
    )

    assert np.allclose(
        du_doan_a2[~mask_profile],
        du_doan_sach[~mask_profile]
    )

    # ----------------------------------------
    # LUU CHI SO TUNG LAN
    # ----------------------------------------

    row = {
        "seed": seed,
        "profile_bi_tan_cong": profile_muc_tieu,
        "a1_mae_ca_ngay": mae(
            du_doan_sach, du_doan_a1
        ),
        "a2_mae_ca_ngay": mae(
            du_doan_sach, du_doan_a2
        ),
        "a3_mae_ca_ngay": a3_mae_ca_ngay,
        "a1_mae_profile": mae(
            du_doan_sach,
            du_doan_a1,
            mask_profile
        ),
        "a2_mae_profile": mae(
            du_doan_sach,
            du_doan_a2,
            mask_profile
        ),
        "a3_mae_trong_5_gio": a3_mae_trong_5_gio,
    }

    ket_qua.append(row)

    print(
        "A1 MAE ca ngay:",
        round(row["a1_mae_ca_ngay"], 4)
    )

    print(
        "A2 MAE ca ngay:",
        round(row["a2_mae_ca_ngay"], 4)
    )

    print(
        "A3 MAE trong 5 gio:",
        round(row["a3_mae_trong_5_gio"], 4)
    )

# ============================================
# 8. TONG HOP THONG KE
# ============================================

bang = pd.DataFrame(ket_qua)

bang.to_csv(
    OUT / "ket_qua_tung_seed.csv",
    index=False,
    encoding="utf-8-sig"
)

cot_chi_so = [
    "a1_mae_ca_ngay",
    "a2_mae_ca_ngay",
    "a3_mae_ca_ngay",
    "a1_mae_profile",
    "a2_mae_profile",
    "a3_mae_trong_5_gio",
]

thong_ke = []

for col in cot_chi_so:
    values = bang[col].to_numpy(dtype=float)

    thong_ke.append({
        "chi_so": col,
        "trung_binh": float(np.mean(values)),
        "do_lech_chuan": float(
            np.std(values, ddof=1)
        ),
        "nho_nhat": float(np.min(values)),
        "lon_nhat": float(np.max(values)),
        "so_lan_chay": len(values)
    })

tong_hop = pd.DataFrame(thong_ke)

tong_hop.to_csv(
    OUT / "tong_hop_thong_ke.csv",
    index=False,
    encoding="utf-8-sig"
)

metadata = {
    "ngay_du_lieu": "2019-01-01",
    "seeds": SEEDS,
    "so_lan_chay": len(SEEDS),
    "profile_bi_tan_cong": profile_muc_tieu,
    "a1_so_mau_gia": SO_MAU_A1,
    "a2_so_mau_gia": SO_MAU_A2,
    "a3_so_moc_can_thiep": int(mask_a3.sum()),
    "a3_he_so_gia": 3.0,
    "nhiet_do_gia_min": NHIET_DO_MIN,
    "nhiet_do_gia_max": NHIET_DO_MAX,
    "ghi_chu": (
        "Gia dien Octopus 2019; "
        "thao tac nguoi dung va thong so "
        "tan cong do nhom mo phong. "
        "A3 la kich ban co dinh, khong "
        "co tham so ngau nhien."
    )
}

with open(
    OUT / "cau_hinh_thuc_nghiem.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        metadata,
        f,
        indent=2,
        ensure_ascii=False
    )

# ============================================
# 9. VE BIEU DO
# ============================================

labels = ["A1", "A2", "A3"]

means = [
    bang["a1_mae_ca_ngay"].mean(),
    bang["a2_mae_ca_ngay"].mean(),
    bang["a3_mae_ca_ngay"].mean()
]

stds = [
    bang["a1_mae_ca_ngay"].std(ddof=1),
    bang["a2_mae_ca_ngay"].std(ddof=1),
    bang["a3_mae_ca_ngay"].std(ddof=1)
]

plt.figure(figsize=(9, 5))

plt.bar(
    labels,
    means,
    yerr=stds,
    capsize=8
)

plt.ylabel("Sai lech trung binh ca ngay (°C)")
plt.title(
    "Squid - MAE qua 5 seed "
    "(cot sai so: do lech chuan)"
)

plt.tight_layout()

plt.savefig(
    OUT / "bieu_do_nhieu_seed.png",
    dpi=180
)

plt.close()

# ============================================
# 10. IN KET QUA
# ============================================

print("\n=== TONG HOP THUC NGHIEM ===")
print("Profile bi tan cong:", profile_muc_tieu)

print(
    tong_hop.to_string(
        index=False,
        float_format=lambda x: f"{x:.4f}"
    )
)

print("\nDa luu ket qua tai:")
print(OUT)

print(
    "\nGHI CHU: A3 co do lech chuan = 0 "
    "vi 5 lan dung cung mot kich ban co dinh."
)

print(
    "Trang thai 5 profile goc "
    "khong bi thay doi."
)
