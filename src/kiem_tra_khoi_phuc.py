
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/octopus_london_2019.csv"
OUT = ROOT / "results"

df = pd.read_csv(DATA)
price_ref = float(df["price_p_per_kwh"].median())

# Trang thai mac dinh cua mo hinh mo phong
prior = np.array([22.0, -0.1])

def du_doan_mac_dinh(gia):
    gia = np.asarray(gia, dtype=float)
    return prior[0] + prior[1] * (gia - price_ref)

ket_qua = []

for ten in ["a1", "a2"]:
    csv_path = OUT / f"{ten}_so_sanh.csv"
    bang = pd.read_csv(csv_path)

    gia = bang["price_p_per_kwh"].to_numpy()

    if ten == "a1":
        truoc = bang["truoc_tan_cong"].to_numpy()
        sau = bang["sau_tan_cong"].to_numpy()
    else:
        truoc = bang["before_A2"].to_numpy()
        sau = bang["after_A2"].to_numpy()

    # Reset profile ve trang thai mac dinh
    sau_reset = du_doan_mac_dinh(gia)

    bang["sau_reset"] = sau_reset
    bang.to_csv(
        OUT / f"{ten}_sau_khoi_phuc.csv",
        index=False
    )

    ket_qua.append({
        "tan_cong": ten.upper(),
        "bien_phap": "Reset profile ve mac dinh",
        "sai_lech_khi_tan_cong": float(
            np.abs(sau - truoc).mean()
        ),
        "sai_lech_reset_voi_mo_hinh_sach": float(
            np.abs(sau_reset - truoc).mean()
        ),
        "trang_thai": "Da loai bo tham so bi dau doc"
    })

# A3: trong luc nguon gia khong dang tin cay,
# chuyen sang dieu khien thu cong
a3 = pd.read_csv(OUT / "a3_so_sanh.csv")

dang_tan_cong = a3["dang_bi_tan_cong"].astype(bool)

# Muc nhiet do thu cong do nhom chon
nhiet_do_thu_cong = 21.5

a3["che_do"] = np.where(
    dang_tan_cong,
    "THU_CONG",
    "AI"
)

a3["nhiet_do_dieu_khien"] = np.where(
    dang_tan_cong,
    nhiet_do_thu_cong,
    a3["du_doan_binh_thuong"]
)

a3.to_csv(
    OUT / "a3_sau_khoi_phuc.csv",
    index=False
)

assert (a3.loc[dang_tan_cong, "che_do"] == "THU_CONG").all()

ket_qua.append({
    "tan_cong": "A3",
    "bien_phap": "Chuyen sang dieu khien thu cong",
    "nhiet_do_thu_cong": nhiet_do_thu_cong,
    "so_moc_dieu_khien_thu_cong": int(dang_tan_cong.sum()),
    "trang_thai": "Khong dung du doan AI trong thoi gian A3"
})

with open(
    OUT / "tong_hop_khoi_phuc.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        ket_qua, f,
        indent=2,
        ensure_ascii=False
    )

print("=== KIEM TRA KHOI PHUC SQUID ===")

for kq in ket_qua:
    print("\nTan cong:", kq["tan_cong"])
    print("Bien phap:", kq["bien_phap"])
    print("Trang thai:", kq["trang_thai"])

print("\nDa luu ket qua khoi phuc.")
