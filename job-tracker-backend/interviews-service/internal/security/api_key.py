import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from internal.config.config import Settings, get_settings

API_KEY_HEADER = "X-API-Key"

# auto_error=False so that a missing key and a wrong key get the same response.
api_key_header = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)


def require_api_key(
    settings: Annotated[Settings, Depends(get_settings)],
    api_key: Annotated[str | None, Depends(api_key_header)],
) -> None:
    """Reject the request unless it carries the shared API key.

    This is the only place that knows about the key. When user accounts are
    added, replace it on the router with a dependency that returns the user.
    """
    expected = settings.api_key.get_secret_value()
    # compare_digest takes the same time wherever the keys differ. It only
    # accepts non-ASCII text as bytes.
    if api_key is None or not secrets.compare_digest(
        api_key.encode(), expected.encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
