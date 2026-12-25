
from pathlib import Path
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "tich_hop_tan_cong"

bang = pd.read_csv(
    OUT / "so_sanh_3_tan_cong_theo_profile.csv"
)

with open(
    OUT / "ket_qua_tich_hop.json",
    encoding="utf-8"
) as f:
    ket_qua = json.load(f)

profile_muc_tieu = ket_qua["profile_tan_cong_a1_a2"]

def kiem_tra(dieu_kien, ten):
    if not dieu_kien:
        raise AssertionError(f"KHONG DAT: {ten}")
    print(f"[DAT] {ten}")

print("=== KIEM THU TICH HOP SQUID ===")

# 1. Du 48 moc trong ngay
kiem_tra(
    len(bang) == 48,
    "Du 48 moc gia dien"
)

# 2. Profile bi tan cong phai hop le
kiem_tra(
    profile_muc_tieu in [
        f"Profile_{i}" for i in range(1, 6)
    ],
    "Profile tan cong hop le"
)

# 3. A1 khong anh huong profile khac
mask_khac = bang["profile"] != profile_muc_tieu

kiem_tra(
    np.allclose(
        bang.loc[mask_khac, "nhiet_do_binh_thuong"],
        bang.loc[mask_khac, "nhiet_do_a1"]
    ),
    "A1 khong anh huong profile khac"
)

# 4. A2 khong anh huong profile khac
kiem_tra(
    np.allclose(
        bang.loc[mask_khac, "nhiet_do_binh_thuong"],
        bang.loc[mask_khac, "nhiet_do_a2"]
    ),
    "A2 khong anh huong profile khac"
)

# 5. A3 chi thay gia trong 5 gio
mask_a3 = bang["dang_bi_a3"].astype(str).str.lower() == "true"

kiem_tra(
    mask_a3.sum() == 10,
    "A3 tac dong dung 10 moc gia"
)

kiem_tra(
    np.allclose(
        bang.loc[~mask_a3, "gia_dien_that"],
        bang.loc[~mask_a3, "gia_dien_a3"]
    ),
    "A3 khong sua gia ngoai thoi gian tan cong"
)

kiem_tra(
    np.allclose(
        bang.loc[~mask_a3, "nhiet_do_binh_thuong"],
        bang.loc[~mask_a3, "nhiet_do_a3"]
    ),
    "A3 khong lam thay doi du doan ngoai 5 gio"
)

# 6. Tan cong phai tao ra tac dong do duoc
for tan_cong in ["a1", "a2", "a3"]:
    kiem_tra(
        not np.allclose(
            bang["nhiet_do_binh_thuong"],
            bang[f"nhiet_do_{tan_cong}"]
        ),
        f"{tan_cong.upper()} co tac dong do duoc"
    )

# 7. Khong co gia tri loi
cac_cot = [
    "nhiet_do_binh_thuong",
    "nhiet_do_a1",
    "nhiet_do_a2",
    "nhiet_do_a3"
]

kiem_tra(
    np.isfinite(bang[cac_cot].to_numpy()).all(),
    "Khong co NaN hoac Infinity"
)

print("\nHOAN THANH CAC KIEM TRA TICH HOP")
    