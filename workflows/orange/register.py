"""Verify Orange predictions against the exact validation CSV and log real results."""

import argparse
import math
import os
import subprocess
from pathlib import Path
from statistics import fmean

from workflows.orange.exchange import KEY, digest, partitions, read_csv


def evaluate(rows, expected, column):
    def key(row):
        return tuple(row[field][:10] for field in KEY)

    lookup = {key(row): float(row["target"]) for row in expected}
    if len(lookup) != len(rows) or set(lookup) != {key(row) for row in rows}:
        raise ValueError("Les dates exportées diffèrent de la partition de validation")
    points = []
    for row in rows:
        actual, pred = float(row["target"]), float(row[column])
        if not math.isfinite(actual) or not math.isfinite(pred):
            raise ValueError("Valeur non finie")
        if not math.isclose(actual, lookup[key(row)], abs_tol=1e-6):
            raise ValueError("La cible d'Orange diffère de l'observation officielle")
        points.append((actual, pred))
    errors = [p - y for y, p in points]
    percentages = [100 * abs((p - y) / y) for y, p in points if y]
    symmetric = [
        200 * abs(p - y) / (abs(p) + abs(y)) if abs(p) + abs(y) else 0
        for y, p in points
    ]
    metrics = dict(
        mae=fmean(map(abs, errors)),
        rmse=math.sqrt(fmean(e * e for e in errors)),
        bias=fmean(errors),
        smape=fmean(symmetric),
        n=len(points),
        mape_n=len(percentages),
    )
    if percentages:
        metrics["mape"] = fmean(percentages)
    return metrics


def main():
    import mlflow

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--model-column", action="append", required=True)
    parser.add_argument("--source", type=Path, default=Path("i_i4167_data.xlsx"))
    parser.add_argument("--workflow", type=Path)
    args = parser.parse_args()
    _, train, valid = partitions(args.partition)
    headers, rows = read_csv(args.predictions)
    if set(args.model_column) - set(headers):
        parser.error("Nom de colonne de prédiction absent du CSV")
    if any(col in train[0] for col in args.model_column):
        parser.error("La colonne de prédiction doit provenir d'un modèle Orange")
    results = {col: evaluate(rows, valid, col) for col in args.model_column}
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    )
    mlflow.set_experiment("CostPredict-Orange")
    for model, metrics in results.items():
        with mlflow.start_run(run_name=f"Orange • {model}") as run:
            mlflow.set_tags(
                dict(
                    tool="Orange",
                    phase="validation",
                    git_commit=commit.stdout.strip()
                    or os.getenv("GIT_COMMIT", "indisponible"),
                )
            )
            mlflow.log_params(
                dict(
                    learner=model,
                    horizon=int(args.partition.name),
                    sector=args.partition.parent.name,
                    dataset_sha256=digest(args.source),
                    train_sha256=digest(args.partition / "train.csv"),
                    validation_sha256=digest(args.partition / "validation.csv"),
                    train_start=train[0]["target_month"],
                    train_end=train[-1]["target_month"],
                    validation_start=valid[0]["target_month"],
                    validation_end=valid[-1]["target_month"],
                )
            )
            mlflow.log_metrics(metrics)
            mlflow.log_artifact(str(args.predictions))
            if args.workflow:
                mlflow.log_artifact(str(args.workflow))
            print(model, run.info.run_id, metrics)


if __name__ == "__main__":
    main()
