from sqlmodel import Session, select

from internal.models.roletype import (
    ROLE_TYPE_CODE_TO_ENUM,
    RoleType,
    RoleTypeCode,
    RoleTypeEnum,
)


def get_or_create_roletype(
    session: Session, role_type: RoleTypeEnum | RoleTypeCode
) -> RoleType:
    roletype_enum = (
        ROLE_TYPE_CODE_TO_ENUM[role_type]
        if isinstance(role_type, RoleTypeCode)
        else RoleTypeEnum(role_type)
    )
    statement = select(RoleType).where(RoleType.name == roletype_enum)

    existing_roletype = session.exec(statement).first()
    if existing_roletype:
        return existing_roletype

    new_roletype = RoleType(name=roletype_enum)
    session.add(new_roletype)
    session.flush()
    return new_roletype
