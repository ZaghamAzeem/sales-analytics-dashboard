import json
from decimal import Decimal
from unittest.mock import MagicMock

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import target_client
from dashboard.processing import sales


@pytest.fixture
def connection(monkeypatch):
    monkeypatch.setenv("SALES_API_URL", "http://api:8000/")
    factory = MagicMock()
    monkeypatch.setattr(target_client, "HTTPConnection", factory)
    response = factory.return_value.getresponse.return_value
    response.status = 200
    response.getheader.return_value = "application/json"
    return factory


def test_standalone(connection, monkeypatch):
    monkeypatch.delenv("SALES_API_URL")
    assert target_client.analyze(1, 2) == (sales.analyze_revenue_target(1, 2), False)
    connection.assert_not_called()


def test_remote_only_sends_amounts(connection, monkeypatch):
    connection.return_value.getresponse.return_value.read.return_value = json.dumps({
        "achievement_percent": "50", "remaining": "0.01",
        "exceeded_by": "0", "status": "below_target",
    }).encode()
    expected = sales.analyze_revenue_target(Decimal("0.01"), Decimal("0.02"))
    monkeypatch.setattr(sales, "analyze_revenue_target", lambda *_: pytest.fail("local call"))
    assert target_client.analyze(Decimal("0.01"), Decimal("0.02")) == (expected, False)
    connection.assert_called_once_with("api", 8000, timeout=3)
    request = connection.return_value.request.call_args
    assert request.args == ("POST", "/revenue-target")
    assert json.loads(request.kwargs["body"]) == {"actual": "0.01", "target": "0.02"}


@pytest.mark.parametrize("status,body", [
    (503, b""), (200, b"invalid"), (200, b"{}"), (200, b"[]"),
    (200, b" " * 4097),
    *((200, json.dumps(dict({"achievement_percent": "50", "remaining": "1",
                             "exceeded_by": "0", "status": "below_target"}, **change)).encode())
      for change in [{"status": "unknown"}, {"remaining": "NaN"}, {"remaining": -1},
                     {"achievement_percent": "1e999999"}, {"exceeded_by": "1"}]),
])
def test_bad_response_falls_back(connection, status, body):
    response = connection.return_value.getresponse.return_value
    response.status = status
    response.read.return_value = body
    assert target_client.analyze(1, 2) == (sales.analyze_revenue_target(1, 2), True)


@pytest.mark.parametrize("failure", [TimeoutError, ConnectionRefusedError])
def test_visible_fallback_keeps_report(connection, failure):
    connection.return_value.request.side_effect = failure
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.text_input(key="target_input").set_value("100000")
    app.button[0].click().run()
    assert not app.exception and "locally" in app.warning[0].value
    assert "119.60%" in app.get("progress")[0].proto.text
    assert app.metric[0].value == "PKR 119,600.00"
