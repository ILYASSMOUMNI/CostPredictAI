import hashlib
import json
import tempfile
import time
from pathlib import Path
from typing import Literal
import mlflow
import pandas as pd
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from backend.app.core.auth import current, decode, hasher, operator, tokens
from backend.app.models.database import (
    session,
    User,
    Organization,
    Dataset,
    DatasetVersion,
    Sector,
    EconomicIndex,
    Forecast,
    ForecastInterval,
    AlertRule,
    Alert,
    Watchlist,
    BudgetSimulation,
    TrainingJob,
    AuditLog,
    ModelDeploymentHistory,
    MonitoringReport,
)
from backend.app.schemas.forms import (
    Login,
    Registration,
    Refresh,
    Prediction,
    Rule,
    Budget,
    BudgetStress,
    Release,
    SectorForm,
)
from backend.app.services.business import simulate, stress_test
from backend.app.services.data import import_file
from ml.preprocessing.features import features, slug

router = APIRouter(prefix="/api/v1")
DB = Depends(session)
USER = Depends(current)
ADMIN = Depends(operator)


def profile(u, db):
    return dict(
        id=u.id,
        email=u.email,
        role=u.role,
        organization=db.get(Organization, u.organization_id).name,
        organization_id=u.organization_id,
    )


def private(db, cls, u):
    return (
        select(cls)
        .where(cls.organization_id == u.organization_id)
        .order_by(cls.id.desc())
    )


def save(db, cls, u, data):
    obj = cls(organization_id=u.organization_id, payload=data)
    db.add(obj)
    db.flush()
    return obj


def audit(db, u, action, **fields):
    save(db, AuditLog, u, dict(action=action, user_id=u.id, **fields))


def dataset(db, code):
    d = db.scalar(select(Dataset).where(Dataset.code == code))
    if not d:
        raise HTTPException(404, "Aucune version importée")
    return d


def check_sector(db, name):
    if not db.scalar(select(Sector.id).where(Sector.name == name)):
        raise HTTPException(404, "Secteur inconnu")


def entries(db, sector):
    return (
        select(EconomicIndex)
        .where(
            EconomicIndex.version == dataset(db, "4167").active,
            EconomicIndex.sector == sector,
        )
        .order_by(EconomicIndex.month)
    )


def records(db, q):
    return [dict(id=r.id, created_at=r.created, **r.payload) for r in db.scalars(q)]


@router.post("/auth/register", status_code=201)
def register(f: Registration, db=DB):
    org = Organization(name=f.organization)
    db.add(org)
    db.flush()
    u = User(
        organization_id=org.id,
        email=f.email.lower(),
        password_hash=hasher.hash(f.password),
        role="owner",
    )
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Adresse indisponible")
    return tokens(u)


@router.post("/auth/login")
def login(f: Login, db=DB):
    u = db.scalar(select(User).where(User.email == f.email.lower()))
    try:
        if u and hasher.verify(u.password_hash, f.password):
            return tokens(u)
    except VerifyMismatchError:
        pass
    raise HTTPException(401, "Identifiants invalides")


@router.post("/auth/refresh")
def refresh(f: Refresh, db=DB):
    return tokens(decode(f.refresh_token, "refresh", db))


@router.get("/auth/me")
def me(u=USER, db=DB):
    return profile(u, db)


@router.get("/users")
def users(u=USER, db=DB):
    return [
        profile(v, db)
        for v in db.scalars(
            select(User).where(User.organization_id == u.organization_id)
        )
    ]


@router.get("/organization")
def organization(u=USER, db=DB):
    return dict(id=u.organization_id, name=db.get(Organization, u.organization_id).name)


@router.get("/datasets")
def datasets(u=USER, db=DB):
    return [
        dict(
            dataset=v.code,
            version=v.digest,
            active=v.digest == dataset(db, v.code).active,
            **{"records": v.profile["usable"]},
        )
        for v in db.scalars(select(DatasetVersion))
    ]


@router.get("/data-quality")
def quality(u=USER, db=DB):
    return [v.profile for v in db.scalars(select(DatasetVersion))]


