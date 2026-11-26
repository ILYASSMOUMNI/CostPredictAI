"""DEMO isolated business identities; official data bootstrapped in the integration check."""

import secrets
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.main import app
from backend.app.models.database import Base, Role, session
from backend.app.services.business import simulate
from backend.app.schemas.forms import Budget


@pytest.fixture
def clients(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", secrets.token_hex(32))
    db_engine = create_engine("sqlite:///" + str(tmp_path / "test.db"))
    Base.metadata.create_all(db_engine)
    sessions = sessionmaker(db_engine, expire_on_commit=False)
    with sessions() as s:
        s.add_all([Role(name="member"), Role(name="owner")])
        s.commit()

    def dep():
        with sessions() as s:
            yield s

    app.dependency_overrides[session] = dep
    client = TestClient(app)

    def signup(email):
        form = dict(email=email, password="DEMO-password-only", organization="DEMO")
        r = client.post("/api/v1/auth/register", json=form)
        assert r.status_code == 201, r.text
        return {"Authorization": "Bearer " + r.json()["access_token"]}, form, r.json()

    try:
        yield client, signup
    finally:
        app.dependency_overrides.clear()
        db_engine.dispose()


def test_auth_and_isolation(clients):
    c, signup = clients
    a, form, pair = signup("one@example.test")
    b, _, _ = signup("two@example.test")
    assert c.get("/api/v1/auth/me", headers=a).json()["email"] == form["email"]
    assert len(c.get("/api/v1/users", headers=b).json()) == 1
    assert c.post(
        "/api/v1/auth/login",
        json={"email": form["email"], "password": form["password"]},
    ).is_success
    assert c.post(
        "/api/v1/auth/refresh", json={"refresh_token": pair["refresh_token"]}
    ).is_success
    assert (
        c.post(
            "/api/v1/auth/refresh", json={"refresh_token": pair["access_token"]}
        ).status_code
        == 401
    )
    assert c.post("/api/v1/mlops/retrain", headers=a).status_code == 403
    assert c.get("/api/v1/auth/me").status_code == 401
    r = c.post(
        "/api/v1/budget/simulate",
        headers=a,
        json=dict(
            budget=1000, exposure=50, price_change=10, quantity_change=0, horizon=3
        ),
    )
    assert r.json()["total"] == 3150
    assert c.get("/api/v1/budget/history", headers=b).json() == []
    assert len(c.get("/api/v1/budget/history", headers=a).json()) == 1


def test_budget_zero_exposure():
    assert (
        simulate(Budget(budget=100, exposure=0, price_change=-100, horizon=6))["delta"]
        == 0
    )


def test_stress_test_uses_forecast_bounds(clients, monkeypatch):
    from backend.app.api import routes

    client, signup = clients
    headers, _, _ = signup("stress@example.test")
    forecast = dict(origin_value=100.0, lower=95.0, prediction=110.0, upper=120.0)
    monkeypatch.setattr(routes, "calculate_forecast", lambda db, sector, horizon: forecast)
    payload = dict(sector="DEMO", horizon=3, budget=1000, exposure=50, quantity_change=10)
    url = "/api/v1/budget/stress-test"
    assert client.post(url, json=payload).status_code == 401
    response = client.post(url, headers=headers, json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["forecast"] == forecast
    assert [s["total"] for s in result["scenarios"]] == [3067.5, 3315.0, 3480.0]
    assert result["reserve"] == 165.0
    assert client.get("/api/v1/budget/history", headers=headers).json() == []

    forecast["origin_value"] = 0
    assert client.post(url, headers=headers, json=payload).status_code == 422


@pytest.mark.parametrize("second_month", [2, 3])
def test_private_alerts_and_watchlists(clients, second_month):
    from backend.app.models.database import (
        Dataset,
        DatasetVersion,
        EconomicIndex,
        Sector,
    )
    from datetime import date

    c, signup = clients
    a, _, _ = signup("buyer-a@example.test")
    b, _, _ = signup("buyer-b@example.test")
    with next(app.dependency_overrides[session]()) as db:
        db.add(Dataset(code="4167", active="demo"))
        db.add(DatasetVersion(code="4167", digest="demo", profile={}))
        db.add(Sector(name="DEMO"))
        db.flush()
        for month, value in [(1, 100), (second_month, 105)]:
            db.add(
                EconomicIndex(
                    version="demo",
                    sector="DEMO",
                    month=date(2024, month, 1),
                    value=value,
                )
            )
        db.commit()
    assert c.post(
        "/api/v1/alerts/rules", headers=a, json={"sector": "DEMO", "threshold": 1}
    ).is_success
    alerts = c.get("/api/v1/alerts", headers=a).json()
    if second_month == 2:
        alert = alerts[0]
        assert c.patch(f"/api/v1/alerts/{alert['id']}/read", headers=b).status_code == 404
        assert c.patch(f"/api/v1/alerts/{alert['id']}/read", headers=a).is_success
    else:
        assert alerts == []
    c.post("/api/v1/watchlist", headers=a, json={"sector": "DEMO"})
    assert c.get("/api/v1/watchlist", headers=b).json() == []
    assert c.get("/api/v1/alerts", headers=b).json() == []
    assert c.get("/api/v1/watchlist", headers=a).json()[0]["sector"] == "DEMO"


def test_scoped_team_management(clients):
    c, signup = clients
    owner, _, _ = signup("owner@example.test")
    other, _, _ = signup("other@example.test")
    member = {"email": "member@example.test", "password": "demo-Team-test"}
    assert c.post("/api/v1/users", json=member, headers=owner).status_code == 201
    member_token = c.post("/api/v1/auth/login", json=member).json()["access_token"]
    assert (
        c.patch(
            "/api/v1/organization",
            json={"name": "DEMO two"},
            headers={"Authorization": "Bearer " + member_token},
        ).status_code
        == 403
    )
    assert len(c.get("/api/v1/users", headers=other).json()) == 1
