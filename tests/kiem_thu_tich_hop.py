
from pathlib import Path
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "tich_hop_tan_cong"

CSV_FILE = OUT / "so_sanh_3_tan_cong_theo_profile.csv"
JSON_FILE = OUT / "ket_qua_tich_hop.json"

bang = pd.read_csv(CSV_FILE)

with open(JSON_FILE, "r", encoding="utf-8") as f:
    ket_qua = json.load(f)


def kiem_tra(dieu_kien, ten):
    if not dieu_kien:
        raise AssertionError(f"[LOI] {ten}")
    print(f"[DAT] {ten}")


print("=== KIEM THU TICH HOP SQUID ===")

# 1. Kiem tra 48 moc trong mot ngay
kiem_tra(
    len(bang) == 48,
    "Du 48 moc gia dien"
)

# 2. Kiem tra profile bi tan cong
profile_muc_tieu = ket_qua["profile_tan_cong_a1_a2"]

kiem_tra(
    profile_muc_tieu in [
        f"Profile_{i}" for i in range(1, 6)
    ],
    "Profile tan cong hop le"
)

# 3. Kiem tra A1 khong anh huong profile khac
mask_khac = bang["profile"] != profile_muc_tieu

kiem_tra(
    np.allclose(
        bang.loc[mask_khac, "nhiet_do_binh_thuong"],
        bang.loc[mask_khac, "nhiet_do_a1"]
    ),
    "A1 khong anh huong profile khac"
)

# 4. Kiem tra A2 khong anh huong profile khac
kiem_tra(
    np.allclose(
        bang.loc[mask_khac, "nhiet_do_binh_thuong"],
        bang.loc[mask_khac, "nhiet_do_a2"]
    ),
    "A2 khong anh huong profile khac"
)

# 5. Kiem tra A3 tac dong dung 10 moc
mask_a3 = (
    bang["dang_bi_a3"].astype(str).str.lower()
    == "true"
)

kiem_tra(
    int(mask_a3.sum()) == 10,
    "A3 tac dong dung 10 moc gia"
)

# 6. Kiem tra A3 khong sua gia ngoai 5 gio
kiem_tra(
    np.allclose(
        bang.loc[~mask_a3, "gia_dien_that"],
        bang.loc[~mask_a3, "gia_dien_a3"]
    ),
    "A3 khong sua gia ngoai thoi gian tan cong"
)

# 7. Kiem tra A3 khong anh huong du doan ngoai 5 gio
kiem_tra(
    np.allclose(
        bang.loc[~mask_a3, "nhiet_do_binh_thuong"],
        bang.loc[~mask_a3, "nhiet_do_a3"]
    ),
    "A3 khong anh huong ngoai 5 gio"
)

# 8. Kiem tra moi tan cong deu gay ra sai lech
for ten in ["a1", "a2", "a3"]:
    kiem_tra(
        not np.allclose(
            bang["nhiet_do_binh_thuong"],
            bang[f"nhiet_do_{ten}"]
        ),
        f"{ten.upper()} co tac dong do duoc"
    )

# 9. Kiem tra khong co NaN hoac Infinity
cot_nhiet_do = [
    "nhiet_do_binh_thuong",
    "nhiet_do_a1",
    "nhiet_do_a2",
    "nhiet_do_a3",
]

kiem_tra(
    np.isfinite(
        bang[cot_nhiet_do].to_numpy(dtype=float)
    ).all(),
    "Khong co NaN hoac Infinity"
)

print("\nHOAN THANH CAC KIEM TRA TICH HOP")