@router.post("/datasets/import")
def upload(
    dataset: Literal["4167", "4166"] = Form(...),
    file: UploadFile = File(...),
    u=ADMIN,
    db=DB,
):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".csv", ".xlsx"}:
        raise HTTPException(422, "Format inconnu")
    body = file.file.read(8_000_001)
    if len(body) > 8_000_000:
        raise HTTPException(413, "Fichier trop volumineux")
    manifest = json.loads(
        Path("data/reference/resources.json").read_text(encoding="utf8")
    )
    official = next(
        (
            r
            for r in manifest
            if r["dataset"] == dataset and r["filename"].endswith("_data.xlsx")
        ),
        None,
    )
    if not official:
        raise HTTPException(422, "Ressource officielle absente du manifeste")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / ("import" + suffix)
        path.write_bytes(body)
        if hashlib.sha256(body).hexdigest() != official["sha256"]:
            if suffix != ".csv":
                raise HTTPException(
                    422, "Empreinte officielle requise. Actualisez le manifeste CKAN."
                )
            from ml.ingestion.profile import normalize

            try:
                frame, _ = normalize(path, dataset)
                original, _ = normalize(
                    Path("data/raw") / official["sha256"] / official["filename"],
                    dataset,
                )
                pd.testing.assert_frame_equal(
                    frame.reset_index(drop=True),
                    original.reset_index(drop=True),
                    check_dtype=False,
                )
            except Exception:
                raise HTTPException(
                    422, "Le CSV doit restituer la ressource officielle"
                )
        report = import_file(db, dataset, path)
    if dataset == "4167":
        for rule in db.scalars(select(AlertRule)):
            evaluate_rule(db, rule)
    audit(db, u, "dataset.import", digest=report["sha256"])
    db.commit()
    return report


@router.get("/sectors")
def sectors(db=DB, u=USER):
    return list(db.scalars(select(Sector.name).order_by(Sector.name)))


@router.get("/indices/history")
def history(
    sector: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(240, ge=1, le=1200),
    db=DB,
    u=USER,
):
    return [
        dict(month=r.month, value=r.value, sector=r.sector)
        for r in db.scalars(entries(db, sector).offset(offset).limit(limit))
    ]


@router.post("/budget/simulate")
def budget(f: Budget, u=USER, db=DB):
    result = simulate(f)
    row = save(db, BudgetSimulation, u, f.model_dump() | result)
    db.commit()
    return dict(id=row.id, **result)


@router.get("/watchlist")
def watches(u=USER, db=DB):
    return [
        dict(id=r.id, sector=r.sector) for r in db.scalars(private(db, Watchlist, u))
    ]


@router.post("/watchlist")
def watch(f: SectorForm, u=USER, db=DB):
    check_sector(db, f.sector)
    db.add(Watchlist(organization_id=u.organization_id, sector=f.sector))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
    return f.model_dump()


@router.post("/alerts/rules")
def rule(f: Rule, u=USER, db=DB):
    check_sector(db, f.sector)
    r = AlertRule(organization_id=u.organization_id, **f.model_dump())
    db.add(r)
    db.flush()
    evaluate_rule(db, r)
    db.commit()
    return dict(id=r.id, **f.model_dump())


def evaluate_rule(db, r):
    rows = list(db.scalars(entries(db, r.sector)))[-2:]
    if len(rows) < 2 or not rows[0].value:
        return
    start, end = rows[0].month, rows[1].month
    if (end.year - start.year) * 12 + end.month - start.month != 1:
        return
    change = 100 * (rows[1].value / rows[0].value - 1)
    if abs(change) >= r.threshold:
        payload = dict(
            rule_id=r.id,
            sector=r.sector,
            month=str(rows[1].month),
            change=change,
            message=f"{r.sector} : {change:+.2f} %",
        )
        prior = db.scalars(
            select(Alert).where(Alert.organization_id == r.organization_id)
        )
        if not any(a.payload == payload for a in prior):
            db.add(Alert(organization_id=r.organization_id, payload=payload))


@router.get("/alerts")
def alerts(u=USER, db=DB):
    return [
        dict(id=a.id, read=a.read, created_at=a.created, **a.payload)
        for a in db.scalars(private(db, Alert, u).limit(200))
    ]


