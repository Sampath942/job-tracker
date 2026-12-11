import datetime

import pytest
from pydantic import ValidationError

from internal.models.roletype import RoleTypeCode
from internal.models.status import StatusCode
from internal.schemas.interview_create import InterviewCreate, QuestionAnswerCreate

VALID_PAYLOAD = {
    "company_name": "Google",
    "role": "Backend Developer",
    "role_type": 2,
    "status": 1,
}


def _error_locations(exc_info: pytest.ExceptionInfo[ValidationError]) -> set[tuple]:
    return {tuple(error["loc"]) for error in exc_info.value.errors()}


# --- InterviewCreate: required fields and defaults -------------------------


def test_minimal_payload_applies_defaults():
    interview = InterviewCreate.model_validate(VALID_PAYLOAD)

    assert interview.role_type is RoleTypeCode.FULL_TIME
    assert interview.status is StatusCode.APPLIED
    assert interview.focus_areas == []
    assert interview.question_answers == []
    assert interview.job_link is None
    assert interview.date_of_interview is None
    assert interview.feedback is None


def test_full_payload_is_parsed():
    interview = InterviewCreate.model_validate(
        {
            **VALID_PAYLOAD,
            "focus_areas": ["Go", "PostgreSQL"],
            "job_link": "https://example.com/jobs/1",
            "date_of_interview": "2026-10-21",
            "question_answers": [
                {"question": "Q1", "answer": "A1"},
                {"question": "Q2"},
            ],
            "feedback": "Good",
        }
    )

    assert interview.date_of_interview == datetime.date(2026, 10, 21)
    assert [(qa.question, qa.answer) for qa in interview.question_answers] == [
        ("Q1", "A1"),
        ("Q2", ""),
    ]


@pytest.mark.parametrize("missing", ["company_name", "role", "role_type", "status"])
def test_required_field_missing(missing):
    payload = {k: v for k, v in VALID_PAYLOAD.items() if k != missing}

    with pytest.raises(ValidationError) as exc_info:
        InterviewCreate.model_validate(payload)

    assert (missing,) in _error_locations(exc_info)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("company_name", 123),
        ("role", 123),
        ("job_link", 123),
        ("feedback", 123),
        ("focus_areas", "System Design"),
        ("focus_areas", [123]),
        ("date_of_interview", "21-10-2026"),
        ("date_of_interview", "2026-02-30"),
    ],
)
def test_wrong_field_type(field, value):
    with pytest.raises(ValidationError) as exc_info:
        InterviewCreate.model_validate({**VALID_PAYLOAD, field: value})

    assert any(loc[0] == field for loc in _error_locations(exc_info))


@pytest.mark.parametrize("blank", ["", " ", "\t\n"])
def test_blank_company_name_is_rejected(blank):
    with pytest.raises(ValidationError, match="Company name must not be empty") as exc_info:
        InterviewCreate.model_validate({**VALID_PAYLOAD, "company_name": blank})

    assert ("company_name",) in _error_locations(exc_info)


def test_company_name_is_not_modified_by_validation():
    interview = InterviewCreate.model_validate({**VALID_PAYLOAD, "company_name": "  Google  "})

    assert interview.company_name == "  Google  "


@pytest.mark.parametrize("blank", ["", " ", "\t\n"])
def test_blank_role_is_rejected(blank):
    with pytest.raises(ValidationError, match="Role must not be empty") as exc_info:
        InterviewCreate.model_validate({**VALID_PAYLOAD, "role": blank})

    assert ("role",) in _error_locations(exc_info)


@pytest.mark.parametrize(
    "focus_areas",
    [[""], [" "], ["Go", "\t\n"], ["", "PostgreSQL"]],
)
def test_blank_focus_area_is_rejected(focus_areas):
    with pytest.raises(
        ValidationError, match="Focus areas must not contain empty values"
    ) as exc_info:
        InterviewCreate.model_validate({**VALID_PAYLOAD, "focus_areas": focus_areas})

    assert ("focus_areas",) in _error_locations(exc_info)


def test_empty_focus_area_list_is_allowed():
    interview = InterviewCreate.model_validate({**VALID_PAYLOAD, "focus_areas": []})

    assert interview.focus_areas == []


@pytest.mark.parametrize("unknown_field", ["questions", "answers", "companyName"])
def test_unknown_fields_are_rejected(unknown_field):
    with pytest.raises(ValidationError) as exc_info:
        InterviewCreate.model_validate({**VALID_PAYLOAD, unknown_field: ["x"]})

    assert (unknown_field,) in _error_locations(exc_info)


# --- InterviewCreate: strict integer codes for role_type / status ----------


@pytest.mark.parametrize("field", ["role_type", "status"])
@pytest.mark.parametrize("code", [1, 2, 3, 4])
def test_valid_codes_are_accepted(field, code):
    interview = InterviewCreate.model_validate({**VALID_PAYLOAD, field: code})

    assert getattr(interview, field) == code


@pytest.mark.parametrize("field", ["role_type", "status"])
@pytest.mark.parametrize(
    "bad_value",
    [True, False, "1", "Full Time", 2.0, None, 0, 5, -1],
)
def test_invalid_codes_are_rejected(field, bad_value):
    with pytest.raises(ValidationError) as exc_info:
        InterviewCreate.model_validate({**VALID_PAYLOAD, field: bad_value})

    assert (field,) in _error_locations(exc_info)


# --- QuestionAnswerCreate -------------------------------------------------


def test_question_answer_defaults_answer_to_empty_string():
    assert QuestionAnswerCreate.model_validate({"question": "Q"}).answer == ""


def test_question_answer_keeps_values_unchanged():
    qa = QuestionAnswerCreate.model_validate(
        {"question": "  Explain indexing  ", "answer": "  B-trees  "}
    )

    assert qa.question == "  Explain indexing  "
    assert qa.answer == "  B-trees  "


@pytest.mark.parametrize("blank", ["", " ", "\t\n"])
def test_question_answer_rejects_blank_question(blank):
    with pytest.raises(ValidationError, match="Question must not be empty"):
        QuestionAnswerCreate.model_validate({"question": blank, "answer": "A"})


@pytest.mark.parametrize(
    "bad_pair",
    [
        {"answer": "A"},
        {"question": None, "answer": "A"},
        {"question": 123, "answer": "A"},
        {"question": "Q", "answer": None},
        {"question": "Q", "answer": 123},
        {"question": "Q", "answer": "A", "extra": "field"},
    ],
)
def test_question_answer_rejects_invalid_pair(bad_pair):
    with pytest.raises(ValidationError):
        QuestionAnswerCreate.model_validate(bad_pair)


@pytest.mark.parametrize(
    "bad_question_answers",
    [
        "Explain your projects",
        ["Explain your projects"],
        {"question": "Q", "answer": "A"},
    ],
)
def test_question_answers_must_be_list_of_objects(bad_question_answers):
    with pytest.raises(ValidationError) as exc_info:
        InterviewCreate.model_validate(
            {**VALID_PAYLOAD, "question_answers": bad_question_answers}
        )

    assert any(loc[0] == "question_answers" for loc in _error_locations(exc_info))


def test_one_invalid_pair_reports_its_index():
    with pytest.raises(ValidationError) as exc_info:
        InterviewCreate.model_validate(
            {
                **VALID_PAYLOAD,
                "question_answers": [
                    {"question": "Q1", "answer": "A1"},
                    {"question": "", "answer": "A2"},
                ],
            }
        )

    assert ("question_answers", 1, "question") in _error_locations(exc_info)
