from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).parent


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark tests by folder so ``pytest -m unit`` / ``-m integration`` work."""
    for item in items:
        relative = Path(item.path).relative_to(TESTS_DIR)
        if relative.parts[0] == "unit":
            item.add_marker(pytest.mark.unit)
        elif relative.parts[0] == "integration":
            item.add_marker(pytest.mark.integration)
