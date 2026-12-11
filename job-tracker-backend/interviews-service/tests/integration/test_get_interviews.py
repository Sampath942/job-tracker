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


def test_get_interviews_empty_database(client):
    response = client.get(URL)

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_get_interviews_returns_only_summary_fields(client):
    interview_id = create_interview(
        client,
        company_name="  Example Corp ",
        status=3,
        date_of_interview="2026-10-21",
        job_link="https://example.com/jobs/123",
        focus_areas=["PostgreSQL", "Go"],
        question_answers=[{"question": "Explain database indexing", "answer": "B-trees"}],
        feedback="Great discussion",
    )

    response = client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    # Exact match: the long fields and collections must not be in the list.
    assert body["items"] == [
        {
            "id": interview_id,
            "company_name": "example corp",
            "status": "Selected",
            "date_of_interview": "2026-10-21",
        }
    ]


def test_get_interviews_missing_date_is_null(client):
    create_interview(client)

    [item] = client.get(URL).json()["items"]

    assert item["date_of_interview"] is None


def test_get_interviews_keeps_company_and_status_with_the_right_interview(client):
    first = create_interview(client, company_name="Google", status=4)
    second = create_interview(client, company_name="Stripe", status=2)
    third = create_interview(client, company_name="Google", status=1)

    items = {item["id"]: item for item in client.get(URL).json()["items"]}

    assert (items[first]["company_name"], items[first]["status"]) == ("google", "Rejected")
    assert (items[second]["company_name"], items[second]["status"]) == ("stripe", "Interviewing")
    assert (items[third]["company_name"], items[third]["status"]) == ("google", "Applied")


def test_get_interviews_ordered_newest_first_with_undated_last(client):
    older = create_interview(client, date_of_interview="2026-01-10")
    undated = create_interview(client)
    newer = create_interview(client, date_of_interview="2026-11-05")
    same_day_later_id = create_interview(client, date_of_interview="2026-11-05")

    ids = [item["id"] for item in client.get(URL).json()["items"]]

    assert ids == [same_day_later_id, newer, older, undated]


def test_get_interviews_pagination(client):
    created = [
        create_interview(client, date_of_interview=f"2026-10-0{day}")
        for day in (1, 2, 3)
    ]

    first_page = client.get(URL, params={"limit": 2, "offset": 0}).json()
    second_page = client.get(URL, params={"limit": 2, "offset": 2}).json()

    assert first_page["total"] == second_page["total"] == 3
    assert (first_page["limit"], first_page["offset"]) == (2, 0)
    assert (second_page["limit"], second_page["offset"]) == (2, 2)
    first_ids = [item["id"] for item in first_page["items"]]
    second_ids = [item["id"] for item in second_page["items"]]
    assert first_ids == [created[2], created[1]]
    assert second_ids == [created[0]]


def test_get_interviews_offset_past_end_returns_empty_page(client):
    create_interview(client)

    body = client.get(URL, params={"offset": 10}).json()

    assert body["items"] == []
    assert body["total"] == 1


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"limit": "abc"}],
    ids=["limit_zero", "limit_too_large", "negative_offset", "non_integer_limit"],
)
def test_get_interviews_invalid_query_params_return_422(client, params):
    response = client.get(URL, params=params)

    assert response.status_code == 422


def test_get_interviews_query_count_does_not_grow_with_rows(client, get_test_engine):
    def count_queries() -> int:
        statements: list[str] = []

        def record(conn, cursor, statement, *args):
            statements.append(statement)

        event.listen(get_test_engine, "before_cursor_execute", record)
        try:
            assert client.get(URL).status_code == 200
        finally:
            event.remove(get_test_engine, "before_cursor_execute", record)
        return len(statements)

    full_interview = {
        "focus_areas": ["Go", "SQL"],
        "question_answers": [{"question": "Q", "answer": "A"}],
    }

    create_interview(client, **full_interview)
    queries_for_one = count_queries()

    for _ in range(9):
        create_interview(client, **full_interview)
    queries_for_ten = count_queries()

    assert queries_for_ten == queries_for_one
