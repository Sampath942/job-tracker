from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from internal.models.interviews import Interview


class Role(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(unique=True, nullable=False)

    interviews: list["Interview"] = Relationship(back_populates="role")


import internal.models.interviews  # noqa: E402, F401
