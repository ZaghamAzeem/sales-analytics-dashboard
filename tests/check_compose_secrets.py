"""Check generated credential bytes without printing them or saving image archives."""
import gzip
import os
from pathlib import Path
import re
import subprocess
import tarfile
import zlib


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


def image_id(service):
    # Inspect the actual container, including the completed migration job.
    try:
        containers = ([os.environ["QA_MIGRATION_CONTAINER"]] if service == "migrate"
                      else subprocess.check_output(
            ["docker", "compose", "ps", "-q", service], stderr=subprocess.DEVNULL
        ).split())
        if len(containers) != 1:
            raise SystemExit(f"{service}: expected one running container")
        value = subprocess.check_output(
            ["docker", "container", "inspect", "--format", "{{.Image}}", containers[0]],
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit(f"{service}: Docker container inspection failed") from None
    match = re.fullmatch(rb"(?:sha256:)?([0-9a-f]{64})", value)
    if not match:
        raise SystemExit(f"{service}: invalid image ID from Docker inspection")
    return "sha256:" + match[1].decode("ascii")


def scan_archive(stream):
    found_file = False
    with tarfile.open(fileobj=stream, mode="r|") as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            found_file = True
            with archive.extractfile(entry) as data:
                prefix = data.peek(4)[:4]
                if prefix.startswith(b"\x1f\x8b"):
                    with gzip.GzipFile(fileobj=data) as layer:
                        scan(layer)
                elif prefix == b"\x28\xb5\x2f\xfd":
                    raise SystemExit("Unsupported zstd layer")
                else:
                    scan(data)
    if not found_file:
        raise tarfile.ReadError("No files in image archive")


def scan_image(service):
    if service == "standalone":
        image = os.environ["QA_STANDALONE_IMAGE"]
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
            raise SystemExit("Invalid standalone image ID")
    else:
        image = image_id(service)
    try:
        process = subprocess.Popen(["docker", "image", "save", image],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        raise SystemExit(f"{service}: could not start docker image save") from None
    with process:
        invalid = False
        try:
            scan_archive(process.stdout)
        except (tarfile.TarError, EOFError, OSError, zlib.error):
            invalid = True
        # Drain padding or remaining output before waiting, even for a broken tar.
        # This avoids a blocked producer and preserves Docker's actual exit status.
        while process.stdout.read(1024 * 1024):
            pass
        status = process.wait()
        if status:
            raise SystemExit(f"{service}: docker image save failed (exit {status})")
        if invalid:
            raise SystemExit(f"{service}: invalid image archive")


for service in ("api", "dashboard", "db", "migrate", "nginx", "standalone"):
    scan_image(service)
    print(service, "image passed")
