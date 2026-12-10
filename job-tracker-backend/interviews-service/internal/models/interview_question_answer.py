from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from internal.models.interviews import Interview


class InterviewQuestionAnswer(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    interview_id: int = Field(foreign_key="interview.id", index=True, ondelete="CASCADE")
    question: str
    answer: str

    interview: Optional["Interview"] = Relationship(back_populates="question_answers")


import internal.models.interviews  # noqa: E402, F401
