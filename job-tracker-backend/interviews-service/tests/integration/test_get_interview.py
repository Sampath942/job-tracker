import pytest
from sqlalchemy import event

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


def test_get_interview_returns_every_detail(client):
    interview_id = create_interview(
        client,
        company_name="  Example Corp ",
        role=" Backend Developer ",
        role_type=3,
        status=2,
        date_of_interview="2026-10-21",
        job_link="https://example.com/jobs/123",
        focus_areas=["PostgreSQL", "Go"],
        question_answers=[
            {"question": "Explain database indexing", "answer": "B-trees"},
            {"question": "What is a goroutine?"},
        ],
        feedback="Great discussion",
    )

    response = client.get(f"{URL}/{interview_id}")

    assert response.status_code == 200
    body = response.json()
    question_answers = body.pop("question_answers")
    assert body == {
        "id": interview_id,
        "company_name": "example corp",
        "role": "backend developer",
        "role_types": ["Contract"],
        "status": "Interviewing",
        "focus_areas": ["go", "postgresql"],
        "job_link": "https://example.com/jobs/123",
        "date_of_interview": "2026-10-21",
        "feedback": "Great discussion",
    }
    # Question/answer ids are generated, so compare everything but the id,
    # and check they are returned in the order they were added.
    assert [(qa["question"], qa["answer"]) for qa in question_answers] == [
        ("Explain database indexing", "B-trees"),
        ("What is a goroutine?", ""),
    ]
    assert all(isinstance(qa["id"], int) for qa in question_answers)
    assert question_answers[0]["id"] < question_answers[1]["id"]


def test_get_interview_with_only_required_fields(client):
    interview_id = create_interview(client)

    body = client.get(f"{URL}/{interview_id}").json()

    assert body["focus_areas"] == []
    assert body["question_answers"] == []
    assert body["job_link"] is None
    assert body["date_of_interview"] is None
    assert body["feedback"] is None


def test_get_interview_returns_only_its_own_collections(client):
    first = create_interview(
        client,
        focus_areas=["Go"],
        question_answers=[{"question": "First Q", "answer": "A"}],
    )
    second = create_interview(
        client,
        company_name="Stripe",
        focus_areas=["SQL"],
        question_answers=[{"question": "Second Q", "answer": "B"}],
    )

    first_body = client.get(f"{URL}/{first}").json()
    second_body = client.get(f"{URL}/{second}").json()

    assert first_body["focus_areas"] == ["go"]
    assert [qa["question"] for qa in first_body["question_answers"]] == ["First Q"]
    assert second_body["company_name"] == "stripe"
    assert second_body["focus_areas"] == ["sql"]
    assert [qa["question"] for qa in second_body["question_answers"]] == ["Second Q"]


def test_get_interview_missing_id_returns_404(client):
    interview_id = create_interview(client)

    response = client.get(f"{URL}/{interview_id + 1000}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Interview not found"}


@pytest.mark.parametrize("interview_id", ["abc", "1.5"])
def test_get_interview_non_integer_id_returns_422(client, interview_id):
    response = client.get(f"{URL}/{interview_id}")

    assert response.status_code == 422


def test_get_interview_query_count_does_not_grow_with_children(client, get_test_engine):
    def count_queries(interview_id: int) -> int:
        statements: list[str] = []

        def record(conn, cursor, statement, *args):
            statements.append(statement)

        event.listen(get_test_engine, "before_cursor_execute", record)
        try:
            assert client.get(f"{URL}/{interview_id}").status_code == 200
        finally:
            event.remove(get_test_engine, "before_cursor_execute", record)
        return len(statements)

    small = create_interview(
        client,
        focus_areas=["Go"],
        question_answers=[{"question": "Q", "answer": "A"}],
    )
    large = create_interview(
        client,
        focus_areas=[f"Area {n}" for n in range(10)],
        question_answers=[{"question": f"Q{n}", "answer": "A"} for n in range(10)],
    )

    assert count_queries(large) == count_queries(small)
