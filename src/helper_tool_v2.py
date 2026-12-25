"""Causal detector: input-burst evidence and persistent average residuals.

No attack labels, clean trajectory or current model parameters enter this API.
Thresholds must be chosen on validation, never on test.
"""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from .helper_tool_cai_tien import Assessment, Config, READING_COLUMNS, LOG_COLUMNS
from .bayesian_model import posterior


@dataclass(frozen=True)
class ConfigV2:
    temperature_delta_c: float = .25
    mean_window_points: int = 3

    def __post_init__(self):
        if (not np.isfinite(self.temperature_delta_c) or self.temperature_delta_c <= 0
                or isinstance(self.mean_window_points, bool)
                or int(self.mean_window_points) != self.mean_window_points
                or not 2 <= self.mean_window_points <= 6):
            raise ValueError('Positive finite delta and window of 2..6 points required')


def compile_evidence(readings, checkpoints, visible_log=None):
    """Prepare observable evidence only; each feature uses present/past samples."""
    if readings.empty or not set(READING_COLUMNS).issubset(readings.columns):
        raise ValueError('Missing observable readings')
    r = readings[READING_COLUMNS].copy().reset_index(drop=True)
    r.timestamp = pd.to_datetime(r.timestamp, utc=True, errors='raise')
    if (r.timestamp.isna().any() or not r.timestamp.is_monotonic_increasing
            or r.timestamp.duplicated().any()):
        raise ValueError('Readings need valid unique increasing timestamps')
    if not np.isfinite(r[['temperature', 'price']].to_numpy(float)).all():
        raise ValueError('Invalid temperature or price')
    if not r.reference_verified.map(lambda x: isinstance(x, (bool, np.bool_))).all():
        raise ValueError('Reference flags must be booleans')
    times = pd.DatetimeIndex(r.timestamp).as_unit('ns').asi8
    names = r.profile.astype(str).to_numpy()
    prices = r.price.to_numpy(float)
    reference = pd.to_numeric(r.reference_price, errors='raise').to_numpy(float)
    reference_ok = r.reference_verified.to_numpy(bool) & np.isfinite(reference)
    base = Config()
    mismatch = reference_ok & (np.abs(prices-reference) > np.maximum(base.price_absolute, base.price_relative*np.abs(reference)))
    cp_ok = np.zeros(len(r), bool)
    residual = np.full(len(r), np.nan)
    for i, row in enumerate(r.itertuples()):
        cp = checkpoints.get(names[i])
        if cp is None or not cp.approved:
            continue
        try:
            created = pd.Timestamp(cp.created_at)
            if created.tzinfo is None or created >= r.timestamp.iloc[0]:
                continue
            expected = cp.predict(prices[i])
        except (ValueError, TypeError, IndexError):
            continue
        cp_ok[i] = True
        residual[i] = float(row.temperature) - expected
    low_counts = np.zeros(len(r), int)
    explained_updates = np.zeros(len(r), int)
    if visible_log is not None and not visible_log.empty:
        if not set(LOG_COLUMNS).issubset(visible_log.columns):
            raise ValueError('Invalid visible log schema')
        log = visible_log[LOG_COLUMNS].copy()
        log.timestamp = pd.to_datetime(log.timestamp, utc=True, errors='raise')
        if log.timestamp.isna().any() or not np.isfinite(log.temperature.to_numpy(float)).all():
            raise ValueError('Invalid visible log')
        log_times = pd.DatetimeIndex(log.timestamp).as_unit('ns').asi8
        low = log.temperature.to_numpy(float) <= base.low_input_c
        log_names = log.profile.astype(str).to_numpy()
        window = pd.Timedelta(minutes=base.burst_window_minutes).value
        for i, now in enumerate(times):
            low_counts[i] = np.count_nonzero(low & (log_names == names[i])
                                            & (log_times > now-window) & (log_times <= now))
        # Update the checkpoint from visible, plausible preference changes.
        # This uses archived TRAIN covariance and only observed past UI inputs,
        # never the current hidden model or the benchmark's clean trajectory.
        if 'price' in visible_log.columns:
            log_prices = pd.to_numeric(visible_log['price'], errors='raise').to_numpy(float)
            if not np.isfinite(log_prices).all():
                raise ValueError('Invalid prices in visible input log')
            log_temperatures = log.temperature.to_numpy(float)
            for i, now in enumerate(times):
                cp = checkpoints.get(names[i])
                past = (log_names == names[i]) & (log_times < now)
                if (not cp_ok[i] or cp.covariance is None or not past.any()
                        or low[past].any()):
                    continue
                observations = [dict(price=float(p), temperature=float(t))
                                for p,t in zip(log_prices[past],log_temperatures[past])]
                mean,_ = posterior(observations,cp.price_ref,
                                   prior_mean=np.asarray(cp.mean),prior_cov=np.asarray(cp.covariance))
                expected = mean[0] + mean[1]*(prices[i]-cp.price_ref)
                residual[i] = r.temperature.iloc[i] - expected
                explained_updates[i] = int(past.sum())
    # A burst is observable evidence of an abnormal input stream. It does not
    # require waiting until a heavily trained model drifts by 2 degrees.
    burst = low_counts >= base.burst_count
    averages = {}
    for window in range(2, 7):
        values = np.full(len(r), np.nan)
        for i in range(window-1, len(r)):
            start = i-window+1
            if (cp_ok[start:i+1].all() and (names[start:i+1] == names[i]).all()
                    and (np.diff(times[start:i+1]) == pd.Timedelta(minutes=30).value).all()):
                values[i] = residual[start:i+1].mean()
        averages[window] = values
    return dict(readings=r, cp_ok=cp_ok, reference_ok=reference_ok,
                mismatch=mismatch, residual=residual, burst=burst,
                low_counts=low_counts, explained_updates=explained_updates, averages=averages)


