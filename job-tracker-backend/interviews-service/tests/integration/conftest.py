"""Fixtures for integration tests that run against the PostgreSQL test database.

Everything here is created lazily inside fixtures, so importing this module
(e.g. during collection of ``pytest -m unit``) does not need ``DATABASE_URL``,
the ``.env`` file, or a running database.
"""

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine


@pytest.fixture(scope="session")
def get_test_engine() -> Generator[Engine, None, None]:
    test_database_url = os.getenv("DATABASE_URL")
    if not test_database_url:
        pytest.fail(
            "DATABASE_URL must point to the test database "
            "(job_tracker_test) to run integration tests."
        )

    engine = create_engine(test_database_url)
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_test_database(get_test_engine: Engine) -> Generator[None, None, None]:
    def clear_tables() -> None:
        # Delete child tables before parent tables.
        with get_test_engine.begin() as connection:
            for table in reversed(SQLModel.metadata.sorted_tables):
                connection.execute(table.delete())

    # Clean up data left by previous runs.
    clear_tables()

    yield

    # Clean up data created by this test.
    clear_tables()


@pytest.fixture
def client(get_test_engine: Engine) -> Generator[TestClient, None, None]:
    # Imported here because main -> routes -> database loads the app settings.
    from internal.config.config import settings
    from internal.database.databases import get_session
    from internal.security.api_key import API_KEY_HEADER
    from main import app

    def override_get_session() -> Generator[Session, None, None]:
        with Session(get_test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    try:
        headers = {API_KEY_HEADER: settings.api_key.get_secret_value()}
        with TestClient(app, headers=headers) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_session, None)
