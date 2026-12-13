from collections import defaultdict
from datetime import date

from sqlmodel import Session

from internal.repository.interview_repository import list_duplicate_keys
from internal.schemas.interview_import import (
    DuplicateCheck,
    DuplicateCheckRead,
    DuplicateMatch,
)
from internal.services.normalize import to_lowercase

DuplicateKey = tuple[str, str, date | None, str]


def find_duplicate_interviews_service(
    session: Session, duplicate_check: DuplicateCheck
) -> DuplicateCheckRead:
    """Find the rows whose company, role, date and link all match a saved interview.

    This is only a warning for the user: two real interviews can share all
    four, so creating interviews does not reject duplicates.
    """
    row_keys = [
        to_duplicate_key(
            row.company_name, row.role, row.date_of_interview, row.job_link
        )
        for row in duplicate_check.interviews
    ]

    saved_ids: defaultdict[DuplicateKey, list[int]] = defaultdict(list)
    for saved in list_duplicate_keys(session, {key[0] for key in row_keys}):
        key = to_duplicate_key(
            saved.company_name, saved.role, saved.date_of_interview, saved.job_link
        )
        saved_ids[key].append(saved.id)

    return DuplicateCheckRead(
        duplicates=[
            DuplicateMatch(index=index, interview_ids=saved_ids[key])
            for index, key in enumerate(row_keys)
            if key in saved_ids
        ]
    )


def to_duplicate_key(
    company_name: str, role: str, date_of_interview: date | None, job_link: str | None
) -> DuplicateKey:
    # Links are stored as sent, so a missing link may be null or blank. Their
    # case is kept, because paths in URLs are case-sensitive.
    return (
        to_lowercase(company_name),
        to_lowercase(role),
        date_of_interview,
        (job_link or "").strip(),
    )
