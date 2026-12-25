"""Evidence-based research prototype; no attack labels or clean output in its API.

Checkpoints and price references must come from a separately trusted store.
This module does not establish their authenticity or connect to real devices.
"""
from dataclasses import dataclass
from typing import Mapping

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Config:
    temperature_delta_c: float = 2.0
    consecutive_points: int = 2
    price_absolute: float = 0.5
    price_relative: float = 0.20
    burst_count: int = 12
    burst_window_minutes: int = 90
    low_input_c: float = 12.0

    def __post_init__(self):
        if (not all(np.isfinite(v) and v > 0 for v in (
            self.temperature_delta_c, self.price_absolute, self.price_relative,
            self.burst_count, self.burst_window_minutes, self.low_input_c,
            self.consecutive_points))
            or int(self.consecutive_points) != self.consecutive_points
            or int(self.burst_count) != self.burst_count):
            raise ValueError("Thresholds must be finite and positive; counts must be integers")


@dataclass(frozen=True)
class Checkpoint:
    mean: tuple[float, float]
    price_ref: float
    created_at: str
    approved: bool = True
    covariance: tuple[tuple[float, float], tuple[float, float]] | None = None

    def predict(self, price: float) -> float:
        if not self.approved or not np.isfinite([*self.mean, self.price_ref, price]).all():
            raise ValueError("Checkpoint is unapproved or contains invalid numbers")
        return float(self.mean[0] + self.mean[1] * (price - self.price_ref))


@dataclass(frozen=True)
class Assessment:
    status: str
    diagnosis: str | None
    action: str
    profile: str
    evidence: dict
    reasons: tuple[str, ...]


READING_COLUMNS = ["timestamp", "profile", "temperature", "price",
                   "reference_price", "reference_verified"]
LOG_COLUMNS = ["timestamp", "profile", "temperature"]


def assess(readings: pd.DataFrame, checkpoints: Mapping[str, Checkpoint],
           visible_log: pd.DataFrame | None = None, config: Config = Config()) -> Assessment:
    """Assess the last available sample using only present/past observations.

    Absence of logs is not proof of A2. A1/A2 labels mean suspected mechanisms.
    Price checks use absolute differences, including zero and negative tariffs.
    """
    if readings.empty or not set(READING_COLUMNS).issubset(readings.columns):
        raise ValueError("Missing or empty observable readings")
    r = readings[READING_COLUMNS].copy()
    r["timestamp"] = pd.to_datetime(r["timestamp"], utc=True, errors="raise")
    if not r["timestamp"].is_monotonic_increasing or r["timestamp"].duplicated().any():
        raise ValueError("Readings must have unique, increasing timestamps")
    if not np.isfinite(r[["temperature", "price"]].to_numpy(dtype=float)).all():
        raise ValueError("Readings contain non-finite temperature/price")
    if not r["reference_verified"].map(lambda v: isinstance(v, (bool, np.bool_))).all():
        raise ValueError("Reference verification flags must be booleans")
    now = r.iloc[-1]
    name = str(now["profile"])
    cp = checkpoints.get(name)
    cp_ok = cp is not None and cp.approved
    if cp_ok:
        try:
            created = pd.Timestamp(cp.created_at)
            if created.tzinfo is None:
                raise ValueError("Checkpoint timestamp must have a timezone")
            cp_ok = bool(created < r["timestamp"].min())
            cp.predict(float(now["price"]))
        except (ValueError, TypeError, IndexError):
            cp_ok = False

    reference_ok = bool(now["reference_verified"]) and pd.notna(now["reference_price"])
    reference_ok = reference_ok and bool(np.isfinite(float(now["reference_price"])))
    price_delta = abs(float(now["price"]) - float(now["reference_price"])) if reference_ok else None
    price_limit = max(config.price_absolute, config.price_relative * abs(float(now["reference_price"]))) if reference_ok else None
    mismatch = reference_ok and price_delta > price_limit

    # Require consecutive time samples, within the same active profile.
    tail = r.tail(config.consecutive_points)
    drift, residual = False, None
    if cp_ok:
        residual = float(now["temperature"]) - cp.predict(float(now["price"]))
        regular = tail['timestamp'].diff().dropna().eq(pd.Timedelta(minutes=30)).all()
        if len(tail) == config.consecutive_points and regular and (tail["profile"] == name).all():
            ds = [float(row.temperature) - cp.predict(float(row.price))
                  for row in tail.itertuples()]
            drift = all(abs(v) > config.temperature_delta_c for v in ds)

    low_count = 0
    if visible_log is not None and not visible_log.empty:
        if not set(LOG_COLUMNS).issubset(visible_log.columns):
            raise ValueError("Invalid visible input log schema")
        log = visible_log[LOG_COLUMNS].copy()
        log["timestamp"] = pd.to_datetime(log["timestamp"], utc=True, errors="raise")
        if not np.isfinite(log["temperature"].to_numpy(dtype=float)).all():
            raise ValueError("Visible input log contains invalid temperatures")
        start = now["timestamp"] - pd.Timedelta(minutes=config.burst_window_minutes)
        low_count = int(((log["timestamp"] > start) & (log["timestamp"] <= now["timestamp"])
                         & (log["profile"] == name) & (log["temperature"] <= config.low_input_c)).sum())
    burst = low_count >= config.burst_count
    evidence = dict(checkpoint_available=cp_ok, reference_available=reference_ok,
                    price_delta=price_delta, price_threshold=price_limit,
                    temperature_residual_c=residual, persistent_drift=drift,
                    visible_low_inputs=low_count, input_burst=burst)
    if mismatch and drift:
        return Assessment("uncertain", None, "manual_review", name, evidence,
                          ("Giá và mô hình cùng bất thường; cần kiểm tra khả năng tấn công kết hợp.",))
    if mismatch:
        return Assessment("attack", "A3", "trusted_price" if cp_ok else "manual_review", name,
                          evidence, (f"Giá nhận lệch nguồn đối chiếu {price_delta:.2f} p/kWh.",
                                     "Kiểm tra nguồn giá; chỉ dùng giá đã được xác minh, không reset profile."))
    if drift:
        diagnosis = "A1" if burst else "A2"
        return Assessment("attack", diagnosis, "restore_profile", name, evidence,
                          (f"Dự đoán lệch checkpoint quá {config.temperature_delta_c:.2f}°C trong {config.consecutive_points} mốc liên tiếp.",
                           "Có chuỗi nhập nhiệt độ thấp trong log." if burst else
                           "Không thấy chuỗi nhập thấp; nghi A2, vẫn có thể là thay đổi hợp lệ chưa được xác nhận.",
                           "Khôi phục riêng profile từ checkpoint và cách ly dữ liệu học mới trong mô phỏng."))
    missing = []
    if not cp_ok:
        missing.append("Thiếu checkpoint hợp lệ có trước dữ liệu đang kiểm tra.")
    if not reference_ok:
        missing.append("Thiếu nguồn giá đối chiếu được xác minh; chưa loại trừ A3.")
    if missing or burst:
        return Assessment("uncertain", None, "manual_review", name, evidence,
                          tuple(missing or ["Có chuỗi nhập thấp nhưng chưa đủ bằng chứng mô hình bị đầu độc."]))
    return Assessment("normal", None, "monitor", name, evidence,
                      ("Chưa thấy sai lệch vượt ngưỡng từ các nguồn đang có.",))
