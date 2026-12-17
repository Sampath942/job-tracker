from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from internal.config.config import Settings, get_settings
from internal.middleware.body_size_limit import BodySizeLimitMiddleware
from internal.routes import interviews_router
from internal.security.api_key import API_KEY_HEADER, require_api_key

# Leaves about 2.5 KB for each row of the largest allowed import.
MAX_BODY_BYTES = 5 * 1024 * 1024


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(
        title="Interviews service",
        # Without the schema, FastAPI does not serve /docs and /redoc either.
        openapi_url="/openapi.json" if settings.enable_docs else None,
    )

    app.add_middleware(BodySizeLimitMiddleware, max_bytes=MAX_BODY_BYTES)

    # Added last so that it runs first: preflight requests carry no API key,
    # and error responses need the CORS headers too.
    if settings.cors_allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_allowed_origins,
            allow_methods=["GET", "POST", "PATCH", "DELETE"],
            allow_headers=[API_KEY_HEADER, "Content-Type"],
        )

    app.include_router(
        interviews_router.router, dependencies=[Depends(require_api_key)]
    )

    # For the host's health checks, so it needs no key. It does not query the
    # database: frequent checks would stop a serverless one from sleeping.
    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app(get_settings())
