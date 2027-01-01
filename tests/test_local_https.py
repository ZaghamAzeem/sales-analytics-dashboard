"""Exercise real OpenSSL issuance and failure recovery without a Docker daemon."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import pytest

from scripts import local_https as tls


@pytest.fixture
def private_workspace():
    with TemporaryDirectory() as directory:
        yield Path(directory)


def test_local_lifecycle(private_workspace, monkeypatch):
    root = private_workspace / "local"
    env = dict(os.environ, LOCAL_PKI=str(root))
    command = [sys.executable, "scripts/local_https.py"]
    subprocess.run([*command, "init", "--disposable"], env=env, check=True)
    subprocess.run([*command, "inspect"], env=env, check=True)
    assert subprocess.run([*command, "init"], env=env).returncode
    current = root / "nginx/current"
    original = current.resolve()
    assert not list((root / "nginx").rglob("ca.key"))
    assert (root / "ca/ca.key").stat().st_mode & 0o777 == 0o600
    cert = current / "server.crt"
    future = int(cert.stat().st_mtime) + 95 * 86400
    expired = subprocess.run(["openssl", "verify", "-attime", str(future), "-CAfile",
                              root / "ca/ca.crt", cert], capture_output=True, text=True)
    assert expired.returncode and "certificate has expired" in expired.stderr
    replacement = tls.issue(root)
    attempted = []

    def fail_once(directory, version):
        assert current.resolve() == version
        attempted.append(version)
        if version == replacement:
            raise RuntimeError("reload failed")

    monkeypatch.setattr(tls, "reload_and_check", fail_once)
    with pytest.raises(RuntimeError, match="reload failed"):
        tls.activate(root, replacement)
    assert attempted == [replacement, original]
    assert current.resolve() == original
    (replacement / "server.key").write_bytes((original / "server.key").read_bytes())
    with pytest.raises(ValueError, match="Mismatched"):
        tls.activate(root, replacement)
    assert current.resolve() == original
    assert subprocess.run([*command, "init"], env=dict(env, LOCAL_PKI=str(Path.cwd()))).returncode
