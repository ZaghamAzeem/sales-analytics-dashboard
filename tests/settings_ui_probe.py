"""Run after settings_probe.py on an isolated training database only."""
import sys

from streamlit.testing.v1 import AppTest


def start():
    return AppTest.from_file("app.py", default_timeout=30).run()


app = start()
app.button[0].click().run()
app.text_input(key="company").set_value("Fictional Retail")
app.selectbox(key="currency").select("EUR")
app.text_input(key="target_input").set_value("150,000.75")
app.button(key="save_settings").click().run()
if sys.argv[1] == "offline":
    assert app.error and not app.success
    app.button(key="load_settings").click().run()
    assert app.error and not app.success
    assert app.text_input(key="company").value == "Fictional Retail"
    assert app.metric[0].value == "EUR 119,600.00"
else:
    assert app.warning and not app.success
    app.button(key="save_settings").click().run()
    assert app.success and not app.exception
    app = start()
    assert app.text_input(key="company").value == "Retail Company"
    app.button(key="load_settings").click().run()
    assert app.success and not app.exception
    assert app.text_input(key="company").value == "Fictional Retail"
    assert app.selectbox(key="currency").value == "EUR"
    assert app.text_input(key="target_input").value == "150000.75"
    assert not app.metric
print("Streamlit settings checks passed", sys.argv[1])
