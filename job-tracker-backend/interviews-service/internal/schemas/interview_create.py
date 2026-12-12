from datetime import date
from typing import Any

from pydantic import ConfigDict, field_validator
from sqlmodel import Field, SQLModel

from internal.models.roletype import RoleTypeCode
from internal.models.status import StatusCode
from internal.schemas.validators import (
    ensure_no_blank_items,
    ensure_not_blank,
    ensure_strict_int,
)


class QuestionAnswerCreate(SQLModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    # A question may be recorded before the answer is known.
    answer: str = ""

    @field_validator("question")
    @classmethod
    def validate_question_not_blank(cls, v: str) -> str:
        return ensure_not_blank(v, "Question")


class InterviewCreate(SQLModel):
    # Reject unknown fields so that a misspelled or outdated field name
    # (e.g. the old "questions"/"answers" lists) fails loudly instead of
    # being silently ignored.
    model_config = ConfigDict(extra="forbid")

    company_name: str
    role: str
    role_type: RoleTypeCode
    status: StatusCode
    focus_areas: list[str] = Field(default_factory=list)
    job_link: str | None = None
    date_of_interview: date | None = None
    question_answers: list[QuestionAnswerCreate] = Field(default_factory=list)
    feedback: str | None = None

    @field_validator("company_name")
    @classmethod
    def validate_company_name_not_blank(cls, v: str) -> str:
        return ensure_not_blank(v, "Company name")

    @field_validator("role")
    @classmethod
    def validate_role_not_blank(cls, v: str) -> str:
        return ensure_not_blank(v, "Role")

    @field_validator("focus_areas")
    @classmethod
    def validate_focus_areas_not_blank(cls, v: list[str]) -> list[str]:
        return ensure_no_blank_items(v, "Focus areas")

    @field_validator("role_type", "status", mode="before")
    @classmethod
    def validate_strict_int(cls, v: Any) -> Any:
        return ensure_strict_int(v)


class InterviewRead(SQLModel):
    id: int
