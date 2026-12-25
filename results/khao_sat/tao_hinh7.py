import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

folder = Path(__file__).resolve().parent

df = pd.read_csv(folder / "tong_hop_hinh7.csv")

print("Các cột CSV:", df.columns.tolist())

# Chỉ lấy A1, A2, A3
df = df[df["attack_type"].isin(["A1", "A2", "A3"])]

# Đọc các tỷ lệ
recognition = df["recognition_correct_pct"]
diagnosis = df["diagnosis_correct_n"] / df["n"] * 100
action = df["action_correct_n"] / df["n"] * 100

x = range(len(df))
width = 0.25

fig, ax = plt.subplots(figsize=(11, 6))

ax.bar([i - width for i in x], recognition, width, label="Recognition")
ax.bar(x, diagnosis, width, label="Diagnosis")
ax.bar([i + width for i in x], action, width, label="Correct action")

ax.set_xticks(list(x))
ax.set_xticklabels(df["attack_type"])
ax.set_ylabel("Correct responses (%)")
ax.set_xlabel("Attack type")
ax.set_title("Figure 7 - Survey results of the Squid reproduction")
ax.set_ylim(0, 100)
ax.legend()

plt.tight_layout()

output = folder / "hinh7_ket_qua_nhom.png"
plt.savefig(output, dpi=300)
print("Da tao:", output)

plt.show()