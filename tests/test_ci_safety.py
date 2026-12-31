"""Exercise CI teardown guards without touching the local Docker daemon."""

import os
import subprocess

import pytest


@pytest.mark.parametrize("project,owner,key,exists,expected", [
    ("development", "development", "postgres_data", True, "refuse"),
    ("dashboard-ci-12-3", "development", "postgres_data", True, "refuse"),
    ("dashboard-ci-12-3", "dashboard-ci-12-3", "other", True, "refuse"),
    ("dashboard-ci-12-3", "dashboard-ci-12-3", "postgres_data", False, "absent"),
    ("dashboard-ci-12-3", "dashboard-ci-12-3", "postgres_data", True, "remove"),
])
def test_cleanup(tmp_path, project, owner, key, exists, expected):
    docker = tmp_path / "docker"
    docker.write_text("""#!/bin/bash
echo "$*" >> "$TRACE"
case "$1 $2" in
  "compose down") ;;
  "volume ls") echo development_postgres_data; echo "$VOLUME" ;;
  "volume inspect")
    if [[ $4 == *compose.project* ]]; then echo "$OWNER"; else echo "$KEY"; fi ;;
  "volume rm") ;;
  *) exit 1 ;;
esac
""")
    docker.chmod(0o700)
    trace = tmp_path / "trace"
    volume = "dashboard-ci-12-3_postgres_data"
    env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}", TRACE=str(trace),
               COMPOSE_PROJECT_NAME=project, GITHUB_RUN_ID="12", GITHUB_RUN_ATTEMPT="3",
               OWNER=owner, KEY=key, VOLUME=volume if exists else "")
    result = subprocess.run(["bash", ".github/scripts/cleanup-compose.sh"], env=env)
    assert (result.returncode != 0) == (expected == "refuse")
    calls = trace.read_text().splitlines() if trace.exists() else []
    if project == "development":
        assert not calls
    assert all("--volumes" not in call for call in calls)
    removals = [call for call in calls if call.startswith("volume rm")]
    assert removals == ([f"volume rm {volume}"] if expected == "remove" else [])


def test_log_summary_never_echoes_input():
    result = subprocess.run(["awk", "-f", "tests/sanitize_logs.awk"], check=True,
                            input="FATAL synthetic-marker\nPANIC example\nWARNING sample\n",
                            capture_output=True, text=True)
    assert result.stdout == ("Recent lines=3 startup=0 shutdown=0 "
                             "error markers=2 warning markers=1\n")
