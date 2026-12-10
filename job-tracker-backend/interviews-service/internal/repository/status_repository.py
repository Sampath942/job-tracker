from sqlmodel import Session, select

from internal.models.status import STATUS_CODE_TO_ENUM, Status, StatusCode, StatusEnum


def get_or_create_status(session: Session, status: StatusEnum | StatusCode) -> Status:
    status_enum = (
        STATUS_CODE_TO_ENUM[status]
        if isinstance(status, StatusCode)
        else StatusEnum(status)
    )
    statement = select(Status).where(Status.name == status_enum)

    existing_status = session.exec(statement).first()
    if existing_status:
        return existing_status

    new_status = Status(name=status_enum)
    session.add(new_status)
    session.flush()
    return new_status
