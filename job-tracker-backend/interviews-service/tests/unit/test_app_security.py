"""Checks on the app around the endpoints. None of them reaches the database."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from internal.config.config import Settings, get_settings
from main import MAX_BODY_BYTES, create_app

URL = "/api/v1/interviews/"
API_KEY = "unit-test-api-key-0123456789-0123456789"
ORIGIN = "https://jobs.example.com"


def make_settings(**overrides) -> Settings:
    values = {
        "postgresql_connection_string": "postgresql://unused",
        "api_key": API_KEY,
        **overrides,
    }
    return Settings(_env_file=None, **values)


def make_client(**overrides) -> TestClient:
    settings = make_settings(**overrides)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-API-Key": ""},
        {"X-API-Key": "wrong"},
        {"X-API-Key": API_KEY + "x"},
        {"X-API-Key": "clé".encode("latin-1")},
        {"Authorization": f"Bearer {API_KEY}"},
    ],
)
def test_request_without_valid_key_is_rejected(headers):
    response = make_client().get(URL, headers=headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing API key"}


def test_every_endpoint_except_health_needs_the_key():
    client = make_client(enable_docs=True)
    checked = 0

    for path, operations in client.get("/openapi.json").json()["paths"].items():
        if path == "/health":
            continue
        for method in operations:
            response = client.request(method, path.replace("{interview_id}", "1"))
            assert response.status_code == 401, f"{method} {path}"
            checked += 1

    assert checked >= 7


def test_valid_key_is_accepted():
    # The invalid limit is reported only after the key check has passed.
    response = make_client().get(
        URL, params={"limit": 0}, headers={"X-API-Key": API_KEY}
    )

    assert response.status_code == 422


def test_health_needs_no_key():
    response = make_client().get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_are_served_only_when_enabled(path):
    assert make_client().get(path).status_code == 404
    assert make_client(enable_docs=True).get(path).status_code == 200


def preflight(client: TestClient, origin: str):
    return client.options(
        URL,
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-api-key,content-type",
        },
    )


def test_cors_preflight_from_allowed_origin():
    response = preflight(make_client(cors_allowed_origins=ORIGIN), ORIGIN)

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_cors_rejects_other_origins():
    client = make_client(cors_allowed_origins=ORIGIN)

    response = preflight(client, "https://evil.example")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cors_is_off_by_default():
    response = preflight(make_client(), ORIGIN)

    assert "access-control-allow-origin" not in response.headers


def test_error_responses_have_cors_headers():
    # Otherwise the browser hides the 401 or 413 from the website's code.
    client = make_client(cors_allowed_origins=ORIGIN)

    unauthorized = client.get(URL, headers={"Origin": ORIGIN})
    too_large = client.post(
        URL, content=b"x" * (MAX_BODY_BYTES + 1), headers={"Origin": ORIGIN}
    )

    assert unauthorized.status_code == 401
    assert too_large.status_code == 413
    for response in (unauthorized, too_large):
        assert response.headers["access-control-allow-origin"] == ORIGIN


def test_body_over_limit_is_rejected_without_content_length():
    def chunks():
        for _ in range(MAX_BODY_BYTES // 1024 + 1):
            yield b"x" * 1024

    response = make_client().post(
        URL, content=chunks(), headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 413
    assert response.json() == {"detail": "Request body is too large"}


def test_cors_origins_are_read_from_comma_separated_variable(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", f"{ORIGIN}, http://localhost:5173")

    assert make_settings().cors_allowed_origins == [ORIGIN, "http://localhost:5173"]


@pytest.mark.parametrize(
    "origin", ["*", "https://*.example.com", "jobs.example.com", f"{ORIGIN}/"]
)
def test_invalid_cors_origin_is_rejected(origin):
    with pytest.raises(ValidationError):
        make_settings(cors_allowed_origins=origin)


def test_missing_api_key_stops_startup(monkeypatch):
    monkeypatch.delenv("API_KEY")

    with pytest.raises(ValidationError):
        Settings(_env_file=None, postgresql_connection_string="postgresql://unused")


def test_settings_error_does_not_reveal_secrets():
    with pytest.raises(ValidationError) as error:
        make_settings(api_key="too-short-secret")

    assert "too-short-secret" not in str(error.value)
