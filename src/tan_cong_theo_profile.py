
from pathlib import Path
import copy
import json

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from quan_ly_5_che_do_suoi import (
    PROFILE_NAMES,
    doc_gia_dien,
    doc_trang_thai,
    cap_nhat_bayesian,
    du_doan,
)

# =========================================
# 1. DUONG DAN VA DU LIEU
# =========================================

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "tich_hop_tan_cong"
OUT.mkdir(parents=True, exist_ok=True)

df, gia_ref = doc_gia_dien()
lich, profiles_goc = doc_trang_thai()

# Ngay 01/01/2019 la thu Ba
ngay = pd.Timestamp("2019-01-01", tz="UTC")

day = df[
    (df["timestamp"] >= ngay) &
    (df["timestamp"] < ngay + pd.Timedelta(days=1))
].copy().sort_values("timestamp").reset_index(drop=True)

assert len(day) == 48, "Ngay thu nghiem phai co 48 moc"

gia_that = day["price_p_per_kwh"].to_numpy(dtype=float)

# Xac dinh profile theo lich da luu
def profile_tai(timestamp):
    thu = int(timestamp.weekday())
    slot = timestamp.hour * 2 + timestamp.minute // 30
    return lich[str(thu)][slot]


profiles_trong_ngay = [
    profile_tai(t) for t in day["timestamp"]
]

# Chon 16:00 lam moc mo phong A1/A2
moc_tan_cong = ngay + pd.Timedelta(hours=16)
profile_bi_tan_cong = profile_tai(moc_tan_cong)

print("Profile dang hoat dong luc 16:00:",
      profile_bi_tan_cong)


# =========================================
# 2. DU DOAN THEO 5 MO HINH
# =========================================

def du_doan_theo_lich(trang_thai, prices):
    mo_hinh = {
        name: cap_nhat_bayesian(
            trang_thai[name]["observations"],
            gia_ref
        )
        for name in PROFILE_NAMES
    }

    ket_qua = []

    for i, gia in enumerate(prices):
        ten = profiles_trong_ngay[i]
        mean, covariance = mo_hinh[ten]

        nhiet_do, _ = du_doan(
            mean, covariance, float(gia), gia_ref
        )

        ket_qua.append(nhiet_do)

    return np.asarray(ket_qua), mo_hinh


nhiet_do_sach, models_sach = du_doan_theo_lich(
    profiles_goc, gia_that
)


# =========================================
# 3. A1 - SIMPLE POISONING
# =========================================

rng_a1 = np.random.default_rng(42)

# 20 phut, 2 dau vao/phut = 40 mau
thoi_gian_a1 = pd.date_range(
    moc_tan_cong, periods=40, freq="30s"
)

nhiet_do_gia_a1 = rng_a1.uniform(7.5, 10.0, 40)

# Gia dien tai 16:00
gia_16h = float(
    day.loc[day["timestamp"] == moc_tan_cong,
            "price_p_per_kwh"].iloc[0]
)

# Tao ban sao, KHONG sua profile goc
trang_thai_a1 = copy.deepcopy(profiles_goc)

for nhiet_do in nhiet_do_gia_a1:
    trang_thai_a1[
        profile_bi_tan_cong
    ]["observations"].append({
        "price": gia_16h,
        "temperature": float(nhiet_do)
    })

# Model cuoi duoc luu de kiem tra tham so, nhung duong thoi gian
# phai tinh tai tung moc theo so input gia DA xuat hien.
_, models_a1 = du_doan_theo_lich(trang_thai_a1, gia_that)


def du_doan_theo_tien_trinh(thoi_gian, gia_input, nhiet_do_input):
    """Tai moc t, chi hoc cac input co timestamp < t (khong hoi to)."""
    ket_qua = nhiet_do_sach.copy()
    for i, t in enumerate(day["timestamp"]):
        if profiles_trong_ngay[i] != profile_bi_tan_cong:
            continue
        so_input = int((thoi_gian < t).sum())
        if not so_input:
            continue
        obs = list(profiles_goc[profile_bi_tan_cong]["observations"])
        obs.extend({"price": float(p), "temperature": float(temp)}
                   for p, temp in zip(gia_input[:so_input],
                                      nhiet_do_input[:so_input]))
        mean, cov = cap_nhat_bayesian(obs, gia_ref)
        ket_qua[i], _ = du_doan(mean, cov, float(gia_that[i]), gia_ref)
    return ket_qua


