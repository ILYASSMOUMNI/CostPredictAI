import hashlib
import numpy as np
import pandas as pd


def slug(sector):
    return hashlib.sha256(sector.encode()).hexdigest()[:12]


def features(series, horizon):
    """Rows are indexed by origin; origin month's published PPI is already observed."""
    s = series.sort_index().asfreq("MS").astype(float)
    target_month = s.index + pd.DateOffset(months=horizon)
    f = pd.DataFrame(index=s.index)
    f.index.name = "origin"
    f["month"] = target_month.month
    f["year"] = target_month.year
    f["quarter"] = target_month.quarter
    f["sin"] = np.sin(2 * np.pi * f.month / 12)
    f["cos"] = np.cos(2 * np.pi * f.month / 12)
    f["current"] = s
    for lag in (1, 3, 6, 12):
        f[f"lag{lag}"] = s.shift(lag)
    for w in (3, 6, 12):
        f[f"mean{w}"] = s.rolling(w).mean()
    f["std3"] = s.rolling(3).std()
    f["mom"] = s.pct_change(fill_method=None)
    f["yoy"] = s.pct_change(12, fill_method=None)
    f["seasonal"] = s.shift(12 - horizon)
    return f.replace([np.inf, -np.inf], np.nan).dropna()


def partitions(series, horizon):
    x = features(series, horizon)
    frame = x.copy()
    frame["target_month"] = frame.index + pd.DateOffset(months=horizon)
    frame["target"] = series.reindex(frame.target_month).to_numpy()
    frame = frame.dropna()
    if len(frame) < 48:
        raise ValueError("Historique insuffisant pour trois partitions")
    test = frame.tail(12)
    development = frame[frame.target_month <= test.index.min()]
    validation = development.tail(12)
    train = development[development.target_month <= validation.index.min()]
    return train, validation, test
