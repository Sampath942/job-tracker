from sqlmodel import Session

from internal.repository.interview_repository import delete_interview
from internal.services.exceptions import InterviewNotFoundError


def delete_interview_details_service(session: Session, interview_id: int) -> None:
    # Company, role, status, role types and focus areas are shared lookup rows,
    # so they are kept even if no other interview uses them.
    with session.begin():
        if not delete_interview(session, interview_id):
            raise InterviewNotFoundError(interview_id)
