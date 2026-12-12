"""Unit tests for the get-interview services and their mappers.

Rows and models are built in memory and the repository functions are mocked,
so no database is needed. The real queries are covered by the integration
tests.
"""

import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlmodel import Session

import internal.services.get_interview_details as service_module
from internal.models.company import Company
from internal.models.focusarea import FocusArea
from internal.models.interview_question_answer import InterviewQuestionAnswer
from internal.models.interviews import Interview
from internal.models.role import Role
from internal.models.roletype import RoleType, RoleTypeEnum
from internal.models.status import Status, StatusEnum
from internal.schemas.interview_read import InterviewListResponse
from internal.services.exceptions import InterviewNotFoundError
from internal.services.get_interview_details import (
    get_all_interview_details_service,
    get_interview_details_service,
    to_interview_detail,
    to_interview_summary,
)


def make_summary_row(**overrides) -> SimpleNamespace:
    fields = {
        "id": 7,
        "company_name": "example corp",
        "status": StatusEnum.SELECTED,
        "date_of_interview": datetime.date(2026, 10, 21),
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


def test_to_interview_summary_maps_the_four_fields():
    summary = to_interview_summary(make_summary_row())

    assert summary.model_dump(mode="json") == {
        "id": 7,
        "company_name": "example corp",
        "status": "Selected",
        "date_of_interview": "2026-10-21",
    }


def test_to_interview_summary_without_date():
    summary = to_interview_summary(make_summary_row(date_of_interview=None))

    assert summary.date_of_interview is None


def make_interview(**overrides) -> Interview:
    fields = {
        "id": 7,
        "job_link": "https://example.com/jobs/7",
        "date_of_interview": datetime.date(2026, 10, 21),
        "feedback": "Went well",
        "company": Company(id=1, name="example corp"),
        "role": Role(id=2, name="backend developer"),
        "status": Status(id=3, name=StatusEnum.SELECTED),
        "role_types": [RoleType(id=4, name=RoleTypeEnum.FULL_TIME)],
        "focus_areas": [
            FocusArea(id=6, name="postgresql"),
            FocusArea(id=5, name="go"),
        ],
        "question_answers": [
            InterviewQuestionAnswer(id=11, interview_id=7, question="Second", answer=""),
            InterviewQuestionAnswer(id=10, interview_id=7, question="First", answer="A"),
        ],
    }
    fields.update(overrides)
    interview = Interview()
    for name, value in fields.items():
        setattr(interview, name, value)
    return interview

def test_service_returns_items_and_pagination_metadata(monkeypatch):
    session = MagicMock(spec=Session)
    count = MagicMock(return_value=25)
    list_ = MagicMock(return_value=[make_summary_row(id=1), make_summary_row(id=2)])
    monkeypatch.setattr(service_module, "count_interviews", count)
    monkeypatch.setattr(service_module, "list_interview_summaries", list_)

    result = get_all_interview_details_service(session, limit=2, offset=4)

    assert isinstance(result, InterviewListResponse)
    assert [item.id for item in result.items] == [1, 2]
    assert (result.total, result.limit, result.offset) == (25, 2, 4)
    count.assert_called_once_with(session)
    list_.assert_called_once_with(session, limit=2, offset=4)


def test_service_with_no_interviews_returns_empty_list(monkeypatch):
    monkeypatch.setattr(service_module, "count_interviews", MagicMock(return_value=0))
    monkeypatch.setattr(
        service_module, "list_interview_summaries", MagicMock(return_value=[])
    )

    result = get_all_interview_details_service(MagicMock(spec=Session), limit=20, offset=0)

    assert result.items == []
    assert result.total == 0


def test_to_interview_detail_maps_every_field_in_a_stable_order():
    detail = to_interview_detail(make_interview())

    assert detail.model_dump(mode="json") == {
        "id": 7,
        "company_name": "example corp",
        "role": "backend developer",
        "role_types": ["Full Time"],
        "status": "Selected",
        "focus_areas": ["go", "postgresql"],
        "job_link": "https://example.com/jobs/7",
        "date_of_interview": "2026-10-21",
        "feedback": "Went well",
        "question_answers": [
            {"id": 10, "question": "First", "answer": "A"},
            {"id": 11, "question": "Second", "answer": ""},
        ],
    }


def test_to_interview_detail_with_only_required_fields():
    detail = to_interview_detail(
        make_interview(
            job_link=None,
            date_of_interview=None,
            feedback=None,
            focus_areas=[],
            question_answers=[],
        )
    )

    assert detail.job_link is None
    assert detail.date_of_interview is None
    assert detail.feedback is None
    assert detail.focus_areas == []
    assert detail.question_answers == []


def test_get_interview_service_returns_the_mapped_interview(monkeypatch):
    session = MagicMock(spec=Session)
    get = MagicMock(return_value=make_interview())
    monkeypatch.setattr(service_module, "get_interview_with_details", get)

    result = get_interview_details_service(session, interview_id=7)

    assert result.id == 7
    assert result.company_name == "example corp"
    get.assert_called_once_with(session, 7)


def test_get_interview_service_raises_when_interview_is_missing(monkeypatch):
    monkeypatch.setattr(
        service_module, "get_interview_with_details", MagicMock(return_value=None)
    )

    with pytest.raises(InterviewNotFoundError) as excinfo:
        get_interview_details_service(MagicMock(spec=Session), interview_id=99)

    assert excinfo.value.interview_id == 99
