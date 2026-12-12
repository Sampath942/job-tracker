from typing import Any

from sqlmodel import Session

from internal.models.interviews import Interview
from internal.repository.interview_repository import (
    count_interviews,
    get_interview_with_details,
    list_interview_summaries,
)
from internal.schemas.interview_read import (
    InterviewDetailRead,
    InterviewListResponse,
    InterviewSummaryRead,
    QuestionAnswerRead,
)
from internal.services.exceptions import InterviewNotFoundError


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


def to_interview_detail(interview: Interview) -> InterviewDetailRead:
    # The relationships are loaded up front by the repository query. The
    # collections come back in no particular order from the database, so they
    # are sorted here to keep the response stable: question/answer pairs in
    # the order they were added, names alphabetically.
    if (
        interview.id is None
        or interview.company is None
        or interview.role is None
        or interview.status is None
    ):
        raise RuntimeError("Interview is missing its id, company, role or status")

    return InterviewDetailRead(
        id=interview.id,
        company_name=interview.company.name,
        role=interview.role.name,
        role_types=sorted(role_type.name for role_type in interview.role_types),
        status=interview.status.name,
        focus_areas=sorted(focus_area.name for focus_area in interview.focus_areas),
        job_link=interview.job_link,
        date_of_interview=interview.date_of_interview,
        feedback=interview.feedback,
        question_answers=[
            QuestionAnswerRead(id=qa.id, question=qa.question, answer=qa.answer)
            for qa in sorted(interview.question_answers, key=lambda qa: qa.id or 0)
        ],
    )


def get_interview_details_service(
    session: Session, interview_id: int
) -> InterviewDetailRead:
    interview = get_interview_with_details(session, interview_id)
    if interview is None:
        raise InterviewNotFoundError(interview_id)
    return to_interview_detail(interview)
