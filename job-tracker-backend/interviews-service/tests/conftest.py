import os
from pathlib import Path

import pytest

# Set before any test imports the app, because environment variables win over
# the .env file: tests must not depend on a developer's settings, and must never
# reach their real database. Integration tests connect through DATABASE_URL.
os.environ["API_KEY"] = "test-api-key-0123456789-0123456789"
os.environ["POSTGRESQL_CONNECTION_STRING"] = (
    "postgresql+psycopg://unused:unused@localhost:1/unused"
)
os.environ["CORS_ALLOWED_ORIGINS"] = ""
os.environ["ENABLE_DOCS"] = "false"

TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark tests by folder so ``pytest -m unit`` / ``-m integration`` work."""
    for item in items:
        relative = Path(item.path).relative_to(TESTS_DIR)
        if relative.parts[0] == "unit":
            item.add_marker(pytest.mark.unit)
        elif relative.parts[0] == "integration":
            item.add_marker(pytest.mark.integration)
