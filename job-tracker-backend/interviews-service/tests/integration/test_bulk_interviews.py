import pytest
from sqlmodel import Session, select

import internal.services.add_interview_details as add_interview_details
from internal.models.company import Company
from internal.models.focusarea import FocusArea
from internal.models.interview_focusarea import InterviewFocusArea
from internal.models.interviews import Interview
from internal.models.role import Role

URL = "/api/v1/interviews/bulk"


def make_row(**overrides) -> dict:
    return {
        "company_name": "Company1",
        "role": "SDE1",
        "role_type": 2,
        "status": 4,
        **overrides,
    }


def assert_nothing_saved(engine) -> None:
    with Session(engine) as session:
        for model in (Interview, Company, Role, FocusArea):
            assert session.exec(select(model)).all() == []


def test_bulk_create_saves_every_row_with_its_own_details(client, get_test_engine):
    rows = [
        make_row(
            date_of_interview="2026-10-20",
            job_link="https://example.com/1",
            focus_areas=["API Design", "Microservices"],
            question_answers=[{"question": "q1", "answer": "a1"}, {"question": "q2"}],
            feedback="Strong foundation, needs preparation.",
        ),
        make_row(
            company_name=" COMPANY1 ",
            role="SDE2",
            role_type=3,
            status=1,
            focus_areas=["api design"],
        ),
    ]

    response = client.post(URL, json={"interviews": rows})

    assert response.status_code == 201
    assert response.json() == {"created": 2}

    with Session(get_test_engine) as session:
        ids = session.exec(select(Interview.id).order_by(Interview.id)).all()
        # The two spellings share one lookup row.
        assert [c.name for c in session.exec(select(Company)).all()] == ["company1"]
        assert len(session.exec(select(FocusArea)).all()) == 2

    first, second = (client.get(f"/api/v1/interviews/{id_}").json() for id_ in ids)
    assert first["role"] == "sde1"
    assert first["date_of_interview"] == "2026-10-20"
    assert first["job_link"] == "https://example.com/1"
    assert first["feedback"] == "Strong foundation, needs preparation."
    assert set(first["focus_areas"]) == {"api design", "microservices"}
    assert [(qa["question"], qa["answer"]) for qa in first["question_answers"]] == [
        ("q1", "a1"),
        ("q2", ""),
    ]
    assert second["role"] == "sde2"
    assert second["date_of_interview"] is None
    assert second["focus_areas"] == ["api design"]
    assert second["question_answers"] == []


def test_one_invalid_row_saves_nothing_and_is_reported(client, get_test_engine):
    rows = [make_row(), make_row(company_name=" "), make_row()]

    response = client.post(URL, json={"interviews": rows})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [
        ["body", "interviews", 1, "company_name"]
    ]
    assert_nothing_saved(get_test_engine)


def test_failure_midway_rolls_back_the_earlier_rows(
    client, monkeypatch, get_test_engine
):
    original = add_interview_details.create_interview
    calls = {"count": 0}

    def fail_on_third_row(*args, **kwargs):
        calls["count"] += 1
        if calls["count"] == 3:
            raise RuntimeError("Simulated database failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(add_interview_details, "create_interview", fail_on_third_row)

    with pytest.raises(RuntimeError, match="Simulated database failure"):
        client.post(URL, json={"interviews": [make_row(focus_areas=["Go"])] * 4})

    assert calls["count"] == 3
    assert_nothing_saved(get_test_engine)


def test_truncated_body_saves_nothing(client, get_test_engine):
    response = client.post(
        URL,
        content='{"interviews": [{"company_name": "Company1", "role": "SDE1", "role_ty',
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 422
    assert_nothing_saved(get_test_engine)


def test_lookup_rows_are_fetched_once_per_import(client, monkeypatch):
    calls = []
    for name in (
        "get_or_create_company",
        "get_or_create_role",
        "get_or_create_status",
        "get_or_create_roletype",
        "get_or_create_focus_area",
    ):
        original = getattr(add_interview_details, name)

        def record(*args, _name=name, _original=original, **kwargs):
            calls.append(_name)
            return _original(*args, **kwargs)

        monkeypatch.setattr(add_interview_details, name, record)

    response = client.post(
        URL, json={"interviews": [make_row(focus_areas=["Go"])] * 10}
    )

    assert response.status_code == 201
    assert len(calls) == len(set(calls)) == 5


@pytest.mark.parametrize("bulk", [False, True])
def test_repeated_focus_areas_are_linked_once(client, get_test_engine, bulk):
    row = make_row(focus_areas=["Go", " go ", "SQL", "GO"])

    response = (
        client.post(URL, json={"interviews": [row]})
        if bulk
        else client.post("/api/v1/interviews", json=row)
    )

    assert response.status_code == 201
    with Session(get_test_engine) as session:
        assert len(session.exec(select(InterviewFocusArea)).all()) == 2
        names = session.exec(select(FocusArea.name)).all()
        assert sorted(names) == ["go", "sql"]
