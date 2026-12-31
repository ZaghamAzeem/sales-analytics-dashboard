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
    assert not any(button.key == "refresh_history" for button in app.button)


def test_recent_history(ui):
    app, client = ui
    app.text_input(key="company").set_value("Unsaved")
    reply(client, 200)
    row = dict(history_id=1, company_name="Training", currency="USD",
               saved_at="2026-01-01T12:00:00Z", revenue_target="999999999999999999.99")
    response = client.getresponse.return_value
    response.read.return_value = json.dumps([row]).encode()
    app.button(key="refresh_history").click().run()
    assert not app.exception
    assert client.request.call_args.args == ("GET", "/settings/history?limit=10")
    assert app.table[0].value["Target"].iloc[0] == "999,999,999,999,999,999.99"
    response.read.return_value = b"[]"
    app.button(key="refresh_history").click().run()
    assert not app.table and any("No settings" in c.value for c in app.caption)
    for status in (200, 503):
        reply(client, status)
        app.button(key="refresh_history").click().run()
        assert app.warning and not app.exception
        assert app.text_input(key="company").value == "Unsaved"


def test_save_refreshes_open_history_without_losing_success(ui):
    app, client = ui
    reply(client, 200)
    response = client.getresponse.return_value
    response.read.return_value = b"[]"
    app.button(key="refresh_history").click().run()
    reply(client, 200, company_name="Retail Company", currency="PKR",
          revenue_target=None, updated_at="2026-01-01T12:00:00Z")
    # The second call gets an invalid history response after a valid save.
    app.button(key="save_settings").click().run()
    assert app.success and app.warning and not app.exception
    assert client.request.call_args.args == ("GET", "/settings/history?limit=10")
