from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session
from internal.services.add_bulk_interviews import add_bulk_interviews_service
from internal.services.add_interview_details import add_interview_details_service
from internal.services.delete_interview_details import delete_interview_details_service
from internal.services.exceptions import InterviewNotFoundError
from internal.services.find_duplicate_interviews import (
    find_duplicate_interviews_service,
)
from internal.services.get_interview_details import (
    get_all_interview_details_service,
    get_interview_details_service,
)
from internal.database.databases import get_session
from internal.schemas.interview_create import InterviewCreate, InterviewRead
from internal.schemas.interview_import import (
    DuplicateCheck,
    DuplicateCheckRead,
    InterviewBulkCreate,
    InterviewBulkRead,
)
from internal.schemas.interview_read import InterviewDetailRead, InterviewListResponse
from internal.schemas.interview_update import InterviewUpdate
from internal.services.update_interview_details import update_interview_details_service

router = APIRouter(prefix="/api/v1/interviews", tags=["interviews"])

@router.get("/")
def get_interview_details(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
) -> InterviewListResponse:
    return get_all_interview_details_service(session, limit=limit, offset=offset)

@router.get("/{interview_id}")
def get_interview(
    interview_id: int, session: Session = Depends(get_session)
) -> InterviewDetailRead:
    try:
        return get_interview_details_service(session, interview_id)
    except InterviewNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found"
        ) from error

@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
)
def add_interview_details(interview_create: InterviewCreate, session: Session = Depends(get_session)) -> InterviewRead:
    return add_interview_details_service(interview_create, session)

@router.post("/bulk", status_code=status.HTTP_201_CREATED)
def add_bulk_interviews(
    bulk_create: InterviewBulkCreate, session: Session = Depends(get_session)
) -> InterviewBulkRead:
    return add_bulk_interviews_service(session, bulk_create)

# POST only because the rows do not fit in a query string; it writes nothing.
@router.post("/duplicates")
def find_duplicate_interviews(
    duplicate_check: DuplicateCheck, session: Session = Depends(get_session)
) -> DuplicateCheckRead:
    return find_duplicate_interviews_service(session, duplicate_check)

@router.patch("/{interview_id}")
def update_interview_details(
    interview_id: int,
    interview_update: InterviewUpdate,
    session: Session = Depends(get_session),
) -> InterviewDetailRead:
    try:
        return update_interview_details_service(session, interview_id, interview_update)
    except InterviewNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found"
        ) from error

@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interview_details(
    interview_id: int, session: Session = Depends(get_session)
) -> None:
    try:
        delete_interview_details_service(session, interview_id)
    except InterviewNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found"
        ) from error

