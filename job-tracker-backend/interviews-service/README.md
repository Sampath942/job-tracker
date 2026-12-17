# Interviews service

FastAPI backend that stores job interviews in PostgreSQL.

## Configuration

Settings come from environment variables, or from a `.env` file in this folder.
Copy `.env.example` to `.env` to start; it describes each one.

| Variable | Required | Purpose |
| --- | --- | --- |
| `POSTGRESQL_CONNECTION_STRING` | yes | Database connection |
| `API_KEY` | yes | Secret that callers must send, 32 characters or more |
| `CORS_ALLOWED_ORIGINS` | no | Websites whose browser code may call the API |
| `ENABLE_DOCS` | no | Serves `/docs`; off by default |

## Calling the API

Send the key in the `X-API-Key` header. Every endpoint except `/health` answers
`401` without it. In `/docs`, use the **Authorize** button.

The key gives full access to all data. Do not put it in the code of a public
website, where any visitor can read it. CORS does not protect against this: it
only limits which websites a browser lets call the API.

## Running locally

```
uv sync
uv run alembic upgrade head
uv run fastapi dev main.py
```

Tests (the integration tests empty every table of the database in
`DATABASE_URL`, so point it at a throwaway one):

```
uv run pytest -m unit
uv run pytest -m integration
```

## Deploying

1. Create the database, and apply the migrations from your machine with
   `DATABASE_URL` set to its connection string: `uv run alembic upgrade head`.
   The container does not run migrations. Repeat this before deploying a version
   that adds one, and unset `DATABASE_URL` afterwards so that the integration
   tests cannot run against the real database.
2. Deploy the `Dockerfile` in this folder. It listens on `PORT`, or 8000 if the
   host does not set it.
3. Set `POSTGRESQL_CONNECTION_STRING` and a newly generated `API_KEY` as secrets
   on the host. Add `CORS_ALLOWED_ORIGINS` once there is a website.
4. Use `/health` as the health check path. It shows that the app is running; it
   does not check the database.
