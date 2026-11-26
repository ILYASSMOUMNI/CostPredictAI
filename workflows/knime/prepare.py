"""Prepare local KNIME inputs or check native outputs against Python."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ml.ingestion.profile import normalize
from ml.preprocessing.features import partitions, slug


def prepare(raw, output):
    data, profile = normalize(raw, "4167")
    output.mkdir(parents=True, exist_ok=True)
    data.to_csv(output / "ipp-long.csv", index=False, date_format="%Y-%m-%d")
    for sector, group in data.groupby("sector"):
        values = group.set_index("month").value
        for h in (1, 3, 6):
            train, valid, _ = partitions(values, h)
            path = output / slug(sector) / str(h)
            path.mkdir(parents=True, exist_ok=True)
            keys = []
            for name, frame in [("train", train), ("validation", valid)]:
                frame.to_csv(path / f"{name}.csv")
                keys.append(frame[["target_month"]].assign(partition=name))
            pd.concat(keys).to_csv(path / "keys.csv")
            (path / "source.json").write_text(
                json.dumps(
                    {
                        "sector": sector,
                        "horizon": h,
                        "source_sha256": profile["sha256"],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf8",
            )


def verify(reference, native):
    for name in ("train", "validation"):
        expected = pd.read_csv(reference / f"{name}.csv")
        actual = pd.read_csv(native / f"{name}.csv")
        if set(actual.columns) != set(expected.columns) or len(actual) != len(expected):
            raise ValueError(f"{name}: colonnes ou nombre de lignes incohérents")
        for key in ("origin", "target_month"):
            pd.testing.assert_series_equal(
                pd.to_datetime(actual[key]), pd.to_datetime(expected[key])
            )
        cols = expected.columns.difference(["origin", "target_month"])
        np.testing.assert_allclose(actual[cols], expected[cols], rtol=1e-8, atol=1e-10)
        print(f"{name}: {len(expected)} lignes conformes")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="action", required=True)
    prep = modes.add_parser("prepare")
    prep.add_argument("raw", type=Path)
    prep.add_argument("output", type=Path)
    check = modes.add_parser("verify")
    check.add_argument("reference", type=Path)
    check.add_argument("native", type=Path)
    args = cli.parse_args()
    if args.action == "prepare":
        prepare(args.raw, args.output)
    else:
        verify(args.reference, args.native)
