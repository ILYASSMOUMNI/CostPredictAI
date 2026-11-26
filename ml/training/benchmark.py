"""Expanding-window backtest; validation alone determines the registered candidate."""

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

import mlflow
import mlflow.sklearn
import mlflow.xgboost
import numpy as np
import pandas as pd
from mlflow.models import infer_signature
from mlflow import MlflowClient
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor
from ml.preprocessing.features import features, partitions, slug


class Persistence(RegressorMixin, BaseEstimator):
    def __init__(self, column="current"):
        self.column = column

    def fit(self, X, y):
        return self

    def predict(self, X):
        return X[self.column].to_numpy()


def candidates():
    return {
        "naive": Persistence(),
        "seasonal": Persistence("seasonal"),
        "ridge": make_pipeline(StandardScaler(), Ridge(alpha=10)),
        "linear": LinearRegression(),
        "forest": RandomForestRegressor(
            n_estimators=30, max_depth=4, random_state=42, n_jobs=1
        ),
        "boost": GradientBoostingRegressor(
            n_estimators=40, max_depth=2, random_state=42
        ),
        "xgb": XGBRegressor(n_estimators=35, max_depth=2, n_jobs=1, random_state=42),
    }


def score(actual, predicted):
    y, p = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    e = p - y
    den = np.abs(y) + np.abs(p)
    m = dict(
        mae=float(np.abs(e).mean()),
        rmse=float(np.sqrt((e**2).mean())),
        bias=float(e.mean()),
    )
    if (y != 0).any():
        m["mape"] = float(100 * np.abs(e[y != 0] / y[y != 0]).mean())
    m["smape"] = float(
        200 * np.divide(abs(e), den, out=np.zeros_like(e), where=den != 0).mean()
    )
    return m


def backtest(model, frame, evaluation, cols):
    errors, predictions, timings = [], [], []
    for origin, row in evaluation.iterrows():
        known = frame[frame.target_month <= origin]
        model.fit(known[cols], known.target)
        start = time.perf_counter()
        value = float(model.predict(evaluation.loc[[origin], cols])[0])
        timings.append((time.perf_counter() - start) * 1000)
        predictions.append(value)
        errors.append(abs(value - row.target))
    return score(evaluation.target, predictions), errors, float(np.mean(timings))


def train(series, sector, horizon, version, register=True):
    train_set, val, test = partitions(series, horizon)
    out = Path("data/processed/partitions") / slug(sector) / str(horizon)
    out.mkdir(parents=True, exist_ok=True)
    for name, part in (("train", train_set), ("validation", val), ("test", test)):
        part.to_csv(out / f"{name}.csv")
    cols = list(features(series, horizon).columns)
    frame = features(series, horizon)
    frame["target_month"] = frame.index + pd.DateOffset(months=horizon)
    frame["target"] = series.reindex(frame.target_month).to_numpy()
    frame = frame.dropna()
    models = candidates()
    if len(train_set) >= 120 and train_set.target.nunique() > 12:
        from ml.training.sarima import SeasonalArima

        models["sarima"] = SeasonalArima(horizon)
    results = {}
    for name, model in models.items():
        metrics, errors, latency = backtest(model, frame, val, cols)
        results[name] = dict(**metrics, latency_ms=latency)
    best = min(results, key=lambda k: round(results[k]["mae"], 10))
    model = models[best]
    _, errors, _ = backtest(model, frame, val, cols)
    radius = float(np.quantile(errors, 0.9, method="higher"))
    metrics, te, latency = backtest(model, frame, test, cols)
    report = dict(
        sector=sector,
        horizon=horizon,
        dataset_version=version,
        winner=best,
        validation=results,
        test=metrics,
        interval_radius=radius,
        test_coverage=float(np.mean(np.array(te) <= radius)),
        evaluation_latency_ms=latency,
        train_start=str(train_set.index.min().date()),
        train_end=str(train_set.target_month.max().date()),
        validation_start=str(val.target_month.min().date()),
        validation_end=str(val.target_month.max().date()),
        test_start=str(test.target_month.min().date()),
        test_end=str(test.target_month.max().date()),
    )
    (out / "benchmark.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
    )
    if register:
        mlflow.set_experiment("CostPredict-IPP")
        model.fit(frame[cols], frame.target)
        example = frame[cols].tail(1)
        with mlflow.start_run(run_name=f"{best}-{slug(sector)}-{horizon}"):
            commit = (
                subprocess.run(
                    ["git", "rev-parse", "HEAD"], capture_output=True, text=True
                ).stdout.strip()
                if os.path.isdir(".git")
                else "unversioned"
            )
            mlflow.log_params(
                {k: v for k, v in report.items() if isinstance(v, (str, int))}
                | {"git_commit": commit}
            )
            mlflow.log_dict(
                model.get_params(deep=False)
                if best in {"naive", "seasonal", "linear", "forest", "boost"}
                else {k: str(v) for k, v in model.get_params().items()},
                "hyperparameters.json",
            )
            mlflow.log_metrics(
                {f"test_{k}": v for k, v in metrics.items()}
                | {f"val_{k}": v for k, v in results[best].items()}
            )
            mlflow.log_artifact(str(out / "benchmark.json"))
            name = f"ipp-{slug(sector)}-h{horizon}"
            flavor = mlflow.xgboost if best == "xgb" else mlflow.sklearn
            info = flavor.log_model(
                model,
                "model",
                signature=infer_signature(example, model.predict(example)),
                input_example=example,
                code_paths=["ml"],
                pip_requirements="requirements.lock",
            )
            reg = mlflow.register_model(info.model_uri, name)
            client = MlflowClient()
            for key, value in {
                "validated": "true",
                "dataset": version,
                "radius": radius,
                "sector": sector,
                "horizon": horizon,
                "validation_mae": results[best]["mae"],
            }.items():
                client.set_model_version_tag(name, reg.version, key, str(value))
            client.set_registered_model_alias(name, "Challenger", reg.version)
    return report


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("parquet", type=Path)
    cli.add_argument("--offline", action="store_true")
    args = cli.parse_args()
    data = pd.read_parquet(args.parquet)
    for sector, group in data.groupby("sector"):
        series = group.set_index("month").value
        for h in (1, 3, 6):
            print(
                sector,
                h,
                train(series, sector, h, args.parquet.parent.name, not args.offline)[
                    "winner"
                ],
                flush=True,
            )


if __name__ == "__main__":
    main()
