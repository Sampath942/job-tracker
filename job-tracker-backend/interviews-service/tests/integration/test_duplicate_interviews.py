import pytest
from sqlmodel import Session, select

from internal.models.company import Company
from internal.models.interviews import Interview

URL = "/api/v1/interviews/duplicates"

ROW = {
    "company_name": "Company1",
    "role": "SDE1",
    "date_of_interview": "2026-10-20",
    "job_link": "https://example.com/Jobs/1",
}


def save(client, **overrides) -> int:
    response = client.post(
        "/api/v1/interviews", json={**ROW, "role_type": 2, "status": 4, **overrides}
    )
    assert response.status_code == 201
    return response.json()["id"]


def find_duplicates(client, *rows) -> list[dict]:
    response = client.post(URL, json={"interviews": list(rows)})
    assert response.status_code == 200
    return response.json()["duplicates"]


def test_lists_only_matching_rows_with_every_saved_match(client):
    first = save(client)
    second = save(client, status=1)

    duplicates = find_duplicates(client, {**ROW, "company_name": "Other"}, ROW)

    assert duplicates == [{"index": 1, "interview_ids": [first, second]}]


def test_ignores_case_of_names_and_outer_spaces(client):
    saved = save(client)

    duplicates = find_duplicates(
        client,
        {
            **ROW,
            "company_name": " COMPANY1 ",
            "role": "sde1 ",
            "job_link": f" {ROW['job_link']} ",
        },
    )

    assert duplicates == [{"index": 0, "interview_ids": [saved]}]


@pytest.mark.parametrize(
    "difference",
    [
        {"company_name": "Company2"},
        {"role": "SDE2"},
        {"date_of_interview": "2026-10-21"},
        {"date_of_interview": None},
        {"job_link": "https://example.com/Jobs/2"},
        {"job_link": "https://example.com/jobs/1"},
        {"job_link": None},
    ],
)
def test_one_different_field_is_not_a_duplicate(client, difference):
    save(client)

    assert find_duplicates(client, {**ROW, **difference}) == []


@pytest.mark.parametrize("saved_link", [None, "", " "])
@pytest.mark.parametrize("sent_link", [None, ""])
def test_blank_date_and_link_match_only_blanks(client, saved_link, sent_link):
    save(client)
    blank = save(client, date_of_interview=None, job_link=saved_link)

    duplicates = find_duplicates(
        client, {**ROW, "date_of_interview": None, "job_link": sent_link}
    )

    assert duplicates == [{"index": 0, "interview_ids": [blank]}]


def test_check_writes_nothing(client, get_test_engine):
    assert find_duplicates(client, ROW) == []

    with Session(get_test_engine) as session:
        assert session.exec(select(Interview)).all() == []
        assert session.exec(select(Company)).all() == []


def test_finds_a_bulk_import_that_was_already_saved(client):
    """The check a client makes before retrying an import with no response."""
    rows = [{**ROW, "role": f"Role {number}"} for number in range(3)]
    assert len(find_duplicates(client, *rows)) == 0

    response = client.post(
        "/api/v1/interviews/bulk",
        json={"interviews": [{**row, "role_type": 2, "status": 4} for row in rows]},
    )
    assert response.status_code == 201

    assert [match["index"] for match in find_duplicates(client, *rows)] == [0, 1, 2]


def test_invalid_row_returns_422(client):
    response = client.post(URL, json={"interviews": [ROW, {**ROW, "role": " "}]})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "interviews", 1, "role"]