@router.patch("/alerts/{id}/read")
def read_alert(id: int, u=USER, db=DB):
    row = db.scalar(private(db, Alert, u).where(Alert.id == id))
    if not row:
        raise HTTPException(404, "Alerte introuvable")
    row.read = True
    db.commit()
    return {"read": True}


def calculate_forecast(db, sector, horizon):
    check_sector(db, sector)
    name = f"ipp-{slug(sector)}-h{horizon}"
    try:
        version = MlflowClient().get_model_version_by_alias(name, "Champion")
        if version.tags.get("validated") != "true":
            raise HTTPException(503, "Champion sans validation")
        start = time.perf_counter()
        from ml.inference.registry import load_version

        model = load_version(mlflow.get_tracking_uri(), name, str(version.version))
    except MlflowException as exc:
        raise HTTPException(503, "Aucun Champion validé disponible") from exc
    rows = list(db.scalars(entries(db, sector)))
    series = pd.Series(
        [r.value for r in rows], index=pd.to_datetime([r.month for r in rows])
    )
    frame = features(series, horizon).tail(1)
    if frame.empty or frame.index[-1] != series.index[-1]:
        raise HTTPException(422, "Historique récent incomplet")
    value = float(model.predict(frame)[0])
    rad = float(version.tags["radius"])
    target = (series.index[-1] + pd.DateOffset(months=horizon)).date()
    return dict(
        sector=sector,
        horizon=horizon,
        prediction=value,
        lower=value - rad,
        upper=value + rad,
        target_month=str(target),
        origin=str(series.index[-1].date()),
        origin_value=rows[-1].value,
        model_version=str(version.version),
        model=name,
        inference_ms=(time.perf_counter() - start) * 1000,
        dataset_version=rows[-1].version,
    )


@router.post("/forecasts")
def predict(f: Prediction, u=USER, db=DB):
    result = calculate_forecast(db, f.sector, f.horizon)
    row = save(db, Forecast, u, result)
    db.add(ForecastInterval(forecast_id=row.id, lower=result["lower"], upper=result["upper"]))
    db.commit()
    return result


@router.post("/budget/stress-test")
def budget_stress(f: BudgetStress, u=USER, db=DB):
    forecast = calculate_forecast(db, f.sector, f.horizon)
    if forecast["origin_value"] <= 0 or forecast["lower"] < 0:
        raise HTTPException(422, "Indice incompatible avec une simulation en pourcentage")
    return stress_test(f, forecast)


@router.get("/forecasts/history")
def predictions(u=USER, db=DB):
    return records(db, private(db, Forecast, u).limit(200))


@router.get("/forecasts/latest")
def latest(u=USER, db=DB):
    return next(iter(records(db, private(db, Forecast, u).limit(1))), None)


@router.get("/mlops/experiments")
def experiments(u=ADMIN):
    return [
        dict(id=e.experiment_id, name=e.name)
        for e in MlflowClient().search_experiments()
    ]


@router.get("/mlops/models")
def models(u=ADMIN):
    client = MlflowClient()
    return [
        dict(
            name=m.name,
            version=v.version,
            aliases=[
                k
                for k, n in client.get_registered_model(m.name).aliases.items()
                if str(n) == str(v.version)
            ],
            **v.tags,
        )
        for m in client.search_registered_models()
        for v in client.search_model_versions(f"name='{m.name}'")
    ]


@router.get("/mlops/metrics")
def metrics(u=ADMIN):
    client = MlflowClient()
    return [
        dict(
            run_id=r.info.run_id,
            duration_seconds=(r.info.end_time - r.info.start_time) / 1000
            if r.info.end_time
            else None,
            **r.data.params,
            **r.data.metrics,
        )
        for r in client.search_runs(
            [e.experiment_id for e in client.search_experiments()], max_results=200
        )
    ]


@router.get("/mlops/drift")
def drift(u=ADMIN, db=DB):
    return [
        r.payload
        for r in db.scalars(
            select(MonitoringReport).order_by(MonitoringReport.id.desc()).limit(100)
        )
    ]


