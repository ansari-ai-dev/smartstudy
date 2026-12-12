"""GET /api/assignments/{id}/risk - prediction with reasons, saved in the predictions table."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import ml_client
from ..database import get_db
from ..models import Prediction, User, utcnow
from ..risk_features import build_features
from ..security import get_current_user
from .assignments import get_owned_assignment

router = APIRouter(prefix="/api/assignments", tags=["risk"])


class RiskOut(BaseModel):
    assignment_id: int
    risk: float
    level: Literal["low", "medium", "high"]
    reasons: list[str]
    model_version: str
    computed_at: datetime


@router.get("/{assignment_id}/risk", response_model=RiskOut)
def get_risk(assignment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assignment = get_owned_assignment(db, user, assignment_id)  # 404 if not the user's
    if assignment.status == "submitted":
        raise HTTPException(status_code=409, detail="Assignment already submitted")

    now = utcnow()
    result = ml_client.predict(build_features(assignment, db, now))  # 503 if ML is not available

    db.add(
        Prediction(
            assignment_id=assignment.id,
            risk=result["risk"],
            level=result["level"],
            reasons=result["reasons"],
            model_version=result["model_version"],
            created_at=now,
        )
    )
    db.commit()
    return RiskOut(assignment_id=assignment.id, computed_at=now, **result)
