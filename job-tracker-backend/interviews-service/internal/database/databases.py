
from collections.abc import Generator

from sqlmodel import Session, create_engine

from internal.config.config import settings


engine = create_engine(
    settings.postgresql_connection_string,
    pool_pre_ping=True,
    # Fail a request instead of hanging when the database is unreachable.
    connect_args={"connect_timeout": 10},
    # Keep interview details out of the error logs.
    hide_parameters=True,
)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
