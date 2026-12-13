from collections.abc import Collection, Sequence
from datetime import date

from sqlalchemy import Row
from sqlalchemy.orm import joinedload, selectinload
from sqlmodel import Session, col, delete, func, select

from internal.models.company import Company
from internal.models.interviews import Interview
from internal.models.role import Role
from internal.models.status import Status, StatusEnum

# Used by the single-interview endpoint (GET /{interview_id}), which returns
# every detail. Loads everything an interview response needs up front, so reading the
# relationships later does not trigger one lazy query per row (N+1).
# Many-to-one lookups are joined into the main query; collections are loaded
# with one extra "WHERE interview_id IN (...)" query each.
INTERVIEW_DETAIL_LOAD_OPTIONS = (
    joinedload(Interview.company),  # type: ignore[arg-type]
    joinedload(Interview.role),  # type: ignore[arg-type]
    joinedload(Interview.status),  # type: ignore[arg-type]
    selectinload(Interview.role_types),  # type: ignore[arg-type]
    selectinload(Interview.focus_areas),  # type: ignore[arg-type]
    selectinload(Interview.question_answers),  # type: ignore[arg-type]
)


def create_interview(session: Session, interview_data: dict) -> Interview:
    new_interview = Interview(**interview_data)
    session.add(new_interview)
    session.flush()
    return new_interview


def list_interview_summaries(
    session: Session, limit: int, offset: int
) -> Sequence[Row[tuple[int, str, StatusEnum, date | None]]]:
    # Selects only the columns the dashboard list shows, so the long text
    # fields and the collections are never read for the list.
    # Newest interviews first, undated ones last; id breaks ties so that
    # pages are stable and never overlap.
    statement = (
        select(
            col(Interview.id).label("id"),
            col(Company.name).label("company_name"),
            col(Status.name).label("status"),
            col(Interview.date_of_interview).label("date_of_interview"),
        )
        .join(Company, col(Interview.company_id) == col(Company.id))
        .join(Status, col(Interview.status_id) == col(Status.id))
        .order_by(
            col(Interview.date_of_interview).desc().nulls_last(),
            col(Interview.id).desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    return session.exec(statement).all()


def count_interviews(session: Session) -> int:
    statement = select(func.count()).select_from(Interview)
    return session.exec(statement).one()


def list_duplicate_keys(
    session: Session, company_names: Collection[str]
) -> Sequence[Row[tuple[int, str, str, date | None, str | None]]]:
    """Return the fields that identify a duplicate, for the given companies."""
    statement = (
        select(
            col(Interview.id).label("id"),
            col(Company.name).label("company_name"),
            col(Role.name).label("role"),
            col(Interview.date_of_interview).label("date_of_interview"),
            col(Interview.job_link).label("job_link"),
        )
        .join(Company, col(Interview.company_id) == col(Company.id))
        .join(Role, col(Interview.role_id) == col(Role.id))
        .where(col(Company.name).in_(company_names))
        .order_by(col(Interview.id))
    )
    return session.exec(statement).all()


def get_interview_with_details(session: Session, interview_id: int) -> Interview | None:
    statement = (
        select(Interview)
        .where(col(Interview.id) == interview_id)
        .options(*INTERVIEW_DETAIL_LOAD_OPTIONS)
    )
    return session.exec(statement).first()


def delete_interview(session: Session, interview_id: int) -> bool:
    """Delete the interview and return whether it existed."""
    # The foreign keys to interview are ON DELETE CASCADE, so the database also
    # removes the question/answer, role type and focus area link rows.
    statement = delete(Interview).where(col(Interview.id) == interview_id)
    return session.exec(statement).rowcount > 0
