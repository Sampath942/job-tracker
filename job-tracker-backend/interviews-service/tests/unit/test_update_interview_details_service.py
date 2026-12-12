"""Unit tests for the update-interview service.

The repository functions are mocked and the interview is built in memory, so
no database is needed. The real queries are covered by the integration tests.
"""

import datetime
from unittest.mock import MagicMock

import pytest
from sqlmodel import Session

import internal.services.update_interview_details as service_module
from internal.models.company import Company
from internal.models.focusarea import FocusArea
from internal.models.interview_question_answer import InterviewQuestionAnswer
from internal.models.interviews import Interview
from internal.models.role import Role
from internal.models.roletype import RoleType, RoleTypeEnum
from internal.models.status import Status, StatusEnum
from internal.schemas.interview_update import InterviewUpdate
from internal.services.exceptions import InterviewNotFoundError
from internal.services.update_interview_details import (
    replace_focus_areas,
    update_interview_details_service,
)


def make_interview() -> Interview:
    interview = Interview()
    fields = {
        "id": 7,
        "job_link": "https://example.com/jobs/7",
        "date_of_interview": datetime.date(2026, 10, 21),
        "feedback": "Went well",
        "company": Company(id=1, name="google"),
        "role": Role(id=2, name="backend developer"),
        "status": Status(id=3, name=StatusEnum.APPLIED),
        "role_types": [RoleType(id=4, name=RoleTypeEnum.FULL_TIME)],
        "focus_areas": [FocusArea(id=5, name="go")],
        "question_answers": [
            InterviewQuestionAnswer(id=10, interview_id=7, question="Q", answer="A")
        ],
    }
    for name, value in fields.items():
        setattr(interview, name, value)
    return interview


@pytest.fixture
def repo(monkeypatch):
    """Mock every repository call the service makes."""
    interview = make_interview()
    mocks = {
        "get_interview_with_details": MagicMock(return_value=interview),
        "get_or_create_company": MagicMock(
            side_effect=lambda session, company_name: Company(id=100, name=company_name)
        ),
        "get_or_create_role": MagicMock(
            side_effect=lambda session, role: Role(id=101, name=role)
        ),
        "get_or_create_status": MagicMock(
            side_effect=lambda session, status: Status(id=102, name=status)
        ),
        "get_or_create_roletype": MagicMock(
            side_effect=lambda session, role_type: RoleType(id=103, name=role_type)
        ),
        "get_or_create_focus_area": MagicMock(
            side_effect=lambda session, focus_area_name: FocusArea(name=focus_area_name)
        ),
    }
    for name, mock in mocks.items():
        monkeypatch.setattr(service_module, name, mock)
    return interview, mocks


def update(payload: dict, session: Session | None = None):
    return update_interview_details_service(
        session or MagicMock(spec=Session), 7, InterviewUpdate.model_validate(payload)
    )


def test_empty_update_changes_nothing(repo):
    interview, mocks = repo

    result = update({})

    assert result.company_name == "google"
    assert result.focus_areas == ["go"]
    assert result.feedback == "Went well"
    for name, mock in mocks.items():
        if name != "get_interview_with_details":
            mock.assert_not_called()


def test_company_name_change_points_to_another_company(repo):
    interview, mocks = repo
    old_company = interview.company

    result = update({"company_name": "  Stripe "})

    mocks["get_or_create_company"].assert_called_once()
    assert mocks["get_or_create_company"].call_args.kwargs["company_name"] == "stripe"
    assert interview.company is not old_company
    # The shared row is never renamed.
    assert old_company.name == "google"
    assert result.company_name == "stripe"


def test_role_status_and_role_type_change(repo):
    _, mocks = repo

    result = update({"role": "SRE", "status": 4, "role_type": 1})

    assert result.role == "sre"
    assert result.status is StatusEnum.REJECTED
    assert result.role_types == [RoleTypeEnum.PART_TIME]


def test_focus_areas_are_replaced_without_renaming_the_old_ones(repo):
    interview, _ = repo
    old_focus_area = interview.focus_areas[0]

    result = update({"focus_areas": ["Golang", "SQL"]})

    assert result.focus_areas == ["golang", "sql"]
    assert old_focus_area.name == "go"


def test_question_answers_are_replaced(repo):
    interview, _ = repo
    session = MagicMock(spec=Session)

    def flush():
        # Stand in for the database assigning ids to the new rows.
        for new_id, qa in enumerate(interview.question_answers, start=20):
            qa.id = qa.id or new_id

    session.flush.side_effect = flush

    result = update({"question_answers": [{"question": "New", "answer": "B"}]}, session)

    assert [(qa.question, qa.answer) for qa in interview.question_answers] == [
        ("New", "B")
    ]
    assert [qa.model_dump() for qa in result.question_answers] == [
        {"id": 20, "question": "New", "answer": "B"}
    ]


def test_empty_lists_clear_collections(repo):
    result = update({"focus_areas": [], "question_answers": []})

    assert result.focus_areas == []
    assert result.question_answers == []


def test_null_clears_nullable_fields(repo):
    result = update({"job_link": None, "date_of_interview": None, "feedback": None})

    assert (result.job_link, result.date_of_interview, result.feedback) == (None, None, None)


def test_fields_left_out_are_kept(repo):
    result = update({"feedback": "Updated"})

    assert result.feedback == "Updated"
    assert result.job_link == "https://example.com/jobs/7"
    assert result.date_of_interview == datetime.date(2026, 10, 21)


def test_missing_interview_raises(repo):
    _, mocks = repo
    mocks["get_interview_with_details"].return_value = None

    with pytest.raises(InterviewNotFoundError) as excinfo:
        update({"feedback": "x"})

    assert excinfo.value.interview_id == 7
    mocks["get_or_create_company"].assert_not_called()


def test_replace_focus_areas_normalises_and_removes_duplicates(repo):
    _, mocks = repo

    result = replace_focus_areas(MagicMock(spec=Session), ["Go", " go ", "SQL", "GO"])

    assert [focus_area.name for focus_area in result] == ["go", "sql"]
    assert mocks["get_or_create_focus_area"].call_count == 2
