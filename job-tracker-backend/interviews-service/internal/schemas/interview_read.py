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
