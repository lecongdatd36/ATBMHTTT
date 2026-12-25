
from pathlib import Path
import argparse
import json

import numpy as np
import pandas as pd

# ==========================================
# 1. DUONG DAN DU AN
# ==========================================

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "processed" / "octopus_london_2019.csv"
RESULTS = ROOT / "results"

RESULTS.mkdir(parents=True, exist_ok=True)

FILE_LICH = RESULTS / "lich_suoi_7_ngay.json"
FILE_PROFILE = RESULTS / "trang_thai_5_profile.json"
FILE_DU_DOAN = RESULTS / "du_doan_5_profile_theo_lich.csv"

# ==========================================
# 2. CAU HINH SQUID
# ==========================================

SO_PROFILE = 5
PROFILE_NAMES = [f"Profile_{i}" for i in range(1, 6)]

# Gia dinh cua nhom, KHONG phai he so Squid goc
PRIOR_MEAN = np.array([22.0, -0.1], dtype=float)
PRIOR_COV = np.diag([4.0, 0.04])
NOISE_VAR = 0.25

# Lich mac dinh MO PHONG, khong khang dinh trung bai bao
# Moi ngay 48 khoang, moi khoang 30 phut

def tao_lich_ngay():
    return (
        ["Profile_1"] * 12 +  # 00:00 - 06:00
        ["Profile_2"] * 6 +   # 06:00 - 09:00
        ["Profile_3"] * 14 +  # 09:00 - 16:00
        ["Profile_4"] * 10 +  # 16:00 - 21:00
        ["Profile_5"] * 6     # 21:00 - 24:00
    )


def tao_du_lieu_mac_dinh():
    lich = {
        str(thu): tao_lich_ngay()
        for thu in range(7)
    }

    profiles = {
        ten: {"observations": []}
        for ten in PROFILE_NAMES
    }

    return lich, profiles


def doc_trang_thai(storage_dir=None):
    file_lich = Path(storage_dir) / FILE_LICH.name if storage_dir else FILE_LICH
    file_profile = Path(storage_dir) / FILE_PROFILE.name if storage_dir else FILE_PROFILE
    if file_lich.exists() and file_profile.exists():
        with open(file_lich, encoding="utf-8") as f:
            lich = json.load(f)

        with open(file_profile, encoding="utf-8") as f:
            profiles = json.load(f)
    elif not file_lich.exists() and not file_profile.exists():
        lich, profiles = tao_du_lieu_mac_dinh()
    else:
        raise RuntimeError(
            "Thieu mot file trang thai. "
            "Khong tu dong tao moi de tranh mat du lieu."
        )

    for thu in range(7):
        slots = lich[str(thu)]
        assert len(slots) == 48
        assert all(x in PROFILE_NAMES for x in slots)

    assert set(profiles) == set(PROFILE_NAMES)

    return lich, profiles


def luu_trang_thai(lich, profiles, storage_dir=None):
    folder = Path(storage_dir) if storage_dir else RESULTS
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / FILE_LICH.name, "w", encoding="utf-8") as f:
        json.dump(lich, f, ensure_ascii=False, indent=2)

    with open(folder / FILE_PROFILE.name, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)


# ==========================================
# 3. DU LIEU GIA DIEN OCTOPUS
# ==========================================

def doc_gia_dien(split=None):
    """Read demo tariffs, or a held-out split with a train-only reference."""
    if split is not None:
        from src.chia_du_lieu import load_split
        return load_split(split)
    df = pd.read_csv(DATA_FILE)
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True
    )

    df["price_p_per_kwh"] = pd.to_numeric(
        df["price_p_per_kwh"]
    )

    assert not df["price_p_per_kwh"].isna().any()

    gia_tham_chieu = float(
        df["price_p_per_kwh"].median()
    )

    return df, gia_tham_chieu


# ==========================================
# 4. BAYESIAN LINEAR REGRESSION
# ==========================================

def cap_nhat_bayesian(observations, gia_tham_chieu):
    try:
        from .bayesian_model import posterior
    except ImportError:
        from bayesian_model import posterior
    return posterior(observations, gia_tham_chieu, PRIOR_MEAN, PRIOR_COV, NOISE_VAR)


def _cap_nhat_bayesian_legacy(observations, gia_tham_chieu):
    precision0 = np.linalg.inv(PRIOR_COV)

    if not observations:
        return PRIOR_MEAN.copy(), PRIOR_COV.copy()

    prices = np.array(
        [x["price"] for x in observations],
        dtype=float
    )

    temperatures = np.array(
        [x["temperature"] for x in observations],
        dtype=float
    )

    X = np.column_stack([
        np.ones(len(prices)),
        prices - gia_tham_chieu
    ])

    precision = (
        precision0 +
        X.T @ X / NOISE_VAR
    )

    covariance = np.linalg.inv(precision)

    mean = covariance @ (
        precision0 @ PRIOR_MEAN +
        X.T @ temperatures / NOISE_VAR
    )

    return mean, covariance


def du_doan(mean, covariance, price, gia_tham_chieu):
    x = np.array([
        1.0,
        float(price) - gia_tham_chieu
    ])

    temperature = float(x @ mean)

    uncertainty = float(
        np.sqrt(x @ covariance @ x)
    )

    return temperature, uncertainty


