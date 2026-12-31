"""Settings HTTP contract. No sales data or database credentials are needed."""

import http.client
import json
import os
import re
from datetime import datetime
from decimal import Decimal
from urllib.parse import urlsplit

CURRENCIES = ["PKR", "USD", "EUR", "GBP", "AED", "INR"]


class AlreadySaved(Exception):
    pass


class Unavailable(Exception):
    pass


def enabled():
    return bool(os.getenv("SALES_API_URL", "").strip())


def _validate(data):
    if not isinstance(data, dict) or set(data) != {
        "company_name", "currency", "revenue_target", "updated_at"
    }:
        raise ValueError
    name = data["company_name"]
    amount = data["revenue_target"]
    if (not isinstance(name, str) or not name.strip() or len(name) > 60
            or not name.isprintable() or data["currency"] not in CURRENCIES):
        raise ValueError
    if amount is not None and (not isinstance(amount, str)
                               or not re.fullmatch(r"[0-9]{1,18}(?:\.[0-9]{1,2})?", amount)
                               or Decimal(amount) <= 0):
        raise ValueError
    stamp = data["updated_at"]
    if not isinstance(stamp, str) or datetime.fromisoformat(stamp).tzinfo is None:
        raise ValueError
    return data


def _request(profile=None, *, replace=False, history=False):
    base = urlsplit(os.getenv("SALES_API_URL", "").strip())
    if (base.scheme not in ("http", "https") or not base.hostname
            or base.username is not None or base.query or base.fragment):
        raise ValueError
    transport = http.client.HTTPSConnection if base.scheme == "https" else http.client.HTTPConnection
    client = transport(base.hostname, base.port, timeout=8)
    try:
        path = base.path.rstrip("/") + "/settings"
        if history:
            path += "/history?limit=10"
        if profile is None:
            client.request("GET", path)
        else:
            headers = {"Content-Type": "application/json"}
            if not replace:
                headers["If-None-Match"] = "*"
            client.request("PUT", path, body=json.dumps(profile), headers=headers)
        response = client.getresponse()
        if response.status == 412 and profile is not None:
            raise AlreadySaved
        if response.status == 404 and profile is None and not history:
            return None
        if response.status != 200 or response.getheader("Content-Type", "").split(";")[0] != "application/json":
            raise ValueError
        maximum = 16384 if history else 4096
        body = response.read(maximum + 1)
        if len(body) > maximum:
            raise ValueError
        if history:
            return _snapshots(json.loads(body))
        result = _validate(json.loads(body))
        if profile is not None and any(result[k] != v for k, v in profile.items()):
            raise ValueError
        return result
    finally:
        client.close()


def _snapshots(rows):
    if not isinstance(rows, list) or len(rows) > 10:
        raise ValueError
    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            "history_id", "company_name", "currency", "revenue_target", "saved_at"
        } or type(row["history_id"]) is not int or row["history_id"] < 1:
            raise ValueError
        _validate(dict(company_name=row["company_name"], currency=row["currency"],
                       revenue_target=row["revenue_target"], updated_at=row["saved_at"]))
    return rows


def exchange(profile=None, *, replace=False, history=False):
    try:
        return _request(profile, replace=replace, history=history)
    except (OSError, http.client.HTTPException, ValueError, RecursionError, OverflowError):
        raise Unavailable from None