def decision_arrays(evidence, config=ConfigV2()):
    """Vectorized decisions; prefixes produce the same decisions as full days."""
    drift = np.abs(evidence['averages'][config.mean_window_points]) > config.temperature_delta_c
    valid = evidence['cp_ok']
    mismatch = evidence['mismatch']
    burst = evidence['burst']
    status = np.full(len(valid), 'normal', dtype='<U9')
    diagnosis = np.full(len(valid), '', dtype='<U2')
    action = np.full(len(valid), 'monitor', dtype='<U15')
    missing = ~valid | ~evidence['reference_ok']
    status[missing] = 'uncertain'
    action[missing] = 'manual_review'
    # Price mismatches remain actionable with a verified source. Restoring a
    # model additionally needs an approved checkpoint.
    status[mismatch] = 'attack'
    diagnosis[mismatch] = 'A3'
    action[mismatch] = np.where(valid[mismatch], 'trusted_price', 'manual_review')
    model_flag = valid & ~mismatch & (burst | drift)
    status[model_flag] = 'attack'
    diagnosis[model_flag] = np.where(burst[model_flag], 'A1', 'A2')
    action[model_flag] = 'restore_profile'
    return status, diagnosis, action


def assessments(evidence, config=ConfigV2()):
    status, diagnosis, action = decision_arrays(evidence, config)
    result = []
    for i, row in enumerate(evidence['readings'].itertuples()):
        result.append(Assessment(str(status[i]), str(diagnosis[i]) or None, str(action[i]),
            str(row.profile), dict(checkpoint_available=bool(evidence['cp_ok'][i]),
                reference_available=bool(evidence['reference_ok'][i]),
                temperature_residual_c=float(evidence['residual'][i]) if np.isfinite(evidence['residual'][i]) else None,
                mean_residual_c=float(evidence['averages'][config.mean_window_points][i]) if np.isfinite(evidence['averages'][config.mean_window_points][i]) else None,
                price_delta=abs(float(row.price)-float(row.reference_price)) if evidence['reference_ok'][i] else None,
                price_threshold=max(.5,.2*abs(float(row.reference_price))) if evidence['reference_ok'][i] else None,
                visible_low_inputs=int(evidence['low_counts'][i]),
                explained_preference_inputs=int(evidence['explained_updates'][i]),
                input_burst=bool(evidence['burst'][i])),
            ('Đối chiếu nguồn giá, chuỗi nhập thấp bất thường và độ lệch trung bình kéo dài.',)))
    return result


def assess(readings, checkpoints, visible_log=None, config=ConfigV2()):
    return assessments(compile_evidence(readings, checkpoints, visible_log), config)[-1]
