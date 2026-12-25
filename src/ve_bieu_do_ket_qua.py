
import matplotlib.pyplot as plt
from pathlib import Path

# Kết quả đã ghi nhận từ các lần chạy trước.
# Cập nhật các số này theo JSON của lần chạy mới.
import pandas as pd
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
attacks = ["A1", "A2", "A3"]
mae = []
for case, before, after in [("a1", "truoc_tan_cong", "sau_tan_cong"), ("a2", "before_A2", "after_A2"), ("a3", "du_doan_binh_thuong", "du_doan_khi_a3")]:
    frame = pd.read_csv(ROOT / f"results/{case}_so_sanh.csv")
    if case == "a3":
        frame = frame[frame["dang_bi_tan_cong"].astype(str).str.lower().eq("true")]
    mae.append(float(np.abs(frame[after] - frame[before]).mean()))

colors = ["#4285F4", "#34A853", "#F28C52"]

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.bar(attacks, mae, color=colors, width=0.55)

for bar, value in zip(bars, mae):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        value + 0.05,
        f"{value:.4f} °C",
        ha="center",
        fontsize=13,
        fontweight="bold"
    )

ax.set_title(
    "KET QUA THUC NGHIEM TAI LAP SQUID",
    fontsize=16,
    fontweight="bold"
)
ax.set_ylabel("MAE (°C)", fontsize=12)
ax.set_xlabel("Kich ban tan cong", fontsize=12)
ax.set_ylim(0, max(mae) * 1.2)
ax.grid(axis="y", alpha=0.2)
ax.set_axisbelow(True)

fig.text(
    0.5, 0.01,
    "A1/A2: MAE 24 gio | A3: MAE trong 5 gio",
    ha="center",
    fontsize=10
)

output = ROOT / "results/bieu_do_cot_ket_qua.png"
output.parent.mkdir(parents=True, exist_ok=True)

plt.tight_layout(rect=[0, 0.04, 1, 1])
plt.savefig(output, dpi=300)
plt.close(fig)

print("Da luu:", output)
