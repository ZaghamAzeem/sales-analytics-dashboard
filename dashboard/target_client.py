"""Select local or remote analysis and flag any fallback for the UI."""

import json
import os
import re
from decimal import Decimal
from http.client import HTTPConnection, HTTPSConnection, HTTPException
from urllib.parse import urlsplit

from dashboard.processing import sales

MAX_RESPONSE = 4096


def _decimal(value):
    # Decimal JSON strings can use scientific notation for very small percentages.
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{1,28}(?:\.[0-9]{1,55})?(?:[Ee][+-]?[0-9]{1,2})?", value
    ):
        raise ValueError("Invalid amount")
    return Decimal(value)


def _parse(body):
    data = json.loads(body)
    if not isinstance(data, dict) or set(data) != {
        "status", "achievement_percent", "remaining", "exceeded_by"
    }:
        raise ValueError("Invalid analysis")
    percent = _decimal(data["achievement_percent"])
    remaining = _decimal(data["remaining"])
    exceeded = _decimal(data["exceeded_by"])
    status = data["status"]
    if not (
        (status == "below_target" and percent < 100 and remaining > 0 and exceeded == 0)
        or (status == "achieved" and percent == 100 and remaining == exceeded == 0)
        or (status == "exceeded" and percent > 100 and remaining == 0 and exceeded > 0)
    ):
        raise ValueError("Inconsistent analysis")
    return sales.RevenueTargetAnalysis(percent, remaining, exceeded, status)


def _remote(url, actual, target):
    base = urlsplit(url)
    if (base.scheme not in ("http", "https") or not base.hostname
            or base.username is not None or base.query or base.fragment):
        raise ValueError("Invalid API base URL")
    connection = HTTPSConnection if base.scheme == "https" else HTTPConnection
    client = connection(base.hostname, base.port, timeout=3)
    try:
        client.request("POST", base.path.rstrip("/") + "/revenue-target",
                       body=json.dumps({"actual": format(Decimal(str(actual)), "f"), "target": format(Decimal(str(target)), "f")}),
                       headers={"Content-Type": "application/json"})
        response = client.getresponse()
        media = response.getheader("Content-Type", "").split(";")[0].strip().lower()
        if response.status != 200 or media != "application/json":
            raise ValueError("Unexpected API response")
        body = response.read(MAX_RESPONSE + 1)
        if len(body) > MAX_RESPONSE:
            raise ValueError("Response too large")
        return _parse(body)
    finally:
        client.close()


def analyze(actual, target):
    """Return the analysis and whether a configured API failed."""
    url = os.getenv("SALES_API_URL", "").strip()
    if url:
        try:
            return _remote(url, actual, target), False
        except (OSError, HTTPException, ValueError, RecursionError, OverflowError):
            return sales.analyze_revenue_target(actual, target), True
    return sales.analyze_revenue_target(actual, target), False
