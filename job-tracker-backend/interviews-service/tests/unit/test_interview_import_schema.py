"""Unit tests for the bulk import and duplicate check request schemas.

The rules for one interview are covered by test_interview_create_schema.py.
"""

import pytest
from pydantic import ValidationError

from internal.schemas.interview_import import (
    MAX_IMPORT_ROWS,
    DuplicateCheck,
    InterviewBulkCreate,
)

INTERVIEW = {"company_name": "Google", "role": "SDE1", "role_type": 2, "status": 4}
CANDIDATE = {"company_name": "Google", "role": "SDE1"}

SCHEMAS = [
    pytest.param(InterviewBulkCreate, INTERVIEW, id="bulk"),
    pytest.param(DuplicateCheck, CANDIDATE, id="duplicates"),
]


@pytest.mark.parametrize(("schema", "row"), SCHEMAS)
@pytest.mark.parametrize("count", [1, MAX_IMPORT_ROWS])
def test_row_counts_within_limits_are_accepted(schema, row, count):
    assert len(schema.model_validate({"interviews": [row] * count}).interviews) == count


@pytest.mark.parametrize(("schema", "row"), SCHEMAS)
@pytest.mark.parametrize(
    ("count", "error_type"), [(0, "too_short"), (MAX_IMPORT_ROWS + 1, "too_long")]
)
def test_row_counts_outside_limits_are_rejected(schema, row, count, error_type):
    with pytest.raises(ValidationError) as error:
        schema.model_validate({"interviews": [row] * count})

    assert [e["type"] for e in error.value.errors()] == [error_type]


@pytest.mark.parametrize(("schema", "row"), SCHEMAS)
@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("company_name", "  "),
        ("role", ""),
        ("date_of_interview", "20/10/2026"),
        ("unknown", "x"),
    ],
)
def test_invalid_row_is_reported_by_position(schema, row, field, value):
    with pytest.raises(ValidationError) as error:
        schema.model_validate({"interviews": [row, {**row, field: value}]})

    assert [e["loc"] for e in error.value.errors()] == [("interviews", 1, field)]
