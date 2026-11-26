"""Run H2O with three ordered development windows; the final test file stays sealed."""

import argparse
import json
from pathlib import Path
import h2o
import mlflow
import mlflow.h2o
import pandas as pd
from h2o.automl import H2OAutoML
from mlflow.models import infer_signature


def run(directory, seconds, seed):
    report = json.loads((directory / "benchmark.json").read_text(encoding="utf8"))
    train = pd.read_csv(directory / "train.csv")
    validation = pd.read_csv(directory / "validation.csv")
    if train.target.nunique() < 2:
        raise ValueError("Cible constante : utiliser la persistance")
    stopping = train.tail(8)
    train = train[train.target_month <= stopping.origin.min()]
    cols = [c for c in train if c not in {"target", "origin", "target_month"}]
    h2o.init(ip="127.0.0.1", nthreads=2, max_mem_size="1G")
    try:
        frames = [
            h2o.H2OFrame(d[cols + ["target"]]) for d in (train, stopping, validation)
        ]
        algorithms = ["GBM", "DRF", "GLM"]
        from h2o.estimators import H2OXGBoostEstimator

        if H2OXGBoostEstimator.available():
            algorithms.append("XGBoost")
        auto = H2OAutoML(
            nfolds=0,
            include_algos=algorithms,
            max_models=5,
            seed=seed,
            max_runtime_secs=seconds,
            sort_metric="MAE",
        )
        auto.train(
            x=cols,
            y="target",
            training_frame=frames[0],
            validation_frame=frames[1],
            leaderboard_frame=frames[2],
        )
        table = auto.leaderboard.as_data_frame()
        if table.empty:
            raise RuntimeError("H2O n’a produit aucun modèle")
        table.to_csv(directory / "h2o-leaderboard.csv", index=False)
        leader = auto.leader
        example = train[cols].head(2)
        predictions = (
            leader.predict(h2o.H2OFrame(example)).as_data_frame().values.ravel()
        )
        mlflow.set_experiment("CostPredict-H2O")
        with mlflow.start_run(run_name=leader.model_id):
            mlflow.log_params(
                {
                    k: report[k]
                    for k in (
                        "dataset_version",
                        "sector",
                        "horizon",
                        "train_start",
                        "validation_end",
                    )
                }
                | {"seed": seed, "seconds": seconds, "nfolds": 0}
            )
            mlflow.log_metrics({k: float(table.iloc[0][k]) for k in ("mae", "rmse")})
            mlflow.log_artifact(str(directory / "h2o-leaderboard.csv"))
            mlflow.h2o.log_model(
                leader,
                "model",
                signature=infer_signature(example, predictions),
                input_example=example,
            )
    finally:
        h2o.cluster().shutdown(prompt=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("partition", type=Path)
    parser.add_argument("--seconds", type=int, default=90)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    run(args.partition, args.seconds, args.seed)
