"""Create local Compose secrets without replacing existing credentials."""

import os
from pathlib import Path
import re
import secrets
import stat


def setup(directory: Path) -> None:
    directory.mkdir(mode=0o700, exist_ok=True)
    if not stat.S_ISDIR(directory.lstat().st_mode):
        raise SystemExit("Expected a private secrets directory")
    directory.chmod(0o700)
    values = set()
    for role in ("admin", "app"):
        path = directory / f"db_{role}_password"
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise SystemExit(f"Unsafe secret file: {path.name}")
        else:
            with os.fdopen(fd, "w") as stream:
                stream.write(secrets.token_hex(32) + "\n")
        value = path.read_bytes()
        if not re.fullmatch(rb"[0-9a-f]{64}\n", value) or value in values:
            raise SystemExit(f"Invalid or duplicate secret: {path.name}")
        values.add(value)
        # Compose bind-mounts individual files with their host permissions.
        # Only the owner can traverse the parent directory on the host.
        path.chmod(0o444)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    setup(root / "secrets")
    # PostgreSQL reads these public bootstrap files as its own UID.
    init = root / "database" / "init"
    init.chmod(0o755)
    (init / "01-settings.sql").chmod(0o644)
    (init / "02-password.sh").chmod(0o755)
