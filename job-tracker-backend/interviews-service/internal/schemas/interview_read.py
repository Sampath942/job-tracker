from datetime import date

from sqlmodel import SQLModel

from internal.models.roletype import RoleTypeEnum
from internal.models.status import StatusEnum

class InterviewSummaryRead(SQLModel):
    id: int
    company_name: str
    status: StatusEnum
    date_of_interview: date | None


class InterviewListResponse(SQLModel):
    items: list[InterviewSummaryRead]
    total: int
    limit: int
    offset: int


class QuestionAnswerRead(SQLModel):
    id: int
    question: str
    answer: str


class InterviewDetailRead(SQLModel):
    id: int
    company_name: str
    role: str
    role_types: list[RoleTypeEnum]
    status: StatusEnum
    focus_areas: list[str]
    job_link: str | None
    date_of_interview: date | None
    feedback: str | None
    question_answers: list[QuestionAnswerRead]
