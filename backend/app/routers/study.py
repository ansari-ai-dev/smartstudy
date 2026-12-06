"""Study log."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import StudySession, User
from ..schemas import StudySessionIn, StudySessionOut
from ..security import get_current_user
from .courses import get_owned_course

router = APIRouter(prefix="/api/study-sessions", tags=["study"])


@router.get("", response_model=list[StudySessionOut])
def list_sessions(
    course_id: Optional[int] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    query = select(StudySession).where(StudySession.user_id == user.id)
    if course_id is not None:
        query = query.where(StudySession.course_id == course_id)
    return db.scalars(query.order_by(StudySession.studied_on.desc(), StudySession.id.desc())).all()


@router.post("", response_model=StudySessionOut, status_code=201)
def create_session(data: StudySessionIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    get_owned_course(db, user, data.course_id)
    session = StudySession(
        user_id=user.id, course_id=data.course_id, studied_on=data.studied_on, minutes=data.minutes, notes=data.notes
    )
    db.add(session)
    db.commit()
    return session


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.scalar(select(StudySession).where(StudySession.id == session_id, StudySession.user_id == user.id))
    if session is None:
        raise HTTPException(status_code=404, detail="Study session not found")
    db.delete(session)
    db.commit()
