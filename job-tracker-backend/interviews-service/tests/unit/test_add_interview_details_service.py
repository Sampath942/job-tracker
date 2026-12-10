"""Unit tests for the create-interview service.

The repository functions are replaced with mocks so these tests cover the
service's own logic (normalisation, code-to-enum mapping, orchestration and
the "ID was not generated" guards) without a database. Whether the
repositories actually persist data is covered by the integration tests.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, call

import pytest
from sqlmodel import Session

import internal.services.add_interview_details as service_module
from internal.models.roletype import RoleTypeEnum
from internal.models.status import StatusEnum
from internal.schemas.interview_create import InterviewCreate, InterviewRead
from internal.services.add_interview_details import (
    add_interview_details_service,
    to_lowercase,
)

INTERVIEW_ID = 42

REPOSITORY_RESULTS = {
    "get_or_create_company": SimpleNamespace(id=1),
    "get_or_create_role": SimpleNamespace(id=2),
    "get_or_create_status": SimpleNamespace(id=3),
    "create_interview": SimpleNamespace(id=INTERVIEW_ID),
    "get_or_create_roletype": SimpleNamespace(id=4),
    "create_interview_roletype": None,
    "get_or_create_focus_area": SimpleNamespace(id=5),
    "create_interview_focus_area": None,
    "create_interview_question_answer": None,
}


@pytest.fixture
def repos(monkeypatch) -> SimpleNamespace:
    mocks = {}
    for name, result in REPOSITORY_RESULTS.items():
        mocks[name] = MagicMock(name=name, return_value=result)
        monkeypatch.setattr(service_module, name, mocks[name])
    return SimpleNamespace(**mocks)


@pytest.fixture
def session() -> MagicMock:
    return MagicMock(spec=Session)


def make_interview(**overrides) -> InterviewCreate:
    payload = {
        "company_name": "  Example Corp ",
        "role": "Backend DEVELOPER",
        "role_type": 2,
        "status": 3,
        "date_of_interview": "2026-10-21",
        "job_link": "https://example.com/jobs/1",
        "feedback": "Went well",
    }
    payload.update(overrides)
    return InterviewCreate.model_validate(payload)


# --- to_lowercase ---------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Google", "google"),
        ("GOOGLE", "google"),
        ("  Google  ", "google"),
        ("\tBackend Developer\n", "backend developer"),
        ("already lower", "already lower"),
        ("", ""),
        ("   ", ""),
    ],
)
def test_to_lowercase(raw, expected):
    assert to_lowercase(raw) == expected


# --- happy path orchestration ---------------------------------------------


def test_returns_created_interview_id(repos, session):
    result = add_interview_details_service(make_interview(), session)

    assert result == InterviewRead(id=INTERVIEW_ID)


def test_runs_inside_a_single_transaction(repos, session):
    add_interview_details_service(make_interview(), session)

    session.begin.assert_called_once_with()
    session.begin.return_value.__enter__.assert_called_once()
    session.begin.return_value.__exit__.assert_called_once_with(None, None, None)


def test_normalises_company_and_role_names(repos, session):
    add_interview_details_service(make_interview(), session)

    repos.get_or_create_company.assert_called_once_with(
        session=session, company_name="example corp"
    )
    repos.get_or_create_role.assert_called_once_with(
        session=session, role="backend developer"
    )


@pytest.mark.parametrize(
    ("status_code", "expected_status"),
    [
        (1, StatusEnum.APPLIED),
        (2, StatusEnum.INTERVIEWING),
        (3, StatusEnum.SELECTED),
        (4, StatusEnum.REJECTED),
    ],
)
def test_maps_status_code_to_enum(repos, session, status_code, expected_status):
    add_interview_details_service(make_interview(status=status_code), session)

    repos.get_or_create_status.assert_called_once_with(
        session=session, status=expected_status
    )


@pytest.mark.parametrize(
    ("roletype_code", "expected_roletype"),
    [
        (1, RoleTypeEnum.PART_TIME),
        (2, RoleTypeEnum.FULL_TIME),
        (3, RoleTypeEnum.CONTRACT),
        (4, RoleTypeEnum.INTERNSHIP),
    ],
)
def test_maps_roletype_code_to_enum(
    repos, session, roletype_code, expected_roletype
):
    add_interview_details_service(make_interview(role_type=roletype_code), session)

    repos.get_or_create_roletype.assert_called_once_with(
        session=session, role_type=expected_roletype
    )
    repos.create_interview_roletype.assert_called_once_with(
        session=session, interview_id=INTERVIEW_ID, roletype_id=4
    )


def test_creates_interview_with_resolved_foreign_keys(repos, session):
    add_interview_details_service(make_interview(), session)

    repos.create_interview.assert_called_once()
    interview_data = repos.create_interview.call_args.kwargs["interview_data"]
    assert interview_data == {
        "date_of_interview": make_interview().date_of_interview,
        "job_link": "https://example.com/jobs/1",
        "company_id": 1,
        "role_id": 2,
        "status_id": 3,
        "feedback": "Went well",
    }


def test_normalises_and_links_each_focus_area(repos, session):
    add_interview_details_service(
        make_interview(focus_areas=["  Go ", "PostgreSQL"]), session
    )

    assert repos.get_or_create_focus_area.call_args_list == [
        call(session=session, focus_area_name="go"),
        call(session=session, focus_area_name="postgresql"),
    ]
    assert repos.create_interview_focus_area.call_args_list == [
        call(session=session, interview_id=INTERVIEW_ID, focus_area_id=5),
        call(session=session, interview_id=INTERVIEW_ID, focus_area_id=5),
    ]


def test_creates_one_row_per_question_answer_pair_in_order(repos, session):
    add_interview_details_service(
        make_interview(
            question_answers=[
                {"question": "Q1", "answer": "A1"},
                {"question": "Q2"},
                {"question": "Q3", "answer": "A3"},
            ]
        ),
        session,
    )

    assert repos.create_interview_question_answer.call_args_list == [
        call(session=session, interview_id=INTERVIEW_ID, question="Q1", answer="A1"),
        call(session=session, interview_id=INTERVIEW_ID, question="Q2", answer=""),
        call(session=session, interview_id=INTERVIEW_ID, question="Q3", answer="A3"),
    ]


def test_no_focus_areas_or_question_answers(repos, session):
    add_interview_details_service(make_interview(), session)

    repos.get_or_create_focus_area.assert_not_called()
    repos.create_interview_focus_area.assert_not_called()
    repos.create_interview_question_answer.assert_not_called()


# --- "ID was not generated" guards ----------------------------------------


@pytest.mark.parametrize(
    ("repository", "message", "not_called_after"),
    [
        ("get_or_create_company", "Company ID", "get_or_create_role"),
        ("get_or_create_role", "Role ID", "get_or_create_status"),
        ("get_or_create_status", "Status ID", "create_interview"),
        ("create_interview", "Interview ID", "get_or_create_roletype"),
        ("get_or_create_roletype", "Role Type ID", "create_interview_roletype"),
        ("get_or_create_focus_area", "Focus Area ID", "create_interview_focus_area"),
    ],
)
def test_missing_generated_id_raises_and_stops(
    repos, session, repository, message, not_called_after
):
    getattr(repos, repository).return_value = SimpleNamespace(id=None)
    interview = make_interview(
        focus_areas=["Go"],
        question_answers=[{"question": "Q1", "answer": "A1"}],
    )

    with pytest.raises(RuntimeError, match=f"{message} was not generated"):
        add_interview_details_service(interview, session)

    getattr(repos, not_called_after).assert_not_called()
    repos.create_interview_question_answer.assert_not_called()

    # The error must propagate through the transaction so it is rolled back.
    exit_args = session.begin.return_value.__exit__.call_args.args
    assert exit_args[0] is RuntimeError


def test_repository_error_propagates_through_transaction(repos, session):
    repos.create_interview_question_answer.side_effect = ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        add_interview_details_service(
            make_interview(question_answers=[{"question": "Q1"}]), session
        )

    exit_args = session.begin.return_value.__exit__.call_args.args
    assert exit_args[0] is ValueError
