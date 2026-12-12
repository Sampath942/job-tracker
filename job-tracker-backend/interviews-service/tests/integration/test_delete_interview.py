import pytest
from sqlmodel import Session, select

from internal.models.company import Company
from internal.models.focusarea import FocusArea
from internal.models.interview_focusarea import InterviewFocusArea
from internal.models.interview_question_answer import InterviewQuestionAnswer
from internal.models.interview_roletype import InterviewRoleType
from internal.models.role import Role
from internal.models.roletype import RoleType
from internal.models.status import Status

URL = "/api/v1/interviews"

PAYLOAD = {
    "company_name": "Google",
    "role": "Backend Developer",
    "role_type": 2,
    "status": 1,
    "focus_areas": ["Go", "SQL"],
    "question_answers": [{"question": "Q", "answer": "A"}],
}

CHILD_MODELS = (InterviewQuestionAnswer, InterviewRoleType, InterviewFocusArea)


def create_interview(client) -> int:
    response = client.post(URL, json=PAYLOAD)
    assert response.status_code == 201
    return response.json()["id"]


def test_delete_removes_the_interview(client):
    interview_id = create_interview(client)

    response = client.delete(f"{URL}/{interview_id}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"{URL}/{interview_id}").status_code == 404
    assert client.get(URL).json()["total"] == 0


def test_delete_removes_child_rows_and_keeps_shared_rows(client, get_test_engine):
    interview_id = create_interview(client)
    with Session(get_test_engine) as session:
        for model in CHILD_MODELS:
            assert session.exec(select(model)).all() != []

    assert client.delete(f"{URL}/{interview_id}").status_code == 204

    with Session(get_test_engine) as session:
        for model in CHILD_MODELS:
            assert session.exec(select(model)).all() == []
        for model in (Company, Role, Status, RoleType):
            assert len(session.exec(select(model)).all()) == 1
        assert len(session.exec(select(FocusArea)).all()) == 2


def test_delete_does_not_affect_other_interviews(client):
    first = create_interview(client)
    second = create_interview(client)
    before = client.get(f"{URL}/{second}").json()

    assert client.delete(f"{URL}/{first}").status_code == 204

    response = client.get(f"{URL}/{second}")
    assert response.status_code == 200
    assert response.json() == before


def test_delete_missing_id_returns_404(client):
    interview_id = create_interview(client)

    response = client.delete(f"{URL}/{interview_id + 1000}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Interview not found"}
    assert client.get(f"{URL}/{interview_id}").status_code == 200


def test_delete_twice_returns_404_the_second_time(client):
    interview_id = create_interview(client)

    assert client.delete(f"{URL}/{interview_id}").status_code == 204
    assert client.delete(f"{URL}/{interview_id}").status_code == 404


@pytest.mark.parametrize("interview_id", ["abc", "1.5"])
def test_delete_non_integer_id_returns_422(client, interview_id):
    assert client.delete(f"{URL}/{interview_id}").status_code == 422
