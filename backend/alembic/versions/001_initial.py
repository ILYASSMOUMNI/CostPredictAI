"""Create application tables with a frozen initial schema."""

from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def field(name, kind=sa.String, foreign=None, **opts):
    refs = [sa.ForeignKey(foreign)] if foreign else []
    return sa.Column(name, kind, *refs, nullable=False, **opts)


def table(name, *cols):
    op.create_table(name, sa.Column("id", sa.Integer, primary_key=True), *cols)


def tenant():
    return field("organization_id", sa.Integer, "organizations.id", index=True)


def payload():
    return [
        tenant(),
        field("payload", sa.JSON),
        field("created", sa.DateTime(timezone=True)),
    ]


def upgrade():
    table("organizations", field("name"))
    table("roles", field("name", unique=True))
    table(
        "users",
        field("email", unique=True),
        field("password_hash"),
        tenant(),
        field("role", sa.String, "roles.name"),
    )
    table("datasets", field("code", unique=True), field("active"))
    table(
        "dataset_versions",
        field("digest", unique=True),
        field("code", sa.String, "datasets.code"),
        field("profile", sa.JSON),
    )
    table("sectors", field("name", unique=True))
    table(
        "economic_indices",
        field("version", sa.String, "dataset_versions.digest"),
        field("sector", sa.String, "sectors.name"),
        field("month", sa.Date),
        field("value", sa.Float),
        sa.UniqueConstraint("version", "sector", "month"),
    )
    table("forecasts", *payload())
    table(
        "forecast_intervals",
        field("forecast_id", sa.Integer, "forecasts.id"),
        field("lower", sa.Float),
        field("upper", sa.Float),
    )
    table("alert_rules", tenant(), field("sector"), field("threshold", sa.Float))
    table("alerts", *payload(), field("read", sa.Boolean))
    table("budget_simulations", *payload())
    table(
        "watchlists",
        tenant(),
        field("sector"),
        sa.UniqueConstraint("organization_id", "sector"),
    )
    table("training_jobs", *payload(), field("status"))
    table("model_deployment_history", *payload())
    table("monitoring_reports", field("payload", sa.JSON))
    table("audit_logs", *payload())


def downgrade():
    for name in (
        "audit_logs",
        "monitoring_reports",
        "model_deployment_history",
        "training_jobs",
        "watchlists",
        "budget_simulations",
        "alerts",
        "alert_rules",
        "forecast_intervals",
        "forecasts",
        "economic_indices",
        "sectors",
        "dataset_versions",
        "datasets",
        "users",
        "roles",
        "organizations",
    ):
        op.drop_table(name)
