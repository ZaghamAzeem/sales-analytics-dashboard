"""Inspect docker save layers without extracting or printing private contents."""
import hashlib
import json
import re
import subprocess
import sys
import tarfile
from pathlib import PurePosixPath

# Public upstream test fixture, verified against tornadoweb/tornado v6.6.2.
FIXTURE = "usr/local/lib/python3.12/site-packages/tornado/test/test.key"
FIXTURE_SHA = "2c95ec86909e3299af80778674140159a44c2b8c8422f31a82e81d40572f0c74"

SENSITIVE = re.compile(
    r"(^|/)(\.env(\..*)?|\.git|\.ssh|\.aws|\.netrc|\.pypirc|secrets\.toml|"
    r"id_rsa|id_ed25519|credentials\.json|\.docker/config\.json|[^/]+\.(key|p12|pfx))(/|$)", re.I
)
SECRET = re.compile(
    rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36}|"
    rb"github_pat_[A-Za-z0-9_]{60,}|(?<![a-zA-Z0-9])AKIA[A-Z0-9]{16}(?![a-zA-Z0-9])"
)


class Finding(Exception):
    pass


def check(condition, reason):
    if not condition:
        raise Finding(reason)


def source_files(revision):
    def read(path):
        return subprocess.check_output(["git", "show", f"{revision}:{path}"])

    paths = read(".dockerignore").decode().splitlines()
    files = {"app/" + p[1:]: hashlib.sha256(read(p[1:])).digest()
             for p in paths if p.startswith("!")}
    check(len(files) == 14, "Unexpected release allowlist")
    return files


def audit_layer(layer, expected, seen):
    for entry in layer:
        path = str(PurePosixPath(entry.name.lstrip("/")))
        if path == FIXTURE and entry.isfile():
            with layer.extractfile(entry) as stream:
                check(hashlib.file_digest(stream, "sha256").hexdigest() == FIXTURE_SHA,
                      "Unrecognized private key in dependency")
            print("Known public Tornado test key present (upstream checksum verified)")
            continue
        check(not SENSITIVE.search(path), "Sensitive path in layer")
        if entry.isdir():
            continue
        app_file = path.startswith("app/")
        if app_file:
            check(entry.isfile() and path in expected, "Unexpected application entry")
        if not entry.isfile():
            continue
        digest = hashlib.sha256()
        tail = b""
        with layer.extractfile(entry) as stream:
            while chunk := stream.read(1024 * 1024):
                check(not SECRET.search(tail + chunk), "Credential pattern in layer")
                tail = chunk[-256:]
                digest.update(chunk)
        if app_file:
            check(digest.digest() == expected[path], "Application content mismatch")
            seen.add(path)


def audit(archive, revision):
    expected = source_files(revision)
    seen = set()
    with tarfile.open(archive) as image:
        item, = json.load(image.extractfile("manifest.json"))
        config = image.extractfile(item["Config"]).read()
        check(not SECRET.search(config), "Credential pattern in image configuration")
        check(len(item["Layers"]) == len(json.loads(config)["rootfs"]["diff_ids"]),
              "Incomplete layer inventory")
        for name in item["Layers"]:
            with image.extractfile(name) as stream, tarfile.open(fileobj=stream, mode="r|*") as layer:
                audit_layer(layer, expected, seen)
    check(seen == expected.keys(), "Missing application files")
    print(f"Scanned {len(item['Layers'])} layers and matched {len(seen)} release files")


if __name__ == "__main__":
    try:
        audit(*sys.argv[1:])
    except Finding as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit("Image audit incomplete")
