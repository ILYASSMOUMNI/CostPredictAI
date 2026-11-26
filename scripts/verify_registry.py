"""Exercise real model loading, authorization and isolation in a disposable app DB.
Uses a disposable registry alias on a copied SQLite tracking store.
"""

import json
import os
import secrets
import sqlite3
import tempfile
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        os.environ["DATABASE_URL"] = "sqlite:///" + (tmp / "app.db").as_posix()
        os.environ["MLFLOW_TRACKING_URI"] = (
            "sqlite:///" + (tmp / "registry.db").as_posix()
        )
        os.environ["JWT_SECRET"] = secrets.token_hex(32)
        with (
            sqlite3.connect("costpredict-tracking.db") as src,
            sqlite3.connect(tmp / "registry.db") as dst,
        ):
            src.backup(dst)
        src.close()
        dst.close()
        from fastapi.testclient import TestClient
        from sqlalchemy import select
        from backend.app.main import app
        from backend.app.models.database import Base, engine, Session, User
        from ml.preprocessing.features import slug

        Base.metadata.create_all(engine)
        with TestClient(app) as c:
            user = c.post(
                "/api/v1/auth/register",
                json=dict(
                    email="operator@example.test",
                    password=secrets.token_hex(16),
                    organization="DEMO intégration",
                ),
            ).json()
            headers = {"Authorization": "Bearer " + user["access_token"]}
            sectors = c.get("/api/v1/sectors", headers=headers).json()
            sector = next(s for s in sectors if "Manufact" in s)
            form = {"sector": sector, "horizon": 6}
            name = f"ipp-{slug(sector)}-h6"
            assert (
                c.post("/api/v1/forecasts", json=form, headers=headers).status_code
                == 503
            )
            with Session() as db:
                db.scalar(select(User)).role = "operator"
                db.commit()
            from mlflow import MlflowClient

            client = MlflowClient()
            client.delete_registered_model_alias(name, "Challenger")
            blocked = c.post(
                "/api/v1/mlops/promote",
                json={"name": name, "version": 1},
                headers=headers,
            )
            assert blocked.status_code == 409, blocked.text
            client.set_registered_model_alias(name, "Challenger", "1")
            response = c.post(
                "/api/v1/mlops/promote",
                json={"name": name, "version": 1},
                headers=headers,
            )
            assert response.is_success, response.text
            r = c.post("/api/v1/forecasts", json=form, headers=headers)
            assert r.is_success, r.text
            assert r.json()["model_version"] == "1"
            print(json.dumps(r.json(), ensure_ascii=False))
            original=client.get_model_version(name,"1")
            other=client.create_model_version(name,original.source,run_id=original.run_id,tags=original.tags)
            client.set_registered_model_alias(name,"Challenger",other.version)
            for action,version in (("promote",other.version),("rollback",1)):
                res=c.post("/api/v1/mlops/"+action,json={"name":name,"version":version},headers=headers)
                assert res.is_success,res.text
                assert str(client.get_model_version_by_alias(name,"Champion").version)==str(version)
            print("PASS: promotion de remplacement et restauration sur registre isolé")
        engine.dispose()


if __name__ == "__main__":
    main()

