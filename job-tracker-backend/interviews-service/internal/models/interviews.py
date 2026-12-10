from datetime import date
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel

from internal.models.company import Company
from internal.models.focusarea import FocusArea
from internal.models.interview_focusarea import InterviewFocusArea
from internal.models.interview_question_answer import InterviewQuestionAnswer
from internal.models.interview_roletype import InterviewRoleType
from internal.models.role import Role
from internal.models.roletype import RoleType
from internal.models.status import Status


class Interview(SQLModel, table=True):

    id: int | None = Field(default=None, primary_key=True)
    job_link: str | None = None
    date_of_interview: date | None = None
    company_id: int = Field(foreign_key="company.id", index=True)
    status_id: int = Field(foreign_key="status.id", index=True)
    role_id: int = Field(foreign_key="role.id", index=True)
    feedback: str | None = None

    company: Optional[Company] = Relationship(back_populates="interviews")
    status: Optional[Status] = Relationship(back_populates="interviews")
    role: Optional[Role] = Relationship(back_populates="interviews")
    role_types: list[RoleType] = Relationship(
        back_populates="interviews",
        link_model=InterviewRoleType,
    )
    focus_areas: list[FocusArea] = Relationship(
        back_populates="interviews",
        link_model=InterviewFocusArea,
    )
    question_answers: list[InterviewQuestionAnswer] = Relationship(
        back_populates="interview",
        cascade_delete=True,
    )
