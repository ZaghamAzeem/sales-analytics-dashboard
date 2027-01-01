"""Linux host-side OpenSSL issuer and transactional Nginx rotation."""
import argparse
import fcntl
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import time
from http.client import HTTPSConnection

REPO = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "-f", "compose.yaml", "-f", "compose.https.yaml"]


def openssl(*args):
    return subprocess.check_output(["openssl", *args], text=True)


def verify(root, version):
    ca = root / "ca"
    cert, key = version / "server.crt", version / "server.key"
    for path, mode in [(ca / "ca.key", 0o600), (key, 0o640)]:
        if path.is_symlink() or path.stat().st_mode & 0o777 != mode:
            raise ValueError(f"Unsafe private key permissions at {path}")
    for option, identity in [("-verify_hostname", "localhost"), ("-verify_ip", "127.0.0.1")]:
        openssl("verify", "-CAfile", ca / "ca.crt", "-purpose", "sslserver",
                option, identity, cert)
    sans = openssl("x509", "-in", cert, "-noout", "-ext", "subjectAltName")
    if sans.splitlines()[-1].strip() != "DNS:localhost, IP Address:127.0.0.1":
        raise ValueError("Unexpected SAN identities")
    if openssl("x509", "-in", cert, "-noout", "-pubkey") != openssl(
            "pkey", "-in", key, "-pubout"):
        raise ValueError("Mismatched server key")


def issue(root):
    ca = root / "ca"
    if (ca / "ca.key").is_symlink() or (ca / "ca.key").stat().st_mode & 0o777 != 0o600:
        raise ValueError("Expected protected CA key with mode 0600")
    if (ca / "ca.crt").stat().st_size == 0:
        raise ValueError("Empty CA certificate")
    try:
        openssl("x509", "-in", ca / "ca.crt", "-noout", "-checkend", str(91 * 86400))
    except subprocess.CalledProcessError as error:
        raise ValueError("Check CA certificate and remaining lifetime (91 days required)") from error
    serial = secrets.token_hex(16)
    version = root / "nginx" / serial
    version.mkdir()
    key = version / "server.key"
    openssl("genrsa", "-out", key, "3072")
    key.chmod(0o600)
    csr = ca / "server.csr"
    openssl("req", "-new", "-key", key, "-subj", "/CN=localhost", "-out", csr)
    extensions = ca / "server.cnf"
    extensions.write_text("""basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost,IP:127.0.0.1
""")
    openssl("x509", "-req", "-in", csr, "-CA", ca / "ca.crt", "-CAkey", ca / "ca.key",
            "-set_serial", "0x" + serial, "-days", "90", "-sha256", "-extfile", extensions,
            "-out", version / "server.crt")
    version.chmod(0o750)
    key.chmod(0o640)
    (version / "server.crt").chmod(0o644)
    verify(root, version)
    return version


def link(name, version):
    temporary = name.with_name(".next-" + secrets.token_hex(8))
    temporary.symlink_to(version.name)
    temporary.replace(name)


def reload_and_check(root, version):
    for flags in [["-t"], ["-s", "reload"]]:
        subprocess.run([*COMPOSE, "exec", "-T", "nginx", "nginx", "-c", "/tmp/nginx.conf",
                        *flags], check=True, cwd=REPO)
    address = subprocess.check_output([*COMPOSE, "port", "nginx", "8443"],
                                      text=True, cwd=REPO).strip()
    host, port = address.split(":")
    if host != "127.0.0.1":
        raise ValueError("Unexpected HTTPS binding")
    context = ssl.create_default_context(cafile=str(root / "ca/ca.crt"))
    expected = ssl.PEM_cert_to_DER_cert((version / "server.crt").read_text())
    for _ in range(30):
        connection = HTTPSConnection(host, int(port), context=context, timeout=2)
        try:
            connection.connect()
            if connection.sock.getpeercert(binary_form=True) == expected:
                connection.request("GET", "/_stcore/health")
                response = connection.getresponse()
                if response.status == 200 and response.read().strip() == b"ok":
                    return
        except OSError:
            pass
        finally:
            connection.close()
        time.sleep(0.2)
    raise RuntimeError("New TLS connection did not confirm certificate and upstream health")


def activate(root, version):
    current = root / "nginx/current"
    old = current.resolve(strict=True)
    verify(root, version)
    try:
        link(current, version)
        reload_and_check(root, version)
        link(root / "nginx/previous", old)
    except BaseException:
        link(current, old)
        reload_and_check(root, old)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "inspect", "verify", "renew", "rollback"])
    parser.add_argument("--disposable", action="store_true", help="unencrypted temporary test CA")
    args = parser.parse_args()
    os.umask(0o077)
    root = Path(os.environ["LOCAL_PKI"])
    if not root.is_absolute() or root.resolve() != root or root.is_relative_to(REPO):
        parser.error("Use an absolute, external, non-symlink LOCAL_PKI path")
    ca, deploy = root / "ca", root / "nginx"
    if args.action == "init":
        root.mkdir(parents=True)
    if root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
        parser.error("Expected private PKI directory owned by this user")
    with (root / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = deploy / "current"
        if args.action == "init":
            ca.mkdir()
            deploy.mkdir()
            deploy.chmod(0o750)
            encryption = [] if args.disposable else ["-aes256"]
            openssl("genrsa", *encryption, "-out", ca / "ca.key", "4096")
            openssl("req", "-new", "-x509", "-key", ca / "ca.key", "-days", "365",
                    "-sha256", "-subj", "/CN=Sales Dashboard Local CA",
                    "-addext", "basicConstraints=critical,CA:TRUE,pathlen:0",
                    "-addext", "keyUsage=critical,keyCertSign,cRLSign", "-out", ca / "ca.crt")
            link(current, issue(root))
        elif args.action == "inspect":
            for cert in [ca / "ca.crt", current / "server.crt"]:
                print(openssl("x509", "-in", cert, "-noout", "-subject", "-issuer",
                              "-serial", "-dates", "-sha256", "-fingerprint"))
                if subprocess.call(["openssl", "x509", "-in", cert, "-noout",
                                    "-checkend", str(30 * 86400)]):
                    print("WARNING: expires within 30 days or already expired")
            return
        elif args.action == "renew":
            activate(root, issue(root))
        elif args.action == "rollback":
            activate(root, (deploy / "previous").resolve(strict=True))
        verify(root, current)
        print("Verified local TLS chain, SANs, key and permissions")


if __name__ == "__main__":
    main()
