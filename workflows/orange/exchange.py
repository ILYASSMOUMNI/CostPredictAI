"""Lossless Orange .tab exchange and chronological checks (Python standard library)."""

import argparse
import csv
import hashlib
from datetime import date
from pathlib import Path

KEY = ("origin", "target_month")
META = set(KEY)
TARGET = "target"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or len(reader.fieldnames) != len(
            set(reader.fieldnames)
        ):
            raise ValueError(f"En-tête invalide dans {path}")
        if not (META | {TARGET}) <= set(reader.fieldnames):
            raise ValueError(f"Colonnes requises dans {path}: {KEY}, {TARGET}")
        return reader.fieldnames, list(reader)


def calendar_month(value):
    month = date.fromisoformat(value[:10])
    if month.day != 1:
        raise ValueError(f"Mois attendu au premier jour: {value}")
    return month.year * 12 + month.month


def check_period(rows, horizon):
    origins = []
    targets = []
    for row in rows:
        origin, target = [calendar_month(row[key]) for key in KEY]
        if target - origin != horizon:
            raise ValueError("Horizon incohérent")
        origins.append(origin)
        targets.append(target)
    if not targets or len(targets) != len(set(targets)) or targets != sorted(targets):
        raise ValueError("Période vide, non triée ou dupliquée")
    return origins, targets


def partitions(folder):
    horizon = int(folder.name)
    if horizon not in (1, 3, 6):
        raise ValueError("Le dossier de partition doit être nommé 1, 3 ou 6")
    columns, train = read_csv(folder / "train.csv")
    val_columns, valid = read_csv(folder / "validation.csv")
    if columns != val_columns:
        raise ValueError("Schémas de partition différents")
    _, train_targets = check_period(train, horizon)
    valid_origins, _ = check_period(valid, horizon)
    if max(train_targets) > min(valid_origins):
        raise ValueError(
            "Étiquette d'entraînement postérieure à la première origine de validation"
        )
    return columns, train, valid


def write_tab(path, columns, rows):
    with path.open("w", encoding="utf8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(columns)
        writer.writerow(["string" if col in META else "continuous" for col in columns])
        writer.writerow(
            [
                "meta" if col in META else "class" if col == TARGET else ""
                for col in columns
            ]
        )
        writer.writerows([row[col] for col in columns] for row in rows)


def export(folder, output):
    columns, train, valid = partitions(folder)
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in (("train", train), ("validation", valid)):
        write_tab(output / f"{name}.tab", columns, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export(args.partition, args.output)
