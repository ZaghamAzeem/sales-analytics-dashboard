import unittest

from streamlit.testing.v1 import AppTest


class UploadScreenTest(unittest.TestCase):
    def test_initial_screen(self):
        app = AppTest.from_file("app.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "Sales Analytics Dashboard")
        headers = [example.value for example in app.code]
        self.assertIn("transaction_id,date,product,quantity,unit_price", headers)
        self.assertIn("Date,Product,Quantity,Unit Price", headers)
        self.assertEqual(len(app.get("file_uploader")), 1)
        self.assertFalse(app.metric)

    def test_sample_filters_settings_and_reset(self):
        from datetime import date

        app = AppTest.from_file("app.py", default_timeout=15).run()
        app.button[0].click().run()
        self.assertEqual([m.value for m in app.metric], ["PKR 119,600.00", "18", "4", "Monitor"])
        self.assertEqual(len(app.get("imgs")), 2)
        app.multiselect[0].select("Keyboard")
        day = date(2026, 12, 2)
        app.date_input[0].set_value((day, day))
        app.text_input[0].set_value("Store A")
        app.selectbox[0].select("USD").run()
        self.assertEqual([m.value for m in app.metric], ["USD 7,500.00", "3", "1", "Keyboard"])
        self.assertEqual(app.subheader[0].value, "Store A")
        self.assertEqual(len(app.dataframe[0].value), 1)
        app.multiselect[0].set_value(["Mouse"]).run()
        self.assertEqual(app.metric[3].value, "—")
        self.assertTrue(app.get("download_button")[0].proto.disabled)
        self.assertFalse(app.get("imgs"))
        app.button[1].click().run()
        self.assertEqual(app.metric[1].value, "18")
        app.button[0].click().run()
        self.assertFalse(app.metric)
        self.assertFalse(app.exception)

    def test_upload_replacement(self):
        from io import BytesIO
        from pathlib import Path
        from unittest.mock import patch

        from dashboard.ui.upload import clear_data

        content = Path("data/sales.csv").read_bytes()
        with patch("streamlit.file_uploader", return_value=BytesIO(content)) as uploader:
            app = AppTest.from_file("app.py", default_timeout=15).run()
            self.assertEqual(app.metric[0].value, "PKR 119,600.00")
            self.assertIs(uploader.call_args.kwargs["on_change"], clear_data)

            def replace_file(*args, **kwargs):
                kwargs["on_change"]()
                return BytesIO(Path("tests/fixtures/negative_quantities.csv").read_bytes())

            uploader.side_effect = replace_file
            app.run()
            self.assertTrue(app.error)
            self.assertIn("Quantity", app.text[0].value)
            self.assertFalse(app.metric)
            self.assertFalse(app.get("download_button"))
            self.assertFalse(app.exception)
