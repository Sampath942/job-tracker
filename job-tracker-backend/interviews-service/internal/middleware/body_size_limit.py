from fastapi import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

TOO_LARGE_STATUS = 413
TOO_LARGE_DETAIL = "Request body is too large"


class BodySizeLimitMiddleware:
    """Reject request bodies over ``max_bytes`` with a 413.

    FastAPI reads the whole body into memory before it runs dependencies, so
    the API key check alone does not stop a stranger from exhausting the
    memory of a small instance.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length = dict(scope["headers"]).get(b"content-length", b"")
        if content_length.isdigit() and int(content_length) > self.max_bytes:
            response = JSONResponse(
                {"detail": TOO_LARGE_DETAIL}, status_code=TOO_LARGE_STATUS
            )
            await response(scope, receive, send)
            return

        # A chunked request has no Content-Length, so count what arrives.
        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.max_bytes:
                # Raised while FastAPI reads the body; it becomes the response.
                raise HTTPException(TOO_LARGE_STATUS, TOO_LARGE_DETAIL)
            return message

        await self.app(scope, limited_receive, send)
