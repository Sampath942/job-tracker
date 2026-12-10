from datetime import date
from typing import Any

from pydantic import field_validator
from sqlmodel import Field, SQLModel

from internal.models.roletype import RoleTypeCode
from internal.models.status import StatusCode


class InterviewCreate(SQLModel):
    company_name: str
    role: str
    role_type: RoleTypeCode
    status: StatusCode
    focus_areas: list[str] = Field(default_factory=list)
    job_link: str | None = None
    date_of_interview: date | None = None
    questions: list[str] = Field(default_factory=list)
    answers: list[str] = Field(default_factory=list)
    feedback: str | None = None

    @field_validator("role_type", "status", mode="before")
    @classmethod
    def validate_strict_int(cls, v: Any) -> Any:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("Must be an integer between 1 and 4")
        return v


class InterviewRead(SQLModel):
    id: int
