"""Build immutable Parquet versions from the official manifest."""

import hashlib
import json
from pathlib import Path
from ml.ingestion.profile import ingest

if __name__ == "__main__":
    for item in json.loads(
        Path("data/reference/resources.json").read_text(encoding="utf8")
    ):
        if item["filename"].endswith("_data.xlsx"):
            path = Path("data/raw") / item["sha256"] / item["filename"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError(f"Empreinte invalide pour {path}")
            ingest(path, item["dataset"])
