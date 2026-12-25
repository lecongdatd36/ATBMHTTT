"""Metrics with explicit denominators, abstentions and reproducible resampling.

Rates are fractions, errors use the input unit. Missing/unknown predictions are
excluded from conditional accuracy and included as failures in strict accuracy.
"""
from statistics import NormalDist
import numpy as np
import pandas as pd


def ratio(k, n):
    return float(k / n) if n else float('nan')


def wilson_interval(k, n, confidence=.95):
    if n < 0 or k < 0 or k > n or not 0 < confidence < 1:
        raise ValueError('Invalid binomial counts/confidence')
    if n == 0:
        return float('nan'), float('nan')
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    p, den = k/n, 1 + z*z/n
    center = (p + z*z/(2*n))/den
    half = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return max(0., center-half), min(1., center+half)


def binary_metrics(truth, prediction):
    t, p = pd.Series(truth).reset_index(drop=True), pd.Series(prediction).reset_index(drop=True)
    if len(t) != len(p) or not t.isin([0, 1]).all():
        raise ValueError('Truth must be binary and lengths must agree')
    if not p.dropna().isin([0, 1]).all():
        raise ValueError('Predictions must be binary or missing')
    valid = p.notna()
    tp = int(((t == 1) & (p == 1)).sum())
    tn = int(((t == 0) & (p == 0)).sum())
    fp = int(((t == 0) & (p == 1)).sum())
    fn = int(((t == 1) & (p == 0)).sum())
    return dict(n=len(t), evaluated_n=int(valid.sum()), unknown_n=int((~valid).sum()),
                tp=tp, tn=tn, fp=fp, fn=fn, accuracy=ratio(tp+tn, valid.sum()),
                strict_accuracy=ratio(tp+tn, len(t)), precision=ratio(tp, tp+fp),
                recall=ratio(tp, tp+fn), f1=ratio(2*tp, 2*tp+fp+fn),
                specificity=ratio(tn, tn+fp), false_positive_rate=ratio(fp, fp+tn),
                false_negative_rate=ratio(fn, tp+fn), coverage=ratio(valid.sum(), len(t)),
                insufficient_information_rate=ratio((~valid).sum(), len(t)))


def error_metrics(truth, prediction):
    t, p = np.asarray(truth, float), np.asarray(prediction, float)
    if t.shape != p.shape or not np.isfinite(t).all() or not np.isfinite(p).all() or not t.size:
        raise ValueError('Errors require nonempty finite paired samples')
    return dict(n=int(t.size), mae=float(np.abs(t-p).mean()), rmse=float(np.sqrt(np.mean((t-p)**2))))


def describe(values):
    x = np.asarray(values, float)
    x = x[np.isfinite(x)]
    return dict(n=len(x), mean=float(np.mean(x)) if len(x) else np.nan,
                std=float(np.std(x, ddof=1)) if len(x)>1 else np.nan,
                median=float(np.median(x)) if len(x) else np.nan,
                iqr=float(np.quantile(x,.75)-np.quantile(x,.25)) if len(x) else np.nan)


def bootstrap_mean(values, repeats=10000, seed=2026):
    x = np.asarray(values, float)
    x = x[np.isfinite(x)]
    if not len(x):
        return np.nan, np.nan
    if repeats < 1:
        raise ValueError('repeats must be positive')
    means = np.random.default_rng(seed).choice(x, size=(repeats,len(x))).mean(axis=1)
    return tuple(float(v) for v in np.quantile(means,[.025,.975]))


def cluster_bootstrap(frame, cluster, value, repeats=10000, seed=2026):
    """Resample people, retaining every response of each sampled person.

    Ratio of resampled sums/counts estimates a response-weighted rate even when
    valid response counts differ. Missing scores never become zeros.
    """
    if frame[cluster].isna().any():
        raise ValueError('Missing cluster identity')
    grouped = frame.groupby(cluster)[value].agg(['sum','count'])
    grouped = grouped[grouped['count'] > 0]
    if grouped.empty:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    idx = rng.integers(0,len(grouped), size=(repeats,len(grouped)))
    totals = grouped['sum'].to_numpy(float)[idx].sum(axis=1)
    counts = grouped['count'].to_numpy(float)[idx].sum(axis=1)
    return tuple(float(v) for v in np.quantile(totals/counts,[.025,.975]))


def paired_seed_difference(frame, left, right, metric, repeats=10000, seed=2026):
    """Pair by seed AND case; resample seed blocks, preserving case dependence."""
    if frame.duplicated(['seed','case','mode']).any():
        raise ValueError('Duplicate seed/case/mode')
    table = frame.pivot(index=['seed','case'],columns='mode',values=metric)
    if left not in table or right not in table or table[[left,right]].isna().any().any():
        raise ValueError('Comparisons require identical paired conditions')
    delta = (table[left]-table[right]).groupby('seed').mean()
    lo, hi = bootstrap_mean(delta, repeats, seed)
    return dict(n_seeds=len(delta), difference=float(delta.mean()), ci_low=lo, ci_high=hi)
