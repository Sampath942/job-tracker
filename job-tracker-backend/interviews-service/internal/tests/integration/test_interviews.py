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
            "question_answers": [
                {
                    "question": "Explain database indexing",
                    "answer": "Indexes can accelerate lookups.",
                },
                {
                    "question": "Explain an issue you fixed in production",
                    "answer": "",
                },
            ],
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
        assert sorted(
            (qa.question, qa.answer) for qa in interviews[0].question_answers
        ) == [
            ("Explain an issue you fixed in production", ""),
            ("Explain database indexing", "Indexes can accelerate lookups."),
        ]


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


@pytest.mark.parametrize(
    "bad_question_answers",
    [
        "Explain your projects",
        ["Explain your projects"],
        {"question": "Explain your projects", "answer": "Golang"},
        [{"question": 123, "answer": "Golang"}],
        [{"question": "Explain your projects", "answer": 123}],
        [{"question": "Explain your projects", "answer": None}],
        [{"question": None, "answer": "Golang"}],
    ],
)
def test_create_interview_wrong_format_question_answers(
    client, get_test_engine, bad_question_answers
):
    payload = {
        "company_name": "Google",
        "role": "Backend Developer",
        "role_type": 2,
        "status": 1,
        "date_of_interview": "2026-10-21",
        "question_answers": bad_question_answers,
    }

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 422
    with Session(get_test_engine) as session:
        assert session.exec(select(Interview)).all() == []
        assert session.exec(select(InterviewQuestionAnswer)).all() == []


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
        "question_answers": [],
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
            "question_answers": [
                {"question": "Describe consensus", "answer": "Raft and Paxos"}
            ],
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


QA_BASE_PAYLOAD = {
    "company_name": "Google",
    "role": "Backend Developer",
    "role_type": 2,
    "status": 2,
    "date_of_interview": "2026-10-21",
}


def _stored_question_answers(engine, interview_id):
    with Session(engine) as session:
        rows = session.exec(
            select(InterviewQuestionAnswer)
            .where(InterviewQuestionAnswer.interview_id == interview_id)
            .order_by(column("id"))
        ).all()
        return [(row.question, row.answer) for row in rows]


def test_create_interview_question_answers_keep_pairing_and_order(
    client, get_test_engine
):
    pairs = [
        ("Explain database indexing", "B-trees speed up lookups"),
        ("What is a deadlock?", "Two transactions waiting on each other"),
        ("Explain CAP theorem", "Consistency, availability, partition tolerance"),
    ]
    response = client.post(
        "/api/v1/interviews",
        json={
            **QA_BASE_PAYLOAD,
            "question_answers": [
                {"question": q, "answer": a} for q, a in pairs
            ],
        },
    )

    assert response.status_code == 201
    assert _stored_question_answers(get_test_engine, response.json()["id"]) == pairs


def test_create_interview_question_without_answer_defaults_to_empty(
    client, get_test_engine
):
    response = client.post(
        "/api/v1/interviews",
        json={
            **QA_BASE_PAYLOAD,
            "question_answers": [
                {"question": "Answered question", "answer": "My answer"},
                {"question": "Unanswered question"},
            ],
        },
    )

    assert response.status_code == 201
    assert _stored_question_answers(get_test_engine, response.json()["id"]) == [
        ("Answered question", "My answer"),
        ("Unanswered question", ""),
    ]


@pytest.mark.parametrize(
    "extra", [{}, {"question_answers": []}], ids=["omitted", "empty_list"]
)
def test_create_interview_without_question_answers(client, get_test_engine, extra):
    response = client.post("/api/v1/interviews", json={**QA_BASE_PAYLOAD, **extra})

    assert response.status_code == 201
    assert _stored_question_answers(get_test_engine, response.json()["id"]) == []


@pytest.mark.parametrize(
    "bad_pair",
    [
        {"answer": "Answer without a question"},
        {"question": "", "answer": "Empty question"},
        {"question": "   ", "answer": "Whitespace question"},
        {"question": "Q", "answer": "A", "unexpected": "field"},
    ],
    ids=["missing_question", "empty_question", "blank_question", "extra_key"],
)
def test_create_interview_rejects_invalid_question_answer_pair(
    client, get_test_engine, bad_pair
):
    response = client.post(
        "/api/v1/interviews",
        json={
            **QA_BASE_PAYLOAD,
            "question_answers": [
                {"question": "Valid question", "answer": "Valid answer"},
                bad_pair,
            ],
        },
    )

    assert response.status_code == 422
    # The whole request is rejected; the valid pair must not be stored either.
    with Session(get_test_engine) as session:
        assert session.exec(select(Interview)).all() == []
        assert session.exec(select(InterviewQuestionAnswer)).all() == []


@pytest.mark.parametrize(
    ("questions", "answers"),
    [
        (["q1", "q2", "q3"], ["a1"]),
        (["q1"], ["a1", "a2", "a3"]),
        (["q1", "q2"], []),
        (["q1"], ["a1"]),
    ],
)
def test_create_interview_rejects_legacy_questions_answers_fields(
    client, get_test_engine, questions, answers
):
    # The old parallel-list format silently dropped unmatched items.
    # It must now be rejected outright rather than ignored.
    response = client.post(
        "/api/v1/interviews",
        json={**QA_BASE_PAYLOAD, "questions": questions, "answers": answers},
    )

    assert response.status_code == 422
    with Session(get_test_engine) as session:
        assert session.exec(select(Interview)).all() == []
        assert session.exec(select(InterviewQuestionAnswer)).all() == []


def test_create_interview_question_answers_rolled_back_on_failure(
    client, monkeypatch, get_test_engine
):
    calls = {"count": 0}
    original = add_interview_details_service.create_interview_question_answer

    def fail_on_second_pair(*args, **kwargs):
        calls["count"] += 1
        if calls["count"] == 2:
            raise RuntimeError("Simulated question answer failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(
        add_interview_details_service,
        "create_interview_question_answer",
        fail_on_second_pair,
    )

    with pytest.raises(RuntimeError, match="Simulated question answer failure"):
        client.post(
            "/api/v1/interviews",
            json={
                **QA_BASE_PAYLOAD,
                "question_answers": [
                    {"question": "q1", "answer": "a1"},
                    {"question": "q2", "answer": "a2"},
                ],
            },
        )

    with Session(get_test_engine) as session:
        assert session.exec(select(Interview)).all() == []
        assert session.exec(select(InterviewQuestionAnswer)).all() == []


def test_create_interview_without_date_of_interview(client, get_test_engine):
    payload = {k: v for k, v in QA_BASE_PAYLOAD.items() if k != "date_of_interview"}

    response = client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 201
    with Session(get_test_engine) as session:
        interview = session.get(Interview, response.json()["id"])
        assert interview is not None
        assert interview.date_of_interview is None
