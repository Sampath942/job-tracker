"""Request and response bodies for importing many interviews at once.

The client parses the user's file (CSV, XLSX, ...) and sends the rows as JSON,
so nothing here depends on the file format.
"""

from datetime import date
from typing import Annotated

from pydantic import ConfigDict, Field, field_validator
from sqlmodel import SQLModel

from internal.schemas.interview_create import InterviewCreate
from internal.schemas.validators import ensure_not_blank

MAX_IMPORT_ROWS = 2000


class InterviewBulkCreate(SQLModel):
    model_config = ConfigDict(extra="forbid")

    interviews: Annotated[
        list[InterviewCreate], Field(min_length=1, max_length=MAX_IMPORT_ROWS)
    ]


class InterviewBulkRead(SQLModel):
    created: int


class DuplicateCandidate(SQLModel):
    """The fields that decide whether two interviews are the same."""

    model_config = ConfigDict(extra="forbid")

    company_name: str
    role: str
    date_of_interview: date | None = None
    job_link: str | None = None

    @field_validator("company_name")
    @classmethod
    def validate_company_name_not_blank(cls, v: str) -> str:
        return ensure_not_blank(v, "Company name")

    @field_validator("role")
    @classmethod
    def validate_role_not_blank(cls, v: str) -> str:
        return ensure_not_blank(v, "Role")


class DuplicateCheck(SQLModel):
    model_config = ConfigDict(extra="forbid")

    interviews: Annotated[
        list[DuplicateCandidate], Field(min_length=1, max_length=MAX_IMPORT_ROWS)
    ]


class DuplicateMatch(SQLModel):
    # Position of the row in the request, starting at 0.
    index: int
    # Saved interviews that match the row.
    interview_ids: list[int]


class DuplicateCheckRead(SQLModel):
    # Only rows that match a saved interview are listed.
    duplicates: list[DuplicateMatch]
