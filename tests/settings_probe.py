"""Use only with a fresh disposable Compose database, from inside the API."""
import json
import sys
from http.client import HTTPConnection
from concurrent.futures import ThreadPoolExecutor


def request(method, path, status, payload=None):
    conn = HTTPConnection("127.0.0.1", 8000, timeout=10)
    try:
        conn.request(method, path, json.dumps(payload) if payload else None,
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        assert response.status == status, (path, response.status)
        return json.load(response)
    finally:
        conn.close()


def first_save(_):
    conn = HTTPConnection("127.0.0.1", 8000, timeout=10)
    try:
        conn.request("PUT", "/settings", json.dumps(profile),
                     {"Content-Type": "application/json", "If-None-Match": "*"})
        response = conn.getresponse()
        return response.status, json.load(response)
    finally:
        conn.close()


phase = sys.argv[1]
profile = {"company_name": "O'Brien Training", "currency": "GBP",
           "revenue_target": "999999999999999999.99"}
request("GET", "/health", 200)
request("POST", "/revenue-target", 200, {"actual": "10", "target": "20"})
if phase == "offline":
    request("GET", "/ready/db", 503)
    request("GET", "/settings/history", 503)
    request("GET", "/settings", 503)
    request("PUT", "/settings", 503, profile)
else:
    request("GET", "/ready/db", 200)
    if phase == "online":
        request("GET", "/settings", 404)
        assert request("GET", "/settings/history", 200) == []
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = dict(workers.map(first_save, range(2)))
        assert set(results) == {200, 412}
        saved = results[200]
        assert saved == profile | {"updated_at": saved["updated_at"]}
        assert request("GET", "/settings", 200) == saved
        updated = request("PUT", "/settings", 200, dict(profile, revenue_target=None))
        assert updated["updated_at"] != saved["updated_at"]
        history = request("GET", "/settings/history", 200)
        assert [h["saved_at"] for h in history] == [updated["updated_at"], saved["updated_at"]]
        assert [h["revenue_target"] for h in history] == [None, profile["revenue_target"]]
        assert request("GET", "/settings/history?limit=1", 200) == history[:1]
        request("PUT", "/settings", 422, dict(profile, revenue_target="0"))
    assert request("GET", "/settings", 200)["revenue_target"] is None
print("Settings checks passed", phase)
