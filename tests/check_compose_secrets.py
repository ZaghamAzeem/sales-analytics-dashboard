"""Check generated credential bytes without printing them or saving image archives."""
import gzip
import os
from pathlib import Path
import subprocess
import tarfile


def scan(stream):
    tail = b""
    while chunk := stream.read(1024 * 1024):
        block = tail + chunk
        if any(password in block for password in passwords):
            raise SystemExit("Generated credential found in project or image")
        tail = block[-64:]


def output(*args):
    return subprocess.check_output(args)


directory = Path(os.environ.get("QA_SECRET_DIR", "secrets"))
passwords = { (root / name).read_bytes().strip()
              for root in {Path("secrets"), directory}
              for name in ("db_admin_password", "db_app_password") }
assert all(len(value) == 64 for value in passwords)
assert not output("git", "ls-files", "--", "secrets/")
for path in output("git", "ls-files", "-co", "--exclude-standard", "-z").split(b"\0"):
    if path and Path(os.fsdecode(path)).is_file():
        with open(path, "rb") as source:
            scan(source)
print("Git and working files passed")

for service in ("api", "dashboard", "db"):
    image = output("docker", "compose", "images", "-q", service).decode().strip()
    assert image
    with subprocess.Popen(["docker", "image", "save", image], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            for entry in archive:
                if not entry.isfile():
                    continue
                with archive.extractfile(entry) as data:
                    prefix = data.peek(4)[:4]
                    if prefix.startswith(b"\x1f\x8b"):
                        scan(gzip.GzipFile(fileobj=data))
                    elif prefix == b"\x28\xb5\x2f\xfd":
                        raise SystemExit("Unsupported zstd layer")
                    else:
                        scan(data)
        proc.stdout.read()
        assert proc.wait() == 0
    print(service, "image passed")
