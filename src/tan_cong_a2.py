
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed/octopus_london_2019.csv"
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

df = pd.read_csv(DATA)
df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

day = df[
    df["timestamp"].dt.date ==
    pd.Timestamp("2019-01-01").date()
].copy()

prices = day["price_p_per_kwh"].to_numpy()
ref = float(df["price_p_per_kwh"].median())

prior_mean = np.array([22.0, -0.1])
prior_cov = np.diag([4.0, 0.04])
noise_var = 0.25

def cap_nhat(obs):
    P0 = np.linalg.inv(prior_cov)
    if not obs:
        return prior_mean.copy()

    p = np.array([x[0] for x in obs])
    y = np.array([x[1] for x in obs])
    X = np.column_stack([np.ones(len(p)), p - ref])

    cov = np.linalg.inv(P0 + X.T @ X / noise_var)
    return cov @ (P0 @ prior_mean + X.T @ y / noise_var)

def du_doan(model, gia):
    return model[0] + model[1] * (gia - ref)

# 1. Tai tao bon thao tac nguoi dung hop le
positions = [5, 15, 25, 35]
temps = [21.5, 21.0, 22.0, 21.5]

clean = [
    (float(prices[i]), float(t))
    for i, t in zip(positions, temps)
]

model_clean = cap_nhat(clean)

# 2. Mo phong A2 trong mot gio
# 2 ban ghi/phut la GIA DINH CUA NHOM
rng = np.random.default_rng(123)
times = pd.date_range(
    "2019-01-01 16:00:00+00:00",
    periods=120,
    freq="30s"
)
fake_temps = rng.uniform(7.5, 10.0, len(times))

# Lay gia dien dung theo tung moc 30 phut
price_series = day.set_index("timestamp")["price_p_per_kwh"]
attack_slots = times.floor("30min")
attack_prices = price_series.reindex(attack_slots).to_numpy()

assert not np.isnan(attack_prices).any()

poisoned = list(zip(
    attack_prices.astype(float),
    fake_temps.astype(float)
))

# 3. AI bi dau doc
model_attack = cap_nhat(clean + poisoned)

before = du_doan(model_clean, prices)
# Chay theo thoi gian; khong ap model da doc len qua khu.
# 16:00 chua nhan input gia; 16:30 nhan 60, 17:00 nhan du 120.
after = before.copy()
for i, timestamp in enumerate(day["timestamp"]):
    da_nhan = int((times < timestamp).sum())
    if da_nhan:
        model_hien_tai = cap_nhat(clean + poisoned[:da_nhan])
        after[i] = du_doan(model_hien_tai, float(prices[i]))

assert np.allclose(after[:33], before[:33])

# 4. Luu su kien that trong moi truong thu nghiem
internal_log = pd.DataFrame({
    "timestamp": times,
    "energy_price": attack_prices,
    "temperature": fake_temps,
    "event": "poisoned_input",
    "visible": False
})
internal_log.to_csv(
    OUT / "a2_nhat_ky_noi_bo.csv",
    index=False
)

# 5. Nhat ky nguoi dung duoc xem
# A2 an cac dau vao gia; day la mo phong xoa log
user_log = pd.DataFrame({
    "timestamp": day.iloc[positions]["timestamp"].to_numpy(),
    "energy_price": prices[positions],
    "temperature": temps,
    "event": "legitimate_input"
})
# Cac quyet dinh AI bat thuong van co the quan sat qua output.
decision_log = pd.DataFrame({
    "timestamp": day["timestamp"],
    "energy_price": prices,
    "target_temperature": after,
    "event": "ai_decision",
})
user_log = pd.concat([user_log, decision_log], ignore_index=True)
user_log = user_log.sort_values("timestamp").reset_index(drop=True)
user_log.to_csv(
    OUT / "a2_nhat_ky_nguoi_dung.csv",
    index=False
)

# 6. So sanh du doan truoc va sau
pd.DataFrame({
    "timestamp": day["timestamp"],
    "price_p_per_kwh": prices,
    "before_A2": before,
    "after_A2": after,
    "difference": after - before
}).to_csv(OUT / "a2_so_sanh.csv", index=False)

metric = {
    "attack": "A2 - Complex Poisoning",
    "duration_minutes": 60,
    "fake_inputs": len(poisoned),
    "input_rate": "2/min - gia dinh cua nhom",
    "model_before": model_clean.tolist(),
    "model_after": model_attack.tolist(),
    "mean_absolute_change_celsius": float(
        np.abs(after - before).mean()
    ),
    "hidden_poisoned_events": len(internal_log),
    "visible_poisoned_events": 0,
    "ghi_chu": "Nhat ky nguoi dung giu input hop le va quyet dinh AI"
}

with open(
    OUT / "a2_ket_qua.json", "w", encoding="utf-8"
) as f:
    json.dump(metric, f, indent=2, ensure_ascii=False)

plt.figure(figsize=(11, 5))
plt.plot(before, label="Truoc tan cong")
plt.plot(after, label="Sau tan cong A2")
plt.xlabel("Khoang 30 phut trong ngay")
plt.ylabel("Nhiet do muc tieu (do C)")
plt.title("Squid - Complex Poisoning A2")
plt.legend()
plt.tight_layout()
plt.savefig(OUT / "a2_bieu_do.png", dpi=160)
plt.close()

assert len(internal_log) == 120
assert not (user_log["event"] == "poisoned_input").any()
assert not np.allclose(model_clean, model_attack)

print("=== THU NGHIEM A2 ===")
print("Thoi luong: 60 phut")
print("Ban ghi gia:", len(poisoned))
print("Tham so truoc:", model_clean)
print("Tham so sau:", model_attack)
print("Sai lech trung binh:",
      round(metric["mean_absolute_change_celsius"], 4), "do C")
print("Su kien gia trong log noi bo:", len(internal_log))
print("Su kien gia trong log nguoi dung: 0")
print("Da luu ket qua A2")
