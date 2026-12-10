from enum import Enum, IntEnum
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import validates
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from internal.models.interviews import Interview


class StatusCode(IntEnum):
    APPLIED = 1
    INTERVIEWING = 2
    SELECTED = 3
    REJECTED = 4


class StatusEnum(str, Enum):
    APPLIED = "Applied"
    INTERVIEWING = "Interviewing"
    SELECTED = "Selected"
    REJECTED = "Rejected"


STATUS_CODE_TO_ENUM: dict[StatusCode, StatusEnum] = {
    StatusCode.APPLIED: StatusEnum.APPLIED,
    StatusCode.INTERVIEWING: StatusEnum.INTERVIEWING,
    StatusCode.SELECTED: StatusEnum.SELECTED,
    StatusCode.REJECTED: StatusEnum.REJECTED,
}


class Status(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: StatusEnum = Field(
        sa_column=sa.Column(
            sa.Enum(
                StatusEnum,
                name="statusenum",
                values_callable=lambda obj: [e.value for e in obj],
            ),
            unique=True,
            nullable=False,
        )
    )

    interviews: list["Interview"] = Relationship(back_populates="status")

    @validates("name")
    def validate_name(self, key: str, value: StatusEnum | StatusCode | str | int) -> StatusEnum:
        if isinstance(value, StatusEnum):
            return value
        if isinstance(value, StatusCode):
            return STATUS_CODE_TO_ENUM[value]
        if isinstance(value, int) and not isinstance(value, bool):
            return STATUS_CODE_TO_ENUM[StatusCode(value)]
        if isinstance(value, str):
            return StatusEnum(value)
        raise ValueError(f"Invalid status name: {value!r}")


import internal.models.interviews  # noqa: E402, F401
