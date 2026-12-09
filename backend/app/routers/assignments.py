"""Assignment CRUD and submission. Ownership is checked through the course."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Assignment, Course, User, utcnow
from ..schemas import AssignmentIn, AssignmentOut, SubmitIn
from ..security import get_current_user
from .courses import get_owned_course

router = APIRouter(prefix="/api/assignments", tags=["assignments"])


def get_owned_assignment(db: Session, user: User, assignment_id: int) -> Assignment:
    assignment = db.scalar(
        select(Assignment)
        .join(Course, Assignment.course_id == Course.id)
        .where(Assignment.id == assignment_id, Course.user_id == user.id)
    )
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


@router.get("", response_model=list[AssignmentOut])
def list_assignments(
    course_id: Optional[int] = None,
    status: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if status is not None and status not in ("pending", "submitted"):
        raise HTTPException(status_code=422, detail="status must be 'pending' or 'submitted'")
    query = select(Assignment).join(Course, Assignment.course_id == Course.id).where(Course.user_id == user.id)
    if course_id is not None:
        query = query.where(Assignment.course_id == course_id)
    if status is not None:
        query = query.where(Assignment.status == status)
    return db.scalars(query.order_by(Assignment.due_at, Assignment.id)).all()


@router.post("", response_model=AssignmentOut, status_code=201)
def create_assignment(data: AssignmentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    get_owned_course(db, user, data.course_id)
    assignment = Assignment(
        course_id=data.course_id,
        title=data.title,
        due_at=data.due_at,
        weight=data.weight,
        estimated_hours=data.estimated_hours,
    )
    db.add(assignment)
    db.commit()
    return assignment


@router.get("/{assignment_id}", response_model=AssignmentOut)
def read_assignment(assignment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_owned_assignment(db, user, assignment_id)


@router.put("/{assignment_id}", response_model=AssignmentOut)
def update_assignment(
    assignment_id: int, data: AssignmentIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    assignment = get_owned_assignment(db, user, assignment_id)
    get_owned_course(db, user, data.course_id)
    assignment.course_id = data.course_id
    assignment.title = data.title
    assignment.due_at = data.due_at
    assignment.weight = data.weight
    assignment.estimated_hours = data.estimated_hours
    db.commit()
    return assignment


@router.delete("/{assignment_id}", status_code=204)
def delete_assignment(assignment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(get_owned_assignment(db, user, assignment_id))
    db.commit()


@router.post("/{assignment_id}/submit", response_model=AssignmentOut)
def submit_assignment(
    assignment_id: int, data: SubmitIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    assignment = get_owned_assignment(db, user, assignment_id)
    if assignment.status == "submitted":
        raise HTTPException(status_code=409, detail="Assignment already submitted")
    assignment.status = "submitted"
    assignment.submitted_at = data.submitted_at or utcnow()
    assignment.score = data.score
    db.commit()
    return assignment
