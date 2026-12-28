from datetime import date

from streamlit.testing.v1 import AppTest


def test_target_tracks_filters_and_keeps_session_settings():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.text_input(key="company").set_value("Store A")
    app.selectbox(key="currency").select("USD")
    app.text_input(key="target_input").set_value("100,000")
    app.button[0].click().run()
    assert not app.exception
    bar = app.get("progress")[0]
    assert "119.60%" in bar.proto.text and bar.proto.value == 100
    assert "**USD 19,600.00**" in [item.value for item in app.markdown]

    app.multiselect[0].select("Keyboard")
    day = date(2026, 12, 2)
    app.date_input[0].set_value((day, day)).run()
    assert "7.50%" in app.get("progress")[0].proto.text
    assert "**USD 92,500.00**" in [item.value for item in app.markdown]
    app.multiselect[0].set_value(["Mouse"]).run()
    assert app.get("progress")[0].proto.value == 0
    app.button[1].click().run()
    assert app.text_input(key="target_input").value == "100,000"
    assert app.subheader[0].value == "Store A"
    assert app.metric[0].value == "USD 119,600.00"
    assert "119.60%" in app.get("progress")[0].proto.text


def test_invalid_target_preserves_report_and_can_be_corrected():
    app = AppTest.from_file("app.py", default_timeout=30).run()
    app.button[0].click().run()
    for value in ("0", "-1", "bad", "1,00"):
        app.text_input(key="target_input").set_value(value).run()
        assert app.warning and not app.get("progress")
        assert app.metric[0].value == "PKR 119,600.00"
        assert not app.exception
    app.text_input(key="target_input").set_value("119600.00").run()
    assert not app.warning
    assert "100.00%" in app.get("progress")[0].proto.text