@router.post("/mlops/retrain", status_code=202)
def retrain(u=ADMIN, db=DB):
    job = save(db, TrainingJob, u, {"dataset": dataset(db, "4167").active})
    audit(db, u, "retrain", job_id=job.id)
    db.commit()
    return dict(id=job.id, status=job.status)


@router.get("/mlops/jobs/{id}")
def job(id: int, u=ADMIN, db=DB):
    j = db.scalar(private(db, TrainingJob, u).where(TrainingJob.id == id))
    if not j:
        raise HTTPException(404, "Travail introuvable")
    return dict(id=j.id, status=j.status, **j.payload)


@router.get("/mlops/deployments")
def deployments(u=ADMIN, db=DB):
    return records(db, private(db, ModelDeploymentHistory, u))


def release(f, u, db, rollback):
    client = MlflowClient()
    try:
        model = client.get_registered_model(f.name)
        version = client.get_model_version(f.name, str(f.version))
    except MlflowException:
        raise HTTPException(404, "Version inconnue")
    if version.tags.get("validated") != "true":
        raise HTTPException(409, "Validation requise")
    if rollback:
        prior = records(db, private(db, ModelDeploymentHistory, u))
        if not any(
            r["name"] == f.name and r["previous"] == str(f.version) for r in prior
        ):
            raise HTTPException(409, "Version absente de l’historique de déploiement")
    else:
        aliases = {alias.lower(): str(number) for alias, number in model.aliases.items()}
        if aliases.get("challenger") != str(f.version):
            raise HTTPException(409, "Version Challenger requise")
    previous = str(model.aliases["Champion"]) if "Champion" in model.aliases else None
    if previous and not rollback:
        incumbent = client.get_model_version(f.name, previous)
        family = client.get_run(incumbent.run_id).data.params.get("winner")
        report_path = client.download_artifacts(version.run_id, "benchmark.json")
        report = json.loads(Path(report_path).read_text(encoding="utf8"))
        reference = report["validation"].get(family)
        if (
            not reference
            or float(version.tags["validation_mae"]) > reference["mae"] + 1e-9
        ):
            raise HTTPException(
                409, "Le candidat ne satisfait pas la comparaison avec le Champion"
            )
    client.set_registered_model_alias(f.name, "Champion", str(f.version))
    payload = dict(
        name=f.name,
        version=str(f.version),
        previous=previous,
        action="rollback" if rollback else "promotion",
    )
    save(db, ModelDeploymentHistory, u, payload)
    audit(db, u, "release", **f.model_dump())
    db.commit()
    return payload


@router.post("/mlops/promote")
def promote(f: Release, u=ADMIN, db=DB):
    return release(f, u, db, False)


@router.post("/mlops/rollback")
def rollback(f: Release, u=ADMIN, db=DB):
    return release(f, u, db, True)


@router.get("/budget/history")
def budget_history(u=USER, db=DB):
    return records(db, private(db, BudgetSimulation, u).limit(200))


@router.get("/mlops/leaderboard")
def leaderboard(u=ADMIN):
    result = []
    for path in Path("data/processed/partitions").glob("*/*/h2o-leaderboard.csv"):
        for row in pd.read_csv(path).to_dict("records"):
            result.append(
                {"series": path.parent.parent.name, "horizon": path.parent.name, **row}
            )
    return result


@router.get("/mlops/comparison")
def comparison(u=ADMIN):
    path = Path("data/processed/partitions/488966dec428/1/benchmark.json")
    if not path.exists():
        return []
    report = json.loads(path.read_text(encoding="utf8"))
    return [dict(model=name, **scores) for name, scores in report["validation"].items()]


@router.get("/indices/consumption")
def consumption(u=USER, db=DB):
    digest = dataset(db, "4166").active
    path = Path("data/processed/4166") / digest / "indices.parquet"
    frame = pd.read_parquet(
        path, filters=[("city", "=", "National"), ("product", "=", "(GR) GENERAL")]
    )
    return [
        dict(month=r.month.date(), value=r.value)
        for r in frame.sort_values("month", ascending=False).itertuples()
    ]
