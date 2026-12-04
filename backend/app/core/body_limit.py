from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.errors import APIError, error_response
from app.rag.service import PDF_LIMIT


class BodyLimit:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        multipart = headers.get("content-type", "").lower().startswith("multipart/form-data")
        limit = 65536 + (PDF_LIMIT if multipart else 0)
        error = APIError(413, "invalid_input", "Request body exceeds the size limit.")
        size = headers.get("content-length", "")
        if size.isascii() and size.isdigit() and (len(size) > 10 or int(size) > limit):
            await error_response(error)(scope, receive, send)
            return
        received = 0

        async def bounded_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                raise error
            return message

        await self.app(scope, bounded_receive, send)
