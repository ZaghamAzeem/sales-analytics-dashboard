"""Run via stdin inside the dashboard container, using only fictional amounts."""

import json
import os
import sys
from http.client import HTTPConnection
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from dashboard import target_client


def request(method, path, expected_status, payload=None):
    connection = HTTPConnection("api", 8000, timeout=5)
    try:
        body = None if payload is None else json.dumps(payload)
        connection.request(method, path, body, {"Content-Type": "application/json"})
        response = connection.getresponse()
        assert response.status == expected_status, (path, response.status)
        return json.load(response)
    finally:
        connection.close()


def check_api():
    assert request("GET", "/health", 200) == {"status": "healthy"}
    assert request("POST", "/revenue-target", 200, {"actual": "75", "target": "100"}) == {
        "achievement_percent": "75", "remaining": "25", "exceeded_by": "0",
        "status": "below_target",
    }
    for actual, target in [(-1, 100), (75, 0), ("invalid", 100)]:
        error = request("POST", "/revenue-target", 422, {"actual": actual, "target": target})
        assert error["detail"]


def check_dashboard(phase):
    target, expected = {
        "online": ("100000", "119.60%"),
        "offline": ("200000", "59.80%"),
        "recovered": ("119600", "100.00%"),
    }[phase]
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.button[0].click().run()
    # Observe the real client and calculation without replacing their results.
    with patch.object(target_client, "_remote", wraps=target_client._remote) as remote, \
         patch.object(target_client.sales, "analyze_revenue_target",
                      wraps=target_client.sales.analyze_revenue_target) as local:
        app.text_input(key="target_input").set_value(target).run()
        remote.assert_called_once()
        assert not app.exception and app.metric[0].value == "PKR 119,600.00"
        assert expected in app.get("progress")[0].proto.text
        if phase == "offline":
            local.assert_called_once()
            assert any("locally" in warning.value for warning in app.warning)
        else:
            local.assert_not_called()
            assert not app.warning


if __name__ == "__main__":
    assert os.environ["SALES_API_URL"] == "http://api:8000"
    phase = sys.argv[1]
    if phase != "offline":
        check_api()
    check_dashboard(phase)
    print(f"Compose checks passed ({phase})")
