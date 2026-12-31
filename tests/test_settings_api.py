from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import psycopg
import pytest
from fastapi.testclient import TestClient

from api.main import app
from api import database

client = TestClient(app)
profile = {"company_name": "Training Shop", "currency": "EUR", "revenue_target": "10.01"}


@pytest.fixture
def connection(monkeypatch):
    factory = MagicMock()
    monkeypatch.setattr(database, "Session", factory)
    return factory


@pytest.mark.parametrize("fields", [
    {"company_name": "  "}, {"company_name": "x" * 61}, {"company_name": "a\x00b"},
    {"company_name": 3}, {"currency": "JPY"}, {"currency": None}, {"actual": "12"},
    {"id": 1}, {"updated_at": "today"}, {"revenue_target": True},
    *[{"revenue_target": amount} for amount in
      ("", "-1", "0", "1.001", "NaN", "1e2", "1000000000000000000")],
])
def test_invalid_settings(connection, fields):
    assert client.put("/settings", json=profile | fields).status_code == 422
    connection.assert_not_called()


def test_body_rules():
    headers = {"content-type": "application/json"}
    for body, status in [('{"currency":"USD","currency":"GBP"}', 422),
                         ("{}", 422), ("x" * 4097, 413), ("{", 422)]:
        assert client.put("/settings", content=body, headers=headers).status_code == status
    assert client.put("/settings", content="{}").status_code == 415


def test_empty_profile_and_readiness(connection):
    db = connection.return_value.__enter__.return_value
    db.scalar.return_value = db.get.return_value = None
    assert client.get("/settings").json() == {"detail": "No settings saved"}
    assert client.get("/settings").status_code == 404
    assert client.get("/ready/db").status_code == 200


def test_exact_upsert(connection):
    db = connection.return_value.__enter__.return_value
    name = "O'Brien; SELECT 1"
    amount = "999999999999999999.99"
    row = dict(company_name=name, currency="USD", revenue_target=Decimal(amount),
               updated_at=datetime.now(timezone.utc))
    db.scalar.return_value = db.get.return_value = SimpleNamespace(**row, id=1)
    body = '{"company_name":"  %s ","currency":"USD","revenue_target":%s}' % (name, amount)
    response = client.put("/settings", content=body, headers={"content-type": "application/json"})
    assert response.status_code == 200
    assert response.json()["revenue_target"] == amount
    compiled = db.scalar.call_args.args[0].compile()
    assert name not in str(compiled)
    assert compiled.params == dict(company_name=name, currency="USD", revenue_target=Decimal(amount))
    snapshot = db.add.call_args.args[0]
    assert snapshot.revenue_target == Decimal(amount) and snapshot.saved_at == row["updated_at"]
    assert client.get("/settings").json() == response.json()


def test_driver(tmp_path, monkeypatch):
    secret = tmp_path / "password"
    secret.write_text("test-only\n")
    monkeypatch.setenv("DB_PASSWORD_FILE", str(secret))
    connection = MagicMock()
    monkeypatch.setattr(psycopg, "connect", connection)
    database.connect()
    options = connection.call_args.kwargs
    assert (options["host"], options["port"], options["user"]) == ("db", 5432, "dashboard_app")
    assert options["password"] == "test-only" and 0 < options["connect_timeout"] <= 5
    assert "statement_timeout=3000" in options["options"]


def test_outage(connection):
    connection.side_effect = psycopg.OperationalError("confidential")
    for result in (client.get("/settings"), client.put("/settings", json=profile),
                   client.get("/ready/db")):
        assert result.status_code == 503 and "confidential" not in result.text
    assert client.get("/health").status_code == 200
    assert client.post("/revenue-target", json={"actual": 1, "target": 2}).status_code == 200


def test_query_timeout_rolls_back(connection):
    db = connection.return_value.__enter__.return_value
    db.scalar.side_effect = psycopg.errors.QueryCanceled("confidential")
    response = client.put("/settings", json=profile)
    assert response.status_code == 503 and "confidential" not in response.text
    assert db.begin.return_value.__exit__.call_args.args[0] is psycopg.errors.QueryCanceled


def test_missing_credentials(monkeypatch):
    connection = MagicMock()
    monkeypatch.setattr(psycopg, "connect", connection)
    monkeypatch.delenv("DB_PASSWORD_FILE", raising=False)
    assert client.get("/settings").status_code == 503
    connection.assert_not_called()


def test_conditional_create_protects_existing_profile(connection):
    db = connection.return_value.__enter__.return_value
    db.scalar.return_value = db.get.return_value = None
    result = client.put("/settings", json=profile, headers={"If-None-Match": "*"})
    assert result.status_code == 412
    assert "DO NOTHING" in str(db.scalar.call_args.args[0])
    db.add.assert_not_called()


def test_history_read_only(connection):
    session = connection.return_value.__enter__.return_value
    session.scalars.return_value = []
    assert client.get("/settings/history").json() == []
    session.add.assert_not_called()
    for limit in ("0", "-1", "51", "abc"):
        assert client.get("/settings/history?limit=" + limit).status_code == 422
    for method in ("put", "post", "delete", "patch"):
        assert client.request(method, "/settings/history").status_code == 405
    session.scalars.side_effect = psycopg.OperationalError("confidential")
    response = client.get("/settings/history")
    assert response.status_code == 503 and "confidential" not in response.text
