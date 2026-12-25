
from pathlib import Path
import hashlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data" / "raw" / "csv_agile_C_London.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT = OUTPUT_DIR / "octopus_london_2019.csv"

# 1. Đọc file CSV không có header
df = pd.read_csv(
    INPUT,
    header=None,
    names=[
        "timestamp",
        "time",
        "region_code",
        "region_name",
        "price_p_per_kwh"
    ]
)

print("Tong ban ghi ban dau:", len(df))

# 2. Chuyển thời gian và giá điện sang kiểu dữ liệu đúng
df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    utc=True,
    errors="coerce"
)

df["price_p_per_kwh"] = pd.to_numeric(
    df["price_p_per_kwh"],
    errors="coerce"
)

# 3. Kiểm tra dữ liệu thiếu
print("So dong thieu theo cot:")
print(df.isna().sum())

# 4. Chỉ giữ năm 2019 theo UTC
df_2019 = df[df["timestamp"].dt.year == 2019].copy()

# 5. Loại dòng không hợp lệ và thời điểm trùng
df_2019 = df_2019.dropna(
    subset=["timestamp", "price_p_per_kwh"]
)

duplicates = df_2019.duplicated(
    subset=["timestamp"]
).sum()

print("So timestamp trung:", duplicates)

df_2019 = (
    df_2019
    .sort_values("timestamp")
    .drop_duplicates(subset=["timestamp"])
    .reset_index(drop=True)
)

# 6. Kiểm tra khoảng cách thời gian
intervals = df_2019["timestamp"].diff().dropna()
irregular = (intervals != pd.Timedelta(minutes=30)).sum()

# 7. Lưu dataset đã xử lý
df_2019.to_csv(OUTPUT, index=False)

# 8. Tính SHA256 để ghi nguồn dữ liệu
sha256 = hashlib.sha256(INPUT.read_bytes()).hexdigest()

print("\n=== OCTOPUS ENERGY 2019 ===")
print("So ban ghi nam 2019:", len(df_2019))
print("Tu ngay:", df_2019["timestamp"].min())
print("Den ngay:", df_2019["timestamp"].max())
print("So khoang khong dung 30 phut:", irregular)
print("Gia min:", df_2019["price_p_per_kwh"].min())
print("Gia max:", df_2019["price_p_per_kwh"].max())
print("Gia trung binh:", df_2019["price_p_per_kwh"].mean())
print("SHA256 file goc:", sha256)
print("Da luu:", OUTPUT)
