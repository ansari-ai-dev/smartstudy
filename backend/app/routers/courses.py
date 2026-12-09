"""Course CRUD. Every query is limited to the signed-in user."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Course, User
from ..schemas import CourseIn, CourseOut
from ..security import get_current_user

router = APIRouter(prefix="/api/courses", tags=["courses"])


def get_owned_course(db: Session, user: User, course_id: int) -> Course:
    course = db.scalar(select(Course).where(Course.id == course_id, Course.user_id == user.id))
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@router.get("", response_model=list[CourseOut])
def list_courses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Course).where(Course.user_id == user.id).order_by(Course.id)).all()


@router.post("", response_model=CourseOut, status_code=201)
def create_course(data: CourseIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = Course(
        user_id=user.id, name=data.name, code=data.code, start_date=data.start_date, end_date=data.end_date
    )
    db.add(course)
    db.commit()
    return course


@router.get("/{course_id}", response_model=CourseOut)
def read_course(course_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_owned_course(db, user, course_id)


@router.put("/{course_id}", response_model=CourseOut)
def update_course(course_id: int, data: CourseIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = get_owned_course(db, user, course_id)
    course.name = data.name
    course.code = data.code
    course.start_date = data.start_date
    course.end_date = data.end_date
    db.commit()
    return course


@router.delete("/{course_id}", status_code=204)
def delete_course(course_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(get_owned_course(db, user, course_id))
    db.commit()
