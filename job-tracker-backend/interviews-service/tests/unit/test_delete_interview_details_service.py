"""Unit tests for the delete-interview service.

The repository function is mocked, so no database is needed. The real query
and the cascades are covered by the integration tests.
"""

from unittest.mock import MagicMock

import pytest
from sqlmodel import Session

import internal.services.delete_interview_details as service_module
from internal.services.delete_interview_details import delete_interview_details_service
from internal.services.exceptions import InterviewNotFoundError


def test_deletes_the_interview_in_a_transaction(monkeypatch):
    session = MagicMock(spec=Session)
    delete_interview = MagicMock(return_value=True)
    monkeypatch.setattr(service_module, "delete_interview", delete_interview)

    delete_interview_details_service(session, 7)

    session.begin.assert_called_once_with()
    delete_interview.assert_called_once_with(session, 7)


def test_missing_interview_raises_not_found(monkeypatch):
    monkeypatch.setattr(
        service_module, "delete_interview", MagicMock(return_value=False)
    )

    with pytest.raises(InterviewNotFoundError) as error:
        delete_interview_details_service(MagicMock(spec=Session), 7)

    assert error.value.interview_id == 7
