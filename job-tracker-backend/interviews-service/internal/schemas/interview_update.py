from datetime import date
from typing import Any

from pydantic import ConfigDict, field_validator
from sqlmodel import SQLModel

from internal.models.roletype import RoleTypeCode
from internal.models.status import StatusCode
from internal.schemas.interview_create import QuestionAnswerCreate
from internal.schemas.validators import (
    ensure_no_blank_items,
    ensure_not_blank,
    ensure_strict_int,
)

# Fields that must always have a value. They may be left out of a PATCH
# request, but not sent as null.
REQUIRED_FIELDS = ("company_name", "role", "role_type", "status")


class InterviewUpdate(SQLModel):
    """Body of PATCH /api/v1/interviews/{interview_id}.

    Every field is optional and only the fields present in the request are
    changed; the service reads them with ``model_dump(exclude_unset=True)``,
    so a field left out is different from a field sent as null.

    - job_link, date_of_interview, feedback: null clears them.
    - focus_areas, question_answers: the list sent replaces the whole list;
      [] clears it. Each question/answer pair is stored again, so its id
      changes.
    - role_type: replaces the interview's role types with this one.

    Ids are not accepted: ``extra="forbid"`` rejects "id", "company_id" and
    any other field not listed here.
    """

    model_config = ConfigDict(extra="forbid")

    company_name: str | None = None
    role: str | None = None
    role_type: RoleTypeCode | None = None
    status: StatusCode | None = None
    focus_areas: list[str] | None = None
    job_link: str | None = None
    date_of_interview: date | None = None
    question_answers: list[QuestionAnswerCreate] | None = None
    feedback: str | None = None

    # Defaults are not validated, so these run only for values that were sent.
    @field_validator(*REQUIRED_FIELDS, "focus_areas", "question_answers", mode="before")
    @classmethod
    def validate_not_null(cls, v: Any) -> Any:
        if v is None:
            raise ValueError("Must not be null")
        return v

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
