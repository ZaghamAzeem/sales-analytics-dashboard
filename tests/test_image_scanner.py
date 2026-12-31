"""Exercise the scanner with a real subprocess and synthetic Docker output."""
import gzip
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile

import pytest

SCRIPT = Path(__file__).with_name("check_compose_secrets.py")
DIGEST = "a" * 64
MARKER = b"b" * 64


@pytest.fixture
def run_scan(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / ".gitignore").write_text("/secrets/\n")
    secrets = tmp_path / "secrets"
    secrets.mkdir()
    (secrets / "db_admin_password").write_bytes(MARKER)
    (secrets / "db_app_password").write_bytes(b"c" * 64)
    docker = tmp_path / "docker"
    docker.write_text("""#!/bin/sh
case "$1 $2" in
  "compose ps") echo container-id ;;
  "compose images") echo "$BARE" ;;
  "container inspect")
    test "$5" = container-id && test "$4" = '{{.Image}}' || exit 8
    echo "$INSPECT" ;;
  "image save")
    test "$3" = "sha256:$BARE" || exit 9
    cat secrets/archive
    cat secrets/db_admin_password >&2
    exit "$STATUS" ;;
  *) exit 10 ;;
esac
""")
    docker.chmod(0o700)

    def run(*, identifier="sha256:" + DIGEST, status=0, raw=None, payload=b"clean"):
        if raw is None:
            buffer = io.BytesIO()
            with tarfile.open(fileobj=buffer, mode="w") as archive:
                member = tarfile.TarInfo("layer.tar")
                member.size = len(payload)
                archive.addfile(member, io.BytesIO(payload))
            raw = buffer.getvalue()
        (secrets / "archive").write_bytes(raw)
        env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}", BARE=DIGEST,
                   INSPECT=identifier, QA_STANDALONE_IMAGE="sha256:" + DIGEST,
                   STATUS=str(status), QA_SECRET_DIR="secrets", QA_MIGRATION_CONTAINER="container-id")
        result = subprocess.run([sys.executable, SCRIPT], cwd=tmp_path, env=env,
                                capture_output=True, timeout=15)
        assert MARKER not in result.stdout + result.stderr
        return result

    return run


@pytest.mark.parametrize("identifier", [DIGEST, "sha256:" + DIGEST])
def test_export_uses_full_inspected_id(run_scan, identifier):
    result = run_scan(identifier=identifier)
    assert result.returncode == 0 and result.stdout.count(b"image passed") == 6


@pytest.mark.parametrize("identifier", ["", "abc123", "sha256:" + "x"*64, DIGEST+"\n"+DIGEST])
def test_invalid_inspection_fails_closed(run_scan, identifier):
    result = run_scan(identifier=identifier)
    assert result.returncode and b"invalid image ID" in result.stderr


@pytest.mark.parametrize("raw", [b"", b"truncated", None])
def test_docker_failure_takes_precedence_over_archive_errors(run_scan, raw):
    result = run_scan(status=23, raw=raw)
    assert result.returncode and b"docker image save failed (exit 23)" in result.stderr
    assert b"ReadError" not in result.stderr


@pytest.mark.parametrize("raw", [b"", b"invalid", bytes(10240)])
def test_invalid_archive_after_success(run_scan, raw):
    result = run_scan(raw=raw)
    assert result.returncode and b"invalid image archive" in result.stderr


@pytest.mark.parametrize("compressed", [False, True])
def test_secret_spanning_chunks_is_detected(run_scan, compressed):
    data = b"." * (1024 * 1024 - 10) + MARKER
    result = run_scan(payload=gzip.compress(data) if compressed else data)
    assert result.returncode and b"Generated credential found" in result.stderr
