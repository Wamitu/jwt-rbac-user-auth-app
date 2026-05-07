import json

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

_SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json", "/favicon.ico"}
_SENSITIVE_FIELDS = {"password", "otp", "current_password", "new_password", "hashed_password"}


class AuditLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in _SKIP_PATHS:
            return await call_next(request)

        # Cache the body so the route handler can still read it
        raw_body = await request.body()

        async def _receive():
            return {"type": "http.request", "body": raw_body, "more_body": False}

        request = Request(request.scope, _receive)

        req_body_str: str | None = None
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and raw_body:
            try:
                parsed = json.loads(raw_body)
                if isinstance(parsed, dict):
                    for field in _SENSITIVE_FIELDS:
                        if field in parsed:
                            parsed[field] = "***"
                req_body_str = json.dumps(parsed)
            except Exception:
                req_body_str = raw_body.decode("utf-8", errors="replace")

        response = await call_next(request)

        user_id: str | None = None
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            try:
                from core.security import decode_token
                payload = decode_token(auth_header.split(" ", 1)[1])
                user_id = payload.get("sub")
            except Exception:
                pass

        ip = request.client.host if request.client else "unknown"

        try:
            from db.models.audit_log import AuditLog
            from db.session import SessionLocal
            db = SessionLocal()
            try:
                log = AuditLog(
                    user_id=user_id,
                    method=request.method,
                    path=str(request.url.path),
                    status_code=str(response.status_code),
                    ip_address=ip,
                    request_body=req_body_str,
                )
                db.add(log)
                db.commit()
            except Exception:
                db.rollback()
            finally:
                db.close()
        except Exception:
            pass  # never let audit logging break a request

        return response
