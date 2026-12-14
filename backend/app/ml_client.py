"""Calls the ML service. Never invents a prediction: any problem becomes a clear 503."""
import logging
import os

import httpx
from fastapi import HTTPException

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5.0
UNAVAILABLE = "Prediction service unavailable"
LEVELS = ("low", "medium", "high")


def _unavailable(reason: str) -> HTTPException:
    logger.warning("ML service call failed: %s", reason)
    return HTTPException(status_code=503, detail=UNAVAILABLE)


def predict(features: dict) -> dict:
    """POST the features to ${ML_URL}/predict. Returns {risk, level, reasons, model_version}."""
    url = os.environ.get("ML_URL", "http://ml:8001").rstrip("/") + "/predict"
    try:
        response = httpx.post(url, json=features, timeout=TIMEOUT_SECONDS)
    except (httpx.HTTPError, httpx.InvalidURL) as exc:  # timeout, connection refused, DNS, ...
        raise _unavailable(f"{type(exc).__name__}: {exc}")

    if response.status_code != 200:
        raise _unavailable(f"status {response.status_code}")
    try:
        data = response.json()
        risk = float(data["risk"])
        level = data["level"]
        reasons = data["reasons"]
        model_version = str(data["model_version"])
    except (ValueError, TypeError, KeyError):
        raise _unavailable("unexpected response body")
    if not (0.0 <= risk <= 1.0) or level not in LEVELS or not isinstance(reasons, list):
        raise _unavailable("response values out of range")
    return {"risk": risk, "level": level, "reasons": [str(r) for r in reasons], "model_version": model_version}


def schedule(today: str, daily_minutes: int, items: list) -> dict:
    """POST the open assignments to ${ML_URL}/schedule. Returns {blocks, assignments, warnings}."""
    url = os.environ.get("ML_URL", "http://ml:8001").rstrip("/") + "/schedule"
    body = {"today": today, "daily_minutes": daily_minutes, "items": items}
    try:
        response = httpx.post(url, json=body, timeout=TIMEOUT_SECONDS)
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        raise _unavailable(f"{type(exc).__name__}: {exc}")

    if response.status_code != 200:
        raise _unavailable(f"status {response.status_code}")
    try:
        data = response.json()
        blocks = data["blocks"]
        warnings = data["warnings"]
        if not isinstance(blocks, list) or not isinstance(warnings, list):
            raise TypeError("blocks and warnings must be lists")
        for b in blocks:
            int(b["assignment_id"]), int(b["minutes"]), str(b["planned_date"])
    except (ValueError, TypeError, KeyError):
        raise _unavailable("unexpected response body")
    return {"blocks": blocks, "warnings": [str(w) for w in warnings]}
