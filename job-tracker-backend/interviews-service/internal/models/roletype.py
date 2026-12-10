from enum import Enum, IntEnum
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import validates
from sqlmodel import Field, Relationship, SQLModel

from internal.models.interview_roletype import InterviewRoleType

if TYPE_CHECKING:
    from internal.models.interviews import Interview


class RoleTypeCode(IntEnum):
    PART_TIME = 1
    FULL_TIME = 2
    CONTRACT = 3
    INTERNSHIP = 4


class RoleTypeEnum(str, Enum):
    PART_TIME = "Part Time"
    FULL_TIME = "Full Time"
    CONTRACT = "Contract"
    INTERNSHIP = "Internship"


ROLE_TYPE_CODE_TO_ENUM: dict[RoleTypeCode, RoleTypeEnum] = {
    RoleTypeCode.PART_TIME: RoleTypeEnum.PART_TIME,
    RoleTypeCode.FULL_TIME: RoleTypeEnum.FULL_TIME,
    RoleTypeCode.CONTRACT: RoleTypeEnum.CONTRACT,
    RoleTypeCode.INTERNSHIP: RoleTypeEnum.INTERNSHIP,
}


class RoleType(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: RoleTypeEnum = Field(
        sa_column=sa.Column(
            sa.Enum(
                RoleTypeEnum,
                name="roletypeenum",
                values_callable=lambda obj: [e.value for e in obj],
            ),
            unique=True,
            nullable=False,
        )
    )

    interviews: list["Interview"] = Relationship(
        back_populates="role_types",
        link_model=InterviewRoleType,
    )

    @validates("name")
    def validate_name(self, key: str, value: RoleTypeEnum | RoleTypeCode | str | int) -> RoleTypeEnum:
        if isinstance(value, RoleTypeEnum):
            return value
        if isinstance(value, RoleTypeCode):
            return ROLE_TYPE_CODE_TO_ENUM[value]
        if isinstance(value, int) and not isinstance(value, bool):
            return ROLE_TYPE_CODE_TO_ENUM[RoleTypeCode(value)]
        if isinstance(value, str):
            return RoleTypeEnum(value)
        raise ValueError(f"Invalid role type name: {value!r}")


import internal.models.interviews  # noqa: E402, F401
