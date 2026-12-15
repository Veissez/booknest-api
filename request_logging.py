import re
from uuid import uuid4

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        incoming = request.headers.get("X-Request-ID", "")
        request_id = (
            incoming
            if re.fullmatch(r"[A-Za-z0-9._-]{1,128}", incoming)
            else uuid4().hex
        )
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id, method=request.method, path=request.url.path
        )
        logger = structlog.get_logger("booknest")
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = request_id
            logger.info("request finished", status=response.status_code)
            return response
        except Exception:
            logger.error("request failed", status=500)
            raise
        finally:
            structlog.contextvars.clear_contextvars()
