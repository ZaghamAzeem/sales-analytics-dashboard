"""Check the Git index and all application build allowlists without logging file data."""
from pathlib import Path
import re
import subprocess


def check():
    tracked = set(subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")[:-1])
    material = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY|CERTIFICATE(?: REQUEST)?)-----"
                          rb"|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{70,}")
    for name in tracked:
        path = Path(name)
        if (path.suffix.lower() in {".pem", ".key", ".csr", ".crt", ".cer", ".der", ".pfx",
                                    ".p12", ".jks", ".srl", ".dump"}
                or "secrets" in path.parts or path.name in {".env", "secrets.toml", "id_rsa"}
                or path.is_symlink() or material.search(path.read_bytes())):
            raise SystemExit(f"Unexpected sensitive material or symbolic link in {name}")

    for ignore in (".dockerignore", "Dockerfile.api.dockerignore", "Dockerfile.maintenance.dockerignore"):
        rules = [line.strip() for line in Path(ignore).read_text().splitlines()
                 if line.strip() and not line.startswith("#")]
        if rules[0] != "**":
            raise SystemExit(f"Expected deny-by-default context in {ignore}")
        for rule in rules[1:]:
            if rule == "secrets/":
                continue
            if not rule.startswith("!") or rule[1:] not in tracked or not Path(rule[1:]).is_file():
                raise SystemExit(f"Only literal tracked files may be included by {ignore}")
    print(f"Checked {len(tracked)} tracked files and three Docker build allowlists")


if __name__ == "__main__":
    check()
