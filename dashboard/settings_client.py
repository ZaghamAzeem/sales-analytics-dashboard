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


def _request(profile=None, *, replace=False):
    base = urlsplit(os.getenv("SALES_API_URL", "").strip())
    if (base.scheme not in ("http", "https") or not base.hostname
            or base.username is not None or base.query or base.fragment):
        raise ValueError
    transport = http.client.HTTPSConnection if base.scheme == "https" else http.client.HTTPConnection
    client = transport(base.hostname, base.port, timeout=8)
    try:
        path = base.path.rstrip("/") + "/settings"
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
        if response.status == 404 and profile is None:
            return None
        if response.status != 200 or response.getheader("Content-Type", "").split(";")[0] != "application/json":
            raise ValueError
        body = response.read(4097)
        if len(body) > 4096:
            raise ValueError
        result = _validate(json.loads(body))
        if profile is not None and any(result[k] != v for k, v in profile.items()):
            raise ValueError
        return result
    finally:
        client.close()


def exchange(profile=None, *, replace=False):
    try:
        return _request(profile, replace=replace)
    except (OSError, http.client.HTTPException, ValueError, RecursionError, OverflowError):
        raise Unavailable from None
