import os
from datetime import datetime, timezone
from sqlalchemy import JSON, Date, DateTime, ForeignKey, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def now():
    return datetime.now(timezone.utc)


engine = create_engine(
    os.getenv("DATABASE_URL", "sqlite:///costpredict.db"), pool_pre_ping=True
)
Session = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Row(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(primary_key=True)


class Organization(Row):
    __tablename__ = "organizations"
    name: Mapped[str]


class Role(Row):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(unique=True)


class User(Row):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"))
    role: Mapped[str] = mapped_column(ForeignKey("roles.name"))


class Dataset(Row):
    __tablename__ = "datasets"
    code: Mapped[str] = mapped_column(unique=True)
    active: Mapped[str]


class DatasetVersion(Row):
    __tablename__ = "dataset_versions"
    digest: Mapped[str] = mapped_column(unique=True)
    code: Mapped[str] = mapped_column(ForeignKey("datasets.code"))
    profile: Mapped[dict] = mapped_column(JSON)


class Sector(Row):
    __tablename__ = "sectors"
    name: Mapped[str] = mapped_column(unique=True)


class EconomicIndex(Row):
    __tablename__ = "economic_indices"
    __table_args__ = (UniqueConstraint("version", "sector", "month"),)
    sector: Mapped[str] = mapped_column(ForeignKey("sectors.name"))
    version: Mapped[str] = mapped_column(ForeignKey("dataset_versions.digest"))
    month: Mapped[datetime] = mapped_column(Date)
    value: Mapped[float]


class Private(Row):
    __abstract__ = True
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id"), index=True
    )


class Record(Private):
    __abstract__ = True
    payload: Mapped[dict] = mapped_column(JSON)
    created: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Forecast(Record):
    __tablename__ = "forecasts"


class ForecastInterval(Row):
    __tablename__ = "forecast_intervals"
    forecast_id: Mapped[int] = mapped_column(ForeignKey("forecasts.id"))
    lower: Mapped[float]
    upper: Mapped[float]


class BudgetSimulation(Record):
    __tablename__ = "budget_simulations"


class Watchlist(Private):
    __tablename__ = "watchlists"
    __table_args__ = (UniqueConstraint("organization_id", "sector"),)
    sector: Mapped[str]


class AlertRule(Private):
    __tablename__ = "alert_rules"
    sector: Mapped[str]
    threshold: Mapped[float]


class Alert(Record):
    __tablename__ = "alerts"
    read: Mapped[bool] = mapped_column(default=False)


class TrainingJob(Record):
    __tablename__ = "training_jobs"
    status: Mapped[str] = mapped_column(default="queued")


class ModelDeploymentHistory(Record):
    __tablename__ = "model_deployment_history"


class MonitoringReport(Row):
    __tablename__ = "monitoring_reports"
    payload: Mapped[dict] = mapped_column(JSON)


class AuditLog(Record):
    __tablename__ = "audit_logs"


def session():
    with Session() as db:
        yield db
