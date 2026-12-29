"""Offline layer tests. No registry, Docker daemon or real credentials required."""
import hashlib
import importlib.util
import io
from pathlib import Path
import tarfile

import pytest

module = Path(__file__).resolve().parents[1] / ".github/scripts/audit_release.py"
spec = importlib.util.spec_from_file_location("audit_release", module)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def scan(name, data):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as layer:
        info = tarfile.TarInfo(name)
        info.size = len(data)
        layer.addfile(info, io.BytesIO(data))
    buffer.seek(0)
    seen = set()
    with tarfile.open(fileobj=buffer) as layer:
        audit.audit_layer(layer, {"app/app.py": hashlib.sha256(b"sample").digest()}, seen)
    return seen


def test_expected_file():
    assert scan("./app/app.py", b"sample") == {"app/app.py"}


@pytest.mark.parametrize("name,data", [
    ("app/app.py", b"changed"),
    ("app/private.csv", b"sample"),
    ("root/.docker/config.json", b"{}"),
    ("tmp/.env.local", b"example"),
    (audit.FIXTURE, b"replacement"),
    ("tmp/data", b" " * (1024 * 1024 - 8) + b"-----BEGIN " + b"PRIVATE KEY-----"),
])
def test_unsafe_entry(name, data):
    with pytest.raises(audit.Finding):
        scan(name, data)
