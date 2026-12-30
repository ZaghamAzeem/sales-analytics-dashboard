"""HTTP contract for the stateless revenue target backend."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from api.main import app
from dashboard.processing.sales import analyze_revenue_target

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


@pytest.mark.parametrize("actual,target", [
    (0, 3), ("0.01", "0.03"), ("20", 20), (125, "100.00"),
    ("999999999999999999.99", "0.01"),
])
def test_matches_shared_calculation(actual, target):
    response = client.post("/revenue-target", json={"actual": actual, "target": target})
    assert response.status_code == 200
    expected = analyze_revenue_target(Decimal(actual), Decimal(target))
    assert response.json() == {
        "achievement_percent": str(expected.achievement_percent),
        "remaining": str(expected.remaining),
        "exceeded_by": str(expected.exceeded_by),
        "status": expected.status,
    }


def test_json_numbers_keep_cents_beyond_float_precision():
    response = client.post("/revenue-target", headers={"Content-Type": "application/json"},
                           content='{"actual":9007199254740992.01,"target":9007199254740992.02}')
    assert response.json()["remaining"] == "0.01"


@pytest.mark.parametrize("payload", [
    {}, [], {"actual": 1}, {"actual": 1, "target": 2, "extra": 3},
    *({"actual": value, "target": 2} for value in
      [-1, True, None, {}, [], "NaN", "Infinity", "1e999999", "0.001", "9" * 19]),
    *({"actual": 1, "target": value} for value in [0, "-1", False, "invalid", "9" * 500]),
])
def test_invalid_input(payload):
    response = client.post("/revenue-target", json=payload)
    assert response.status_code == 422
    assert response.json()["detail"]


@pytest.mark.parametrize("body", [
    b'{"actual":1,"target":', b'\xff', b'[' * 1200,
    b'{"actual":1e999999,"target":2}', b'{"actual":NaN,"target":2}',
    b'{"actual":1,"actual":2,"target":3}',
])
def test_bad_json(body):
    response = client.post("/revenue-target", content=body,
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert response.json()["detail"]


def test_oversized_stream():
    response = client.post("/revenue-target", content=iter([b" " * 4096, b"x"]),
                           headers={"Content-Type": "application/json"})
    assert response.status_code == 413
    assert response.json()["detail"]
