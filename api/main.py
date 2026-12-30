"""Stateless HTTP interface to the dashboard's revenue calculation."""

import json
from decimal import Decimal
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from dashboard.processing.sales import analyze_revenue_target

app = FastAPI(title="Revenue Target API")
MAX_BODY_BYTES = 4096
AMOUNT = r"^[0-9]{1,18}(?:\.[0-9]{1,2})?$"


class RevenueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    actual: str = Field(pattern=AMOUNT)
    target: str = Field(pattern=AMOUNT)


class RevenueResponse(BaseModel):
    achievement_percent: Decimal
    remaining: Decimal
    exceeded_by: Decimal
    status: Literal["below_target", "achieved", "exceeded"]


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return fields


async def read_amounts(request: Request) -> RevenueRequest:
    media_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if media_type != "application/json":
        raise HTTPException(415, "Expected application/json")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BODY_BYTES:
            raise HTTPException(413, "Request exceeds 4096 bytes")
        body.extend(chunk)

    try:
        # Preserve the original numeric tokens before validation and Decimal conversion.
        payload = json.loads(body.decode("utf-8"), parse_float=str, parse_int=str,
                             object_pairs_hook=unique_fields)
        return RevenueRequest.model_validate(payload)
    except ValidationError:
        raise HTTPException(422, "Expected actual and target as non-negative amounts "
                                 "with up to 18 whole digits and two decimal places") from None
    except (ValueError, RecursionError):
        raise HTTPException(422, "Invalid JSON") from None


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/revenue-target", openapi_extra={
    "requestBody": {"required": True, "content": {
        "application/json": {"schema": RevenueRequest.model_json_schema()}
    }}
})
async def revenue_target(request: Request) -> RevenueResponse:
    amounts = await read_amounts(request)
    target = Decimal(amounts.target)
    if target <= 0:
        raise HTTPException(422, "Target must be positive")
    result = analyze_revenue_target(Decimal(amounts.actual), target)
    return RevenueResponse.model_validate(result, from_attributes=True)
