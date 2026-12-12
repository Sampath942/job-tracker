from sqlmodel import Session

from internal.models.focusarea import FocusArea
from internal.models.interview_question_answer import InterviewQuestionAnswer
from internal.models.roletype import ROLE_TYPE_CODE_TO_ENUM
from internal.models.status import STATUS_CODE_TO_ENUM
from internal.repository.company_repository import get_or_create_company
from internal.repository.focus_area_repository import get_or_create_focus_area
from internal.repository.interview_repository import get_interview_with_details
from internal.repository.role_repository import get_or_create_role
from internal.repository.roletype_repository import get_or_create_roletype
from internal.repository.status_repository import get_or_create_status
from internal.schemas.interview_read import InterviewDetailRead
from internal.schemas.interview_update import InterviewUpdate
from internal.services.exceptions import InterviewNotFoundError
from internal.services.get_interview_details import to_interview_detail
from internal.services.normalize import to_lowercase

# Columns stored on the interview row itself; they are copied as sent,
# including null.
PLAIN_FIELDS = ("job_link", "date_of_interview", "feedback")


def update_interview_details_service(
    session: Session, interview_id: int, interview_update: InterviewUpdate
) -> InterviewDetailRead:
    with session.begin():
        interview = get_interview_with_details(session, interview_id)
        if interview is None:
            raise InterviewNotFoundError(interview_id)

        # Company, role, status, role types and focus areas are shared lookup
        # rows. A change points this interview at the row with the new name
        # (creating it if needed); the old row is never renamed, because other
        # interviews may still point at it.
        # The schema rejects null for these fields, so "not None" means
        # "sent in the request".
        if interview_update.company_name is not None:
            interview.company = get_or_create_company(
                session=session,
                company_name=to_lowercase(interview_update.company_name),
            )

        if interview_update.role is not None:
            interview.role = get_or_create_role(
                session=session,
                role=to_lowercase(interview_update.role),
            )

        if interview_update.status is not None:
            interview.status = get_or_create_status(
                session=session,
                status=STATUS_CODE_TO_ENUM[interview_update.status],
            )

        if interview_update.role_type is not None:
            # Assigning the relationship list makes SQLAlchemy add and remove
            # the interviewroletype link rows.
            interview.role_types = [
                get_or_create_roletype(
                    session=session,
                    role_type=ROLE_TYPE_CODE_TO_ENUM[interview_update.role_type],
                )
            ]

        if interview_update.focus_areas is not None:
            interview.focus_areas = replace_focus_areas(
                session, interview_update.focus_areas
            )

        if interview_update.question_answers is not None:
            # The relationship has delete-orphan cascade, so the pairs that
            # are no longer in the list are deleted.
            interview.question_answers = [
                InterviewQuestionAnswer(question=qa.question, answer=qa.answer)
                for qa in interview_update.question_answers
            ]

        # These may be sent as null to clear them, so check what was sent.
        for field in PLAIN_FIELDS:
            if field in interview_update.model_fields_set:
                setattr(interview, field, getattr(interview_update, field))

        # Flush so that new question/answer rows have ids, then build the
        # response while everything is still loaded (commit expires it).
        session.flush()
        response = to_interview_detail(interview)

    return response


def replace_focus_areas(session: Session, names: list[str]) -> list[FocusArea]:
    # Normalise first so "Go" and " go " count as the same focus area, and
    # keep the first occurrence only: there is no unique constraint on
    # (interview_id, focusarea_id) to stop a duplicate link row.
    unique_names = list(dict.fromkeys(to_lowercase(name) for name in names))
    return [
        get_or_create_focus_area(session=session, focus_area_name=name)
        for name in unique_names
    ]

