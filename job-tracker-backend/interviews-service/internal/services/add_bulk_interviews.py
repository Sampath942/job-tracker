from sqlmodel import Session

from internal.schemas.interview_import import InterviewBulkCreate, InterviewBulkRead
from internal.services.add_interview_details import LookupIds, insert_interview


def add_bulk_interviews_service(
    session: Session, bulk_data: InterviewBulkCreate
) -> InterviewBulkRead:
    lookup_ids = LookupIds()

    # One transaction for every row: if any insert fails, none are saved.
    with session.begin():
        for interview_data in bulk_data.interviews:
            insert_interview(session, interview_data, lookup_ids)

    return InterviewBulkRead(created=len(bulk_data.interviews))
