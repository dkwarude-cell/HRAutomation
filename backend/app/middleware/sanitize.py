import re
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


# Regex patterns for sanitization
SCRIPT_TAG_RE = re.compile(r"<script[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)
SCRIPT_OPEN_RE = re.compile(r"<script[^>]*>", re.IGNORECASE)
SQL_KEYWORDS_RE = re.compile(
    r"\b(DROP|DELETE|INSERT|UPDATE|SELECT)\b",
    re.IGNORECASE,
)


def _sanitize_body(body: bytes) -> bytes:
    """Strip script tags and SQL injection keywords from request body."""
    try:
        text = body.decode("utf-8", errors="replace")
        # Remove <script> tags and their content
        text = SCRIPT_TAG_RE.sub("", text)
        text = SCRIPT_OPEN_RE.sub("", text)
        # Replace SQL keywords with empty string to prevent injection
        text = SQL_KEYWORDS_RE.sub("", text)
        return text.encode("utf-8")
    except Exception:
        return body


class SanitizeMiddleware(BaseHTTPMiddleware):
    """Middleware to sanitize request bodies and add security headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        # Sanitize body for mutating methods
        if request.method in ("POST", "PUT", "PATCH"):
            try:
                body = await request.body()
                sanitized = _sanitize_body(body)

                # Rebuild request scope with sanitized body
                async def receive():
                    return {"type": "http.request", "body": sanitized, "more_body": False}

                request = Request(request.scope, receive)
            except Exception:
                pass

        response = await call_next(request)

        # Add security headers to every response
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"

        return response
