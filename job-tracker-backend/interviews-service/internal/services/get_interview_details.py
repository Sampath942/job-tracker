from typing import Any

from sqlmodel import Session

from internal.models.interviews import Interview
from internal.repository.interview_repository import (
    count_interviews,
    list_interview_summaries,
)
from internal.schemas.interview_read import (
    InterviewListResponse,
    InterviewSummaryRead,
)


def to_interview_summary(row: Any) -> InterviewSummaryRead:
    # row is a result row from list_interview_summaries, with attributes
    # named after the selected column labels.
    return InterviewSummaryRead(
        id=row.id,
        company_name=row.company_name,
        status=row.status,
        date_of_interview=row.date_of_interview,
    )


def get_all_interview_details_service(
    session: Session, limit: int, offset: int
) -> InterviewListResponse:
    total = count_interviews(session)
    rows = list_interview_summaries(session, limit=limit, offset=offset)

    return InterviewListResponse(
        items=[to_interview_summary(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
