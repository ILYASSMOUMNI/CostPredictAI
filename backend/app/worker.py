import json
import logging
import os
import time
from pathlib import Path
from datetime import datetime, timezone, timedelta
import pandas as pd
from sqlalchemy import select
from backend.app.models.database import Dataset, Session, TrainingJob, User, AlertRule
from backend.app.services.data import import_file
from backend.app.api.routes import evaluate_rule
from ml.training.benchmark import train
from ml.monitoring.report import monitor
from scripts.fetch import main as fetch


def monthly(db):
    fetch()
    previous = db.scalar(select(Dataset.active).where(Dataset.code == "4167"))
    for item in json.loads(
        Path("data/reference/resources.json").read_text(encoding="utf8")
    ):
        if item["filename"].endswith("_data.xlsx"):
            active = db.scalar(
                select(Dataset.active).where(Dataset.code == item["dataset"])
            )
            if active != item["sha256"]:
                import_file(
                    db,
                    item["dataset"],
                    Path("data/raw") / item["sha256"] / item["filename"],
                )
    current = db.scalar(select(Dataset.active).where(Dataset.code == "4167"))
    if previous != current:
        owner = db.scalar(select(User).where(User.role == "operator"))
        if owner:
            db.add(
                TrainingJob(
                    organization_id=owner.organization_id, payload={"dataset": current}
                )
            )
    for r in db.scalars(select(AlertRule)):
        evaluate_rule(db, r)
    monitor(db)


def work(db):
    # An interrupted external JVM or terminated container must leave a recoverable job.
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
    for running in db.scalars(
        select(TrainingJob)
        .where(TrainingJob.status == "running")
        .with_for_update(skip_locked=True)
    ):
        if running.payload.get("heartbeat", "") < cutoff:
            running.status = "failed"
            running.payload = {
                **running.payload,
                "error": "Worker interrompu : relancer le travail",
            }
    db.flush()
    job = db.scalar(
        select(TrainingJob)
        .where(TrainingJob.status == "queued")
        .order_by(TrainingJob.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if not job:
        db.commit()
        return
    job.status = "running"
    job.payload = {**job.payload, "heartbeat": datetime.now(timezone.utc).isoformat()}
    db.commit()
    try:
        version = job.payload["dataset"]
        data = pd.read_parquet(
            Path("data/processed/4167") / version / "indices.parquet"
        )
        for sector, group in data.groupby("sector"):
            for h in (1, 3, 6):
                train(group.set_index("month").value, sector, h, version)
                job.payload = {
                    **job.payload,
                    "heartbeat": datetime.now(timezone.utc).isoformat(),
                    "last_sector": sector,
                    "last_horizon": h,
                }
                db.commit()
        monitor(db)
        job.status = "succeeded"
    except Exception as exc:
        logging.exception("Échec de l’entraînement")
        db.rollback()
        job.status = "failed"
        job.payload = {**job.payload, "error": type(exc).__name__}
    db.commit()


if __name__ == "__main__":
    next_check = 0
    while True:
        with Session() as db:
            try:
                work(db)
                if time.time() >= next_check:
                    monthly(db)
                    next_check = time.time() + int(
                        os.getenv("CHECK_INTERVAL_SECONDS", "86400")
                    )
            except Exception:
                db.rollback()
                logging.exception("Échec du cycle")
                next_check = time.time() + 3600
        time.sleep(5)
