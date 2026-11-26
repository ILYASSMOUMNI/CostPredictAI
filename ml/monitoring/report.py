"""Monitor public series and reconciled forecasts without mixing horizons or tenants' budgets."""

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sqlalchemy import select
from backend.app.models.database import (
    Dataset,
    DatasetVersion,
    EconomicIndex,
    Forecast,
    MonitoringReport,
)
from ml.preprocessing.features import features


def distribution(ref, cur):
    ref = np.asarray(ref, dtype=float)
    cur = np.asarray(cur, dtype=float)
    return dict(
        reference_mean=float(ref.mean()),
        recent_mean=float(cur.mean()),
        ks=float(ks_2samp(ref, cur).statistic),
    )


def monitor(db):
    dataset = db.scalar(select(Dataset).where(Dataset.code == "4167"))
    versions = list(
        db.scalars(
            select(DatasetVersion)
            .where(DatasetVersion.code == "4167")
            .order_by(DatasetVersion.id.desc())
        )
    )
    current = next(v for v in versions if v.digest == dataset.active)
    previous = next((v for v in versions if v.id < current.id), None)
    schema = ["dimensions", "base"]
    changed = [
        k for k in schema if previous and current.profile[k] != previous.profile[k]
    ]
    rows = list(
        db.scalars(
            select(EconomicIndex)
            .where(EconomicIndex.version == dataset.active)
            .order_by(EconomicIndex.month)
        )
    )
    predictions = [
        r.payload for r in db.scalars(select(Forecast).order_by(Forecast.id))
    ]
    for sector in sorted({r.sector for r in rows}):
        actual = {str(r.month): r.value for r in rows if r.sector == sector}
        s = pd.Series(list(actual.values()), index=pd.to_datetime(list(actual)))
        for h in (1, 3, 6):
            frame = features(s, h)
            if len(frame) <= 12:
                continue
            recent = frame.tail(12)
            history = frame.iloc[:-12]
            forecasts = [
                r for r in predictions if r["sector"] == sector and r["horizon"] == h
            ]
            errors = [
                abs(actual[r["target_month"]] - r["prediction"])
                for r in forecasts
                if r["target_month"] in actual
            ]
            report = dict(
                dataset_version=dataset.active,
                sector=sector,
                horizon=h,
                first_recent_month=str(recent.index.min().date()),
                schema_changes=changed,
                missing=current.profile["missing"],
                features={
                    k: distribution(history[k], recent[k])
                    for k in ("current", "lag1", "mean3", "mom", "yoy")
                },
                matched_forecasts=len(errors),
                observed_mae=float(np.mean(errors)) if errors else None,
                mean_inference_ms=float(np.mean([r["inference_ms"] for r in forecasts]))
                if forecasts
                else None,
            )
            if len(forecasts) >= 24:
                p = [f["prediction"] for f in forecasts]
                report["prediction_shift"] = distribution(p[:-12], p[-12:])
            db.add(MonitoringReport(payload=report))
    db.commit()