# ==========================================
# 5. HOC RIENG TUNG PROFILE
# ==========================================

def them_du_lieu_hoc(
    profiles, ten, price, temperature
):
    if ten not in PROFILE_NAMES:
        raise ValueError("Profile khong hop le")

    if not np.isfinite([price, temperature]).all():
        raise ValueError("Gia va nhiet do phai huu han")

    profiles[ten]["observations"].append({
        "price": float(price),
        "temperature": float(temperature)
    })


def reset_profile(profiles, ten):
    if ten not in PROFILE_NAMES:
        raise ValueError("Profile khong hop le")

    profiles[ten]["observations"] = []


# ==========================================
# 6. SUA LICH THEO NGAY TRONG TUAN
# ==========================================

def sua_lich(lich, thu, gio_bat_dau, gio_ket_thuc, ten):
    if ten not in PROFILE_NAMES:
        raise ValueError("Profile khong hop le")

    if not 0 <= thu <= 6:
        raise ValueError("Thu phai tu 0 den 6")

    if not (
        0 <= gio_bat_dau < gio_ket_thuc <= 24
    ):
        raise ValueError("Khoang gio khong hop le")

    if gio_bat_dau * 2 != int(gio_bat_dau * 2) or gio_ket_thuc * 2 != int(gio_ket_thuc * 2):
        raise ValueError("Lich chi ho tro cac moc cach nhau 30 phut")

    # Moi gio tuong ung 2 moc, moi moc 30 phut
    dau = int(gio_bat_dau * 2)
    cuoi = int(gio_ket_thuc * 2)

    for i in range(dau, cuoi):
        lich[str(thu)][i] = ten


# ==========================================
# 7. TINH NHIET DO CHO TUNG MOC THOI GIAN
# ==========================================

def tao_bang_du_doan(df, lich, profiles, gia_ref, write=True):
    # Lay 7 ngay dau cua nam 2019
    start = pd.Timestamp("2019-01-01", tz="UTC")
    end = start + pd.Timedelta(days=7)

    week = df[
        (df["timestamp"] >= start) &
        (df["timestamp"] < end)
    ].copy()

    assert len(week) == 7 * 48, (
        "Tuan duoc chon khong du 336 moc"
    )

    models = {
        name: cap_nhat_bayesian(
            profiles[name]["observations"], gia_ref
        )
        for name in PROFILE_NAMES
    }

    rows = []

    for _, row in week.iterrows():
        timestamp = row["timestamp"]
        price = float(row["price_p_per_kwh"])

        # Monday = 0, Sunday = 6
        thu = int(timestamp.weekday())

        slot = timestamp.hour * 2 + timestamp.minute // 30

        profile_name = lich[str(thu)][slot]

        mean, covariance = models[profile_name]

        temperature, uncertainty = du_doan(
            mean, covariance, price, gia_ref
        )

        rows.append({
            "timestamp": timestamp,
            "thu": thu,
            "slot": slot,
            "profile": profile_name,
            "price_p_per_kwh": price,
            "nhiet_do_du_doan": temperature,
            "do_bat_dinh": uncertainty
        })

    result = pd.DataFrame(rows)
    if write:
        result.to_csv(FILE_DU_DOAN, index=False)

    return result, models


# ==========================================
# 8. CHUONG TRINH CHINH
# ==========================================

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--demo",
        action="store_true"
    )

    parser.add_argument(
        "--reset",
        type=str,
        default=None
    )

    parser.add_argument(
        "--set-slot",
        nargs=4,
        metavar=("THU", "GIO_DAU", "GIO_CUOI", "PROFILE")
    )

    args = parser.parse_args()

    df, gia_ref = doc_gia_dien()
    lich, profiles = doc_trang_thai()

    # Demo: tao mot thao tac nguoi dung cho moi profile
    if args.demo:
        demo_prices = [10.0, 12.0, 8.0, 15.0, 9.0]
        demo_temps = [21.5, 22.0, 21.0, 22.5, 20.5]

        for i, name in enumerate(PROFILE_NAMES):
            them_du_lieu_hoc(
                profiles,
                name,
                demo_prices[i],
                demo_temps[i]
            )

        print(
            "Da them 1 thao tac mo phong "
            "cho moi profile (tong 5)."
        )

    if args.reset:
        reset_profile(profiles, args.reset)
        print("Da reset:", args.reset)

    if args.set_slot:
        thu, dau, cuoi, ten = args.set_slot

        sua_lich(
            lich,
            int(thu),
            float(dau),
            float(cuoi),
            ten
        )

        print(
            f"Da sua lich thu {thu}: "
            f"{dau}:00 - {cuoi}:00 -> {ten}"
        )

    luu_trang_thai(lich, profiles)

    result, models = tao_bang_du_doan(
        df, lich, profiles, gia_ref
    )

    print("\n=== 5 CHE DO SUOI - SQUID ===")
    print("So moc du doan:", len(result))

    for name in PROFILE_NAMES:
        mean, _ = models[name]
        count = len(
            profiles[name]["observations"]
        )

        print(
            f"{name}: {count} mau hoc | "
            f"mean={np.round(mean, 5)}"
        )

    print("\nDa luu:")
    print(FILE_LICH)
    print(FILE_PROFILE)
    print(FILE_DU_DOAN)


if __name__ == "__main__":
    main()
