"""Exercise the actual Streamlit client with fictional multipart uploads."""
import os
import re
import sys
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import Error, sync_playwright

LIMIT = 10_000_000  # Streamlit 1.50 in Linux Chromium uses decimal MB.


def fictional_csv(size):
    # Keep each ignored padding field below Python's CSV field size limit.
    header = b"Date,Product,Quantity,Unit Price,Extra\n"
    row = b"2026-01-01,ProxyCanary,2,3.00,"
    prefix = header + (row + b"x" * 95000 + b"\n") * 104 + row
    return prefix.ljust(size - 1, b"x") + b"\n"


def launch(playwright, home, ca=None):
    env = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / ".local/share"),
               XDG_CONFIG_HOME=str(home / ".config"), XDG_CACHE_HOME=str(home / ".cache"))
    if ca:
        # Chromium changed its Linux NSS default directory in version 146.
        for relative in (".pki/nssdb", ".local/share/pki/nssdb"):
            directory = home / relative
            directory.mkdir(parents=True)
            db = "sql:" + str(directory)
            subprocess.run(["certutil", "-N", "-d", db, "--empty-password"], check=True)
            subprocess.run(["certutil", "-A", "-d", db, "-t", "C,,", "-n", "Test CA",
                            "-i", ca], check=True)
    return playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"), env=env)


secure = len(sys.argv) == 3
origin = ("https://" if secure else "http://") + sys.argv[1]
with TemporaryDirectory() as temporary, sync_playwright() as playwright:
    home = Path(temporary)
    if secure:
        clean = home / "clean"
        clean.mkdir()
        untrusted = launch(playwright, clean)
        try:
            untrusted.new_page().goto(origin)
        except Error as error:
            assert "ERR_CERT_AUTHORITY_INVALID" in str(error), error
        else:
            raise AssertionError("Browser unexpectedly trusted the training CA")
        finally:
            untrusted.close()
    browser = launch(playwright, home, sys.argv[2] if secure else None)
    page = browser.new_page()
    handshakes = []
    session = page.context.new_cdp_session(page)
    session.on("Network.webSocketHandshakeResponseReceived",
               lambda event: handshakes.append(event["response"]["status"]))
    session.send("Network.enable")
    streams = []
    page.on("websocket", lambda ws: streams.append(ws) if "/_stcore/stream" in ws.url else None)
    page.goto(origin + "/?probe=ProxyCanary")
    page.get_by_text("Load sample data").click()
    page.get_by_text("Fictional sample", exact=False).first.wait_for()
    assert 101 in handshakes
    assert streams and not streams[-1].is_closed()
    if secure:
        assert page.evaluate("window.isSecureContext")
        assert streams[-1].url.startswith("wss://" + sys.argv[1] + "/_stcore/stream")
    page.get_by_text("Clear sample").click()
    page.get_by_text("Load sample data").wait_for()
    uploader = page.locator('input[type="file"]')
    for size in (LIMIT + 1, LIMIT):
        uploader.set_input_files({"name": "fiction.csv", "mimeType": "text/csv",
                                  "buffer": fictional_csv(size)})
        if size > LIMIT:
            page.get_by_text(re.compile(r"File must be 10.*or smaller", re.I)).first.wait_for()
    page.get_by_text(re.compile("Uploaded CSV.*105 of 105")).wait_for()
    with page.expect_download() as download:
        page.get_by_text("Download CSV").first.click()
    assert b"ProxyCanary" in download.value.path().read_bytes()
    if secure:
        assert download.value.url.startswith(origin + "/")
        assert not streams[-1].is_closed()
    browser.close()
