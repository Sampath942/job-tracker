import datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
import sqlalchemy as sa
from sqlmodel import Session, column, select

from internal.models.company import Company
from internal.models.focusarea import FocusArea
from internal.models.interview_question_answer import InterviewQuestionAnswer
from internal.models.interviews import Interview
from internal.models.role import Role
from internal.models.roletype import RoleType, RoleTypeEnum
from internal.models.status import Status, StatusEnum
import internal.services.add_interview_details as add_interview_details_service


def test_create_interview(client, get_test_engine):
    response = client.post(
        "/api/v1/interviews",
        json={
            "date_of_interview": "2026-10-21",
            "job_link": "https://example.com/jobs/123",
            "company_name": "Example Corp",
            "role": "Backend Developer",
            "role_type": 2,
            "status": 3,
            "focus_areas": ["Go", "PostgreSQL"],
            "questions": [
                "Explain database indexing",
                "Explain an issue you fixed in production",
            ],
            "answers": ["Indexes can accelerate lookups.", ""],
            "feedback": (
                "The interviewer asked about "
                "O'Reilly's database design."
            ),
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["id"] is not None

    with Session(get_test_engine) as session:
        interviews = session.exec(select(Interview)).all()

        assert len(interviews) == 1
        assert interviews[0].date_of_interview == datetime.date(2026, 10, 21)
        assert interviews[0].job_link == "https://example.com/jobs/123"
        assert (
            interviews[0].feedback
            == "The interviewer asked about O'Reilly's database design."
        )
        assert interviews[0].company is not None
        assert interviews[0].company.name == "example corp"
        assert interviews[0].role is not None
        assert interviews[0].role.name == "backend developer"
        assert interviews[0].status is not None
        assert interviews[0].status.name == StatusEnum.SELECTED
        assert [rt.name for rt in interviews[0].role_types] == [
            RoleTypeEnum.FULL_TIME
        ]
        assert {fa.name for fa in interviews[0].focus_areas} == {
            "go",
            "postgresql",
        }
        assert len(interviews[0].question_answers) == 2


def test_create_interview_missing_company_name(client):
    payload = {
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_missing_role(client):
    payload = {
        "company_name": "Google",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_missing_roletype(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Engineer",
        "status": 1,
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_missing_status(client):
    payload = {
        "company_name": "Google",
        "role_type": 2,
        "role": "Backend Engineer",
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_invalid_date_format(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "21-10-2026",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_impossible_date(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-02-30",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_company_name(client):
    payload = {
        "company_name": 123,
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_role(client):
    payload = {
        "company_name": "Google",
        "role": 123,
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_role_type(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 123,
        "status": 1,
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_status(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 123,
        "date_of_interview": "2026-10-21",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_focus_areas(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
        "focus_areas": "System Design",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_job_link(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
        "job_link": 123,
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_questions(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
        "questions": "Explain your projects",
        "answers": ["Golang based project"],
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_answers(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
        "questions": ["Explain your projects"],
        "answers": "Golang based project",
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_wrong_format_feedback(client):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
        "feedback": 123,
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422


def test_create_interview_rolls_back_on_mid_transaction_failure(
    client, monkeypatch, get_test_engine
):
    job_link = "https://example.com/jobs/rollback-test"

    def fail_association(*args, **kwargs):
        raise RuntimeError("Simulated database failure")

    monkeypatch.setattr(
        add_interview_details_service,
        "create_interview_focus_area",
        fail_association,
    )

    payload = {
        "date_of_interview": "2026-10-21",
        "job_link": job_link,
        "company_name": "Rollback Test Company",
        "role": "Rollback Test Engineer",
        "role_type": 2,
        "status": 1,
        "focus_areas": ["Rollback Test Focus"],
        "questions": [],
        "answers": [],
    }

    # TestClient normally re-raises unhandled application exceptions.
    with pytest.raises(RuntimeError, match="Simulated database failure"):
        client.post("/api/v1/interviews", json=payload)

    # Open a fresh session to verify what was actually committed.
    with Session(get_test_engine) as session:
        interview = session.exec(
            select(Interview).where(Interview.job_link == job_link)
        ).first()

        assert interview is None


def test_create_interview_case_sensitive(client, get_test_engine):
    response = client.post(
        "/api/v1/interviews",
        json={
            "company_name": "Google",
            "role": "Backend Developer",
            "role_type": 2,
            "status": 4,
            "date_of_interview": "2026-10-21",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["id"] is not None

    response = client.post(
        "/api/v1/interviews",
        json={
            "company_name": "GOOGLE",
            "role": "Backend Developer",
            "role_type": 2,
            "status": 4,
            "date_of_interview": "2026-10-21",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["id"] is not None

    with Session(get_test_engine) as session:
        companies = session.exec(
            select(Company).where(
                column("name").in_(["Google", "GOOGLE", "google"])
            )
        ).all()

        assert len(companies) == 1
        assert companies[0].name == "google"
        assert len(companies[0].interviews) == 2


def test_create_interview_feedback_with_sql_like_text(client, get_test_engine):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 4,
        "date_of_interview": "2026-10-21",
    }
    payload["feedback"] = "' OR '1'='1"

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 201
    with Session(get_test_engine) as session:
        interviews = session.exec(select(Interview)).all()

        assert len(interviews) == 1
        assert interviews[0].feedback == "' OR '1'='1"


@pytest.mark.parametrize(
    ("status_code", "expected_status", "roletype_code", "expected_roletype"),
    [
        (1, "Applied", 1, "Part Time"),
        (2, "Interviewing", 2, "Full Time"),
        (3, "Selected", 3, "Contract"),
        (4, "Rejected", 4, "Internship"),
    ],
)
def test_all_status_and_roletype_codes(
    client,
    get_test_engine,
    status_code,
    expected_status,
    roletype_code,
    expected_roletype,
):
    response = client.post(
        "/api/v1/interviews",
        json={
            "company_name": "Stripe",
            "role": "Platform Engineer",
            "role_type": roletype_code,
            "status": status_code,
            "date_of_interview": "2026-10-21",
        },
    )
    assert response.status_code == 201
    interview_id = response.json()["id"]

    with Session(get_test_engine) as session:
        interview = session.get(Interview, interview_id)
        assert interview is not None
        assert interview.status is not None
        assert interview.status.name == expected_status
        assert len(interview.role_types) == 1
        assert interview.role_types[0].name == expected_roletype


@pytest.mark.parametrize("bad_status", ["Applied", "Completed", "1", 0, 5, True])
def test_rejects_custom_or_invalid_status_input(client, bad_status):
    response = client.post(
        "/api/v1/interviews",
        json={
            "company_name": "Google",
            "role": "SWE",
            "role_type": 2,
            "status": bad_status,
            "date_of_interview": "2026-10-21",
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "bad_roletype", ["Full Time", "Full-time", "2", 0, 5, True]
)
def test_rejects_custom_or_invalid_roletype_input(client, bad_roletype):
    response = client.post(
        "/api/v1/interviews",
        json={
            "company_name": "Google",
            "role": "SWE",
            "role_type": bad_roletype,
            "status": 1,
            "date_of_interview": "2026-10-21",
        },
    )
    assert response.status_code == 422


def test_status_and_roletype_models_reject_custom_strings(get_test_engine):
    with pytest.raises(ValueError):
        Status(name="CustomStatus")

    with pytest.raises(ValueError):
        RoleType(name="Freelance")

    with get_test_engine.connect() as conn:
        with conn.begin() as trans:
            with pytest.raises(sa.exc.DataError):
                conn.execute(
                    sa.text("INSERT INTO status (name) VALUES ('CustomStatus')")
                )
            trans.rollback()


def test_interview_relationships_and_cascade_delete(client, get_test_engine):
    response = client.post(
        "/api/v1/interviews",
        json={
            "company_name": "Anthropic",
            "role": "Research Engineer",
            "role_type": 2,
            "status": 2,
            "date_of_interview": "2026-10-25",
            "focus_areas": ["Distributed Systems", "Python"],
            "questions": ["Describe consensus"],
            "answers": ["Raft and Paxos"],
            "feedback": "Great technical discussion",
        },
    )
    assert response.status_code == 201
    interview_id = response.json()["id"]

    with Session(get_test_engine) as session:
        interview = session.get(Interview, interview_id)
        assert interview is not None
        assert interview.company.interviews[0].id == interview_id
        assert interview.role.interviews[0].id == interview_id
        assert interview.status.interviews[0].id == interview_id
        assert interview.role_types[0].interviews[0].id == interview_id
        assert interview.focus_areas[0].interviews[0].id == interview_id
        assert interview.question_answers[0].interview.id == interview_id

        session.delete(interview)
        session.commit()

    with Session(get_test_engine) as session:
        assert session.get(Interview, interview_id) is None
        assert session.exec(select(InterviewQuestionAnswer)).all() == []
        # Parent lookup records remain intact
        assert len(session.exec(select(Company)).all()) == 1
        assert len(session.exec(select(Role)).all()) == 1
        assert len(session.exec(select(Status)).all()) == 1
        assert len(session.exec(select(RoleType)).all()) == 1
        assert len(session.exec(select(FocusArea)).all()) == 2
