import hashlib
import json
from pathlib import Path
from sqlalchemy import select
from ml.ingestion.profile import ingest
from backend.app.models.database import (
    Dataset,
    DatasetVersion,
    EconomicIndex,
    Role,
    Sector,
    Session,
)
import pandas as pd


def import_file(db, code, path):
    report = ingest(path, code)
    digest = report["sha256"]
    dataset = db.scalar(select(Dataset).where(Dataset.code == code))
    if not dataset:
        dataset = Dataset(code=code, active=digest)
        db.add(dataset)
        db.flush()
    if not db.scalar(select(DatasetVersion).where(DatasetVersion.digest == digest)):
        db.add(DatasetVersion(digest=digest, code=code, profile=report))
        db.flush()
        if code == "4167":
            frame = pd.read_parquet(
                Path("data/processed") / code / digest / "indices.parquet"
            )
            existing = set(db.scalars(select(Sector.name)))
            db.add_all(Sector(name=s) for s in set(frame.sector) - existing)
            db.flush()
            db.add_all(
                EconomicIndex(
                    version=digest, sector=r.sector, month=r.month.date(), value=r.value
                )
                for r in frame.itertuples()
            )
    dataset.active = digest
    db.commit()
    return report


def bootstrap():
    with Session() as db:
        for role in ("member", "owner", "operator"):
            if not db.scalar(select(Role).where(Role.name == role)):
                db.add(Role(name=role))
        db.commit()
        for meta in json.loads(
            Path("data/reference/resources.json").read_text(encoding="utf8")
        ):
            if not meta["filename"].endswith("_data.xlsx"):
                continue
            if db.scalar(select(Dataset).where(Dataset.code == meta["dataset"])):
                continue
            path = Path("data/raw") / meta["sha256"] / meta["filename"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
                raise ValueError("Empreinte invalide")
            import_file(db, meta["dataset"], path)
