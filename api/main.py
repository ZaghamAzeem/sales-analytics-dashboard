"""Revenue calculations and optional PostgreSQL settings."""

import json
from decimal import Decimal
from typing import Literal

from contextlib import asynccontextmanager
from fastapi import Query, Depends, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from api.database import engine
from api.settings import Snapshot, recent_history, SavedSettings, SettingsInput, load_settings, save_settings
from dashboard.processing.sales import analyze_revenue_target


@asynccontextmanager
async def lifespan(app):
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(lifespan=lifespan, title="Revenue Target API")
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


class NumberToken(str):
    """Keep exact numeric spelling distinct from a JSON string."""


async def read_json(request: Request):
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
        return json.loads(body.decode("utf-8"), parse_float=NumberToken, parse_int=NumberToken,
                          object_pairs_hook=unique_fields)
    except (ValueError, RecursionError):
        raise HTTPException(422, "Invalid JSON") from None


async def read_amounts(request: Request) -> RevenueRequest:
    try:
        return RevenueRequest.model_validate(await read_json(request))
    except ValidationError:
        raise HTTPException(422, "Expected actual and target as non-negative amounts "
                                 "with up to 18 whole digits and two decimal places") from None


async def read_settings(request: Request) -> SettingsInput:
    payload = await read_json(request)
    if isinstance(payload, dict) and isinstance(payload.get("company_name"), NumberToken):
        raise HTTPException(422, "Company name must be a string")
    try:
        return SettingsInput.model_validate(payload)
    except ValidationError:
        raise HTTPException(422, "Invalid dashboard settings") from None


@app.get("/ready/db")
def database_readiness():
    # A successful query also verifies access to the initialized table.
    load_settings()
    return {"status": "ready"}


@app.get("/settings/history", response_model=list[Snapshot])
def get_history(limit: int = Query(10, ge=1, le=50)):
    return recent_history(limit)


@app.get("/settings", response_model=SavedSettings)
def get_settings():
    profile = load_settings()
    if profile is None:
        raise HTTPException(404, "No settings saved")
    return profile


@app.put("/settings", response_model=SavedSettings, openapi_extra={
    "requestBody": {"required": True, "content": {
        "application/json": {"schema": SettingsInput.model_json_schema()}
    }}
})
def put_settings(profile: SettingsInput = Depends(read_settings),
                 if_none_match: Literal["*"] | None = Header(default=None)):
    saved = save_settings(profile, create_only=if_none_match == "*")
    if saved is None:
        raise HTTPException(412, "Settings already exist")
    return saved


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
