"""Inspect the running Compose network boundaries and probe loopback HTTP."""
from http.client import HTTPConnection
import json
import os
import re
from subprocess import check_output


def docker(*args):
    return check_output(["docker", *args], text=True).strip()


project = os.environ["COMPOSE_PROJECT_NAME"]
expected = {"nginx": {"frontend"}, "dashboard": {"frontend", "application"},
            "api": {"application", "database"}, "db": {"database"}}
for service, networks in expected.items():
    container = docker("compose", "ps", "-q", service)
    info = json.loads(docker("inspect", container))[0]
    assert set(info["NetworkSettings"]["Networks"]) == {f"{project}_{n}" for n in networks}
    bindings = info["HostConfig"]["PortBindings"]
    if service == "nginx":
        assert list(bindings) == ["8080/tcp"]
        assert info["HostConfig"]["ReadonlyRootfs"]
        assert docker("compose", "exec", "-T", "nginx", "id", "-u") == "101"
        docker("compose", "exec", "-T", "nginx", "test", "!", "-e", "/run/secrets")
    else:
        assert not bindings
for network in ("application", "database"):
    assert docker("network", "inspect", "-f", "{{.Internal}}", f"{project}_{network}") == "true"

address = docker("compose", "port", "nginx", "8080")
assert re.fullmatch(r"127\.0\.0\.1:[1-9]\d*", address)


def probe(path, status, headers=None):
    connection = HTTPConnection(address, timeout=5)
    try:
        connection.request("GET", path, headers=headers or {})
        response = connection.getresponse()
        assert response.status == status, (path, response.status)
        assert response.getheader("X-Content-Type-Options") == "nosniff"
        assert response.getheader("X-Frame-Options") == "SAMEORIGIN"
        return response.read()
    finally:
        connection.close()


assert probe("/nginx-health", 200) == b"ok"
assert probe("/_stcore/health?test=ProxyCanary", 200) == b"ok"
probe("/", 400, {"Host": "invalid.example"})
probe("/", 413, {"Content-Length": str(11 * 1024 * 1024 + 1)})
probe("/_stcore/stream", 403, {
    "Connection": "Upgrade", "Upgrade": "websocket", "Origin": "http://invalid.example",
    "Sec-WebSocket-Version": "13", "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ==",
})
assert "ProxyCanary" not in docker("compose", "logs", "nginx")

# Streamlit serves its SPA shell for unknown GET paths. A 200 on its own
# does not establish whether Nginx accidentally exposed a FastAPI route.
shell = probe("/", 200)
assert b"<html" in shell.lower()
connection = HTTPConnection(address, timeout=5)
try:
    connection.request("GET", "/_stcore/health")
    health = connection.getresponse()
    assert health.read() == b"ok"
    cookie = health.getheader("Set-Cookie").split(";", 1)[0]
    assert cookie.startswith("_streamlit_xsrf=")
    xsrf = {"Cookie": cookie, "X-Xsrftoken": cookie.split("=", 1)[1]}
finally:
    connection.close()

for prefix in ("", "/api"):
    for route in ("/health", "/ready/db", "/settings", "/settings/history",
                  "/revenue-target", "/openapi.json", "/docs"):
        assert probe(prefix + route, 200) == shell, prefix + route
    for method, route in (("POST", "/revenue-target"), ("PUT", "/settings")):
        # Tornado checks XSRF before dispatching to its static handler.
        for auth, expected_status in (({}, 403), (xsrf, 405)):
            connection = HTTPConnection(address, timeout=5)
            try:
                connection.request(method, prefix + route, "{}",
                                   {"Content-Type": "application/json", **auth})
                response = connection.getresponse()
                assert response.status == expected_status, (method, route, response.status)
                assert response.getheader("Content-Type", "").startswith("text/html")
            finally:
                connection.close()
