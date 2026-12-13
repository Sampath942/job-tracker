from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class InterviewRoleType(SQLModel, table=True):
    # The constraint's index starts with interview_id, so that column does not
    # need an index of its own.
    __table_args__ = (
        UniqueConstraint(
            "interview_id",
            "roletype_id",
            name="uq_interviewroletype_interview_id_roletype_id",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    interview_id: int = Field(foreign_key="interview.id", ondelete="CASCADE")
    roletype_id: int = Field(foreign_key="roletype.id", index=True)
