"""Read the wide French HCP export, validate its identity and retain dimensions."""

import argparse
import csv
import hashlib
import json
import unicodedata
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from ml.ingestion.storage import atomic_path

MONTHS = "janv fevr mars avr mai juin juill aout sept oct nov dec".split()
SOURCES = {
    "4167": (2018, "production", ["Secteurs"]),
    "4166": (2017, "consommation", ["Villes", "Divisions et groupes de produits"]),
}


def month(label):
    name, year = str(label).strip().split("-")
    name = (
        unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    )
    return pd.Timestamp(int(year), MONTHS.index(name) + 1, 1)


def read_rows(path):
    if path.suffix.lower() == ".xlsx":
        with zipfile.ZipFile(path) as archive:
            if sum(i.file_size for i in archive.infolist()) > 64_000_000:
                raise ValueError("Classeur trop volumineux")
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            return list(book["Data"].values)
        finally:
            book.close()
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as file:
            sample = file.read(12000)
            file.seek(0)
            delim = ";" if ";" in sample.splitlines()[1] else ","
            return list(csv.reader(file, delimiter=delim))
    raise ValueError("Formats acceptés : XLSX, CSV UTF-8")


def normalize(path, code):
    base, index_type, dims = SOURCES[code]
    title, header, *rows = read_rows(path)
    if (
        index_type not in title[0].lower()
        or f"100 {base}" not in title[0]
        or list(header[: len(dims)]) != dims
    ):
        raise ValueError("Titre, base ou dimensions incompatibles")
    dates = [month(v) for v in header[len(dims) :]]
    if len(set(dates)) != len(dates) or any(len(row) != len(header) for row in rows):
        raise ValueError("Structure mensuelle invalide")
    wide = pd.DataFrame(rows, columns=dims + dates)
    for col in dims:
        wide[col] = wide[col].astype("string").str.split().str.join(" ")
        if wide[col].isna().any() or wide[col].eq("").any():
            raise ValueError("Dimension vide")
    long = wide.melt(dims, var_name="month", value_name="value")
    raw = long.value.astype("string").str.strip().str.replace(",", ".", regex=False)
    numeric = pd.to_numeric(raw, errors="coerce")
    invalid = (
        numeric.isna() & ~raw.isna() & ~raw.isin(["", "-", "...", "…", "ND", "///"])
    )
    if invalid.any():
        raise ValueError(f"Valeurs inconnues : {raw[invalid].unique()[:10]}")
    long["value"] = numeric
    missing = int(numeric.isna().sum())
    long = long.dropna().copy()
    if not np.isfinite(long.value.astype(float)).all() or long.value.lt(0).any():
        raise ValueError("Indice invalide")
    keys = dims + ["month"]
    duplicates = int(long.duplicated(keys).sum())
    if long.groupby(keys).value.nunique().gt(1).any():
        raise ValueError("Observations contradictoires")
    long = long.drop_duplicates(keys).sort_values(keys)
    long["month"] = pd.to_datetime(long.month)
    report = dict(
        dataset=code,
        base=base,
        title=title[0],
        dimensions=dims,
        months=len(dates),
        first=str(min(dates).date()),
        last=str(max(dates).date()),
        source_rows=len(rows),
        cells=len(rows) * len(dates),
        missing=missing,
        duplicates=duplicates,
        usable=len(long),
        distinct={col: wide[col].nunique() for col in dims},
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )
    expected = pd.date_range(min(dates), max(dates), freq="MS")
    report["absent_months"] = [str(d.date()) for d in expected.difference(dates)]
    if code == "4167":
        report["sectors"] = (
            long.groupby("Secteurs")
            .value.agg(["count", "min", "max", "nunique"])
            .to_dict("index")
        )
    return long.rename(
        columns={
            "Secteurs": "sector",
            "Villes": "city",
            "Divisions et groupes de produits": "product",
        }
    ), report


def ingest(path, code, output=Path("data/processed")):
    data, report = normalize(path, code)
    version = output / code / report["sha256"]
    version.mkdir(parents=True, exist_ok=True)
    with atomic_path(version / "indices.parquet") as temp:
        data.to_parquet(temp, index=False)
    with atomic_path(version / "profile.json") as temp:
        temp.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
        )
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("dataset", choices=SOURCES)
    cli.add_argument("file", type=Path)
    args = cli.parse_args()
    print(json.dumps(ingest(args.file, args.dataset), indent=2, ensure_ascii=False))
