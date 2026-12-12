import pytest
from sqlmodel import Session, func, select

from internal.models.company import Company
from internal.models.focusarea import FocusArea
from internal.models.interview_focusarea import InterviewFocusArea
from internal.models.interview_question_answer import InterviewQuestionAnswer

URL = "/api/v1/interviews"

BASE_PAYLOAD = {
    "company_name": "Google",
    "role": "Backend Developer",
    "role_type": 2,
    "status": 1,
}


def create_interview(client, **overrides) -> int:
    response = client.post(URL, json={**BASE_PAYLOAD, **overrides})
    assert response.status_code == 201
    return response.json()["id"]


def patch(client, interview_id: int, payload: dict):
    return client.patch(f"{URL}/{interview_id}", json=payload)


def get(client, interview_id: int) -> dict:
    response = client.get(f"{URL}/{interview_id}")
    assert response.status_code == 200
    return response.json()


def test_update_returns_the_updated_interview(client):
    interview_id = create_interview(client, feedback="Old")

    response = patch(client, interview_id, {"feedback": "New", "status": 3})

    assert response.status_code == 200
    body = response.json()
    assert body["feedback"] == "New"
    assert body["status"] == "Selected"
    # The response is the same as a fresh GET.
    assert body == get(client, interview_id)


def test_empty_update_changes_nothing(client):
    interview_id = create_interview(
        client, focus_areas=["Go"], question_answers=[{"question": "Q", "answer": "A"}]
    )
    before = get(client, interview_id)

    response = patch(client, interview_id, {})

    assert response.status_code == 200
    assert response.json() == before


def test_company_change_does_not_affect_other_interviews(client, get_test_engine):
    first = create_interview(client, company_name="Google")
    second = create_interview(client, company_name="Google")

    response = patch(client, first, {"company_name": "  Stripe "})

    assert response.status_code == 200
    assert get(client, first)["company_name"] == "stripe"
    assert get(client, second)["company_name"] == "google"
    with Session(get_test_engine) as session:
        names = set(session.exec(select(Company.name)).all())
    assert names == {"google", "stripe"}


def test_company_change_reuses_an_existing_company(client, get_test_engine):
    create_interview(client, company_name="Stripe")
    interview_id = create_interview(client, company_name="Google")

    patch(client, interview_id, {"company_name": "STRIPE"})

    with Session(get_test_engine) as session:
        stripe_rows = session.exec(
            select(func.count()).select_from(Company).where(Company.name == "stripe")
        ).one()
    assert stripe_rows == 1
    assert get(client, interview_id)["company_name"] == "stripe"


def test_role_role_type_and_status_change(client):
    interview_id = create_interview(client)

    body = patch(
        client, interview_id, {"role": "Site Reliability Engineer", "role_type": 4, "status": 4}
    ).json()

    assert body["role"] == "site reliability engineer"
    assert body["role_types"] == ["Internship"]
    assert body["status"] == "Rejected"


def test_role_type_and_status_accept_the_lowest_code(client):
    interview_id = create_interview(client, role_type=2, status=3)

    body = patch(client, interview_id, {"role_type": 1, "status": 1}).json()

    assert body["role_types"] == ["Part Time"]
    assert body["status"] == "Applied"


def test_focus_areas_are_replaced(client, get_test_engine):
    first = create_interview(client, focus_areas=["Go", "SQL"])
    second = create_interview(client, focus_areas=["Go"])

    body = patch(client, first, {"focus_areas": ["Golang", "sql", "Golang"]}).json()

    assert body["focus_areas"] == ["golang", "sql"]
    # The shared "go" row is untouched and still used by the other interview.
    assert get(client, second)["focus_areas"] == ["go"]
    with Session(get_test_engine) as session:
        names = set(session.exec(select(FocusArea.name)).all())
        first_links = session.exec(
            select(func.count())
            .select_from(InterviewFocusArea)
            .where(InterviewFocusArea.interview_id == first)
        ).one()
    assert names == {"go", "golang", "sql"}
    assert first_links == 2


def test_empty_focus_areas_clear_them(client):
    interview_id = create_interview(client, focus_areas=["Go", "SQL"])

    body = patch(client, interview_id, {"focus_areas": []}).json()

    assert body["focus_areas"] == []


def test_question_answers_are_replaced(client, get_test_engine):
    interview_id = create_interview(
        client,
        question_answers=[{"question": "Old 1", "answer": "A"}, {"question": "Old 2"}],
    )
    other_id = create_interview(client, question_answers=[{"question": "Other"}])

    body = patch(
        client,
        interview_id,
        {"question_answers": [{"question": "New", "answer": "B"}]},
    ).json()

    assert [(qa["question"], qa["answer"]) for qa in body["question_answers"]] == [
        ("New", "B")
    ]
    assert [qa["question"] for qa in get(client, other_id)["question_answers"]] == ["Other"]
    with Session(get_test_engine) as session:
        questions = set(session.exec(select(InterviewQuestionAnswer.question)).all())
    # The old pairs are deleted, not just unlinked.
    assert questions == {"New", "Other"}


def test_null_clears_nullable_fields(client):
    interview_id = create_interview(
        client,
        job_link="https://example.com/jobs/1",
        date_of_interview="2026-10-21",
        feedback="Good",
    )

    body = patch(
        client,
        interview_id,
        {"job_link": None, "date_of_interview": None, "feedback": None},
    ).json()

    assert (body["job_link"], body["date_of_interview"], body["feedback"]) == (None, None, None)


def test_fields_left_out_are_kept(client):
    interview_id = create_interview(
        client,
        company_name="Stripe",
        focus_areas=["Go"],
        question_answers=[{"question": "Q", "answer": "A"}],
        job_link="https://example.com/jobs/1",
    )
    before = get(client, interview_id)

    body = patch(client, interview_id, {"date_of_interview": "2026-12-01"}).json()

    assert body["date_of_interview"] == "2026-12-01"
    assert {**body, "date_of_interview": None} == {**before, "date_of_interview": None}


def test_missing_interview_returns_404(client):
    interview_id = create_interview(client)

    response = patch(client, interview_id + 1000, {"feedback": "x"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Interview not found"}


@pytest.mark.parametrize(
    "payload",
    [
        {"id": 99},
        {"company_id": 1},
        {"company_name": None},
        {"company_name": "  "},
        {"status": None},
        {"status": 9},
        {"focus_areas": None},
        {"focus_areas": [""]},
    ],
    ids=[
        "id",
        "company_id",
        "null_company",
        "blank_company",
        "null_status",
        "bad_status",
        "null_focus_areas",
        "blank_focus_area",
    ],
)
def test_invalid_update_returns_422_and_changes_nothing(client, payload):
    interview_id = create_interview(client, focus_areas=["Go"])
    before = get(client, interview_id)

    response = patch(client, interview_id, payload)

    assert response.status_code == 422
    assert get(client, interview_id) == before


@pytest.mark.parametrize("field", ["status", "role_type"])
@pytest.mark.parametrize(
    "value",
    [0, 5, -1, 2.0, "2", True, None],
    ids=["zero", "five", "negative", "whole_float", "numeric_string", "true", "null"],
)
def test_invalid_status_or_role_type_returns_422_and_changes_nothing(
    client, field, value
):
    interview_id = create_interview(client)
    before = get(client, interview_id)

    response = patch(client, interview_id, {field: value})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert get(client, interview_id) == before


def test_non_integer_id_returns_422(client):
    response = client.patch(f"{URL}/abc", json={"feedback": "x"})

    assert response.status_code == 422
