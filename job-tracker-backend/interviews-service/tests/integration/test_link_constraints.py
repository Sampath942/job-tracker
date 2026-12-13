import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from internal.models.interview_focusarea import InterviewFocusArea
from internal.models.interview_roletype import InterviewRoleType


@pytest.mark.parametrize(
    ("link_model", "lookup_column", "constraint"),
    [
        (
            InterviewFocusArea,
            "focusarea_id",
            "uq_interviewfocusarea_interview_id_focusarea_id",
        ),
        (
            InterviewRoleType,
            "roletype_id",
            "uq_interviewroletype_interview_id_roletype_id",
        ),
    ],
)
def test_database_rejects_a_repeated_link(
    client, get_test_engine, link_model, lookup_column, constraint
):
    response = client.post(
        "/api/v1/interviews",
        json={
            "company_name": "Company1",
            "role": "SDE1",
            "role_type": 2,
            "status": 4,
            "focus_areas": ["Go"],
        },
    )
    assert response.status_code == 201

    # Insert directly, because the services never send a repeated link.
    with Session(get_test_engine) as session:
        link = session.exec(select(link_model)).one()
        session.add(
            link_model(
                interview_id=link.interview_id,
                **{lookup_column: getattr(link, lookup_column)},
            )
        )
        with pytest.raises(IntegrityError, match=constraint):
            session.flush()
