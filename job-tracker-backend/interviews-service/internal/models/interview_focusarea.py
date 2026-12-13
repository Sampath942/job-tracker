from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class InterviewFocusArea(SQLModel, table=True):
    # The constraint's index starts with interview_id, so that column does not
    # need an index of its own.
    __table_args__ = (
        UniqueConstraint(
            "interview_id",
            "focusarea_id",
            name="uq_interviewfocusarea_interview_id_focusarea_id",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    interview_id: int = Field(foreign_key="interview.id", ondelete="CASCADE")
    focusarea_id: int = Field(foreign_key="focusarea.id", index=True)
