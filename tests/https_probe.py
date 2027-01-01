"""Probe the published ports using real certificate and identity checks."""
from http.client import HTTPConnection, HTTPSConnection
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys

http_address, https_address = sys.argv[1:]
assert http_address.startswith("127.0.0.1:") and https_address.startswith("127.0.0.1:")
port = int(https_address.split(":")[1])
assert port == int(os.getenv("NGINX_HTTPS_PORT", "8443"))
ca = Path(os.environ["LOCAL_PKI"]) / "ca/ca.crt"
path = "/a%20b/test?x=1&x=2&encoded=%2F%3F"
for host in ("localhost", "127.0.0.1", "localhost.invalid", "evil.invalid"):
    http = HTTPConnection(http_address, timeout=5)
    http.request("POST", path, headers={"Host": host + ":8080", "X-Forwarded-Host": "evil.invalid",
                                        "Forwarded": "host=evil.invalid"})
    response = http.getresponse()
    if host.endswith(".invalid"):
        assert response.status == 400 and not response.getheader("Location")
    else:
        assert response.status == 308
        assert response.getheader("Location") == f"https://{host}:{port}{path}"
    http.close()

for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
    for host in ("localhost", "127.0.0.1"):
        context = ssl.create_default_context(cafile=str(ca))
        context.minimum_version = context.maximum_version = version
        https = HTTPSConnection(host, port, context=context, timeout=5)
        https.request("GET", "/_stcore/health")
        response = https.getresponse()
        assert response.status == 200 and response.read().strip() == b"ok"
        assert response.getheader("X-Content-Type-Options") == "nosniff"
        assert not response.getheader("Strict-Transport-Security")
        https.close()

for name, trust, codes in [("localhost", None, {20, 21}), ("wrong.invalid", str(ca), {62})]:
    context = ssl.create_default_context(cafile=trust)
    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        try:
            context.wrap_socket(sock, server_hostname=name).close()
        except ssl.SSLCertVerificationError as error:
            assert error.verify_code in codes, error
        else:
            raise AssertionError(f"Unexpectedly accepted {name}")

# Require the peer's TLS protocol_version alert, not a local cipher error.
for legacy in ("-tls1", "-tls1_1"):
    result = subprocess.run(
        ["openssl", "s_client", "-connect", https_address, "-servername", "localhost",
         "-CAfile", ca, "-verify_hostname", "localhost", "-verify_return_error",
         legacy, "-cipher", "DEFAULT:@SECLEVEL=0"],
        input="", text=True, capture_output=True, timeout=5,
    )
    assert result.returncode and "alert protocol version" in result.stderr, result.stderr
