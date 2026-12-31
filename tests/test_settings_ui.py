import json
from unittest.mock import MagicMock

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def ui(monkeypatch):
    monkeypatch.setenv("SALES_API_URL", "http://api:8000")
    http = MagicMock()
    monkeypatch.setattr("http.client.HTTPConnection", http)
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert not http.called
    return app, http.return_value


def reply(client, status, **fields):
    response = client.getresponse.return_value
    response.status = status
    response.getheader.return_value = "application/json"
    response.read.return_value = json.dumps(fields).encode()


def test_create_update_and_load(ui):
    app, client = ui
    app.text_input(key="company").set_value("Training Shop")
    app.selectbox(key="currency").select("USD")
    app.text_input(key="target_input").set_value("123,456.78").run()
    assert not client.request.called
    values = dict(company_name="Training Shop", currency="USD", revenue_target="123456.78")
    stamp = "2026-01-01T12:00:00Z"
    reply(client, 200, **values, updated_at=stamp)
    app.button(key="save_settings").click().run()
    assert app.success and not app.exception
    args, kwargs = client.request.call_args
    assert args == ("PUT", "/settings") and json.loads(kwargs["body"]) == values
    assert kwargs["headers"]["If-None-Match"] == "*"
    reply(client, 412)
    app.text_input(key="company").set_value("Updated").run()
    app.button(key="save_settings").click().run()
    assert app.warning and not app.success
    values["company_name"] = "Updated"
    reply(client, 200, **values, updated_at=stamp)
    app.button(key="save_settings").click().run()
    assert app.success and "If-None-Match" not in client.request.call_args.kwargs["headers"]
    app.text_input(key="company").set_value("Draft").run()
    app.button(key="load_settings").click().run()
    assert app.warning and app.text_input(key="company").value == "Draft"
    app.button(key="load_settings").click().run()
    assert app.success and app.subheader[0].value == "Updated"
    assert app.text_input(key="target_input").value == "123456.78"
    assert app.selectbox(key="currency").value == "USD"


def test_failures_and_validation(ui):
    app, client = ui
    for bad in ("0", "bad", "1.234", "1" * 19):
        app.text_input(key="target_input").set_value(bad)
        app.button(key="save_settings").click().run()
        assert app.error and not client.request.called
    app.text_input(key="target_input").set_value("")
    app.text_input(key="company").set_value("  ")
    app.button(key="save_settings").click().run()
    assert app.error and not client.request.called
    app.text_input(key="company").set_value("Draft")
    for status in (503, 200, 404):
        reply(client, status)
        for action in ("save_settings", "load_settings"):
            app.button(key=action).click().run()
            assert not app.success and not app.exception and (app.error or app.info)
            assert app.text_input(key="company").value == "Draft"
    client.request.side_effect = TimeoutError
    app.button(key="save_settings").click().run()
    assert app.error and not app.success


def test_session_only(monkeypatch):
    monkeypatch.delenv("SALES_API_URL", raising=False)
    app = AppTest.from_file("app.py", default_timeout=30).run()
    assert app.button(key="save_settings").disabled
    assert app.button(key="load_settings").disabled
