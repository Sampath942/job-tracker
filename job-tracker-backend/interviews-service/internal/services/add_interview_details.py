from collections.abc import Callable

from sqlmodel import Session

from internal.models.roletype import ROLE_TYPE_CODE_TO_ENUM
from internal.models.status import STATUS_CODE_TO_ENUM
from internal.repository.company_repository import get_or_create_company
from internal.repository.focus_area_repository import get_or_create_focus_area
from internal.repository.interview_focus_area_repository import (
    create_interview_focus_area,
)
from internal.repository.interview_question_answer_repository import (
    create_interview_question_answer,
)
from internal.repository.interview_repository import create_interview
from internal.repository.interview_roletype_repository import create_interview_roletype
from internal.repository.role_repository import get_or_create_role
from internal.repository.roletype_repository import get_or_create_roletype
from internal.repository.status_repository import get_or_create_status
from internal.schemas.interview_create import InterviewCreate, InterviewRead
from internal.services.normalize import to_lowercase, unique_lowercase


class LookupIds:
    """Ids of the shared lookup rows, each fetched or created at most once.

    A bulk import repeats the same few companies, roles and focus areas, so
    remembering their ids saves several queries per interview. Use one instance
    per transaction: ids of rows created in it are invalid after a rollback.
    """

    def __init__(self) -> None:
        self._ids: dict[tuple[str, str], int] = {}

    def get(self, label: str, name: str, fetch: Callable[[], int | None]) -> int:
        key = (label, name)
        if key not in self._ids:
            lookup_id = fetch()
            if lookup_id is None:
                raise RuntimeError(f"{label} ID was not generated after insertion")
            self._ids[key] = lookup_id
        return self._ids[key]


def add_interview_details_service(
    interview_data: InterviewCreate, session: Session
) -> InterviewRead:
    with session.begin():
        interview_id = insert_interview(session, interview_data, LookupIds())

    return InterviewRead(id=interview_id)


def insert_interview(
    session: Session, interview_data: InterviewCreate, lookup_ids: LookupIds
) -> int:
    """Insert one interview with all its details and return its id.

    The caller owns the transaction, so that a bulk import can insert many
    interviews and commit or roll back all of them together.
    """
    company_name = to_lowercase(interview_data.company_name)
    role_name = to_lowercase(interview_data.role)
    status_enum = STATUS_CODE_TO_ENUM[interview_data.status]
    roletype_enum = ROLE_TYPE_CODE_TO_ENUM[interview_data.role_type]

    company_id = lookup_ids.get(
        "Company",
        company_name,
        lambda: get_or_create_company(session=session, company_name=company_name).id,
    )
    role_id = lookup_ids.get(
        "Role",
        role_name,
        lambda: get_or_create_role(session=session, role=role_name).id,
    )
    status_id = lookup_ids.get(
        "Status",
        status_enum.value,
        lambda: get_or_create_status(session=session, status=status_enum).id,
    )

    interview = create_interview(
        session=session,
        interview_data={
            "date_of_interview": interview_data.date_of_interview,
            "job_link": interview_data.job_link,
            "company_id": company_id,
            "role_id": role_id,
            "status_id": status_id,
            "feedback": interview_data.feedback,
        },
    )

    if interview.id is None:
        raise RuntimeError("Interview ID was not generated after insertion")

    roletype_id = lookup_ids.get(
        "Role Type",
        roletype_enum.value,
        lambda: get_or_create_roletype(session=session, role_type=roletype_enum).id,
    )
    create_interview_roletype(
        session=session,
        interview_id=interview.id,
        roletype_id=roletype_id,
    )

    for focus_area in unique_lowercase(interview_data.focus_areas):
        focus_area_id = lookup_ids.get(
            "Focus Area",
            focus_area,
            lambda: get_or_create_focus_area(
                session=session, focus_area_name=focus_area
            ).id,
        )
        create_interview_focus_area(
            session=session,
            interview_id=interview.id,
            focus_area_id=focus_area_id,
        )

    for question_answer in interview_data.question_answers:
        create_interview_question_answer(
            session=session,
            interview_id=interview.id,
            question=question_answer.question,
            answer=question_answer.answer,
        )

    return interview.id
