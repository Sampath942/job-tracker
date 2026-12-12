import datetime

import pytest
from pydantic import ValidationError

from internal.models.roletype import RoleTypeCode
from internal.models.status import StatusCode
from internal.schemas.interview_update import InterviewUpdate


def test_empty_body_sets_nothing():
    update = InterviewUpdate.model_validate({})

    assert update.model_fields_set == set()


def test_only_sent_fields_are_marked_as_set():
    update = InterviewUpdate.model_validate(
        {"company_name": "Stripe", "status": 2, "feedback": None}
    )

    assert update.model_fields_set == {"company_name", "status", "feedback"}
    assert update.status is StatusCode.INTERVIEWING
    assert update.feedback is None


def test_full_payload_is_parsed():
    update = InterviewUpdate.model_validate(
        {
            "company_name": "Stripe",
            "role": "SRE",
            "role_type": 3,
            "status": 4,
            "focus_areas": ["Go"],
            "job_link": "https://example.com/jobs/2",
            "date_of_interview": "2026-12-01",
            "question_answers": [{"question": "Q"}],
            "feedback": "Fine",
        }
    )

    assert update.role_type is RoleTypeCode.CONTRACT
    assert update.date_of_interview == datetime.date(2026, 12, 1)
    assert [(qa.question, qa.answer) for qa in update.question_answers or []] == [("Q", "")]


@pytest.mark.parametrize("field", ["job_link", "date_of_interview", "feedback"])
def test_nullable_fields_accept_null(field):
    update = InterviewUpdate.model_validate({field: None})

    assert field in update.model_fields_set
    assert getattr(update, field) is None


@pytest.mark.parametrize(
    "field",
    ["company_name", "role", "role_type", "status", "focus_areas", "question_answers"],
)
def test_required_fields_reject_null(field):
    with pytest.raises(ValidationError) as exc_info:
        InterviewUpdate.model_validate({field: None})

    assert {error["loc"] for error in exc_info.value.errors()} == {(field,)}


@pytest.mark.parametrize(
    "payload",
    [
        {"company_name": "   "},
        {"role": ""},
        {"focus_areas": ["Go", "  "]},
        {"question_answers": [{"question": " "}]},
    ],
    ids=[
        "blank_company",
        "blank_role",
        "blank_focus_area",
        "blank_question",
    ],
)
def test_invalid_values_are_rejected(payload):
    with pytest.raises(ValidationError):
        InterviewUpdate.model_validate(payload)


# --- status and role_type: integers 1 to 4 only ------------------------------

CODE_FIELDS = {"status": StatusCode, "role_type": RoleTypeCode}


@pytest.mark.parametrize("field", CODE_FIELDS)
@pytest.mark.parametrize("value", [1, 2, 3, 4])
def test_codes_accept_every_value_from_1_to_4(field, value):
    update = InterviewUpdate.model_validate({field: value})

    assert getattr(update, field) is CODE_FIELDS[field](value)


@pytest.mark.parametrize("field", CODE_FIELDS)
@pytest.mark.parametrize(
    "value",
    [0, 5, -1, 100, 2.0, 2.5, "2", "Applied", True, False, [2]],
    ids=[
        "zero",
        "five",
        "negative",
        "large",
        "whole_float",
        "fraction",
        "numeric_string",
        "name_string",
        "true",
        "false",
        "list",
    ],
)
def test_codes_reject_anything_but_integers_1_to_4(field, value):
    with pytest.raises(ValidationError) as exc_info:
        InterviewUpdate.model_validate({field: value})

    assert {error["loc"] for error in exc_info.value.errors()} == {(field,)}


@pytest.mark.parametrize("field", ["id", "company_id", "status_id", "questions"])
def test_ids_and_unknown_fields_are_rejected(field):
    with pytest.raises(ValidationError):
        InterviewUpdate.model_validate({field: 1})
