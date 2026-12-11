from datetime import date
from typing import Any

from pydantic import ConfigDict, field_validator
from sqlmodel import Field, SQLModel

from internal.models.roletype import RoleTypeCode
from internal.models.status import StatusCode


class QuestionAnswerCreate(SQLModel):
    model_config = ConfigDict(extra="forbid")

    question: str
    # A question may be recorded before the answer is known.
    answer: str = ""

    @field_validator("question")
    @classmethod
    def validate_question_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Question must not be empty")
        return v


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

    # The NOT NULL constraints on company.name, role.name and focusarea.name do
    # not stop an empty string, and the service strips whitespace, so "   "
    # would be stored as "".
    @field_validator("company_name")
    @classmethod
    def validate_company_name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Company name must not be empty")
        return v

    @field_validator("role")
    @classmethod
    def validate_role_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Role must not be empty")
        return v

    # The list itself may be empty; each entry must name a focus area.
    @field_validator("focus_areas")
    @classmethod
    def validate_focus_areas_not_blank(cls, v: list[str]) -> list[str]:
        if any(not focus_area.strip() for focus_area in v):
            raise ValueError("Focus areas must not contain empty values")
        return v

    @field_validator("role_type", "status", mode="before")
    @classmethod
    def validate_strict_int(cls, v: Any) -> Any:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("Must be an integer between 1 and 4")
        return v


class InterviewRead(SQLModel):
    id: int
