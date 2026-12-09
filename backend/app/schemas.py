"""Request and response models with validation rules."""
import re
from datetime import date, datetime, timedelta, timezone
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- auth and profile ----------
class RegisterIn(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=72)
    name: str = Field(min_length=1, max_length=100)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("invalid email address")
        return v

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v


class LoginIn(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalise_email(cls, v: str) -> str:
        return v.strip().lower()


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(_Out):
    id: int
    email: str
    name: str
    program: Optional[str]
    created_at: datetime


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    program: Optional[str] = Field(default=None, max_length=150)


# ---------- courses ----------
class CourseIn(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    code: Optional[str] = Field(default=None, max_length=30)
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    @model_validator(mode="after")
    def end_after_start(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must not be before start_date")
        return self

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v


class CourseOut(_Out):
    id: int
    name: str
    code: Optional[str]
    start_date: Optional[date]
    end_date: Optional[date]
    created_at: datetime


# ---------- assignments ----------
class AssignmentIn(BaseModel):
    course_id: int
    title: str = Field(min_length=1, max_length=200)
    due_at: datetime
    weight: float = Field(default=10.0, ge=0, le=100)
    estimated_hours: Optional[float] = Field(default=None, gt=0, le=200)

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title must not be blank")
        return v

    @field_validator("due_at")
    @classmethod
    def naive_due(cls, v: datetime) -> datetime:
        return _to_naive_utc(v)


class SubmitIn(BaseModel):
    submitted_at: Optional[datetime] = None  # default: now
    score: Optional[float] = Field(default=None, ge=0, le=100)

    @field_validator("submitted_at")
    @classmethod
    def naive_submitted(cls, v: Optional[datetime]) -> Optional[datetime]:
        return _to_naive_utc(v) if v is not None else v


class AssignmentOut(_Out):
    id: int
    course_id: int
    title: str
    due_at: datetime
    weight: float
    estimated_hours: Optional[float]
    status: Literal["pending", "submitted"]
    submitted_at: Optional[datetime]
    score: Optional[float]
    created_at: datetime


# ---------- study sessions ----------
class StudySessionIn(BaseModel):
    course_id: int
    studied_on: date
    minutes: int = Field(ge=1, le=1440)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("studied_on")
    @classmethod
    def not_in_future(cls, v: date) -> date:
        if v > date.today() + timedelta(days=1):  # one day of slack for time zones
            raise ValueError("studied_on cannot be in the future")
        return v


class StudySessionOut(_Out):
    id: int
    course_id: int
    studied_on: date
    minutes: int
    notes: Optional[str]
    created_at: datetime