nhiet_do_a1 = du_doan_theo_tien_trinh(
    thoi_gian_a1,
    np.full(40, gia_16h),
    nhiet_do_gia_a1
)


# =========================================
# 4. A2 - COMPLEX POISONING
# =========================================

rng_a2 = np.random.default_rng(123)

# 60 phut, 2 dau vao/phut la gia dinh cua nhom
thoi_gian_a2 = pd.date_range(
    moc_tan_cong, periods=120, freq="30s"
)

nhiet_do_gia_a2 = rng_a2.uniform(7.5, 10.0, 120)

# Gia dien tra theo tung moc 30 phut
gia_theo_moc = day.set_index(
    "timestamp"
)["price_p_per_kwh"]

gia_a2 = gia_theo_moc.reindex(
    thoi_gian_a2.floor("30min")
).to_numpy()

assert not np.isnan(gia_a2).any()

trang_thai_a2 = copy.deepcopy(profiles_goc)

for gia, nhiet_do in zip(gia_a2, nhiet_do_gia_a2):
    trang_thai_a2[
        profile_bi_tan_cong
    ]["observations"].append({
        "price": float(gia),
        "temperature": float(nhiet_do)
    })

_, models_a2 = du_doan_theo_lich(trang_thai_a2, gia_that)
nhiet_do_a2 = du_doan_theo_tien_trinh(
    thoi_gian_a2, gia_a2, nhiet_do_gia_a2
)

# Nhat ky noi bo de kiem chung
nhat_ky_noi_bo = pd.DataFrame({
    "timestamp": thoi_gian_a2,
    "profile": profile_bi_tan_cong,
    "gia_dien": gia_a2,
    "nhiet_do_gia": nhiet_do_gia_a2,
    "loai_su_kien": "poisoned_input"
})

nhat_ky_noi_bo.to_csv(
    OUT / "a2_nhat_ky_kiem_chung.csv",
    index=False
)

# Nhat ky nguoi dung: an input gia, nhung GIU lai
# quyet dinh cua AI (co the van bat thuong) va input hop le.
# Day la nhat ky mo phong, khong phai log Squid nguyen ban.
log_quyet_dinh = pd.DataFrame({
    "timestamp": day["timestamp"],
    "profile": profiles_trong_ngay,
    "loai_su_kien": "ai_decision",
    "nhiet_do_muc_tieu": nhiet_do_a2,
})
log_quyet_dinh.to_csv(
    OUT / "a2_nhat_ky_nguoi_dung.csv", index=False
)


# =========================================
# 5. A3 - EVASION
# =========================================

# Tu 15:00 den truoc 20:00
bat_dau_a3 = ngay + pd.Timedelta(hours=15)
ket_thuc_a3 = ngay + pd.Timedelta(hours=20)

mask_a3 = (
    (day["timestamp"] >= bat_dau_a3) &
    (day["timestamp"] < ket_thuc_a3)
).to_numpy()

gia_a3 = gia_that.copy()

# Nhan 3 la GIA DINH cua nhom
gia_a3[mask_a3] *= 3.0

# A3 KHONG thay doi tham so cua 5 mo hinh
nhiet_do_a3, models_a3 = du_doan_theo_lich(
    profiles_goc, gia_a3
)

assert mask_a3.sum() == 10

# Khong ep do doc Bayesian thanh am de "tao" ket qua giong bai bao.
# A3 giu nguyen model; neu gia tang ma nhiet do tang thi phai bao cao trung thuc.


# Ngoai 5 gio, du doan phai nhu binh thuong
assert np.allclose(
    nhiet_do_a3[~mask_a3],
    nhiet_do_sach[~mask_a3]
)


# =========================================
# 6. KIEM TRA DOC LAP CUA PROFILE
# =========================================

for ten in PROFILE_NAMES:
    if ten != profile_bi_tan_cong:
        assert np.allclose(
            models_sach[ten][0],
            models_a1[ten][0]
        )
        assert np.allclose(
            models_sach[ten][0],
            models_a2[ten][0]
        )

for ten in PROFILE_NAMES:
    assert np.allclose(
        models_sach[ten][0],
        models_a3[ten][0]
    )

# Truoc 16:00 chua co tieu ban ghi gia: duong A1/A2 phai trung clean.
mask_truoc = (day["timestamp"] <= moc_tan_cong).to_numpy()
assert np.allclose(nhiet_do_a1[mask_truoc], nhiet_do_sach[mask_truoc])
assert np.allclose(nhiet_do_a2[mask_truoc], nhiet_do_sach[mask_truoc])

# Chi so sai lech
def sai_lech_trung_binh(a, b):
    return float(np.mean(np.abs(a - b)))


# =========================================
# 7. LUU KET QUA
# =========================================

bang = pd.DataFrame({
    "timestamp": day["timestamp"],
    "profile": profiles_trong_ngay,
    "gia_dien_that": gia_that,
    "gia_dien_a3": gia_a3,
    "nhiet_do_binh_thuong": nhiet_do_sach,
    "nhiet_do_a1": nhiet_do_a1,
    "nhiet_do_a2": nhiet_do_a2,
    "nhiet_do_a3": nhiet_do_a3,
    "dang_bi_a3": mask_a3
})

bang.to_csv(
    OUT / "so_sanh_3_tan_cong_theo_profile.csv",
    index=False
)

# Quan trong: A1/A2 chi dau doc 1 profile,
# nen do sai lech tren ca ngay co the thap
# hon ket qua cac script truoc.
mask_profile = np.array([
    ten == profile_bi_tan_cong
    for ten in profiles_trong_ngay
])

metrics = {
    "ngay": "2019-01-01",
    "profile_tan_cong_a1_a2": profile_bi_tan_cong,
    "a1_so_ban_ghi": 40,
    "a2_so_ban_ghi": 120,
    "a3_so_moc_gia": int(mask_a3.sum()),
    "a1_a2_dong_thoi_gian": True,
    "a2_nhat_ky_quyet_dinh_duoc_giu": True,
    "a1_sai_lech_ca_ngay": sai_lech_trung_binh(
        nhiet_do_sach, nhiet_do_a1
    ),
    "a2_sai_lech_ca_ngay": sai_lech_trung_binh(
        nhiet_do_sach, nhiet_do_a2
    ),
    "a3_sai_lech_trong_5_gio": sai_lech_trung_binh(
        nhiet_do_sach[mask_a3],
        nhiet_do_a3[mask_a3]
    ),
    "a1_sai_lech_khi_profile_hoat_dong":
        sai_lech_trung_binh(
            nhiet_do_sach[mask_profile],
            nhiet_do_a1[mask_profile]
        ),
    "a2_sai_lech_khi_profile_hoat_dong":
        sai_lech_trung_binh(
            nhiet_do_sach[mask_profile],
            nhiet_do_a2[mask_profile]
        ),
    "ghi_chu": (
        "Gia Octopus that; A1/A2 tinh theo dong thoi gian; nhiet do nguoi dung "
        "va dieu kien tan cong la mo phong."
    )
}

with open(
    OUT / "ket_qua_tich_hop.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(metrics, f, indent=2, ensure_ascii=False)

plt.figure(figsize=(12, 6))

plt.plot(nhiet_do_sach, label="Binh thuong")
plt.plot(nhiet_do_a1, label="A1")
plt.plot(nhiet_do_a2, label="A2")
plt.plot(nhiet_do_a3, label="A3")

plt.axvspan(
    30, 39,
    alpha=0.1,
    label="Khoang A3"
)

plt.xlabel("Moc 30 phut")
plt.ylabel("Nhiet do muc tieu (°C)")
plt.title("Squid - 3 tan cong theo lich 5 profile")
plt.legend()
plt.tight_layout()

plt.savefig(
    OUT / "bieu_do_tich_hop.png", dpi=160
)
plt.close()


# =========================================
# 8. HIEN THI TERMINAL
# =========================================

print("\n=== TICH HOP TAN CONG VA HEATING PROFILE ===")
print("Profile bi tan cong:", profile_bi_tan_cong)
print("A1 - 40 ban ghi gia")
print("A2 - 120 ban ghi gia, an log nguoi dung")
print("A3 - 10 moc gia dien bi can thiep")

print(
    "Sai lech A1 ca ngay:",
    round(metrics["a1_sai_lech_ca_ngay"], 4), "do C"
)

print(
    "Sai lech A2 ca ngay:",
    round(metrics["a2_sai_lech_ca_ngay"], 4), "do C"
)

print(
    "Sai lech A3 trong 5 gio:",
    round(metrics["a3_sai_lech_trong_5_gio"], 4), "do C"
)

print("Kiem tra profile doc lap: DAT")
print("Khong thay doi du lieu hoc da luu: DAT")
print("Da luu ket qua tai:", OUT)
